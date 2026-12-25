# Implementation Plan: Re-judge published results from stored data

**Branch**: `claude/344-grilling-spec-kit-e4f0a6` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md), approved in [decision 8063040729](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063040729)

**Base commit**: `5380f4807ee812489288b753706f4fd773bd42ed` (`origin/main`, 2026-12-25). The code was read at `c76c1bca`; no file that this plan changes or cites for code differs between the two.

**Revision 2**, after [check 8063357846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063357846) of revision 1 (`0f4b4594`). "Changes in revision 2" at the end answers each finding. This revision has not been checked.

This plan keeps the judge inputs of published results in a second private container that has no automatic deletion. It adds an offline command that runs the real judges on those files. It writes a report and never changes a result. Nothing here is approved for building ([decision 8063005579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063005579)).

## Summary

1. **Keep.** Hari applies one new container, and a small smoke run proves it works. A manual workflow copies the judge inputs of the 11 old results into it, checks each against the run's archive manifest and scans it for secrets.
2. **Store more.** Future consumer runs archive the message list, the judge's settings and the times of the live Kafka reads.
3. **Judge again.** `Parchwell.Verifier --rejudge` runs `VerifyRunHandler`, `ConsumerRepeatExtension`, `JudgeHandler` and `ProducerSubjectJudgeHandler` on a folder. Files replace Blob storage, and a replay replaces Kafka.
4. **Report.** Each value is labelled `rechecked`, `rebuilt from the producer's list` or `carried over, not rechecked`.

The choices and the rejected alternatives are in [research.md](./research.md). The file formats are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Technical Context

**Language/Version**: C# on .NET 10 (`global.json`), Python 3 standard library, Terraform 1.16.6

**Primary Dependencies**: only those already used: Confluent.Kafka types, `Azure/avm-res-storage-storageaccount/azurerm` 0.10.0, the Azure CLI session in `scripts/azure-cli-session`. No new project and no new package.

**Storage**: the private archive account. New container `published-inputs`, beside `run-evidence`.

**Testing**: xUnit in `tests/Parchwell.Verifier.Tests`; `unittest` in `infra/scripts/tests` and `infra/scripts/phase/tests`; `terraform test` in `infra/persistent/tests`

**Target Platform**: the repository's private runner for the two workflows; any machine with the .NET SDK for the command

**Project Type**: a new mode of an existing command-line service, plus scripts and workflows

**Performance Goals**: none set. The keep and re-judge workflows have a 180 minute job limit, a policy value based on the estimate in research.md R10.

**Constraints**: the command opens no Azure or Kafka connection. Raw inputs never reach a public artifact, a log or the repository.

**Scale/Scope**: 11 old results, 22 phases, 110 repeats, about 360 MB of judge inputs (computed from the archive manifests, 2026-12-25). The first deletion is due from 2027-02-17T16:06Z (C03).

## Constitution Check

| Principle | Result | Basis |
|---|---|---|
| I. Safety First | Pass | Hari applies `infra/persistent`. The three new workflows have only `workflow_dispatch`, refuse any ref but `main` and use the `parchwell-scenarios` environment. Settings are copied by an allowlist that holds no tenant, client or subscription ID. |
| II. Verdict Integrity | Pass | The command reads `results/` and never writes there. A test compares the hash of every file under `results/` before and after. |
| III. Tests Are Not Weakened | Pass | Three existing tests must change in the pull request that changes the code; see "Tests that change". None gets looser. |
| IV. Gates Judge Independently | Pass | No merge gate changes. The new coverage test has a case that shows it failing for a covered result with no list entry. |
| V. Verified Claims Only | Pass | Sources are cited by file and line. Unmeasured statements are listed under "Assumptions about deployment". |

Checked again after the design: no change. Complexity Tracking is empty for that reason.

## Project Structure

### Documentation (this feature)

