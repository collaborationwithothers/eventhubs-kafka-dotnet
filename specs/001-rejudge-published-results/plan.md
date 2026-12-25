# Implementation Plan: Re-judge published results from stored data

**Branch**: `claude/344-grilling-spec-kit-e4f0a6` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md), approved in [decision 8063040729](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063040729)

**Base commit**: `c76c1bca2dc57350dc2382f1e8702508cee22bf6` (`origin/main`, read again on 2026-12-25). Every statement about code below was read at this commit.

This plan keeps the judge inputs of published results in a second private container that has no automatic deletion. It adds an offline command that runs the real judges on those files. It writes a report and never changes a result. Nothing here is approved for building ([decision 8063005579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063005579)).

## Summary

1. **Keep.** Hari applies one new container. A manual workflow copies the judge inputs of the 11 old results into it, checks each against the run's archive manifest and scans it for secrets.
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

**Performance Goals**: none set. The two workflows have a 60 minute job limit, which is a policy value and not a measurement.

**Constraints**: the command opens no Azure or Kafka connection. Raw inputs never reach a public artifact, a log or the repository.

**Scale/Scope**: 11 old results, 22 phases, 110 repeats, about 360 MB of judge inputs (computed from the archive manifests, 2026-12-25). The first deletion is due from 2027-02-17T16:06Z (C03).

## Constitution Check

| Principle | Result | Basis |
|---|---|---|
| I. Safety First | Pass | Hari applies `infra/persistent`. Both new workflows have only `workflow_dispatch`, refuse any ref but `main` and use the `parchwell-scenarios` environment. Settings are copied by an allowlist that holds no tenant, client or subscription ID. |
| II. Verdict Integrity | Pass | The command reads `results/` and never writes there. A test compares the hash of every file under `results/` before and after. |
| III. Tests Are Not Weakened | Pass | Two tests must change in the pull request that changes the code; see "Tests that change". Each keeps its assertion and gains cases. |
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
  + published_runs.json  keep.py  fetch.py  judge_settings.py
infra/scripts/tests/
  + test_rejudge_keep.py  test_rejudge_fetch.py  test_rejudge_workflows.py  test_published_runs.py
infra/scripts/phase/
  ~ archive.py  tests/test_archive_config.py  tests/test_archive_consumer.py
.github/workflows/
  + keep-published-inputs.yml  rejudge.yml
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
    ~ VerifyRunHandler.cs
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
- ADR-020 (`docs/adr/ADR-020.md:30-31`) owns retention. It gains one amendment: judge inputs of published results are kept until Hari deletes them.

### Part 2: keeping the inputs

- `published_runs.json` lists each covered published result: scenario, result file, run ID, attempt, source commit and, for each phase, the archive manifest artifact ID, the manifest SHA-256 and the pods artifact ID and SHA-256. The values for the 11 results are in research.md.
- `keep.py` does this for each phase in the list, in this order:
  1. Download the public archive manifest and compare it with the pinned SHA-256.
  2. Select the judge inputs by object kind (data-model.md "Judge input kinds"). An unknown kind stops the phase, so a new kind cannot be dropped unseen.
  3. Read each object from `run-evidence`, and compare its length and SHA-256 with the manifest.
  4. Scan it (research.md R5). A file that fails is not kept.
  5. Write it to `published-inputs` create-only and read it back. A file that already exists must have the same SHA-256.
  6. Build `judge-settings.json` from the pods artifact with `judge_settings.py`, scan it and write it.
  7. Write `kept-manifest.json` last. A phase without it is not kept.
- The public output is one table per phase: file name, SHA-256, and `kept`, `missing`, `mismatch` or `failed scan` with the kind of problem. It never holds a value.
- C04's manifests are marked incomplete, with 8 and 10 gaps. All its judge inputs are `verified` in the manifests; the gaps are about collecting the witness Job. It is kept, and the gaps are copied into `kept-manifest.json`.
- **Later results (FR-002).** `test_published_runs.py` fails when a covered result under `results/` has no list entry, so a verdict pull request must add one. `docs/agents/factory-scenarios.md` "Evidence pack" gains one bullet: after the merge, the keep workflow runs, and the issue closes only with a link to a run that shows the phase kept.

### Part 3: what future runs store

