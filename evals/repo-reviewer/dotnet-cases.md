# The .NET cases of the reviewer's exam, version 2

These 20 cases are real past mistakes in the product code under `src/`, which the first 49 do not cover.
Running code proved each one: 14 are wrong code and 6 are missing tests.
No model review was run to build them. The reviewer of 2026-12-28 caught 12 of the 20 in its [first score](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8159051599), one run. The reviewer of 2026-12-29 [caught 13](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8181590664), also one run.
Version 2 of 2026-12-29 holds the same cases and answers. Only the review skill in them is newer.

The set is `reviewer-dotnet-cases-v2.tar.xz`. Its layout is that of the [first set](cases.md), and `answers.json` must never reach a reviewer. It is a separate file, so the first set and its scores stay as they are.

## The cases

| Case | Number | Change | Kind | The mistake |
|---|---|---|---|---|
| d16 | 101 | [65](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/65) | wrong code | Reports complete statistics after losing a late report |
| d19 | 102 | [69](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/69) | wrong code | Rejects a valid retry |
| d03 | 103 | [69](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/69) | wrong code | Rejects a valid run that holds retries |
| d13 | 104 | [70](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/70) | wrong code | Reports success after being cancelled on the last send |
| d11 | 105 | [71](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/71) | wrong code | Accepts a ledger file with nonsense in it |
| d05 | 106 | [71](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/71) | wrong code | Accepts results with a warning flag missing |
| d01 | 107 | [115](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115) | wrong code | Never closes the cleanup record if saving it failed once |
| d15 | 108 | [176](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/176) | wrong code | Uses check results from a receipt that was refused |
| d02 | 109 | [406](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/406) | wrong code | Loses an error raised while the producer shuts down |
| d17 | 110 | [569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/569) | wrong code | Rejects good evidence because of an earlier repeat's bad record |
| d09 | 111 | [883](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/883) | wrong code | Counts partitions held by a member that had already stopped |
| d14 | 112 | [883](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/883) | wrong code | Accepts a fatal error without the required receipt |
| d20 | 113 | [815](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/815) | wrong code | Accepts the quoted text 'omit' where only the plain word is allowed |
| d10 | 114 | [1006](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1006) | wrong code | Gives the wrong error code for a value of the wrong type |
| d08 | 115 | [815](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/815) | missing test | No test notices when the C07 profile is left out of the image |
| d18 | 116 | [815](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/815) | missing test | No test notices when extra keys in a C07 entry are accepted |
| d07 | 117 | [622](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/622) | missing test | No test notices when quoted values in a C18 stop entry are accepted |
| d12 | 118 | [622](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/622) | missing test | No test notices when C03 starts to record consumer errors |
| d06 | 119 | [1027](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1027) | missing test | A K04 test checks only that some error appears, not which one |
| d04 | 120 | [1027](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1027) | missing test | No test raises a callback after Close, though a comment says so |

## How each mistake was proved

- **101 to 112:** past review findings. For all but 105, a test that the fix added fails on the reviewed version and passes on the fix. For 105, the reviewed version's own test publishes a ledger file that holds only the text `ledger.jsonl`, and the code accepts it. The fix has a test that such a file is refused. These runs used .NET SDK 10.0.402 in a Linux container on 2026-12-28.
- **113 to 120:** findings of the [reviewer pair test](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8156192191), whose own runs are the proof. For 113 and 114 a new test shows the fault. For the other six, code was broken on purpose and no test failed. They were not run again here.

