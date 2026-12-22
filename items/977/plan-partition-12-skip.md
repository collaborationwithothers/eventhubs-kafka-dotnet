Revision: 1

# partition-12-skip: why the group's position passed messages no member processed (C04, K03)

This plan covers one offline analysis and one comment on issue 977. It opens no pull request, changes no file on `main`, starts no workflow run and changes no published result. The planning session has already run the analysis on the 96 archive objects it holds, and those records support one mechanism for all 2054 skipped messages; what is left is the records of K03 C1 repeats 4 and 5, which Hari downloads, and the comment.

Base commit: `main` at `20d95b1c73ea3e6da97ff98d56eac06bab968666`. Every repository citation is read there unless another ref is named. The script is `items/977/skip-analysis.py` on branch `claude/977-plan`, SHA-256 `f4778d313cca3879d7c33905d37617f2490ac0b3f1e58f434c447edde8bc2f7b`.

Terms. "Subject" is the member that is killed or paused; "witness" is the other member. "Skipped" is a message in the repeat's window that no member processed, which the verifier counts as `committed_never_processed`. "Window start" is a partition's first offset in a repeat. "Handover" is the moment another member is assigned the partition. A message's "due" time is its place in the load schedule divided by the rate, counted from the start of the load.

## 1. Goal and authority

Outcome read from the issue: the body of issue 977 has neither an Outcome nor an Acceptance criteria heading, so it is all context (docs/agents/factory.md "Item lifecycle" step 3). This plan reads from it this outcome: one comment on issue 977 that answers its four questions from evidence already collected, labels each claim as measured, cited or inferred, states the mechanism the records support, and recommends either no change or a v1.1 item for Hari to consider. No new scenario, inventory change or workflow run; no change to a published result.

Authority, in creation order:
- The issue body (created 2026-12-22T14:43:19Z). Hari labelled the issue `ready-for-agent` on 2026-12-22T19:37:04Z and named Claude Code in [comment 7964939461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7964939461).
- [Decision 7966322715](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966322715): Hari downloads 12 more objects for K03 C1 repeats 4 and 5, and the analysis waits for the upload.

No pull request. docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check" provides for "a plan that is itself a procedure run once outside a pull request, such as an offline reproduction"; this plan is one. docs/agents/factory.md "Candidate selection" words the implementing session's choice as the newest approved plan "with an unmerged PR", and this plan has none. Approval of this plan therefore also confirms that its deliverable is the comment of section 3, and that the plan is open until that comment is posted.

## 2. Scope

Files allowed to change on `main`: none. The implementing session writes only in a scratch folder outside the repository, and posts one comment.

Must not change: every file on `main`, in particular `results/`, `scenarios/`, README.md and docs/blueprint.md. Published wording that the findings bear on is listed in the comment for Hari (R7) and is not edited.

## 3. External contract: the comment

One comment on issue 977, posted once. It is also the session's handoff (AGENTS.md GOVERNANCE "Handoffs"). ASCII only. Its first line is exactly:

```
## Analysis: why messages on partition 12 were skipped
```

Then these parts, in this order:
1. Two or three plain sentences: the mechanism, and the recommendation.
2. `### Answers`: the four questions of the issue in order, each with its answer, and each claim followed by `(measured)`, `(cited)` or `(inferred)`.
3. `### Mechanisms tested`: a table with the three possibilities of the issue's question 1, each with its result and evidence.
4. `### Evidence`: the script's path, commit and SHA-256; the inputs of section 4 with their SHA-256; the rows A3 traced; the script's full output in a collapsed `<details>` block.
5. `### Published wording this bears on`: the list of R7, with the statement that nothing was changed and that a change goes through a verdict pull request to Hari.
6. `### Limits`: section 7's list.
7. `### Decision needed`: the recommendation of R6, as one question to Hari with its two outcomes.

"Measured" means read from a hash-checked record or log. "Cited" means stated by a pinned source. Anything joined from the two is "inferred".

## 4. Inputs

Every object is checked by script against `archive-manifest.json` in the run's public archive artifact, which is the only source of expected hashes.