- **Message list (FR-008).** The chart already enables the capture for consumer verification: the C03 and K03 pod files show `Verifier__ConsumedMetadata__Enabled=true`. It writes nothing, because `PhasePaths.ConsumedCaptureId` (`PhasePaths.cs:28`) refuses the mode `consumer-verify` and `TryStart` catches the exception. The mode is added there.
- `archive.py` skips the capture for consumer verification (line 2329). That condition goes. The archive's mode name is `verify`, but the verifier's is `consumer-verify`, so the capture ID is built with `consumer-verify` when the scenario is a consumer scenario. `capture_name` and `expected_capture_window` accept it. A missing or partial list then becomes an archive gap by the existing code.
- This reverses point 1 of [decision 6943512296](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/531#issuecomment-6943512296), which FR-008 (confirmed by Hari) requires. The archive deadline is now 1800 seconds (`archive.py:8`), not the 600 of that decision.
- **Judge settings (FR-009).** `archive.py` stores one `judge-settings.json` per phase, built from the `pods.json` files of the verify and judge Jobs by the same `judge_settings.py`. Today `project_pods` drops the pod configuration.
- **Times of the live reads (FR-009).** End offsets, the committed-offset read and the drain duration are already in `result.json`. The start of the watermark read is not, and the completion deadline counts from it (`VerifyRunHandler.cs:124`). In consumer mode the handler writes `live-readings.json` with that time and the deadline. A failed write never changes the judgement; the archive reports the missing file as a gap.

### Part 4: the offline command

- `VerifierKafkaSession` gets the interface `IVerifierKafkaSession` with the members its callers use: `InstallToken`, `ReadHighWatermarks`, `Consumer`, `MetadataBrokers` and `Cleanup`. `VerifierKafkaSessionFactory.Create` returns the interface. This is our own boundary, not a wrapper around Confluent.Kafka: the consumer is still `IConsumer<byte[], byte[]>`.
- `RejudgeHost` checks every file against `kept-manifest.json` before it judges (FR-013). It then runs, for each phase, the five repeats through `VerifyRunHandler` with `ConsumerRepeatExtension`, and the phase through `JudgeHandler`. It constructs these classes with file stores and builds no Blob client, token provider or telemetry. Options come from `judge-settings.json` and pass the existing `VerifierHostOptionsValidator`.
- New `result.json`, receipts and `candidate.json` go to the output folder. The kept files are read-only inputs. A read looks in the output folder first for `result.json`, `verify-completion.json`, `candidate.json` and `judge-completion.json`, and never falls back to the original for these four.
- `ReplayKafkaSession` returns the end offsets from the original `result.json`. `ReplayConsumer` supports `Assign`, `Position` and `Consume`; every other member throws `NotSupportedException`.
- `ReplayClock` returns the recorded start of the watermark read and advances by the recorded drain duration when the last message is served. `WindowConsumer` and `ConsumerJudgement` then compare the recorded times by their own rules.
- The committed-offset delegate returns the read stored in the original `result.json` (`consumer.offset_read`).
- The scenario folder is a parameter. The workflow fills it from the run's source commit (FR-014).
- K03-producer: `RejudgeHost` builds `ProducerSubjectJudgeOptions` from the settings and runs `ProducerSubjectJudgeHandler` with `FileProducerSubjectLedger`. This judge uses no Kafka.
- Another scenario stops with exit code 2 and a message that names it and the covered list (FR-011).

### Part 5: the rebuilt list for the old results

The old results have no message list. `RebuiltMessageList` makes a stand-in for each repeat. It applies only if all of these hold; otherwise the repeat's counts are carried over and the report says why:

1. The original counts have loss, phantom, reported failure and duplicate at 0.
2. The number of positions in the window, summed over partitions, equals the number of delivered ledger rows.
3. Every processed consumer row joins one delivered ledger row, and lies in the window.

Then each position with a processed row gets that row's identity. The remaining positions get the remaining delivered identities in ledger order. That last pairing is arbitrary, but no count depends on it: `ConsumerJudgement.cs:134-146` classifies a message by position and by whether its identity was delivered.

C14's zombie split needs only positions, the zombie's rows and the committed offsets (`C14Judgement.ZombieClass`). It can therefore be rebuilt as well. The spec allows this where "another kept input gives the position".

Checks that would be circular are never shown as redone. They are listed in [contracts/report-labels.md](./contracts/report-labels.md).

### Part 6: the re-judge workflow

- `rejudge.yml` takes one input: a scenario ID or `all-old`. It runs `fetch.py` to copy the kept inputs to a private folder on the runner and check them, exports the scenario files with `git show <source commit>:<path>`, builds the verifier from the checked-out `main` commit and runs the command.
- It uploads only the report files. The inputs and the re-judged `result.json` files stay on the runner and are deleted in an `always()` step.
- Exit code 3 (a difference) still uploads the report and fails the job, so a difference is not missed. Differences go to Hari as a comment by the session that asked for the run.

## Order and pull requests

| PR | Content | Needs | Merged and applied by |
|---|---|---|---|
| 1 | Part 1: container, output, Terraform test, ADR-020 amendment | none | Hari merges and applies |
| 2 | Part 2: list, `keep.py`, `judge_settings.py`, keep workflow, tests, evidence-pack bullet, `docs/operations/rejudge.md` | PR 1 applied | Hari merges |
| 3 | Part 3: message list, settings and live readings for future runs | PR 2 (shares `judge_settings.py`) | Hari merges |
| 4 | Parts 4 and 5: session interface, replay, command, report | PR 2 (kept-file format) | Hari merges |
| 5 | Part 6: `fetch.py`, re-judge workflow | PR 4 | Hari merges |

- PR 1 and PR 2 carry the deadline. The keep run must succeed before 2027-02-17T16:06Z. If it has not by 2027-02-03, the session that owns the work tells Hari which results are at risk. The two weeks are a policy margin.
- PR 3 should merge before the next consumer run. A run before it is kept and re-judged by the rules for old results. K03-producer needs only its settings, which `keep.py` reads from the pods artifact.
- **Workflow runs this plan names**, for `docs/agents/factory-control.md` "Scenario workflow dispatch": `keep-published-inputs.yml` once and one repeat after a failure; `rejudge.yml` with `all-old` once and one repeat after a failure. Any more need a decision by Hari.

### Tests that change

- `ConsumedMetadataCaptureTests.cs`: the accepted modes gain `consumer-verify`. The refusals of `judge` and of bad names stay.
- Archive tests that expect no capture for consumer verification now expect one, because the requirement is reversed. The pull request names each such assertion and links FR-008, for the P1 rule on assertions changed with their code.

### Mutation testing

PR 3 and PR 4 change files that the mutation runner fingerprints (`tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`: `Program.cs`, `PhasePaths.cs`, `VerifierKafkaSession.cs`, `VerifierKafkaSessionFactory.cs`, `VerifyRunHandler.cs`). Each needs the runtime qualification before merge and an accepted mutation run on `main` after it (`docs/agents/factory-scenarios.md` "Evidence pack" onward; `docs/operations/verifier-mutation.md`). No judgement rule changes: `ConsumerJudgement.cs`, `C14Judgement.cs` and `VerifyRun/Judgement/` are not edited.

## Requirement coverage

| Requirement | Where | Proof |
|---|---|---|
| FR-001, FR-005 | Part 2 | `test_rejudge_keep.py`: match, mismatch, missing file, rerun |
| FR-002 | Part 2 | `test_published_runs.py`, with a failing case |
| FR-003, FR-004, FR-007 | Part 1 | `main.tftest.hcl`: container private, rule unchanged |
| FR-006 | Part 2 | one test per scan kind; the output does not contain the value |
| FR-008, FR-009 | Part 3 | archive tests for present, partial and missing; settings allowlist test |
| FR-010, FR-012 | Part 4 | end-to-end test with the rehearsal's evidence; test that the host registers no Azure or Kafka client |
| FR-011, FR-013, FR-014 | Part 4 | refusal tests; test with a changed scenario folder |
| FR-015, FR-016, FR-017 | Part 5, labels | one test per condition of Part 5; a test that every candidate field has a label |
| FR-018, FR-019 | report | schema test; test that no input row text is in the report |
| FR-020 | command | hash of `results/` before and after |
| FR-021 | Part 6 | `test_rejudge_workflows.py`: only `workflow_dispatch`, main guard, environment |
| FR-022 | after PR 5 | the `all-old` run; Hari sees every difference |

## Assumptions about deployment

No test in the repository proves these. Each has a first check.

| # | Assumption | First check |
|---|---|---|
| D1 | The workflow identity can write to `published-inputs` after Hari's apply. The grant is the same as for `run-evidence`; new grants can take time to act. | the keep run's first write; it stops before copying more |
| D2 | The deletion rule leaves `published-inputs` alone. Inference from the prefix rule. | after 90 days, a re-judge fetch still finds the files; before then, the portal shows one rule with one prefix |
| D3 | The archived old objects still exist and match their manifests. | the keep run |
| D4 | The runner has room for about 360 MB of inputs and a .NET build. `fetch.py` handles one result at a time and deletes it afterwards. | the re-judge run |
| D5 | The current judge accepts the old files. The judge changed after the old runs. | the `all-old` run |
| D6 | The current settings resolver gives the old runs' producer and consumer settings from the old scenario files. | the `all-old` run |
| D7 | The added message list fits the archive's 1800 second deadline. Not measured. | the archive receipt of the first consumer run after PR 3 |

## Questions for Hari

None. Every choice above follows from the confirmed requirements or is an engineering choice with its reason in research.md.

## Complexity Tracking

No constitution violation needs a justification.
