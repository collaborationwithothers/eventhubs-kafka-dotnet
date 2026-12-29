# The reviewer's test cases, version 2

The set holds 69 cases: 49 real past mistakes and 20 changes in which no serious mistake is known.
It was built on 2026-12-28 for the small design in [eval-design.md](eval-design.md). Building it ran no model review.
Version 2 of 2026-12-29 holds the same cases and answers. Only the review skill in them is newer.
The set is in `reviewer-cases-v2.tar.xz`, one compressed file, because the 69 folders hold about 750 text files.

## What is in the archive

- `cases/c01` to `cases/c69`: one folder per case. `00-task.txt` is the task and the numbered files are the whole reading list. `01.txt` is the review skill, so a test of a new skill replaces that file.
- `answers.json`: which case is which, and the original finding for each mistake. **A reviewer must never see it.** Case names are shuffled (seed 1056), so a name does not show the group.
- `SHA256SUMS`: one hash for each case file and for `answers.json`, to notice any later change.

Before a run, unpack the archive outside the repository, copy one case folder to a place of its own and replace `{FOLDER}` in its task with that place.

## The 49 mistakes

Apart from the review skill, these are the exact files that the reviewer read in the small-size test of [issue 1053](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1053#issuecomment-8120305329). That test caught 41 of the 49. It used the review skill of `7a92498b` (2026-12-27), which version 1 held. Version 2 holds the skill of `47cb5a48` (2026-12-29), and `check-cases.py` compares with that commit. That skill caught [39 of the 49](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8181590664) in one run.

One exception: finding 17 was reviewed on a slightly larger earlier build, with an older closing line in its task. Here every case has the same closing rules.

## The 20 clean changes

"Clean" means that nobody has found a serious mistake, not that there is none. Each change met all of these on 2026-12-28:

1. It was merged to `main`, and is not a pull request behind any of the 90 findings that issue 1053 examined.
2. No review comment on its lines was rated P0 or P1.
3. The hosted Codex review reported no findings on the exact version that was merged, and that version's checks passed.
4. No issue, pull request or comment (10,499 texts searched by script, matches read) blames it for a later fault.
5. The titles of later changes that removed its lines were read, and none names a serious fault in it.
6. It changes at least 40 lines and fits the size of the other cases.

One candidate, [pull request 669](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/669), was dropped under point 4: issue 798 reports that its fix did not hold.

From the changes that passed, the session picked for variety, with half in product code or its tests. None of the 49 mistakes is there.

| Case | Change | Merged | Kind |
|---|---|---|---|
| c05 | [Isolate the native metric state test capture](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/544) | 2026-11-17 | product code or its tests |
| c07 | [Bound private packet flow-label storage](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/369) | 2026-11-04 | product code or its tests |
| c15 | [docs: correct verification and handoff wording](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/460) | 2026-11-13 | documents or replay tooling |
| c23 | [C5 mutation: replay mutants 11986 and 11988 with their syntax-tree grouping (#312)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/314) | 2026-11-01 | documents or replay tooling |
| c25 | [Log a safe exception summary when the consumer worker fails](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/557) | 2026-11-19 | product code or its tests |
| c26 | [ci: update C5 coverage trial for ProbeGateHostTests exclusion and coarse shard (#914)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/916) | 2026-12-15 | script or workflow |
| c31 | [Fail with a Docker message when LoadGen finds no Docker endpoint (#444)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/446) | 2026-11-13 | product code or its tests |
| c33 | [Make producer registration tests independent of CPU load](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/645) | 2026-11-29 | product code or its tests |
| c38 | [Accumulate packet-capture statistics](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/366) | 2026-11-04 | product code or its tests |
| c39 | [Fix fenced close receipt for C14 consumer worker (#886)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/892) | 2026-12-12 | product code or its tests |
| c40 | [Add the wait timer test workflow (issue 618, wait-timer-test)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/623) | 2026-11-28 | infrastructure or shell |
| c43 | [Test the B10 sweep line, final sweep and Judge on live-form pod seconds (#483)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/489) | 2026-11-15 | product code or its tests |
| c46 | [Reject non-text content in source ID cells](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/53) | 2026-10-14 | script or workflow |
| c47 | [Boundary clock timers](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/642) | 2026-11-29 | product code or its tests |
| c48 | [Replay script: check the replayed tree and state which tests it runs (#280)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/284) | 2026-11-01 | documents or replay tooling |
| c50 | [Fix late-capture test synchronization races (#885)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/888) | 2026-12-12 | product code or its tests |
| c59 | [C18 attribution extract: manual workflow to copy the attribution rows from the evidence archive (issue 649, PR 1)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/656) | 2026-11-29 | infrastructure or shell |
| c63 | [Separate archive workflow failure-suppression test policy](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/530) | 2026-11-16 | infrastructure or shell |
| c64 | [Add the dedicated K03 producer topic behind a switch (issue 982)](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/986) | 2026-12-22 | infrastructure or shell |
| c69 | [Receipt clarifications and shellcheck coverage](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/197) | 2026-10-25 | infrastructure or shell |

## Checks

`check-cases.py` passes, on the folder and on the archive. It compares the 49, without the review skill, with the reviewed copies byte for byte (this needs the evidence folder of issue 1053, which is not in the repository), compares the 20 diffs with git, and looks for the answer's comment number or sentences in the mistake cases. It also failed each of five copies broken on purpose: a changed character, a pasted answer, a missing file, two answers swapped, and a different closing rule in one task.

## Limits

- **A serious finding on a clean change may be real.** It is settled by decision D8 before it counts as a false alarm.
- **The clean cases have no specification.** Neither do most mistake cases. The reviewer is told so in the task.
- **The size of the clean cases is an estimate:** a median of 55,362 tokens of supplied text, against 56,007 for the mistakes by the same formula. Their real peak is known only after a run.
- **The answers are public.** The archive holds them, and so does issue 1053. A run is valid only in a sealed folder, checked from its transcript.
- **The groups differ in kind.** The clean set has product code and the mistake set has none, so the false-alarm rate and the catch rate describe different mixes.

## Rebuild

`build-cases.py` rebuilds version 1 from the evidence folder of issue 1053 and this repository's git history. That folder is on one computer. Fourteen of the mistakes come from saved copies that no commit holds, so the archive is the only durable copy of those cases. `replace-skill.py` made version 2 from version 1, which is in git history up to `47cb5a48`. The same input gives the same archive.