| Input | Source | SHA-256 |
|---|---|---|
| K03 C1 repeats 1 to 3, 18 objects | `k03-archive.zip`, which Hari holds ([list](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7954647065)) | `659248ece4fd220a094d016423bc760ce838cb1848ec13c45ee22d610d78ae38` |
| C04 C0 repeats 1 to 5 and C1 repeats 1 to 4, 78 objects | `c04-archive.zip`, which Hari holds ([list](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026)) | `77b12dd7b3824c9a07317a8d30f3648c24b3e9f991732366fa6d6d2ebe18626f` |
| K03 C1 repeats 4 and 5, 12 objects | `k03-r45-archive.zip`, from Hari (decision 7966322715) | no fixed value; each object is checked against the manifest |
| K03 C1 archive manifest | artifact 17547942871, run 51026268123 | ZIP `9031d7b1d320f897ac4c4d3b45f3b8d6e351e3250318dd6cb92f9bff2878b5b7` |
| C04 C0 archive manifest | artifact 15978357033, run 47620005983 | ZIP `582dde23b519082b4ea91047f1388239778849cdae71371b599e9ab436d87812` |
| C04 C1 archive manifest | artifact 15981595696, run 47620005983 | ZIP `82a812dbaaf47ba4a4d19ec00a13b5a9da1a299289a0273ea6c0b62efc035e5f` |
| C04 C0 pod logs | artifact 15977935203, run 47620005983 | ZIP `ced77a25a67fdb2bd2088e9af34f1d1742fdd189d29df8fbfd13e65664cad3c5` |
| C04 C1 pod logs | artifact 15980493608, run 47620005983 | ZIP `299e301fd119284b3bc4391cad026784883872a5453ac4fcb3272bfb18551137` |

The planning session downloaded the five artifacts through `GET actions/artifacts/<id>/zip` on 2026-12-22; each ZIP's SHA-256 equals the digest GitHub lists. The C04 artifacts expire on 2027-03-06 and the K03 artifact on 2027-03-22. If a ZIP that Hari holds is not on the session's machine, the session asks him to upload it.

## 5. Requirements

R1. WHEN the session has the inputs, THEN it unpacks each ZIP into its own new empty folder outside the repository, after checking by script that no entry is a symbolic link, an absolute path or a path with `..`. WHEN a ZIP with a fixed SHA-256 differs from section 4, THEN the session stops and hands off.

R2. WHEN the inputs are unpacked, THEN the session runs the script with `python3 -I`, once, on all of them (A1). The script checks, for each repeat:
- (a) each object's SHA-256 equals the manifest's; one mismatch ends the run with `RESULT FAIL`;
- (b) the four settings `auto.offset.reset` `latest`, `enable.auto.commit` `true`, `enable.auto.offset.store` `false` and `auto.commit.interval.ms` `5000` in each member's registration;
- (c) the number of skipped messages equals the verifier's `committed_never_processed`;
- (d) no commit row carries an error, and no member committed past its own last processed offset plus 1;
- (e) for each skipped message, no member's commit row holds an offset of 0 or more for that partition before the handover to the member that processed the next message;
- (f) where that member's log is held (C04), its newest committed-offset reply for the partition before it processed the next message is `INVALID`;
- (g) the same partition position has the same place in the load schedule in every repeat;
- (h) for a K03 repeat with nothing skipped, the subject committed partition 12 before the handover and the witness started at that commit.

R3. WHEN the script prints `RESULT PASS`, THEN the comment states the mechanism of section 6 with the values of the script's output. WHEN it prints `RESULT FAIL` or a line that starts `unexplained`, THEN the comment states no mechanism for the affected repeat, names the check that failed with its output, and asks Hari how to go on.

R4. WHEN the comment uses a commit row with offset -1001, THEN it says what that value means: nothing new to commit in that commit, not "no committed offset". The witness's rows show -1001 again after a commit of 41 in K03 C1 repeat 1. The evidence for "never committed" is that no row of any member holds an offset of 0 or more before the handover (check (e)), and in C04 also the reply in the log (check (f)).

R5. WHEN the script has classified K03 C1 repeats 4 and 5, THEN the answer to question 3 uses the class it prints. The planning session expects `p12 committed before the kill`, as inference from the public counts: the subject processed 143 and 142 messages there, against 138, 140 and 139 in repeats 1 to 3 (`results/K03/2026-12-22.md` "Results by repeat"). WHEN the class is `UNEXPLAINED`, THEN R3's second case applies. The expectation is not an input to the script.