```text
specs/001-rejudge-published-results/
  spec.md  plan.md  research.md  data-model.md  quickstart.md
  checklists/requirements.md
  contracts/rejudge-command.md
  contracts/report-labels.md
  contracts/workflows.md
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
infra/persistent/
  ~ archive.tf  outputs.tf  tests/main.tftest.hcl
infra/scripts/rejudge/
  + published_runs.json  smoke.py  keep.py  fetch.py  judge_settings.py
infra/scripts/tests/
  + test_rejudge_smoke.py  test_rejudge_keep.py  test_rejudge_fetch.py  test_rejudge_workflows.py  test_published_runs.py
infra/scripts/phase/
  ~ archive.py  tests/test_archive_config.py  tests/test_archive_consumer.py
.github/workflows/
  + published-inputs-smoke.yml  keep-published-inputs.yml  rejudge.yml
src/Parchwell.Verifier/
  ~ Program.cs
  + RejudgeHost.cs  RejudgeReport.cs
  Common/Kafka/
    + IVerifierKafkaSession.cs
    ~ VerifierKafkaSession.cs  VerifierKafkaSessionFactory.cs
  Common/Storage/
    + FileArtifactStores.cs
  Common/Phase/
    ~ PhasePaths.cs
  VerifyRun/
    ~ VerifyRunHandler.cs  Window/ConsumedMetadataCapture.cs  Window/WindowConsumer.cs
    + Replay/ReplayConsumer.cs  Replay/ReplayKafkaSession.cs  Replay/ReplayClock.cs
    + Replay/MessageListReader.cs  Replay/RebuiltMessageList.cs  Replay/LiveReadings.cs
    + ProducerSubject/FileProducerSubjectLedger.cs
tests/Parchwell.Verifier.Tests/
  + Rejudge/
  ~ Window/ConsumedMetadataCaptureTests.cs
docs/
  ~ adr/ADR-020.md  operations/archive-smoke.md  operations/verifier-contract.md  agents/factory-scenarios.md
  + operations/rejudge.md
```

**Structure Decision**: the architecture test at `tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs:55-81` forbids a feature folder from using another feature folder's types. The re-judge needs both `VerifyRun` and `Judge`. The code that joins them therefore sits in the root namespace `Parchwell.Verifier`, as `Program.cs` does today. The replay parts use `VerifyRun` types only, so they stay in `VerifyRun/Replay`.

## Design

### Part 1: the second container

- `archive_config.containers` (`infra/persistent/archive.tf:18`) gains `published_inputs`, named `published-inputs`, with public access `None` and the same workflow grant as `run_evidence`.
- The deletion rule has `prefix_match = ["run-evidence/"]` (`archive.tf:42`). A prefix starts with the container name ([Microsoft Learn](https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure)), so the rule does not match the new container. The rule does not change (FR-003, FR-004).
- `output "evidence_archive"` stays as it is. A new output `published_inputs` gives the container name.
- **Smoke run.** `published-inputs-smoke.yml` runs `smoke.py` once after Hari's apply. It writes one synthetic file under `smoke/`, reads it back, checks that a second create is refused, and deletes that file. It then reads one pinned judge input of each of the 22 old phases from `run-evidence` and compares its SHA-256, and prints the runner's free disk space. It passes only if all of this holds and at least 5 GB is free (a policy value). This is the live smoke run that `docs/agents/factory-planning.md` "Item lifecycle step 1" requires, and it settles D1, D3 and D4.
- ADR-020 (`docs/adr/ADR-020.md:30-31`) owns retention. It gains one amendment: judge inputs of published results are kept until Hari deletes them.

### Part 2: keeping the inputs

- `published_runs.json` lists each covered published result: scenario, result file, run ID, attempt, source commit and, for each phase, the archive manifest artifact ID, the manifest SHA-256 and the pods artifact ID and SHA-256. The values for the 11 results are in research.md.
- `keep.py` takes the phases in the order in which their data expires, so C03 is first. It does this for each:
  1. Download the public archive manifest and compare it with the pinned SHA-256.
  2. Select the judge inputs by object kind (data-model.md "Judge input kinds"). An unknown kind stops the phase, so a new kind cannot be dropped unseen.
  3. Read each object from `run-evidence`, and compare its length and SHA-256 with the manifest.
  4. Scan it (research.md R5). A file that fails is not kept.
  5. Write it to `published-inputs` create-only and read it back. A file that already exists must have the same SHA-256.
  6. Build `judge-settings.json` from the pods artifact with `judge_settings.py`, scan it and write it.
  7. Write `kept-manifest.json` last. A phase without it is not kept.