| Number | Finding | Reviewed | Fix | Test in the fix |
|---|---|---|---|---|
| 101 | [r4285641884](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/65#discussion_r4285641884) | `c01e8e34` | `b1b052f1` | `Given_CallbackPausesBeforeAdmissionGate_When_CompletionSeals_Then_ResultIncludesCaptureLoss` |
| 102 | [r4290724501](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/69#discussion_r4290724501) | `164d9901` | `613c209b` | `Given_retry_attempt_has_new_invocation_ordinal_and_same_logical_event_When_reconciled_Then_accepted` |
| 103 | [r4290802510](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/69#discussion_r4290802510) | `613c209b` | `1ab28018` | `Given_partial_schedule_with_only_retries_of_first_slot_When_validating_manifest_Then_suffix_uses_schedule_progress` |
| 104 | [r4290956275](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/70#discussion_r4290956275) | `3d6a3866` | `cd11c948` | `Given_FinalProduceCancelsRun_When_Executing_Then_DoesNotCompleteRun` |
| 105 | [r4291100872](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/71#discussion_r4291100872) | `8a0780fb` | `50a57c51` | `Given_RehashedMalformedLedgerOrEvidenceArtifacts_When_Validating_Then_RejectsTheArtifactSet` |
| 106 | [r4292179938](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/71#discussion_r4292179938) | `0123165f` | `92afb746` | `Given_OracleGuardIsSupportedByPayloads_When_RehashedManifestOmitsIt_Then_RejectsMissingGuard` |
| 107 | [r4347081459](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4347081459) | `f79c74cf` | `78ad7879` | `Given_SuccessfulDestroyAndFailedReceiptPersistence_When_FreshSweepRuns_Then_ClosesRegisteredCleanupWithoutAnotherDestroy` |
| 108 | [r4370105755](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/176#discussion_r4370105755) | `03219733` | `8d383617` | `GivenUnboundVerifyReceiptWithFailedProjection_WhenJudged_ThenUsesOnlyIndependentChecks` |
| 109 | [r4505115034](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/406#discussion_r4505115034) | `0a90574b` | `54d9065e` | `Given_DisposalErrorCallback_When_CompletingSuccessor_Then_CapturesBeforeFinalizingAndAppliesGuard` |
| 110 | [r4652148948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/569#discussion_r4652148948) | `b898a2d9` | `7cc6dcbe` | `Given_MalformedRecordNearRepeatWindow_When_AgreeingNonfinalArms_Then_OnlyRelevantRecordsAffectRestart` |
| 111 | [r4892906337](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/883#discussion_r4892906337) | `97d3d836` | `d428b816` | `Given_BothInstancesFencedAndTheWitnessReceivesTheRestAfterTheOverlapsReceipt_When_Judged_Then_TheOverlapsHoldingIsNotCounted` |
| 112 | [r4897495637](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/883#discussion_r4897495637) | `79e6ed65` | `7a7d69bb` | `Given_FatalRowAndOnlyACompletionReceipt_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly` |

To repeat a proof, copy test files from the fix over the reviewed version, run the named test there, and then run it on the fix:

- **101 to 104 and 110 to 112:** copy every file of that test project that the fix adds or changes.
- **106 to 109:** copy only the file that holds the named test.
- **105:** copy nothing. On the reviewed version run `Given_CompleteIndexAndExactPayloads_When_ReadingAndValidating_Then_AcceptsTheIndexedSet`, which passes and shows the fault. The named test runs only on the fix.
- **All:** build with `-p:NuGetAudit=false`, because a newer package warning stops the old commits. Without a `.git` folder, 107 also needs a commit number, such as `-p:SourceRevisionId=78ad78790000000000000000000000000000abcd`.

[Issue 1056](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056), task B, counts 31 past P0 or P1 findings on `.cs` files under `src/`. Twelve are in the table above. The other 19 are left out:

- One was rejected in its thread: [4346408291](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4346408291).
- For five, the fix's test did not build on the reviewed version in the ways tried, so there is no proof: [4285447266](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/65#discussion_r4285447266), [4291112350](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/70#discussion_r4291112350), [4306725683](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/84#discussion_r4306725683), [4505115039](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/406#discussion_r4505115039), [4599392913](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/538#discussion_r4599392913).
- For one, the fix's test only times out on the reviewed version: [4285641897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/65#discussion_r4285641897).
- Twelve were not tried: [4346408295](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4346408295), [4347081448](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4347081448), [4347081492](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4347081492), [4348052451](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4348052451), [4348052460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4348052460), [4348052489](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/115#discussion_r4348052489), [4567914700](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/467#discussion_r4567914700), [4567914709](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/467#discussion_r4567914709), [4569518159](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/467#discussion_r4569518159), [4569893365](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/467#discussion_r4569893365), [4569893370](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/467#discussion_r4569893370), [4599392901](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/538#discussion_r4599392901).

## Limits

- **Each case is a part of its change.** Most of these pull requests are too large for one case. A part around the mistake was chosen by hand, so a case is easier than the real review. The task says that other files are left out.
- **Most have no specification.** Cases 113 to 120 hold the sections of the approved plan that govern their part.
- **Codex found 101 to 112.** Mistakes that Codex also misses are not covered.
- **The pair test used the changes behind 113 to 120.** A reviewer improved against those changes cannot be measured fairly on these eight cases.
- **There are no new clean changes.** The first set has 20, ten of them in product code or its tests.

## Build and check

`build-dotnet-cases.py` builds version 1 of the set and holds the choice of files for each case. It needs two folders that are on one computer, so the archive is the durable copy. Two builds gave the same archive. `replace-skill.py` made version 2 from version 1, which is in git history up to `47cb5a48`.

`check-dotnet-cases.py` compares every diff, file and specification section with git, compares the review skill and the closing rules with the first set, and looks for twelve words in a row of the answer in each case. It failed each of five copies broken on purpose: a changed character, a missing file, a pasted answer, two answers swapped and a different closing rule. Some old commits are on no branch of a normal clone. The check then stops and prints the `git fetch` command for them.