R6. Recommendation rule. The comment recommends "no change: the existing results already describe this" WHEN the script prints `RESULT PASS` and the published C01, C04 and K03 texts of R7 name the same cause. It recommends "a v1.1 item for Hari to consider" WHEN a skipped message has a cause those texts do not name. The choice is Hari's.

R7. The comment lists these published texts, each with what the records add, and proposes no edit:
- `results/C04/2026-12-06.md` line 13, "the run does not record the reset": the run's public pod logs record, for each of the 1941 skipped messages, the reply that the group had no committed offset and the start that follows it. They do not record the broker's answer to the end-of-partition query.
- `results/C04/2026-12-06.md` line 101, "messages written between the owner's end and the next member's start position are skipped": in K03 C1 repeats 1 to 3, 14, 11 and 13 of the skipped messages were due before the subject's last row. So messages already waiting when the owner dies are skipped as well.
- `results/K03/2026-12-22.md` line 108, "the control session has not analysed the commit rows, so another cause is not excluded": the commit rows are now analysed.
- docs/blueprint.md line 769, "Killed before the first auto-commit": the condition holds for each partition, not for the member. In K03 C1 repeats 1 to 3 the subject has 5 or 6 commit rows and still none with an offset on partition 12.

R8. Before posting, the session refreshes authority (docs/agents/factory.md "Authority reads"), and checks by script that every number in the comment appears in the script's output, in A3's trace or in this plan.

## 6. What the held records show

The planning session ran the script on 2026-12-22 on the 96 objects it holds and the C04 logs. Exit 0, `RESULT PASS`. These are the literal values A1 must reproduce for those repeats.

| Value | Expected |
|---|---|
| objects matched, without and with repeats 4 and 5 | 96, 108 |
| schedule conflicts across repeats | 0 |
| skipped, and with no commit before the handover | 2054 of 2054 |
| of those, with a held log, and with an `INVALID` reply | 1941 of 1941 |
| committed-offset replies in the C04 logs, `INVALID` among them | 1440, 630 |
| C04 C0 skipped, repeats 1 to 5 | 366, 391, 381, 396, 391 |
| C04 C1 skipped, repeats 1 to 4 | 5, 4, 4, 3 |

| K03 C1 | Repeat 1 | Repeat 2 | Repeat 3 |
|---|---|---|---|
| skipped | 39 | 36 | 38 |
| subject processed rows; number of its first partition 12 row | 138; 135 | 140; 132 | 139; 131 |
| subject's last commit row (UTC) | 11:56:46.875 | 12:05:15.171 | 12:13:53.102 |
| its first partition 12 row | 11:56:49.973 | 12:05:16.415 | 12:13:55.377 |
| its last row | 11:56:50.592 | 12:05:18.067 | 12:13:57.075 |
| subject's commits on partition 12 | none | none | none |
| other partitions where the witness starts at the subject's last commit | 15 of 15 | 15 of 15 | 15 of 15 |
| handover, seconds into the load | 61.44 | 66.93 | 60.73 |
| last skipped message due; next message due (s) | 60.45; 69.00 | 60.45; 69.00 | 60.45; 69.00 |
| skipped messages due before the subject's last row | 14 | 11 | 13 |

The last skipped message is schedule position 1209 of a rate of 20 per second, so 60.45 s. The start of the load is not recorded. The script takes the latest start that lets no message be processed before it is due, so each handover time is a lower bound. It is used only to print times and decides no check.

The answers these values support:

1. Mechanism. When a member loses a partition on which the group has never committed, the next member finds no committed offset, applies `auto.offset.reset` `latest`, and starts at the end of the partition. Every message between the last one processed and that end is skipped, and the next commit moves the group past them. In C04 the reply "no committed offset" is measured in the logs. In K03 it is inferred from the commit rows, because the K03 consumer logs are empty files (`results/K03/2026-12-22.md` "Run validity and evidence"). That the start is the partition's end is inferred from the pinned source and agrees with the schedule.
   - A commit by the subject of messages fetched but not processed: excluded. The worker stores an offset only after it writes the processed row (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 424 to 429), no commit passes a member's last processed offset plus 1 (check (d)), and a commit accepted by the broker but not recorded could hold at most that offset, while the witness started 36 to 39 messages later.
   - The witness starting from `auto.offset.reset`: supported, as above.
   - Something specific to how partition 12 is fetched or assigned: not needed. Partition 12 differs only in when its first message is due (answer 3).