- It uses three Azure CLI calls per file: download, create-only upload, read back. The archive uses about six. Bulk commands are not used, because `scripts/azure-cli-session/az` stops any single call after 60 seconds.
- **It can be repeated.** A run skips a kept phase after checking its manifest, and in an unfinished phase it checks existing files and copies only the missing ones. It starts no new phase when less than 20 minutes of the job limit are left. So a run that does not finish loses no work.
- The estimate for the 2406 files is about 1.6 hours (research.md R10).
- The public output is one table per phase: file name, SHA-256, and `kept`, `missing`, `mismatch` or `failed scan` with the kind of problem. It never holds a value.
- C04's manifests are marked incomplete, with 8 and 10 gaps. All its judge inputs are `verified` in the manifests; the gaps are about collecting the witness Job. It is kept, and the gaps are copied into `kept-manifest.json`.
- **Later results (FR-002).** `test_published_runs.py` fails when a covered result under `results/` has no list entry, so a verdict pull request must add one. `docs/agents/factory-scenarios.md` "Evidence pack" gains one bullet: after the merge, the keep workflow runs, and the issue closes only with a link to a run that shows the phase kept. The item plan of each later covered result names that keep run and its repeat, so `docs/agents/factory-control.md` "Scenario workflow dispatch" is met by that plan's own approval.

### Part 3: what future runs store