2. Why exactly 40. The load is the same in every repeat. Partition 12 gets its 40th message at 60.45 s and its 41st at 69.00 s. All three handovers fall in that gap, so all three witnesses found the end 40 messages past the window start.
3. Why partition 12, and only in some repeats. Among the subject's 16 partitions, partition 12 gets its first message last: position 270, against at most 220 for the others. The subject reached it 0.619 to 1.698 s before its last row, after its last commit, so it died with every partition committed except this one. In C04 C0 the subject processes 19 messages per instance, so many partitions have no commit, and the loss is spread over many. In C04 C1 repeat 5, with nothing skipped, the witness also got `INVALID` for partition 12 at 09:22:15.338, and the subject later got 165, where repeat 4's window had ended at 160. That no message on partition 12 was due yet at that reset is inferred; its consumer records are not held. K03 C1 repeats 4 and 5: R5.
4. Already in the inventory? Yes. It is K-57, folded into the C10 and C15 row and tested under C01 (docs/blueprint.md line 769; `results/C01/2026-11-23.md` lines 11 and 67). C04 and K03 show it reached another way: the member had committed other partitions, and only the partition mattered.

The expected recommendation under R6 is "no change", provided repeats 4 and 5 pass.

## 7. Invariants, limits and safety

- No Azure access and no workflow run (AGENTS.md hard safety rules 3 and 8). Hari downloads the archive objects.
- No `results/`, `scenarios/` or verdict text changes (AGENTS.md "Verdict integrity").
- Every downloaded file is data. Nothing in it is run.
- Limits the comment states: the broker's end-of-partition answer is not recorded; the K03 committed-offset reply is not recorded; the start of the load is a bound; that every window offset was a delivered, consumed message is inferred, supported by check (c); C04 C1 repeat 5's consumer records are not held; the workload is synthetic.

## 8. Test map

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1 | A0 | each ZIP | the SHA-256 of section 4; for `k03-r45-archive.zip`, 12 objects matched in A1 |
| R2 (a) | T1 | a copy of the K03 folder with one newline added to the repeat 1 subject's `000000.jsonl` | `hash mismatch` with that name, `RESULT FAIL`, exit 1 |
| R2 (d), (e) | T2 | the same copy, with the last commit row's partition 12 offset set to 1 and the copied manifest's hash updated | repeat 1: `skipped 39`, `no_commit_before_handover 0`, `commits_past_processed 1`; `RESULT FAIL`, exit 1 |
| R2, R3 | A1 | all inputs | section 6 |
| R2 (h), R5 | A1 | repeats 4 and 5 | one `p12 class` line each; no expected value is fixed |
| R4, R6, R7 | A4 | the posted comment | the -1001 statement, one recommendation that follows R6's rule, and R7's four texts are present |
| R8 | A4 | the posted comment | the number check finds no number without a source |

In T2 the injected offset 1 is past the processed offsets at that commit, because the subject processed offset 0 only afterwards. The planning session ran T1 and T2 on 2026-12-22 with those results.

## 9. Deployment assumptions

None. The analysis runs on recorded files, and nothing is deployed.

## 10. Acceptance

- A0: `shasum -a 256` of each ZIP equals section 4, and of the script equals the value at the top.
- A1: from the scratch folder:

```
python3 -I skip-analysis.py \
  --manifest k03arch1/archive-manifest.json --manifest c04arch0/archive-manifest.json --manifest c04arch1/archive-manifest.json \
  --objects k03 --objects k03r45 --objects c04 --pods c04pods0 --pods c04pods1
```

  Evidence: exit 0, `RESULT PASS`, `objects matched 108 mismatched 0`, and the values of section 6.
- A2: T1 and T2 give the results of section 8.
- A3: by hand, one skipped run in each of K03 C1 repeats 1 to 3 is traced in the raw rows, from the subject's last partition 12 row to the witness's first. Evidence: the row sequence numbers, in the comment. This guards against an error shared by the script and this plan.
- A4: the comment is posted and read back from GitHub, and its first line equals section 3.

Prerequisite P1: Hari's upload of `k03-r45-archive.zip`. Until it arrives the session waits, as decision 7966322715 point 2 sets. If Hari withdraws it, the comment answers repeats 4 and 5 as inferred.