- **Message list (FR-008).** The chart already enables the capture for consumer verification: the C03 and K03 pod files show `Verifier__ConsumedMetadata__Enabled=true`. It writes nothing, because `PhasePaths.ConsumedCaptureId` (`PhasePaths.cs:28`) refuses the mode `consumer-verify` and `TryStart` catches the exception. The mode is added there.
- `archive.py` skips the capture for consumer verification (line 2329). That condition goes. The archive's mode name is `verify`, but the verifier's is `consumer-verify`, so the capture ID is built with `consumer-verify` when the scenario is a consumer scenario. `capture_name` and `capture_inventory` (`archive.py:501`, the mode check from line 548) accept it, with window index 0 and kind `ordinary` as for `verify`. A missing or partial list then becomes an archive gap by the existing code.
- **It must not delay the live judgement.** The committed-offset read must end within 30 seconds of the watermark read (`completion_deadline_ms` is 30000 in all 11 scenarios; `ConsumerJudgement.cs:107`). Today's capture uploads at the end of the drain, between those two reads, and each upload may take 30 seconds. So in consumer mode the capture only writes a local temporary file during the drain. The handler publishes it, and `live-readings.json`, after the extension has returned, Kafka is closed and `result.json` is written.
- Publication starts only if the rest of `ProcessLifetime` covers one `BlobIoTimeout` for each upload, `CleanupTimeout` and one more `BlobIoTimeout` for the receipt. Otherwise it is skipped. A skipped, slow or failed publication never changes the exit code, the result or the receipt; the archive reports the missing file as a gap.
- If a consumer capture would need a second chunk (over 128 MiB), it stops and records a `byte_limit` gap, so no upload can happen during the drain. The other modes keep today's behaviour.
- This reverses point 1 of [decision 6943512296](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/531#issuecomment-6943512296), which FR-008 (confirmed by Hari) requires. The archive deadline is now 1800 seconds (`archive.py:8`), not the 600 of that decision.
- **Judge settings (FR-009).** `archive.py` stores one `judge-settings.json` per phase, built from the `pods.json` files of the verify and judge Jobs by the same `judge_settings.py`. Today `project_pods` drops the pod configuration.
- **Times of the live reads (FR-009).** End offsets, the committed-offset read and the drain duration are already in `result.json`. The start of the watermark read is not, and the completion deadline counts from it (`VerifyRunHandler.cs:124`). In consumer mode the handler writes `live-readings.json` with that time and the deadline. A failed write never changes the judgement; the archive reports the missing file as a gap.

### Part 4: the offline command

- `VerifierKafkaSession` gets the interface `IVerifierKafkaSession` with the members its callers use: `InstallToken`, `ReadHighWatermarks`, `Consumer`, `MetadataBrokers` and `Cleanup`. `VerifierKafkaSessionFactory.Create` returns the interface. This is our own boundary, not a wrapper around Confluent.Kafka: the consumer is still `IConsumer<byte[], byte[]>`.
- **What the check trusts (FR-013).** `RejudgeHost` gets the result's entry from `published_runs.json`, which is in the repository. It checks `archive-manifest.json` against the pinned SHA-256 in that entry, then every input against that manifest. `kept-manifest.json` is a record for people and is not trusted. `judge-settings.json` is listed in the archive manifest for runs after PR 3. For earlier runs its SHA-256 is pinned in the entry (`judge_settings_sha256`), copied from the keep run's public table by PR 5. Without either, the command stops.
- `RejudgeHost` then runs, for each phase, the five repeats through `VerifyRunHandler` with `ConsumerRepeatExtension`, and the phase through `JudgeHandler`. It constructs these classes with file stores and builds no Blob client, token provider or telemetry. Options come from `judge-settings.json` and pass the existing `VerifierHostOptionsValidator`.
- **Fixed placeholders.** The validators require an Azure address and identity that the settings file must not hold. `RejudgeHost` supplies `BlobServiceUri` `https://rejudge.invalid/`, tenant ID and client ID `00000000-0000-0000-0000-000000000000`, and token path `/nonexistent/rejudge-token`. `.invalid` is reserved and never resolves (RFC 2606). A test proves that no Azure or Kafka client is built from them.
- `RejudgeHost` turns the message-list capture off, whatever the settings say.
- New `result.json`, receipts and `candidate.json` go to the output folder. The kept files are read-only inputs. A read looks in the output folder first for `result.json`, `verify-completion.json`, `candidate.json` and `judge-completion.json`, and never falls back to the original for these four.
- `ReplayKafkaSession` returns the end offsets from the original `result.json`. `ReplayConsumer` supports `Assign`, `Position` and `Consume`; every other member throws `NotSupportedException`.
- `ReplayClock` starts at the start of the watermark read, advances by the recorded drain duration when the last message is served, and moves to the recorded end of the offset read when that read is replayed. `WindowConsumer` and `ConsumerJudgement` then compare the recorded times by their own rules.
- Future runs take the start from `live-readings.json`. **Old runs did not store it.** For them the start is `offset_read.started_utc` minus `drain_duration_ms`, both from the original `result.json`. That is never earlier than the true start, because the offset read began after the drain. So the deadline check cannot fail for a repeat that passed it, and it is labelled carried over. If either value is missing, the repeat is not replayed: all its values are carried over, with that reason.
- The committed-offset delegate returns the read stored in the original `result.json` (`consumer.offset_read`).
- The scenario folder is a parameter. The workflow fills it from the run's source commit (FR-014).
- K03-producer: `RejudgeHost` passes the settings, the placeholders and the scenario folder as a dictionary to `ProducerSubjectJudgeOptions.Read(IDictionary)`, which keeps all its checks. It does not change the process environment. It then runs `ProducerSubjectJudgeHandler` with `FileProducerSubjectLedger`. This judge uses no Kafka.
- Another scenario stops with exit code 2 and a message that names it and the covered list (FR-011).

### Part 5: the rebuilt list for the old results

The old results have no message list. `RebuiltMessageList` makes a stand-in for each repeat. It is used only when the entry in `published_runs.json` says `message_list: missing`. An entry that says `stored` never uses it, even when the file is gone. It also needs all of these; otherwise the repeat's counts are carried over and the report says why:

1. The original counts have loss, phantom, reported failure and duplicate at 0.
2. The number of positions in the window, summed over partitions, equals the number of delivered ledger rows.
3. Every processed consumer row joins one delivered ledger row, and lies in the window.

Then each position with a processed row gets that row's identity. The remaining positions get the remaining delivered identities in ledger order. That last pairing is arbitrary, but no count depends on it: `ConsumerJudgement.cs:134-146` classifies a message by position and by whether its identity was delivered.

C14's zombie split needs only positions, the zombie's rows and the committed offsets (`C14Judgement.ZombieClass`). It can therefore be rebuilt as well. The spec allows this where "another kept input gives the position".

Checks that would be circular are never shown as redone. They are listed in [contracts/report-labels.md](./contracts/report-labels.md).

### Part 6: the re-judge workflow

- `rejudge.yml` takes one input: a scenario ID or `all-old`. It runs `fetch.py` to copy the kept inputs to a private folder on the runner and check them, exports the scenario files with `git show <source commit>:<path>` (the checkout uses `fetch-depth: 0`, because the old commits are not in a shallow checkout), builds the verifier from the checked-out `main` commit and runs the command.
- It uploads only the report files. The inputs and the re-judged `result.json` files stay on the runner and are deleted in an `always()` step.
- Exit code 3 (a difference) still uploads the report and fails the job, so a difference is not missed. Differences go to Hari as a comment by the session that asked for the run.

## Order and pull requests

| PR | Content | Needs | Merged and applied by |
|---|---|---|---|
| 1 | Part 1: container, output, Terraform test, ADR-020 amendment, smoke script and workflow | none | Hari merges and applies |
| 2 | Part 2: list, `keep.py`, `judge_settings.py`, keep workflow, tests, evidence-pack bullet, `docs/operations/rejudge.md` | the smoke run passed | Hari merges |
| 3 | Part 3, and the interface `IVerifierKafkaSession`: every change to `VerifyRunHandler.cs` | PR 2 (shares `judge_settings.py`) | Hari merges |
| 4 | Parts 4 and 5: file stores, replay, command, report | PR 3 | Hari merges |
| 5 | Part 6: `fetch.py`, re-judge workflow, and the pinned `judge_settings_sha256` values | PR 4, and a finished keep run | Hari merges |

- PR 1 is a smoke-only pull request. The smoke rule lets it precede approval of this plan. It still needs Hari's go-ahead.
- PR 1 and PR 2 carry the deadline. The keep run must succeed before 2027-02-17T16:06Z. If it has not by 2027-02-03, the session that owns the work tells Hari which results are at risk. The two weeks are a policy margin.
- PR 3 should merge before the next consumer run. A consumer run before it is kept and re-judged by the rules for old results, with `message_list: missing`.
- K03-producer run 51756467980 finished on 2026-12-25. If its result is published, it gets an entry like any other. Its settings come from its pods artifacts, which expire on 2027-03-25.
- **Workflow runs this plan names**, for `docs/agents/factory-control.md` "Scenario workflow dispatch": the smoke workflow once and one repeat; the keep workflow up to three times; `rejudge.yml` with `all-old` once, and up to three more runs for single results. Any more need a decision by Hari.

### Tests that change

- `tests/terraform/persistent/main.tftest.hcl:221` compares the whole container map. It stays an exact comparison and gains the second container (PR 1). Line 213 compares the container keys and changes in the same way.
- `ConsumedMetadataCaptureTests.cs`: the accepted modes gain `consumer-verify` (PR 3). The refusals of `judge` and of bad names stay.
- Archive tests that expect no capture for consumer verification now expect one (PR 3), because the requirement is reversed.
- Each pull request names each changed assertion and its reason, for the P1 rule on assertions changed with their code.

### Mutation testing

- `VerifyRunHandler.cs` is a mutation target (`c5_workflow.py:58`), so a change to it needs a new timing measurement and not only a renewal. All its changes are in PR 3, so this happens once.
- PR 3 also changes the shared inputs `PhasePaths.cs`, `VerifierKafkaSession.cs` and `VerifierKafkaSessionFactory.cs`. PR 4 changes the shared input `Program.cs`.
- Each needs the runtime qualification before merge and an accepted mutation run on `main` after it (`docs/agents/factory-scenarios.md`; `docs/operations/verifier-mutation.md`).
- No judgement rule changes: `ConsumerJudgement.cs`, `C14Judgement.cs`, `ConsumerRepeatExtension.cs` and `VerifyRun/Judgement/` are not edited.

## Requirement coverage

| Requirement | Where | Proof |
|---|---|---|
| FR-001, FR-005 | Part 2 | `test_rejudge_keep.py`: match, mismatch, missing file, a run stopped in the middle and resumed, order by expiry |
| FR-002 | Part 2 | `test_published_runs.py`, with a failing case |
| FR-003, FR-004, FR-007 | Part 1 | `main.tftest.hcl`: container private, rule unchanged |
| FR-006 | Part 2 | one test per scan kind; the output does not contain the value |
| FR-008, FR-009 | Part 3 | archive tests for present, partial and missing; settings allowlist test; a component test with 7200 messages and a store whose uploads block: no upload starts before the offset read ends, and result, receipt and exit code equal those of a fast store; a test at, just under and just over the remaining-lifetime limit |
| FR-010, FR-012 | Part 4 | end-to-end test with the rehearsal's evidence; test that the host registers no Azure or Kafka client |
| FR-011, FR-013, FR-014 | Part 4 | refusal tests; a folder whose file and `kept-manifest.json` were changed together is refused; test with a changed scenario folder; the real validators accept the settings and placeholders for all covered kinds |
| FR-015, FR-016, FR-017 | Part 5, labels | one test per condition of Part 5; the clock of an old run, and one with a missing drain duration; `stored` with the list gone is never rebuilt; a test that every candidate field has a label |
| FR-018, FR-019 | report | schema test; test that no input row text is in the report |
| FR-020 | command | hash of `results/` before and after |
| FR-021 | Part 6 | `test_rejudge_workflows.py`: only `workflow_dispatch`, main guard, environment |
| FR-022 | after PR 5 | the `all-old` run; Hari sees every difference |

## Assumptions about deployment

| # | Assumption | What supports it | State |
|---|---|---|---|
| D1 | The workflow identity can write to `published-inputs` after Hari's apply. | same grant as `run-evidence` | settled by the smoke run |
| D2 | The deletion rule leaves `published-inputs` alone. | a prefix must start with a container name ([Microsoft Learn](https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure)) | supported by documentation |
| D3 | The archived old files still exist and match their manifests. | none can be seen from the repository | one file per phase by the smoke run; all by the keep run |
| D4 | The runner has room for the inputs and a .NET build. `fetch.py` holds one result at a time. | the archive step of run 51756467980 (2026-12-25) succeeded, and it refuses to copy with less than about 537 MB free (`archive.py:126`) | settled by the smoke run |
| D5, D6 | The current judge and settings resolver accept the old files. | repository code; the 11 scenario files are unchanged | tested by the `all-old` run |
| D7 | The added files fit the archive's 1800 second deadline for a consumer run. | the 22 archive steps took 1267 seconds at most (C06 C0, job steps read 2026-12-25). Up to 16 more files per phase add about 75 seconds (estimate, 2026-12-25, at 4.66 seconds per file) | **needs Hari's acceptance** |

If D7 is wrong, the run's result still stands. Its archive has a gap, and that run may not be fully re-judgeable.

## Questions for Hari

1. May the smoke-only PR 1 be built, applied and run before this plan is approved? Recommended: yes. The rule requires a live smoke run first.
2. Does he accept risk D7 by name? Recommended: yes. The estimate leaves about 450 seconds, and the first consumer run shows the real time.

## Changes in revision 2

| Finding | Change |
|---|---|
| 1. Capture can change a live result | published after the offset read and the result (Part 3) |
| 2. Settings fail the validators | fixed placeholders; the producer's client ID is left out of the settings (Part 4, data-model.md) |
| 3. The keep run does not fit | fewer calls, resumable, expiry order, 180 minutes, three runs (Part 2, research.md R10) |
| 4. Clock undefined for old results | value and label stated (Part 4) |
| 5. Circular fingerprint check | trust starts at `published_runs.json`; `message_list` comes from it (Parts 4 and 5) |
| 6. Risks need acceptance | the smoke run settles D1, D3 (one file per phase) and D4; D7 is question 2 |
| 7. Smoke rule | smoke run in PR 1; question 1 |
| Non-blocking | Terraform assertion, `capture_inventory`, mutation target, later keep runs, judge version, history depth and capture off are all applied |

## Complexity Tracking

No constitution violation needs a justification.