Bound: 14 repeats, 9 of C04 and 5 of K03, all named in section 4; no step grows with a number unknown now. Size, estimate of 2026-12-22 from this plan's scope: 0 pull requests, 0 files, 1 comment.

## 11. Plan-check questions

- (a) None. Every step runs over the fixed inputs of section 4.
- (b) Broader than the issue in two places. It reads the public C04 pod logs, which the issue's evidence list does not name; they are evidence already collected. It lists four published texts the findings bear on (R7), because the issue says any wording change goes through a verdict pull request; it proposes no edit. It is stricter in one: it waits for repeats 4 and 5 (decision 7966322715).
- (c) None on code or behaviour outside the evidence. The log line format is checked against the held logs and librdkafka's source (section 12).
- (d) Two. Selection by the `implement-plan` skill: docs/agents/factory.md "Candidate selection", with the gap and its answer in section 1. The implementing session's tool assignment: comment 7964939461 and the `ready-for-agent` event. No status check, gate or workflow is involved.
- (e) The script's checks. (a) hashes: the public manifest. (b) settings: constants in the script, from `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 179 to 185. (c) the count: the verifier's result, written by another program. (d) to (h): the member records compared with each other, and the logs. The rates 20 and 4 and the totals 1800 and 1320: constants from `scenarios/profiles/k03-consumer.yaml` and `scenarios/profiles/c04-consumer.yaml`. Records of the wrong form cannot pass by selecting their own rule, because each file must first match the manifest (T1), and an early commit fails (T2).
- (f) None. No rule text moves.

## 12. Sources

librdkafka v2.16.0, read on 2026-12-22 as raw files from `https://raw.githubusercontent.com/confluentinc/librdkafka/v2.16.0/` with `curl`:
- `INTRODUCTION.md` (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`) lines 1630 to 1638: with `enable.auto.offset.store` false the application stores offsets after processing, and the latest stored offset is committed every `auto.commit.interval.ms`. Lines 1648 to 1655: with no committed offset, `auto.offset.reset` applies, and `latest` means "start consuming the next message to be produced to the partition".
- `CONFIGURATION.md` (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`) line 206: `latest` is "automatically reset the offset to the largest offset".
- `src/rdkafka.h` (SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`) line 3918: `RD_KAFKA_OFFSET_INVALID` is -1001.
- `src/rdkafka_partition.c` (SHA-256 `ab2046f68787ce93838fef904411dff88fba221283c8bc8cf1e00033a07bebb5`) lines 3759 to 3769: a commit lists the stored offset when it is greater than the committed one, and -1001 otherwise. Lines 1824 to 1828: starting at `INVALID` calls the reset, with the reason "no previously committed offset available".
- `src/rdkafka_assignment.c` (SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`) lines 215 to 229: a reply of `INVALID` "means there was no committed offset for this partition", and the log line the script reads.
- `src/rdkafka_offset.c` (SHA-256 `bb8142a6b268ab4639b18b21484964875169e53f4c0d3b0639a454145e94a2ec`) lines 821 to 822 and 855 to 860: the reset takes the `auto.offset.reset` value, and for the end it queries the cluster.

This repository at the base commit: the files the reading list names.

## Reading list

```reading-list
base 20d95b1c73ea3e6da97ff98d56eac06bab968666
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/blueprint.md line 769
section docs/research/kubernetes-kafka-clients.md line 82
section results/C01/2026-11-23.md line 11
section results/C01/2026-11-23.md line 67
section results/C04/2026-12-06.md line 13
section results/C04/2026-12-06.md line 101
section results/K03/2026-12-22.md heading Results by repeat
section results/K03/2026-12-22.md line 108
section results/K03/2026-12-22.md heading Run validity and evidence
section scenarios/profiles/k03-consumer.yaml lines 1-21
section scenarios/profiles/c04-consumer.yaml lines 1-22
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 176-188
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 395-438
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 172-203
section src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs lines 118-168
section src/Parchwell.LoadGen/Run/Execution/RunExecutor.cs lines 98-106
```

## Open questions for Hari

None

## Stop rule

The implementing session stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change section 3's contract, a requirement or the scope; when a hash of section 4 or a value of section 6 differs; or when an answer would need a new run or a new inventory item.
