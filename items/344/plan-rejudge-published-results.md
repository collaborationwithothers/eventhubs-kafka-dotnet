# Contract-grade plan: `rejudge-published-results` (issue #344)

This plan covers the remaining work of issue #344 after pull request #1025 merged the private `published-inputs` container and its smoke workflow. It keeps the judge inputs of published consumer and K03 producer-subject results without automatic deletion, enables future consumer runs to archive the verifier's consumed message list, live-read timings and judge settings, and adds an offline `Parchwell.Verifier --rejudge` command and manual workflow that re-run the real judges and publish a labelled report without modifying `results/`.

Base commit: `6ea44b705a55124fc579da789463bc0c899fdee0` (`origin/main`, 2026-12-30).

**Terms used here**
- **Judge input**: an archived file read by the consumer verifier/judge or the K03 producer-subject judge to reach its decision.
- **Message list**: the verifier's consumed-metadata capture (`capture.json` and `chunk-*.jsonl`) recording every in-window Kafka message read in one repeat.
- **Pre-PR-2 published results**: covered results already published on `main` under `results/` before PR 2 merges. They are the 11 old consumer results (`C01`, `C02`, `C03`, `C04`, `C06`, `C07`, `C10`, `C14`, `C18`, `K02`, `K03`) plus three covered results published between 2026-12-25 and 2026-12-29 (`K03-producer`, `K04`, `C09`). `K03-heap-limit` (`results/K03/2026-12-27.json`) is listed under Open questions for Hari (Q2).

## 1. Goal and authority

The body of issue #344 has neither an `Outcome` nor an `Acceptance criteria` heading. Under `docs/agents/factory.md` "Item lifecycle" step 3, approval of this plan confirms the reading below.

Outcome read from the issue:
Keep each covered judge's input data privately for as long as the result is published, archive every input needed for full re-judging in future consumer runs, and provide an offline repository command and manual `main`-only workflow that re-run the real consumer and K03 producer-subject judges on kept inputs, verify fingerprints and secret hygiene, label each reported value as rechecked, rebuilt or carried over, and report differences to Hari without changing anything under `results/`, expected outcomes or verdicts.

### Binding authorities in creation order

1. **Issue #344 body** (context; outcome stated above).
2. **[Decision 8062986445](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8062986445)** (2026-12-25): establishes the goal and 8 choices: (1) old and future published results; (2) private data, SHA-256 fingerprints in reports; (3) keep judge inputs while published, other run data stays at 90 days; (4) old consumer results may recount message counts from the producer's list when labelled, other missing-input checks show original outcome labelled `carried over, not rechecked`; (5) disagreements report to Hari and change nothing under `results/`; (6) prove on all 11 old results or explain each difference; (7) manual workflow on `main` plus offline repository command; (8) first version covers the consumer judge and the K03 producer judge (`K03-producer`), refusing other kinds with a clear message. Also confirms: future consumer runs archive the message list (reversing point 1 of [#531 decision 6943512296](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/531#issuecomment-6943512296)); copy old data before 2027-02-17 (C03 expiry); scan kept files for secrets, tenant IDs and subscription IDs before keeping; report C04's incomplete archive.
3. **[Decision 8062995145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8062995145)** (2026-12-25): permitted setting aside `plan-pr`, the contract-grade format and the 2-check allowance for the Spec Kit planning trial on #344 only. Hari invoked `/plan-pr issue 344` in this session (2026-12-30), returning #344 to the standard contract-grade `plan-pr` process.
4. **[Decision 8063005579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063005579)** (2026-12-25): spec approved before plan for the trial; building requires separate approval.
5. **[Decision 8063040729](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8063040729)** (2026-12-25): approves [`spec.md`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/430d234fcd1fae20c24edd43f7ae7cb6afba14eb/specs/001-rejudge-published-results/spec.md) at commit `430d234fcd1fae20c24edd43f7ae7cb6afba14eb` (FR-001 through FR-022, SC-001 through SC-006) plus five explicit additions: use the original run's scenario definition; withdrawn result inputs stay until Hari decides; fingerprint mismatch stops re-judge of that result; "published" means on `main` under `results/`; never rebuild counts from the producer's list when lost, duplicate or unexpected > 0.
6. **[Decision 8064845009](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8064845009)** (2026-12-25): authorized only PR 1 (private container `published-inputs`, Terraform output and test, ADR-020 amendment, smoke script and manual workflow), leaving the rest unapproved. PR 1 merged in PR #1025 at `b2f70ebd8c004c64d1aad9ea04b9e028a18fcaca`.

### Live status checked on 2026-12-30

- `.github/workflows/published-inputs-smoke.yml` has `total_count: 0` completed runs (checked via `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/published-inputs-smoke.yml/runs` on 2026-12-30).
- All 14 covered published results currently on `main` (11 old + `K03-producer`, `K04`, `C09`), plus `K03-heap-limit`, have non-expired archive and pods artifacts as of 2026-12-30 (verified via `gh api repos/.../actions/runs/<run_id>/artifacts`).
- Because this plan names workflows using the `parchwell-scenarios` environment (`published-inputs-smoke.yml`, `keep-published-inputs.yml`, `rejudge.yml`), Hari's `## Approval` requires `Confirmation: thumbs-up required` and Hari's thumbs-up under `docs/agents/factory.md` "Item lifecycle" step 3.

## 2. Split by scope and size estimates

The remaining work splits into four ordered pull requests under `docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope". Each PR is coherent, builds and tests green on its own, and touches Hari-only paths (`docs/agents/`, `.github/workflows/`, `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/`), so Hari merges each PR. Size estimates below are estimates (basis: comparable recent PRs #1025 and #1056 and file counts on `main`, dated 2026-12-30).

| Order | PR short name | Purpose | Depends on | Size estimate (2026-12-30) |
|---|---|---|---|---|
| PR 1 | `keep-published-inputs` | Published run registry, `judge_settings.py`, `keep.py`, manual keep workflow, tests, evidence-pack bullet and operator runbook | None for code/merge (see Q3); live keep dispatch depends on Hari applying `infra/persistent` and `published-inputs-smoke.yml` passing | 9 files, ~1,100 lines |
| PR 2 | `future-consumer-archive` | Consumer-verify deferred message-list capture, `live-readings.json`, `IVerifierKafkaSession`, all `VerifyRunHandler.cs` changes in one PR, `archive.py` capture + `live-readings.json` + `judge-settings.json`, tests, hosted `verify-run-handler` sizing and mutation qualification, and docs | PR 1 (shares `judge_settings.py`) | 17 files, ~1,250 lines |
| PR 3 | `offline-rejudge-command` | `Parchwell.Verifier --rejudge`, `RejudgeHost`, `RejudgeReport`, `FileArtifactStores`, Kafka replay (`Replay*`), `RebuiltMessageList`, `FileProducerSubjectLedger`, unit/component tests, mutation renewal and docs | PR 2 (uses `IVerifierKafkaSession` and `LiveReadings`) | 16 files, ~2,200 lines |
| PR 4 | `rejudge-workflow-and-pins` | `fetch.py`, manual `rejudge.yml` workflow, tests, and pinning `judge_settings_sha256` values in `published_runs.json` from the completed keep run's public table | PR 3 merged and keep run completed for pre-PR-2 results | 5 files, ~550 lines |

### Authorized workflow runs named by this plan

For `docs/agents/factory-control.md` "Scenario workflow dispatch" and AGENTS.md hard safety rule 8:
1. `.github/workflows/published-inputs-smoke.yml` on `main` (no inputs; uses `parchwell-scenarios`): up to **2** runs (1 initial + 1 repeat).
2. `.github/workflows/keep-published-inputs.yml` on `main` (no inputs; uses `parchwell-scenarios`): up to **3** runs (resumable, expiry-ordered).
3. `.github/workflows/rejudge.yml` on `main` (uses `parchwell-scenarios`): **1** run with `target: all-old`, plus up to **3** single-result runs (4 runs total).

Non-Azure hosted sizing workflow (no `parchwell-scenarios` environment, `contents: read` only):
4. `.github/workflows/verifier-c5-sizing.yml` on `main` (input `source_sha`: PR 2 branch commit): up to **2** dispatches (`timeout-minutes: 90` per shard) to measure modified mutation target `verify-run-handler` (`VerifyRunHandler.cs`).

Any additional run or rerun of workflows 1-3 requires a new `## Decision` with Hari's thumbs-up; exhausting workflow 4's cap stops PR 2 and hands off `-wip` to Hari (`docs/agents/session-rules.md` rule 11). Later verdict issues name their own keep run in their own item plan (FR-002).

## 3. Scope

### PR 1 (`keep-published-inputs`)

Allowed files to create or change:
- Create `infra/scripts/rejudge/published_runs.json`
- Create `infra/scripts/rejudge/judge_settings.py`
- Create `infra/scripts/rejudge/keep.py`
- Create `.github/workflows/keep-published-inputs.yml`
- Create `infra/scripts/tests/test_published_runs.py`
- Create `infra/scripts/tests/test_rejudge_keep.py`
- Create `infra/scripts/tests/test_rejudge_workflows.py`
- Create `docs/operations/rejudge.md`
- Change `docs/agents/factory-scenarios.md` (add one bullet under `## Evidence pack` for keeping later covered results after merge)

### PR 2 (`future-consumer-archive`)

Allowed files to create or change:
- Create `src/Parchwell.Verifier/Common/Kafka/IVerifierKafkaSession.cs`
- Create `src/Parchwell.Verifier/Common/Phase/LiveReadings.cs`
- Change `src/Parchwell.Verifier/Common/Phase/PhasePaths.cs`
- Change `src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSession.cs`
- Change `src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSessionFactory.cs`
- Change `src/Parchwell.Verifier/VerifyRun/Window/ConsumedMetadataCapture.cs`
- Change `src/Parchwell.Verifier/VerifyRun/Window/WindowConsumer.cs`
- Change `src/Parchwell.Verifier/VerifyRun/VerifyRunHandler.cs`
- Change `infra/scripts/phase/archive.py`
- Change `tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs`
- Create `tests/Parchwell.Verifier.Tests/VerifyRun/ConsumerLiveEvidencePublicationTests.cs`
- Change `infra/scripts/phase/tests/test_archive_config.py`
- Change `infra/scripts/phase/tests/test_archive_consumer.py`
- Change `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`
- Create `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` (one row for shard `verify-run-handler`, matching `tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py:24-30`, removed or kept per repo sizing convention after qualification; `c5_runtime.py` does not include it in `input_maps`)
- Create `tests/Parchwell.Verifier.Tests/Mutation/layout/344_future_consumer_archive.py` (computes the updated `kind: "measured"` qualification record for `verify-run-handler` from the `verifier-c5-sizing.yml` artifact under `docs/agents/factory-scenarios.md` "Layout scripts")
- Change `docs/operations/archive-smoke.md`
- Change `docs/operations/verifier-contract.md`

### PR 3 (`offline-rejudge-command`)

Allowed files to create or change:
- Change `src/Parchwell.Verifier/Program.cs`
- Create `src/Parchwell.Verifier/RejudgeHost.cs`
- Create `src/Parchwell.Verifier/RejudgeReport.cs`
- Create `src/Parchwell.Verifier/Common/Storage/FileArtifactStores.cs`
- Create `src/Parchwell.Verifier/VerifyRun/Replay/ReplayConsumer.cs`
- Create `src/Parchwell.Verifier/VerifyRun/Replay/ReplayKafkaSession.cs`
- Create `src/Parchwell.Verifier/VerifyRun/Replay/ReplayClock.cs`
- Create `src/Parchwell.Verifier/VerifyRun/Replay/MessageListReader.cs`
- Create `src/Parchwell.Verifier/VerifyRun/Replay/RebuiltMessageList.cs`
- Create `src/Parchwell.Verifier/VerifyRun/ProducerSubject/FileProducerSubjectLedger.cs`
- Create tests under `tests/Parchwell.Verifier.Tests/Rejudge/` (`RejudgeHostTests.cs`, `RejudgeReplayTests.cs`, `RebuiltMessageListTests.cs`, `RejudgeReportTests.cs`, `RejudgeProducerSubjectTests.cs`)
- Change `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (version 2 shared-input renewal via `c5_runtime.py renew` only; no mutation target file changes in PR 3)
- Change `docs/operations/verifier-contract.md`

### PR 4 (`rejudge-workflow-and-pins`)

Allowed files to create or change:
- Create `infra/scripts/rejudge/fetch.py`
- Create `.github/workflows/rejudge.yml`
- Create `infra/scripts/tests/test_rejudge_fetch.py`
- Change `infra/scripts/tests/test_rejudge_workflows.py`
- Change `infra/scripts/rejudge/published_runs.json` (populate `judge_settings_sha256` from the completed keep run's public table)
- Change `docs/operations/rejudge.md`

### Paths that must not change in any PR of this plan

- `results/` (verdict integrity; FR-020; SC-006)
- `scenarios/` (expected outcomes and definitions)
- `infra/persistent/` and `infra/ephemeral/` (container already merged in PR #1025)
- `charts/` (`Verifier__ConsumedMetadata__*` is already rendered by `charts/parchwell/templates/jobs.yaml:181`; `ConsumedMetadataOptions` gains no properties)
- `Directory.Packages.props`, `*.csproj`, `global.json`, `Parchwell.slnx` (no new project, reference or NuGet package)
- Judgement rule files: `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/*`, `src/Parchwell.Verifier/VerifyRun/Consumer/ConsumerRepeatExtension.cs`, `src/Parchwell.Verifier/VerifyRun/Judgement/*`, `src/Parchwell.Verifier/Judge/*`, `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs`, `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs`, `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs`, `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs`

## 4. External contracts

### 4.1 Published run registry (`infra/scripts/rejudge/published_runs.json`)

Schema version `1`. Top-level JSON object:
- `schema_version`: `1`
- `covered_consumer_scenarios`: closed sorted list equal to `ConsumerPlanValidation.IsConsumerScenario` in `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs:87`: `["C01","C02","C03","C04","C06","C07","C09","C10","C14","C18","H02","K02","K03","K04"]`
- `covered_producer_scenarios`: `["K03-producer"]` (or `["K03-heap-limit","K03-producer"]` if Hari answers yes to Q2)
- `runs`: array of objects, one per published result of a covered scenario under `results/`, each with exact keys:
  - `scenario_id`: string in `covered_consumer_scenarios` or `covered_producer_scenarios`
  - `result_file`: repo-relative path under `results/` (must exist on `main`; unique across `runs`)
  - `run_id`: positive integer (GitHub Actions workflow run ID)
  - `run_attempt`: positive integer
  - `source_commit`: 40 lowercase hex chars, matching `publication.run.head_sha` (or `source_commit`) in `result_file`
  - `message_list`: `"missing"`, `"stored"`, or `"not_applicable"` (`"missing"` for pre-PR-2 consumer runs; `"stored"` for post-PR-2 consumer runs; `"not_applicable"` for producer-subject runs)
  - `phases`: object keyed by the scenario's declared phases (`C0` and `C1`, except `H02` which declares `C0` only per `ConsumerPlanValidation.HasConfiguration`), each phase having exact keys:
    - `manifest_artifact_id`: positive integer
    - `manifest_sha256`: 64 lowercase hex chars (SHA-256 of `archive-manifest.json` inside the archive ZIP, matching `publication.archives.<phase>.manifest_sha256` in `result_file`)
    - `pods_artifact_id`: positive integer or `null` (required non-null when `archive-manifest.json` has no `kind == "judge_settings"` object; may be `null` for post-PR-2 runs whose archive manifest already includes `judge_settings`)
    - `pods_sha256`: 64 lowercase hex chars or `null` (non-null if and only if `pods_artifact_id` is non-null; GitHub Actions artifact digest without `sha256:`)
    - `expires_at`: UTC RFC 3339 timestamp (`YYYY-MM-DDTHH:MM:SSZ`)
    - `judge_settings_sha256`: 64 lowercase hex chars or `null` (`null` until populated by PR 4 for pre-PR-2 phases whose `archive-manifest.json` has no `judge_settings` object; optional/null when the manifest lists `judge_settings`)

Verified entries for the 14 covered published results currently on `main` (verified 2026-12-30 from `results/` and GitHub REST API; `K03-heap-limit` included in brackets pending Q2):

| Scenario | Result file | Run ID | Source commit | C0 manifest ID / SHA-256 prefix | C1 manifest ID / SHA-256 prefix | C0 pods ID / SHA-256 prefix | C1 pods ID / SHA-256 prefix | Expires UTC | `message_list` |
|---|---|---|---|---|---|---|---|---|---|
| C03 | `results/C03/2026-11-19.json` | 44562323424 | `a1cf429dc7a57827c2a3d5bb658ae290f5ea9145` | `14558051290` / `19acf2f9ca96` | `14568811998` / `388adf58f4d7` | `14556692046` / `5680e14ded81` | `14567423531` / `2e92c81db119` | `2027-02-17T16:06:29Z` | `missing` |
| C10 | `results/C10/2026-11-22.json` | 45074268881 | `f23fa035405cb13699235b03e98f058b3cd6cf25` | `14776529837` / `c474ac169f0e` | `14794880764` / `2ee1d7fad27d` | `14775989790` / `9de6a66e8972` | `14793209973` / `d22a170953de` | `2027-02-20T21:49:49Z` | `missing` |
| C01 | `results/C01/2026-11-23.json` | 45124695288 | `2d370de00059df30506154c1fd504d0f81d237bc` | `14870530520` / `0d7cd201bc7e` | `14896405743` / `eb2d4f785a3e` | `14868618067` / `e49f1a3f2088` | `14895726646` / `aff647840c18` | `2027-02-21T06:31:39Z` | `missing` |
| C18 | `results/C18/2026-11-29.json` | 46239450604 | `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` | `15303504765` / `5c1ed1f49c05` | `15306881303` / `112552bff324` | `15303641709` / `bf823e3386b9` | `15305409764` / `11e938fdf10d` | `2027-02-27T07:45:34Z` | `missing` |
| C06 | `results/C06/2026-12-03.json` | 47200909496 | `e59c6641598022e9530733a679f4a6cc8c275a91` | `15777759271` / `55190d1ae02e` | `15786842098` / `4b1a953b56ce` | `15779816011` / `3b2d55a9dc7a` | `15785391747` / `067918e1e3f1` | `2027-03-03T20:54:23Z` | `missing` |
| C04 | `results/C04/2026-12-06.json` | 47620005983 | `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` | `15978357033` / `4cea1d104abc` | `15981595696` / `776aedc752de` | `15977935203` / `ced77a25a67f` | `15980493608` / `299e301fd119` | `2027-03-06T06:51:41Z` | `missing` |
| C02 | `results/C02/2026-12-08.json` | 48003688179 | `ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b` | `16147737156` / `d3fb15973c0f` | `16152058222` / `3302ac4bb400` | `16146094618` / `4cac979d3b89` | `16150633538` / `2b949b00162f` | `2027-03-08T06:37:00Z` | `missing` |
| C07 | `results/C07/2026-12-09.json` | 48279696553 | `18801c22692c943cff3c6eebbd8cd1d52b9e1860` | `16284638891` / `f205e528f390` | `16297828658` / `2b11c7690093` | `16281538064` / `d65a2ac65003` | `16297082786` / `df24e7ad6107` | `2027-03-09T10:18:08Z` | `missing` |
| C14 | `results/C14/2026-12-13.json` | 49096081010 | `6e86c9779601b833f6cdada347bc56225400eb28` | `16671469383` / `99ab46f9734c` | `16676076077` / `261d988f1d23` | `16671061957` / `d66897db4383` | `16674173860` / `f3c0b550c558` | `2027-03-13T10:03:35Z` | `missing` |
| K02 | `results/K02/2026-12-18.json` | 50249211496 | `05cca2dd74dcaf2553fcff49819e0a5553e1059e` | `17210074792` / `60746370c199` | `17218048584` / `eb0b3f371e74` | `17210601153` / `7271c5deb3fa` | `17216083892` / `0b7cd5ff681f` | `2027-03-18T07:34:22Z` | `missing` |
| K03 | `results/K03/2026-12-22.json` | 51026268123 | `98de1552251e51ebf25544ce02df58135b6c0de8` | `17542060369` / `9ac1747b83ee` | `17547942871` / `d557e1301ae1` | `17538962499` / `dcbbc75968df` | `17546443054` / `e403d750c221` | `2027-03-22T09:48:22Z` | `missing` |
| K03-producer | `results/K03/2026-12-25.json` | 51756467980 | `01ca65234c1ca382a90d2cb6847747c227fd71ec` | `17841140755` / `e585002172e4` | `17843701056` / `eb51cc4b56a5` | `17839678095` / `f606114c15bd` | `17843391920` / `8c9fec2cc9b2` | `2027-03-25T08:37:05Z` | `not_applicable` |
| K04 | `results/K04/2026-12-26.json` | 51993562432 | `2ac3be69773487fec0fe02e56945d94a925bd5b4` | `17934068162` / `8b37ac65c538` | `17938227997` / `b07341e3a32a` | `17933335993` / `b4dee3a2401a` | `17937268686` / `efaceeb544c1` | `2027-03-26T18:58:58Z` | `missing` |
| C09 | `results/C09/2026-12-29.json` | 52565347642 | `81d5eb0f3dcd5a6efb2663bd0a0679aed85c7dc3` | `18172033581` / `07c17a4e032d` | `18183900092` / `50a4fb15c788` | `18173070351` / `2c264e2fa82b` | `18181231877` / `dfd8a27d07d9` | `2027-03-29T16:36:11Z` | `missing` |
| [Q2: K03-heap-limit] | `results/K03/2026-12-27.json` | 52096352609 | `7d50e6c4fdac3a20b006238e2b3a1388dc60324f` | `17973019171` / `6188fba626cd` | `17977295708` / `1357485789b9` | `17973755858` / `cfba4e2445c1` | `17976367687` / `8e5769387f57` | `2027-03-27T10:40:44Z` | `not_applicable` |

All 64-hex digests are stored in full in `published_runs.json` and cross-checked against `results/` by `test_published_runs.py` (for manifests) and against GitHub REST artifact metadata at PR 1 implementation time.

### 4.2 Archive object kind classification (closed sets)

- **Kept kinds (`KEEP_KINDS`)**: `producer_registration`, `producer_index`, `producer_completion`, `producer_publication`, `producer_diagnostic`, `producer_journal`, `producer_manifest`, `consumer_registration`, `consumer_record`, `consumer_completion`, `consumer_stop_receipt`, `consumer_fenced_receipt`, `verifier_output`, `consumed_capture`, `consumed_metadata`, `judge_settings`, `consumer_pod_stop`, `consumer_overlap_start`, `consumer_pause`, `phase_status`.
- **Skipped kinds (`SKIP_KINDS`)**: `pod_log`, `pod_diagnostics`, `collection_status`, `native_monitoring_index`, `native_monitoring_raw`.
- **Unknown kind**: stops the phase with reason `unknown_object_kind` and writes no `kept-manifest.json`.

### 4.3 Kept input set layout in `published-inputs`

```text
<scenario_id>/<run_id>-<run_attempt>/<phase>/
  archive-manifest.json
  judge-settings.json
  objects/<container>/<source.name>   (source.container in ledger, verifier, consumer-record)
  runner/<source.name>                (source.container == "runner" except kind == "judge_settings": phase_status, consumer_pod_stop, consumer_overlap_start, consumer_pause; mirrors archive.py:711-712)
  kept-manifest.json
```

- **Path and source selection for `judge-settings.json`:** In post-PR-2 runs, `archive.py` archives `judge-settings.json` with `kind: "judge_settings"`, `source.container: "runner"`, `source.name: "judge-settings.json"`, `destination_name: "<prefix>runner/judge-settings.json"`. When `archive-manifest.json` contains a `kind == "judge_settings"` object, `keep.py` copies it from `run-evidence` (verifying its length/SHA-256 against the manifest and scanning it), stores it ONCE at `<phase>/judge-settings.json` (not duplicated under `<phase>/runner/`), and does NOT download any pods ZIP. When `archive-manifest.json` has no `kind == "judge_settings"` object (pre-PR-2 runs), `keep.py` requires non-null `pods_artifact_id`/`pods_sha256` in `published_runs.json`, downloads and verifies the pods ZIP, builds `judge-settings.json` via `judge_settings.py`, scans it, and stores it at `<phase>/judge-settings.json`.
- `kept-manifest.json` (written last; human record only, never trusted by `--rejudge`): `schema_version` (`1`), `scenario_id`, `run_id`, `run_attempt`, `phase`, `source_commit`, `archive_manifest_sha256`, `judge_settings_sha256`, `archive_complete`, `gaps` (copied verbatim from `archive-manifest.json`), `state` (`"kept"` when `not_kept` is empty, `"partly_kept"` otherwise), `objects` (`[{"name","bytes","sha256","kind"}]`), `not_kept` (`[{"name","reason","problem_kind"}]`).
- Public artifact of `keep-published-inputs.yml`: `keep-published-inputs-<run_id>-<run_attempt>/keep-report.json` and `keep-report.md`, containing per-phase state, `judge_settings_sha256`, and per-file table (`name`, `sha256`, `status` in `kept` | `already_kept` | `missing` | `mismatch` | `failed_scan`, `problem_kind` when `failed_scan`). Never contains secret values, raw input rows, account names or IDs.

### 4.4 Secret and ID scan (`keep.py` and `archive.py`)

Rejects any file matching any of:
1. Workflow `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` or `AZURE_CLIENT_ID` (case-insensitive, with hyphens or 32-hex without hyphens) -> `problem_kind`: `tenant_id`, `subscription_id`, `client_id`.
2. Literal tokens (case-insensitive): `SharedAccessKey=`, `AccountKey=`, `SharedAccessSignature=`, `InstrumentationKey=`, or query parameter `[?&]sig=` -> `problem_kind`: `credential_token`.
3. JSON Web Token (`eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+`) -> `problem_kind`: `jwt`.
4. PEM private key header (`-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----`) -> `problem_kind`: `private_key`.

Failed files are never uploaded to `published-inputs`. The report names only the file path and `problem_kind`, never the matched substring.

### 4.5 Judge settings (`judge-settings.json` via `infra/scripts/rejudge/judge_settings.py`)

Schema version `1`:
```json
{
  "schema_version": 1,
  "run_id": "<run_id>",
  "phase": "<phase>",
  "scenario_id": "<scenario_id>",
  "configuration_id": "<configuration_id>",
  "source_commit": "<40 hex>",
  "jobs": {
    "<job_name>": {
      "mode": "consumer-verify | judge | producer-subject-judge",
      "env": { "<allowlisted_name>": "<value>" }
    }
  }
}
```
Allowlist:
- For `consumer-verify` and `judge` Jobs: every `Verifier__*` name bound by `VerifierHostOptions` EXCEPT `Verifier__BlobServiceUri`, `Verifier__TenantId`, `Verifier__WorkloadIdentityClientId`, `Verifier__FederatedTokenFilePath`; plus `PARCHWELL_SOURCE_COMMIT`, `PARCHWELL_JOB_NAME`, `PARCHWELL_POD_NAME`, `PARCHWELL_POD_UID`.
- For `producer-subject-judge` Jobs: every `ProducerSubjectJudge__*` name in `ProducerSubjectJudgeOptions.FixedValues` and `OtherNames` EXCEPT `ProducerSubjectJudge__BlobServiceUri` and `ProducerSubjectJudge__WorkloadIdentityClientId`; plus `PARCHWELL_SOURCE_COMMIT`, `PARCHWELL_JOB_NAME`, `PARCHWELL_POD_NAME`, `PARCHWELL_POD_UID`.
- `valueFrom.fieldRef` entries (`metadata.name`, `metadata.uid`) are resolved from the pod's `metadata.name` / `metadata.uid` (`PARCHWELL_POD_NAME`, `PARCHWELL_POD_UID`, `Verifier__VerifierClientId`, `ProducerSubjectJudge__PodName`, `ProducerSubjectJudge__PodUid`). Any other `valueFrom` reference fails extraction.
- Repository name for artifact downloads in `keep.py` and `fetch.py` is loaded from `scripts/repository.json` (same settings contract as `scripts/repository-settings.py`), with no hardcoded fallback.

### 4.6 Live readings (`<run>/<phase>/r<repeat>/live-readings.json`, PR 2)

Schema version `1`, archived under kind `verifier_output`. Records every live Kafka and timing observation made during a `consumer-verify` repeat so future runs can be re-judged without reading original `result.json` (FR-009, SC-003):
```json
{
  "schema_version": 1,
  "run_id": "<run_id>",
  "phase": "<phase>",
  "repeat": 1,
  "scenario_id": "<scenario_id>",
  "configuration_id": "<configuration_id>",
  "job_name": "<job_name>",
  "pod_uid": "<pod_uid>",
  "source_commit": "<40 hex>",
  "watermark_read_started_utc": "<ISO-8601 UTC 'O' or null>",
  "completion_deadline_utc": "<ISO-8601 UTC 'O' or null>",
  "end_high_watermarks": [ { "partition": 0, "offset": 123 } ],
  "drain_duration_ms": 1234.5,
  "stop_duration_ms": null,
  "offset_read": {
    "outcome": "success",
    "requested_partitions": [0, 1],
    "started_utc": "<ISO-8601 UTC 'O' or null>",
    "ended_utc": "<ISO-8601 UTC 'O' or null>",
    "error_code": null,
    "offsets": [ { "partition": 0, "offset": 123 } ]
  }
}
```
- `end_high_watermarks` is `null` when `ReadHighWatermarks` threw `VerifierKafkaOperationException`; `watermark_read_started_utc` and `completion_deadline_utc` are `null` if that failure occurred before `beforeFirstWatermark`.
- `drain_duration_ms` and `stop_duration_ms` match `VerifyRunHandler.cs:181` (`Milliseconds(drain?.DrainDuration)` and `Milliseconds(drain?.StopDuration)`).
- `offset_read` is extracted by `VerifyRunHandler` from `result.Consumer`'s `offset_read` property (matching `ConsumerOffsetRead` in `src/Parchwell.Verifier/VerifyRun/Consumer/Offsets/ConsumerOffsetRead.cs:4-5`), so `ConsumerRepeatExtension.cs` is not edited.
- Written by `VerifyRunHandler` in live `consumer-verify` mode (`publishLiveEvidence == true`) even when watermark read failed (recording `null` fields and `not_attempted` `offset_read`), AFTER `ConsumerRepeatExtension.EvaluateAsync`, Kafka `Cleanup`, and `result.json` publication, subject to the remaining-lifetime gate:
`remaining = options.ProcessLifetime - elapsed` must satisfy `remaining > (uploads_needed * options.BlobIoTimeout) + options.CleanupTimeout + Program.FinalReceiptBudget(options)`, where `uploads_needed` is `3` when the deferred capture has a chunk (chunk + `capture.json` + `live-readings.json`), `2` when the capture has 0 rows (`capture.json` + `live-readings.json`), or `1` when `window.CanAssign` was `false` (`live-readings.json` only). If the gate is not met, or any upload throws/times out, the write is skipped and `VerifyRunHandler` still writes `verify-completion.json` and returns the unchanged scientific exit code.

In `consumer-verify` mode, `ConsumedMetadataCapture` spools to a single local temporary file during `WindowConsumer.Drain` and performs zero Blob uploads during the drain. If an additional row would exceed `MaxChunkBytes` (128 MiB), it stops capturing and records a `byte_limit` gap rather than rolling over mid-drain. Non-consumer modes keep immediate upload behaviour unchanged. `ConsumedMetadataOptions` keeps its exact four properties (`Enabled`, `MaxRowBytes`, `MaxChunkBytes`, `MaxBytes`) so `charts/parchwell/tests/test_chart.py:33` stays unchanged.

For `VerifierKafkaSessionFactory.cs`: keep `public VerifierKafkaSession Create(CancellationToken)` returning `VerifierKafkaSession` unchanged for the five out-of-scope handlers (`StartLineHandler`, `B10SweepLineHandler`, `B10SweepHandler`, `B10AbruptVerifyHandler`, `B10FinalSweepHandler`), and add `public IVerifierKafkaSession CreateSession(CancellationToken)` used by `VerifyRunHandler` plus `internal static VerifierKafkaSessionFactory FromSessionFactory(Func<CancellationToken, IVerifierKafkaSession> create)` for replay/tests (keeping the existing `Func<CancellationToken, VerifierKafkaSession>` test constructor with zero overload ambiguity).

### 4.7 Offline re-judge CLI (`Parchwell.Verifier --rejudge`, PR 3)

```text
Parchwell.Verifier --rejudge \
  --inputs <dir> \
  --scenario-root <dir> \
  --runs <published_runs.json> \
  --results <repository results dir> \
  --judge-commit <40 lowercase hex> \
  --scenario-commit <40 lowercase hex> \
  --out <empty dir>
```

| Exit code | Meaning |
|---|---|
| `0` | Judged. Zero rechecked or rebuilt values differ from published values. |
| `2` | Refused: invalid arguments, non-empty `--out`, uncovered `scenario_id` (message names requested kind and covered kinds), or `--scenario-commit` differs from the run's `source_commit`. |
| `3` | Judged. Report written, and at least one rechecked or rebuilt value differs from published. |
| `4` | Stopped: `archive-manifest.json` does not match `published_runs.json`'s `manifest_sha256`, any read input file is missing or unlisted or differs in bytes/SHA-256 from `archive-manifest.json`, or `judge-settings.json` lacks a verified SHA-256 pin (from `archive-manifest.json` for post-PR-2 runs or `published_runs.json` `judge_settings_sha256` for pre-PR-2 runs). Error names the file. |
| `1` | Any other unhandled failure. No complete report written. |

- Process environment variables starting with `Verifier__`, `ProducerSubjectJudge__`, or `AZURE_` are ignored.
- Fixed synthetic placeholders injected only into in-memory option binding/dictionaries (never written to files or process env):
  - `BlobServiceUri`: `https://rejudge.invalid/` (RFC 2606 reserved TLD)
  - `TenantId` / `AZURE_TENANT_ID`: `00000000-0000-0000-0000-000000000000`
  - `WorkloadIdentityClientId` / `AZURE_CLIENT_ID`: `00000000-0000-0000-0000-000000000000`
  - `FederatedTokenFilePath` / `AZURE_FEDERATED_TOKEN_FILE`: `/nonexistent/rejudge-token`
- Outputs: `<out>/report/report.json` and `<out>/report/report.md` (publishable); `<out>/private/` (re-judged `result.json`, receipts, `candidate.json`; never published). Never writes outside `--out`.
- File store read rule: for `result.json`, `verify-completion.json`, `candidate.json`, and `judge-completion.json`, `FileArtifactStores` looks ONLY in `<out>/private/` during judge execution and never falls back to the original input copies. For pre-PR-2 runs (`message_list: "missing"`), `RejudgeHost` pre-extracts the legacy replay inputs (`end_line`, `drain_duration_ms`, `stop_duration_ms`, `consumer.offset_read`, and original `counts` for `RebuiltMessageList`) from verified original `result.json` BEFORE invoking `VerifyRunHandler`, outside `FileArtifactStores`. For post-PR-2 runs (`message_list: "stored"`), `RejudgeHost` reads all live replay inputs exclusively from verified `live-readings.json` and never reads original `result.json` for replay (only for the separate receipt-integrity check in `RejudgeReport`).
- `VerifyRunHandler` receives an optional `bool publishLiveEvidence = true` parameter (default `true`); `RejudgeHost` passes `false` so offline re-judge validates the original `judge-settings.json` untouched while never starting `ConsumedMetadataCapture` or writing `live-readings.json`.

### 4.8 Rebuilt message list and replay inputs (`RebuiltMessageList`, `ReplayKafkaSession`, `ReplayClock`, PR 3)

Used ONLY when the run's `published_runs.json` entry has `"message_list": "missing"` (never when `"stored"`, even if the capture file is absent). For each repeat, all three preconditions must hold, otherwise all message-dependent values of that repeat are `carried over, not rechecked` with the failing precondition named as `reason`:
1. Original `result.json` has `counts.loss == 0`, `counts.phantom == 0`, `counts.reported_failure == 0`, and `counts.duplicate == 0`.
2. Sum of `(end - start)` over window partitions equals the count of delivered ledger rows in that repeat.
3. Every `processed` consumer row joins one delivered ledger row (matching `instance_id`, `attempt_id`, `key`, `sequence`), lies within `[start, end)` of its partition, and has no contradiction across rows (no two `processed` rows name different delivered identities at the same `(partition, offset)`, and no two `processed` rows name the same delivered identity at different `(partition, offset)` positions).

Pairing: each window position referenced by a `processed` row gets that row's delivered identity; remaining positions get remaining delivered identities in ledger order. C14 zombie positions (`C14Judgement.ZombieClass`) depend only on window positions, zombie rows and committed offsets and are rebuilt when the preconditions hold.

Replay inputs (`ReplayKafkaSession`, `ReplayClock`, `ConsumerOffsetReader`, PR 3):
- **Source of replay readings:**
  - For `"message_list": "stored"`: read `watermark_read_started_utc`, `end_high_watermarks`, `drain_duration_ms`, `stop_duration_ms`, and `offset_read` from verified `live-readings.json` only.
  - For `"message_list": "missing"`: pre-extract `end_high_watermarks` (from `end_line`), `drain_duration_ms`, `stop_duration_ms`, and `offset_read` (from `consumer.offset_read`) from verified original `result.json` outside `FileArtifactStores`; derive `watermark_read_started_utc` as `offset_read.started_utc - drain_duration_ms` (if `end_high_watermarks` is non-null and either `offset_read.started_utc` or `drain_duration_ms` is null/missing, do not replay the repeat and mark all its values `carried over, not rechecked` with reason `missing_timing_inputs`).
- **Null watermarks:** When `end_high_watermarks` is `null`, `ReplayKafkaSession.ReadHighWatermarks` throws `VerifierKafkaOperationException` so `VerifyRunHandler` records check 11 failed identically to live.
- **Drain vs safety-stop clock progression (`ReplayClock`):** Starts at `watermark_read_started_utc` (or `DateTimeOffset.UnixEpoch` if `watermark_read_started_utc` is `null` because watermark read failed). When `stop_duration_ms` is non-null (safety stop hit), `ReplayClock` advances by `stop_duration_ms` (reaching `>= options.SafetyStop`) during `WindowConsumer.Drain` so check 10 fails identically to live. Otherwise, `ReplayClock` advances by `drain_duration_ms` when the last message is served, and moves to `offset_read.ended_utc` (when non-null) when the `ConsumerOffsetReader` delegate returns the recorded `offset_read`.

### 4.9 Re-judge report and closed label table (`RejudgeReport`, PR 3)

`report.json` holds: `schema_version` (`1`), `scenario_id`, `run_id`, `run_attempt`, `judge_commit`, `scenario_commit`, `published_file`, `published_file_sha256`, `phases` (per phase: `archive_manifest_sha256`, `judge_settings_sha256`, `archive_complete`, `gaps`, `inputs` `[ {name, sha256} ]`), `checks`, `values`, `not_compared`, `differing_count`, `carried_over_differing_count`.
Each entry of `checks` and `values` has `path`, `published`, `new`, `equal`, `label` (one of `"rechecked"`, `"rebuilt from the producer's list"`, `"carried over, not rechecked"`), and `reason` (required when carried over, null otherwise). Any `candidates.<phase>` field without an explicit rule below throws and fails report generation (exit `1`), guaranteeing SC-004.

Difference counting and exit code rule (consistent across Section 4.7, Section 4.9, and R3.7):
- `report.json` compares the union of keys of published `candidates.<phase>` and newly generated `candidate.json`, setting `equal: false` whenever values differ or a key exists on only one side.
- `differing_count` counts every entry in `checks` or `values` whose `equal == false` AND whose `label` is `"rechecked"` or `"rebuilt from the producer's list"`.
- `carried_over_differing_count` separately counts entries with `equal == false` whose `label` is `"carried over, not rechecked"` (for example, `duplicate_breakdown` emitted by current `JudgeHandler.cs:370` when absent from pre-C14 published results such as `results/C03/2026-11-19.json`).
- Exit code `0` when `differing_count == 0`; exit code `3` when `differing_count > 0` (matching FR-022 / SC-002).

Closed label rules:
- **Separate `checks` entries in `report.json`** (outside `candidates.<phase>`):
  - `receipt_integrity.<phase>.r<1..5>.verify_completion` (original `verify-completion.json` names original `result.json`'s SHA-256) and `receipt_integrity.<phase>.judge_completion` (original `judge-completion.json` names original `candidate.json`'s SHA-256) -> `rechecked`.
  - `repeat_checks.<phase>.r<1..5>.consumer_completion_deadline` -> `carried over, not rechecked` for `message_list: "missing"` (derived clock start); `rechecked` for `message_list: "stored"` (from `live-readings.json`).
  - `repeat_checks.<phase>.r<1..5>.kafka_window_and_drain` (verifier checks 9, 10, 11 and message-list half of check 6) -> `carried over, not rechecked` for `message_list: "missing"`; `rechecked` for `message_list: "stored"`.
- **Not compared** (`not_compared`): `timings.*` and SHA-256 values of files newly written by the judge.
- **K03-producer** (and `K03-heap-limit` if Q2 is yes): every compared field of `candidates.<phase>` (`schema_version`, `mode`, `synthetic`, `scenario_id`, `run_id`, `phase`, `configuration_id`, `source_commit`, `image_digests.*`, `status`, `gate`, `memory_limit_mib`, `heap_limit.*`, `stall_mode`, `late_delivery_ms`, `managed_version`, `native_version`, `repeats[*].{repeat,status,reasons,pod.*,registration.*,ending.*,produce.*,memory.*,broker_count.*,client_errors.*}`) and receipt check -> `rechecked`.
- **Consumer runs with `message_list: "stored"`** (and complete capture + `live-readings.json`): every compared `candidates.<phase>` field and check -> `rechecked` (if capture or `live-readings.json` is incomplete/missing, message-dependent or timing-dependent fields are `carried over, not rechecked` with the archive gap reason and never rebuilt).
- **Consumer runs with `message_list: "missing"`** (pre-PR-2 consumer runs, covering every key of `PhaseCandidateCodec.cs` across all 13 published consumer results on `main`):
  - **`rebuilt from the producer's list`** (or `carried over, not rechecked` if any Section 4.8 precondition or timing input fails):
    - `consumer.counts.*` (phase aggregate)
    - `repeats[*].consumer.counts.*` (`processed_once`, `processed_again`, `processed_again_extra_rows`, `committed_never_processed`)
    - `repeats[*].consumer.zombie.consumed_messages` (C14 C0)
  - **`carried over, not rechecked`**:
    - `counts.*` and `repeats[*].counts.*` (`ok`, `loss`, `phantom`, `reported_failure`, `duplicate`, `reorder` -- assumed by the rebuilt list)
    - `duplicate_breakdown.*` and `repeats[*].duplicate_breakdown.*` (assumed by the rebuilt list; absent on pre-C14 published results)
    - `repeats[*].consumer.offset_read.*` (original live Kafka offset read is the input)
    - `status`, `gate`, `reasons`, `consumer.status`, `consumer.reasons`, `repeats[*].status`, `repeats[*].reasons`, `repeats[*].consumer.status`, `repeats[*].consumer.reasons` when `equal == true` (they join redone and carried checks); **`rechecked`** when a redone/rebuilt check makes `equal == false`.
  - **`rechecked`**:
    - Top-level & repeat headers/bookkeeping: `schema_version`, `synthetic`, `scenario_id`, `configuration_id`, `run_id`, `phase`, `source_commit`, `versions.*`, `image_digests.*`, `diagnostics.*`, `repeats[*].repeat`, `repeats[*].identity`, `repeats[*].probe_observation`, `repeats[*].workload_observation`, `repeats[*].broker_count`, `repeats[*].checks.*` (`j1_repeat_slots`, `j2_publication_unaccepted`, `j3_verifier_receipt`, `j4_producer_job_binding`, `j5_registered_producer_count`, `j6_broker_inventory_coverage`, `j8_probe_inconclusive`).
    - Consumer repeat fields: `repeats[*].consumer.group_id`, `repeats[*].consumer.kill_count`, `repeats[*].consumer.zombie.{held_at_start,partitions,consumed_rows}`, and all scenario-specific blocks (`membership.*`, `reassignment.*`, `shutdown_margin.*`, `consumer_errors.*`, `partition_events.*`, `subject_commit_entries_after_stop`, `steady_run.*`, `witness_rejoin.*`, `witness_rebalance.*`, `successor_same_partitions`, `overlap_assigned_before_stop`, `witness_held_at_start`, `witness_revoked.*`, `witness_gap.*`, `member_consumer_errors.*`, `rebalance_events.*`, `restart_rebalance.*`, `subject_commit_coverage.*`, `member_errors.*`, `fenced.*`, `fence_takeover.*`, `k02.*`, `k03.*`, `k04.*`, `c09.*`).

### 4.10 Manual workflows (PR 1 and PR 4)

Both `.github/workflows/keep-published-inputs.yml` and `.github/workflows/rejudge.yml` follow `.github/workflows/c18-attribution-extract.yml`:
- Trigger: `workflow_dispatch` only (`keep-published-inputs.yml` has no inputs; `rejudge.yml` has input `target` string required, default `all-old`).
- Permissions: `contents: read`, `id-token: write`, `actions: read`.
- Job: `runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}`, `environment: parchwell-scenarios`, `timeout-minutes: 180` (policy value based on Section 7 timing estimate), concurrency group `rejudge-keep` / `rejudge-run` with `cancel-in-progress: false`.
- First step guards `GITHUB_REF == refs/heads/main` and validates GUID shape of `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` before `azure/login`.
- Pinned action SHAs matching `.github/workflows/c18-attribution-extract.yml` and `.github/workflows/dotnet-verification.yml`; renewable serialized Azure CLI session (`scripts/azure-cli-session`).
- `rejudge.yml` checks out with `fetch-depth: 0` so `git show <source_commit>:<path>` exports each run's scenario files (FR-014); deletes private inputs and `<out>/private/` in an `if: always()` step; uploads ONLY `<out>/report/` (`if: always()` when reports exist) and fails the job on exit code 3 (difference) or any error.

## 5. Numbered requirements and enforced checks

### PR 1 requirements (`keep-published-inputs`)

- **R1.1**: WHEN `test_published_runs.py` runs against `main`, THEN every published result under `results/` whose scenario is in `covered_consumer_scenarios` or `covered_producer_scenarios` has exactly one entry in `published_runs.json` (no duplicate `result_file` or `(scenario_id, run_id, run_attempt)`), its `source_commit` and manifest SHA-256 values match the result file, `covered_consumer_scenarios` equals `ConsumerPlanValidation.IsConsumerScenario`, and each phase's key set matches `ConsumerPlanValidation.HasConfiguration` (or `{C0, C1}` for producer-subject scenarios).
- **R1.2**: WHEN `keep.py` runs, THEN it validates `published_runs.json` (exiting `2` on duplicate entries or schema errors before any Azure call), loads the repository name from `scripts/repository.json` (exiting `2` if missing/invalid), orders unkept phases by ascending `expires_at` (C03 first), downloads and verifies each archive manifest against `manifest_sha256`, rejects any unknown object kind, copies `source.container != "runner"` kept objects to `<phase>/objects/<container>/<source.name>` and non-`judge_settings` `source.container == "runner"` objects to `<phase>/runner/<source.name>`, obtains `<phase>/judge-settings.json` either by copying `kind == "judge_settings"` from `run-evidence` (when present in the manifest) or by downloading and verifying the pods ZIP against `pods_sha256` and running `judge_settings.py` (when absent, stopping the phase with `missing` or `mismatch` on failure), records any kept-kind object with `state != "verified"` in `not_kept` as `archive_state_<state>` without downloading it, scans every kept object and `judge-settings.json` with the Section 4.4 scanner, uploads create-only (`--if-none-match '*' --overwrite false`) to `published-inputs` and reads back to verify SHA-256, and writes `kept-manifest.json` last.
- **R1.3**: WHEN any file fails the secret/ID scan, THEN `keep.py` does not upload that file, continues checking remaining files, marks the phase `partly_kept`, records `name` and `problem_kind` without any matched value, and exits non-zero.
- **R1.4**: WHEN a phase already has `kept-manifest.json` in `published-inputs` matching the manifest SHA-256, OR an object already exists with matching SHA-256, THEN `keep.py` skips re-uploading it; if an existing object has a different SHA-256, THEN `keep.py` fails the phase with `mismatch` and never overwrites it.
- **R1.5**: WHEN less than 20 minutes remain before the 180-minute job timeout before starting a new phase, THEN `keep.py` stops cleanly, writes the partial report, and exits non-zero so a subsequent authorized run resumes without lost work.
- **R1.6**: WHEN `judge_settings.py` extracts settings from a pods ZIP or local job directory, THEN it keeps only allowlisted names (Section 4.5), resolves `valueFrom.fieldRef` for pod name/UID, drops `BlobServiceUri`/`TenantId`/`WorkloadIdentityClientId`/`FederatedTokenFilePath`, and fails if any verify/judge pod is missing or has an unsupported `valueFrom`.
- **R1.7**: WHEN a later covered result's evidence pack is reviewed under `docs/agents/factory-scenarios.md` "Evidence pack", THEN the pack includes the `published_runs.json` entry, names its keep run in its item plan, and closes the issue only after a linked keep run shows all phases kept.

### PR 2 requirements (`future-consumer-archive`)

- **R2.1**: WHEN `PhasePaths.ConsumedCaptureId` is called with mode `consumer-verify`, THEN it returns `consumer-verify-<job>-<podUid>-w<index:D4>` with the same segment/length bounds as `verify`.
- **R2.2**: WHEN `VerifyRunHandler` runs in live `consumer-verify` mode (`publishLiveEvidence == true`), THEN `ConsumedMetadataCapture` spools to one local temporary file during `WindowConsumer.Drain` (when `window.CanAssign` is true), performs zero Blob uploads during the drain, stops with a `byte_limit` gap if a row would exceed `MaxChunkBytes`, and publishes chunk + `capture.json` + `live-readings.json` (holding `watermark_read_started_utc`, `completion_deadline_utc`, `end_high_watermarks`, `drain_duration_ms`, `stop_duration_ms`, and `offset_read`) ONLY AFTER `ConsumerRepeatExtension.EvaluateAsync`, Kafka `Cleanup`, and `result.json` publication, and ONLY when remaining `ProcessLifetime` satisfies the Section 4.6 gate (if `WindowConsumer.Drain` throws, the temp file is disposed without uploading).
- **R2.3**: WHEN deferred capture or `live-readings.json` upload is skipped by the lifetime gate, blocks until `BlobIoTimeout`, or fails with an I/O error, THEN `result.json`, `verify-completion.json`, and `VerifyRunHandler`'s exit code are identical to a fast successful upload.
- **R2.4**: WHEN `VerifyRunHandler` runs with `publishLiveEvidence == false`, THEN it does not start `ConsumedMetadataCapture` and does not write `live-readings.json`.
- **R2.5**: WHEN `archive.py` archives a consumer phase, THEN it requires `live-readings.json` (`verifier_output`) in both `collect_ordinary` and `ordinary_fixed_inventory`, collects the `consumer-verify` consumed-metadata capture (`capture_name` and `capture_inventory` accepting `consumer-verify` with index `0` and kind `ordinary`), records missing/partial captures as archive gaps, and builds, scans and archives `judge-settings.json` (`kind: judge_settings`, `source.container: runner`) for consumer and producer-subject phases (recording a `monitoring_incomplete` gap `"judge settings unavailable"` or `"judge settings failed scan"` without uploading the file or aborting the rest of the phase when extraction or scan fails).

### PR 3 requirements (`offline-rejudge-command`)

- **R3.1**: WHEN `Parchwell.Verifier --rejudge` is invoked with invalid arguments, an existing non-empty `--out` (or a file at `--out`; a non-existent `--out` directory is created), an input folder whose run ID is missing from `--runs` or mixes multiple run IDs, an uncovered `scenario_id`, or `--scenario-commit` != `source_commit`, THEN it writes nothing outside `--out` and exits `2` with a clear message naming the kind and covered kinds where applicable.
- **R3.2**: WHEN `RejudgeHost` starts, THEN it ignores `Verifier__*`, `ProducerSubjectJudge__*` and `AZURE_*` environment variables, builds zero Azure Blob, credential, telemetry or Kafka clients, verifies `archive-manifest.json` against `published_runs.json`, verifies every input file against `archive-manifest.json`, and verifies `judge-settings.json` against `archive-manifest.json` (or `published_runs.json` `judge_settings_sha256` when absent from the manifest; if both are present and differ, or neither is present, exits `4`); any missing, unlisted or mismatched file exits `4` naming the file.
- **R3.3**: WHEN `RejudgeHost` runs a consumer scenario, THEN it validates `judge-settings.json` plus Section 4.7 placeholders through `VerifierHostOptionsValidator` and `ConsumerPlanValidation`, runs all five repeats through `VerifyRunHandler` (`publishLiveEvidence: false`) with `ConsumerRepeatExtension`, `ReplayKafkaSession`, `ReplayConsumer`, `ReplayClock`, and `FileArtifactStores`, and runs the phase through `JudgeHandler` reading newly generated outputs from `<out>/private/` without falling back to originals.
- **R3.4**: WHEN `ReplayConsumer` replays a stored message list, THEN it supports `Assign`, `Position` and `Consume`, throws `NotSupportedException` on all other `IConsumer<byte[], byte[]>` members, enforces `ConsumedRecordBudget` using recorded `payload.length` without allocating payload bytes, and reconstructs key and ordered headers for `MessageIdentityReader`.
- **R3.5**: WHEN a consumer entry has `message_list: "missing"`, THEN `RebuiltMessageList` runs only if all three Section 4.8 preconditions hold and `offset_read.started_utc` and `drain_duration_ms` are present, producing rebuilt message counts (and C14 zombie counts) labelled `rebuilt from the producer's list`; when any precondition fails or `message_list == "stored"` with a missing/incomplete capture, it never rebuilds and marks affected values `carried over, not rechecked` with reason.
- **R3.6**: WHEN `RejudgeHost` runs `K03-producer` (or `K03-heap-limit` if Q2 is yes), THEN it validates `judge-settings.json` plus Section 4.7 placeholders through `ProducerSubjectJudgeOptions.Read(IDictionary)` without mutating process environment, runs `ProducerSubjectJudgeHandler` with `FileProducerSubjectLedger`, and labels every compared field `rechecked`.
- **R3.7**: WHEN judging finishes, THEN `RejudgeReport` verifies original receipts, compares new `candidate.json` against `candidates.<phase>` in `result_file` across the union of keys (reporting any key present on only one side as `equal: false`), copies each phase's `archive_complete` and `gaps` verbatim (including C04's 8 and 10 gaps), assigns a closed label to every compared field (failing with exit `1` if any field is unmapped), writes `<out>/report/report.json` and `report.md` containing zero raw input rows, leaves every file under `--results` byte-for-byte unchanged, and exits `0` when `differing_count == 0` (all `rechecked` and `rebuilt from the producer's list` entries equal published) or `3` when `differing_count > 0` (while still reporting `carried_over_differing_count` in `report.json`).

### PR 4 requirements (`rejudge-workflow-and-pins`)

- **R4.1**: WHEN `fetch.py` runs for a scenario ID or `all-old`, THEN it validates the target against `published_runs.json`, downloads kept inputs for one result at a time from `published-inputs`, checks `archive-manifest.json` against `published_runs.json` and every object against `archive-manifest.json`, and refuses a missing or mismatched file before invoking `--rejudge`.
- **R4.2**: WHEN `rejudge.yml` runs on `main`, THEN it exports each run's `scenarios/` tree at `source_commit` via `git show`, builds `Parchwell.Verifier` from checked-out `main`, runs `Parchwell.Verifier --rejudge`, deletes private inputs and `<out>/private/` in `if: always()`, uploads only `<out>/report/`, and exits non-zero when any result exits `3` or fails.
- **R4.3**: `published_runs.json` pins the exact `judge_settings_sha256` from the completed keep run's public table for every pre-PR-2 phase.

### Enforced checks (numbered)

1. `test_published_runs.py`: checks every covered `results/` file has a `published_runs.json` entry, exact `source_commit` and manifest SHA-256 parity, exact parity with `ConsumerPlanValidation.IsConsumerScenario` and `HasConfiguration`.
2. `keep.py` manifest & object verifier: checks `archive-manifest.json` SHA-256 against `published_runs.json`, rejects unknown object `kind`, checks each object's length and SHA-256 on download and readback after create-only upload.
3. `keep.py` & `archive.py` secret/ID scanner: checks Section 4.4 patterns (tenant/subscription/client IDs, credential tokens, JWTs, PEM private keys) before upload.
4. `judge_settings.py` allowlist checker: admits only Section 4.5 allowlisted names and rejects forbidden identity/URI keys or unsupported `valueFrom`.
5. `archive.py` consumer capture & inventory checker: validates `consumer-verify` capture manifest/chunks/window binding, requires `live-readings.json` in `ordinary_fixed_inventory`, and archives `judge-settings.json`.
6. `RejudgeHost` trust-chain verifier: checks `archive-manifest.json` against `published_runs.json`, every read input against `archive-manifest.json`, and `judge-settings.json` against its pinned SHA-256 (manifest or `published_runs.json`).
7. `RebuiltMessageList` precondition checker: requires `message_list == "missing"` from `published_runs.json`, zero loss/phantom/reported_failure/duplicate, exact window-to-delivered-ledger count match, and every processed row joined and in-window.
8. `RejudgeReport` label & receipt checker: checks original verify/judge completion receipts against original `result.json`/`candidate.json` SHA-256 and requires a closed label rule for every candidate field.

### Standing fixture rule (existing tests)

Modeled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. When PR 2's new consumer-verify capture, `live-readings.json`, or `judge-settings.json` checks reject an existing test fixture, the implementer does exactly one of:
- (a) updates the fixture so it passes the new checks while keeping every existing assertion and boundary exercised;
- (b) where invalid/absent input is the test's purpose, keeps the input and updates the expected values to exactly what PR 2's checks produce.

Never remove a test case, loosen an assertion, or weaken a check. Known affected existing tests in PR 2 (each listed in PR 2 implementation notes with its forcing check):
- `tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs`: do NOT edit `PhasePaths_ConsumedCaptureNamesAreConfined` (which still passes unchanged and would trigger G2 `changed-test-body`); add a new `[Fact]` method `PhasePaths_ConsumedCaptureIdAcceptsConsumerVerifyMode` instead.
- `infra/scripts/phase/tests/test_archive_consumer.py` (`Phase` helper, `test_complete_consumer_phase`, and `K03ProducerArchiveTests`/`K03HeapLimitArchiveTests` `harness()` at lines 1302-1352): supply `live-readings.json`, consumer-verify capture (`capture.json` + chunk) and pod env in `Phase`, supply producer-subject judge pod env in `K03ProducerArchiveTests.harness()` (inherited by `K03HeapLimitArchiveTests`), and update `test_complete_consumer_phase`'s `manifest['captures']` expectation from `[]` to the 5 complete `consumer-verify` captures.
- `infra/scripts/phase/tests/test_archive_config.py` (`test_expected_objects_derive_from_jobs_even_without_listing`, `test_capture_name_matches_verifier_path`): keep existing A01 assertions untouched and add consumer-scenario cases.

## 6. Invariants and safety rules

- AGENTS.md hard safety rules 1-12 hold without exception. No PR touches `infra/persistent`, `infra/ephemeral`, or Azure credentials in agent sessions.
- Both new workflows carry only `workflow_dispatch`, guard `refs/heads/main`, use `parchwell-scenarios`, and pass `infra/scripts/lifecycle/check-offline.sh`.
- Verdict integrity: `--rejudge` never writes to `results/`, `scenarios/`, or any path outside `--out`.
- No raw input data, setting value, account name or matched secret text ever enters a public artifact, log or report.
- `keep.py` and `fetch.py` never delete any object from `published-inputs`.
- Mutation testing (`docs/agents/factory-scenarios.md` "Evidence pack"): PR 2 modifies mutation target `VerifyRunHandler.cs` (`c5_workflow.py:58`, shard `verify-run-handler`), which `c5_runtime.py renew` refuses. Before PR 2 merges, the implementer measures `verify-run-handler` via hosted `.github/workflows/verifier-c5-sizing.yml` on `main` (input `source_sha` pointing to the PR 2 commit holding `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` with one row for `verify-run-handler`; cap: 2 dispatches, `timeout-minutes: 90` per shard; exhaustion action: push `-wip` and hand off to Hari with the sizing receipts), generates the `kind: "measured"` qualification record via `tests/Parchwell.Verifier.Tests/Mutation/layout/344_future_consumer_archive.py`, and verifies `c5_runtime.py check` passes without raising `budget_seconds` (4500 s). After PR 2 merges, a passing mutation acceptance run on `main` is required. PR 3 modifies shared input `Program.cs` and adds `.cs` files without touching any mutation target, so PR 3 renews `c5-runtime-qualification.json` via `c5_runtime.py renew` before merge and requires mutation acceptance on `main` after merge.

## 7. Test map

Each requirement maps to named tests with concrete inputs, literal expected outputs and boundaries, and a wrong implementation the test rejects:

| Req | Test file and method | Inputs and literal expected output / boundary | Wrong implementation rejected |
|---|---|---|---|
| R1.1 | `infra/scripts/tests/test_published_runs.py` (`test_all_covered_results_listed`, `test_missing_covered_result_fails`, `test_h02_single_phase_allowed`) | Scans `results/`, compares with `published_runs.json` and `ConsumerPlanValidation`; synthetic extra covered result under tmp `results/` fails with missing scenario name; synthetic `H02` entry with `{"C0": ...}` passes and with `"C1"` fails | Validator that checks only JSON syntax or hardcodes `{C0, C1}` for all consumer scenarios |
| R1.2, R1.4, R1.5 | `infra/scripts/tests/test_rejudge_keep.py` (`test_expiry_order_c03_first`, `test_unknown_kind_stops_phase`, `test_mismatch_never_overwrites`, `test_resume_skips_kept_and_stops_at_20m_margin`) | Stub `az` + ZIP fetcher; 2 phases with different `expires_at` processed earliest first; object with `kind="new_kind"` returns exit 1 and writes no `kept-manifest.json`; existing blob with different SHA-256 fails with `mismatch` and 0 overwrite calls; clock at `remaining = 1199 s` stops before next phase while `1200 s` starts | `keep.py` that skips kind allowlist, uses `--overwrite true`, or ignores the 20-minute stop margin |
| R1.3 | `infra/scripts/tests/test_rejudge_keep.py` (`test_scanner_rejects_each_secret_kind_without_leaking_value`) | 6 synthetic inputs containing tenant ID (hyphenated & 32-hex), subscription ID, client ID, `SharedAccessKey=SECRET`, JWT `eyJ...`, PEM private key -> each returns `failed_scan`, 0 uploads for that blob, report contains `problem_kind` and does NOT contain the sentinel substring | Scanner that logs the matched line or only checks hyphenated GUIDs |
| R1.6 | `infra/scripts/tests/test_rejudge_keep.py` (`test_judge_settings_allowlist_and_fieldref`) | Synthetic verify, judge and producer-subject `pods.json` containing `BlobServiceUri`, `TenantId`, `WorkloadIdentityClientId`, `FederatedTokenFilePath`, `Telemetry__ConnectionString`, and `valueFrom.fieldRef` for `metadata.name`/`metadata.uid` -> output contains exact allowlisted keys, resolves pod name/UID, omits all 5 forbidden keys | Allowlist that passes `ProducerSubjectJudge__WorkloadIdentityClientId` or leaves `fieldRef` empty |
| R1.7, R4.2 | `infra/scripts/tests/test_rejudge_workflows.py` (`test_keep_workflow_guards`, `test_rejudge_workflow_guards`) | Parses `.github/workflows/keep-published-inputs.yml` and `rejudge.yml`: asserts trigger is `workflow_dispatch` only, `environment == parchwell-scenarios`, `timeout-minutes == 180`, main-ref + GUID guard before `azure/login`, `fetch-depth: 0` and `if: always()` cleanup in `rejudge.yml` | Workflow missing `fetch-depth: 0`, allowing non-`main`, or uploading private inputs |
| R2.1 | `tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs` (`PhasePaths_ConsumedCaptureIdAcceptsConsumerVerifyMode`) | New `[Fact]` asserting `PhasePaths.ConsumedCaptureId("consumer-verify", "job", "pod", 0)` returns `"consumer-verify-job-pod-w0000"` and bad segments throw `ArgumentException` (without editing existing `PhasePaths_ConsumedCaptureNamesAreConfined`) | `ConsumedCaptureId` still rejecting `"consumer-verify"` or accepting bad path segments |
| R2.2, R2.3, R2.4 | `tests/Parchwell.Verifier.Tests/VerifyRun/ConsumerLiveEvidencePublicationTests.cs` (`Given_SlowStore_When_ConsumerVerifyRuns_Then_NoUploadBeforeOffsetReadAndOutcomeUnchanged`, `Given_RemainingLifetimeBoundary_When_Publishing_Then_GateEnforced`, `Given_ConsumerCaptureExceedsSingleChunk_When_Draining_Then_ByteLimitGapWithoutMidDrainUpload`, `Given_WatermarkReadFails_When_ConsumerVerifyRuns_Then_LiveReadingsRecordsNullWatermarks`, `Given_PublishLiveEvidenceFalse_When_Rejudging_Then_NoCaptureOrLiveReadingsWritten`) | 7200-record consumer verify with blocking store: asserts 0 capture/live-readings uploads occur before offset-read delegate finishes, `live-readings.json` holds `watermark_read_started_utc`, `end_high_watermarks`, `drain_duration_ms`, `stop_duration_ms`, and `offset_read`, and `result.json`, receipt and exit code `0` equal fast store; lifetime boundary tested at `needed - 1 ms` (skipped), `needed` (skipped), `needed + 1 ms` (published); 2-chunk size triggers `byte_limit` with 0 mid-drain uploads; failed watermark read writes `live-readings.json` with null watermarks and `not_attempted` offset read; `publishLiveEvidence: false` produces 0 capture and 0 `live-readings.json` writes | Handler that uploads inside `WindowConsumer.Drain`, omits `offset_read`/`end_high_watermarks` from `live-readings.json`, or fails the exit code when `live-readings.json` upload times out |
| R2.5 | `infra/scripts/phase/tests/test_archive_consumer.py` & `test_archive_config.py` (`test_complete_consumer_phase`, `test_missing_or_partial_consumer_capture_is_gap`, `test_missing_live_readings_is_gap`, `test_judge_settings_archived_without_secrets`, `K03ProducerArchiveTests`, `K03HeapLimitArchiveTests`) | Complete consumer phase yields 5 complete `consumer-verify` captures, 5 `live-readings.json` (`verifier_output`) and 1 `judge-settings.json` (`judge_settings`, `source.container: runner`); missing `capture.json` yields `capture_missing`, partial yields `capture_incomplete`, missing `live-readings.json` fails `archive_complete`; K03-producer/K03-heap-limit archive `judge-settings.json` and record `judge settings unavailable` gap when judge pod env is absent | `archive.py` that skips `consumer-verify` in `capture_inventory`, omits `live-readings.json` from `ordinary_fixed_inventory`, or fails to archive producer-subject `judge-settings.json` |
| R3.1, R3.2 | `tests/Parchwell.Verifier.Tests/Rejudge/RejudgeHostTests.cs` (`Given_UncoveredScenario_Then_Exit2NamesKind`, `Given_TamperedFileAndKeptManifest_Then_Exit4NamesFile`, `Given_AzureEnvVarsSet_Then_IgnoredAndZeroClientsRegistered`, `Given_AllCoveredKinds_Then_RealValidatorsAcceptPlaceholders`) | Scenario `"A01"` exits `2` naming `A01` and covered kinds; modifying both an object and `kept-manifest.json` exits `4` naming the object (trust starts at `published_runs.json`); setting `AZURE_CLIENT_ID`/`Verifier__Mode` env vars has no effect; service graph has 0 `BlobServiceClient`/`BlobContainerClient`/`IConsumer` registrations; real `VerifierHostOptionsValidator` and `ProducerSubjectJudgeOptions.Read` accept settings + placeholders | Host that trusts `kept-manifest.json`, reads `AZURE_*` env vars, or bypasses real validators |
| R3.3, R3.4 | `tests/Parchwell.Verifier.Tests/Rejudge/RejudgeReplayTests.cs` (`Given_StoredCaptureAndLiveReadings_When_RejudgedOffline_Then_MatchesLiveOutcomeWithoutReadingOriginalResult`, `Given_NullWatermarksOrStopDuration_When_Replaying_Then_FailsCheck11OrCheck10`, `Given_PayloadLengthExceedsBudget_When_ReplayingEmptyValue_Then_ThrowsInputLimitExceeded`, `Given_UnsupportedConsumerMember_Then_ThrowsNotSupported`) | Replays rehearsal consumer evidence with `message_list: "stored"` reading only `live-readings.json` (original `result.json` unreadable by `FileArtifactStores`) -> exit `0`, all fields `rechecked`, matches live `candidate.json`; null `end_high_watermarks` fails check 11 and non-null `stop_duration_ms` fails check 10; record with `payload.length = MaxConsumedBytes + 1` and empty value throws `InputLimitExceededException`; calling `Commit`/`Subscribe` on `ReplayConsumer` throws `NotSupportedException` | Replay path that reads original `result.json` for `stored` runs or budgets `Message.Value.Length` (0) instead of recorded `payload.length` |
| R3.5 | `tests/Parchwell.Verifier.Tests/Rejudge/RebuiltMessageListTests.cs` (`Given_OldRunMeetsThreeConditions_Then_CountsAndC14ZombieRebuilt`, `Given_EachPreconditionOrContradictoryProcessedRowsViolated_Then_CarriedOverWithReason`, `Given_StoredEntryWithMissingCapture_Then_NeverRebuilt`, `Given_MissingDrainDuration_Then_RepeatCarriedOver`) | Tests valid old C03/C14/K04/C09 fixtures -> counts & C14 zombie labelled `rebuilt from the producer's list`; each of 3 conditions broken individually (`loss=1`, window/ledger count mismatch, unjoined or contradictory processed rows at same offset / duplicate identity) -> `carried over, not rechecked`; `message_list: "stored"` with missing capture -> never rebuilt; missing `drain_duration_ms` -> repeat carried over | Rebuilder that infers old-run mode from missing file, ignores contradictory processed rows, or rebuilds when `duplicate > 0` |
| R3.6 | `tests/Parchwell.Verifier.Tests/Rejudge/RejudgeProducerSubjectTests.cs` (`Given_K03ProducerInputs_When_Rejudged_Then_MatchesCandidateAndAllRechecked`) | Synthetic K03-producer phase inputs + `judge-settings.json` -> exit `0`, all fields `rechecked`, process env unchanged | Host that mutates `Environment.SetEnvironmentVariable` or skips `ProducerSubjectJudgeOptions.Read` |
| R3.7 | `tests/Parchwell.Verifier.Tests/Rejudge/RejudgeReportTests.cs` (`Given_RecheckedDifference_Then_Exit3AndResultsUnchanged`, `Given_CarriedOverSchemaAdditionOnly_Then_Exit0AndCarriedOverDifferingCountRecorded`, `Given_UnknownCandidateField_Then_FailsClosed`, `Given_ReportWritten_Then_ZeroRawInputRowsAndReceiptsChecked`) | Altered rechecked value -> exit `3`, `differing_count == 1`, SHA-256 of every file under `--results` unchanged; `duplicate_breakdown` absent in old published JSON -> exit `0`, `differing_count == 0`, `carried_over_differing_count >= 1`; injected unmapped field in candidate -> throws (exit `1`); unique sentinel in input rows absent from `report.json` and `report.md`; corrupted `verify-completion.json` fails receipt check | Report writer that exits `3` on carried-over `duplicate_breakdown` drift, defaults unknown fields to `rechecked`, or skips receipt hash check |
| R4.1 | `infra/scripts/tests/test_rejudge_fetch.py` (`test_fetch_verifies_manifest_and_objects`, `test_fetch_rejects_hash_mismatch_and_unknown_target`) | Stub `az` downloads phase files, verifies against `published_runs.json` and `archive-manifest.json`; corrupted byte fails before returning; unknown target exits `2` | Fetcher that skips SHA-256 verification against `archive-manifest.json` |

## 8. Deployment assumptions and live facts

Live facts checked on 2026-12-30 via GitHub REST API (`gh api`):
- `repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/published-inputs-smoke.yml/runs` -> `total_count: 0` (2026-12-30).
- `repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52498315626` (`judge-recount.yml`, 2026-12-29) -> `conclusion: success` (private runner read `run-evidence` successfully).
- Archive step durations (jobs API, 2026-12-30): C06 (`47200909496`) 1267 s / 1236 s; K04 (`51993562432`) 1017 s / 1019 s; C09 (`52565347642`) 985 s / 997 s; K03-producer (`51756467980`) 198 s / 203 s; K03-heap-limit (`52096352609`) 201 s / 198 s.
- Kept object totals (computed by script on 2026-12-30 from archive manifests): 11 old runs = 2,406 objects / 359.96 MB; 14 covered runs (+ K03-producer, K04, C09) = 2,874 objects / 462.16 MB; 15 runs (+ K03-heap-limit) = 2,920 objects / 514.64 MB.
- Keep runtime estimate (2026-12-30, basis: 22 old archive steps measured 23,526 s for 5,052 objects = 4.66 s/object at ~6 CLI calls/object -> ~0.8 s/call; `keep.py` makes 3 CLI calls/object -> ~2.4 s/object): 14 covered runs ~6,898 s (~1.92 h), or ~13,393 s (~3.72 h) at the conservative 4.66 s/object rate; fits within 1 to 2 of the 3 authorized 180-minute resumable runs.

| # | Assumption | Connection & load condition | Evidence / settlement | Status |
|---|---|---|---|---|
| D1 | Workflow identity can create, read and delete in `published-inputs` after Hari applies `infra/persistent`. | Fresh CLI connections, idle storage | `published-inputs-smoke.yml` has 0 runs on 2026-12-30; settled by `published-inputs-smoke.yml` before `keep-published-inputs.yml` dispatches | Gated on smoke run |
| D2 | 90-day lifecycle deletion rule (`prefix_match = ["run-evidence/"]` in `infra/persistent/archive.tf:55`) spares `published-inputs`. | Service background policy | Supported by official [Microsoft Learn lifecycle prefix docs](https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure) (prefix must start with container name) | Supported by docs |
| D3 | Archived judge input objects of all 14 (or 15) covered runs still exist in `run-evidence` and match their manifests. | Fresh CLI connections, idle storage | 1 object per old phase settled by `published-inputs-smoke.yml`; all objects verified by `keep-published-inputs.yml` | Gated on smoke & keep runs |
| D4 | Private runner has >= 5 GB free in `RUNNER_TEMP` for one result's inputs plus .NET build. | Fresh runner job, idle/build load | Partial prior evidence: `archive.py:126` (~537 MB spool check) passed on 2026-12-29 (C09 run `52565347642`); full 5 GB check settled by `published-inputs-smoke.yml` | Gated on smoke run |
| D5, D6 | Current verifier and settings resolver accept all pre-PR-2 archived files. | Offline command on runner, single-result load | Verified offline by unit/component tests; proved end-to-end by `rejudge.yml` `all-old` run | Tested by `all-old` run |
| D7 | Up to 16 added files per future consumer phase (5 captures, 5 chunks, 5 `live-readings.json`, 1 `judge-settings.json`) fit `ArchiveDeadlineSeconds` (1800 s). | Fresh CLI connections, post-phase archive load | Measured max consumer archive step: 1267 s (C06 C0, run `47200909496`). Estimate (2026-12-30, at 4.66 s/object): +75 s (~1342 s total, ~458 s margin). If exceeded, scientific result stands and archive records a gap. | **Open question Q1 (needs Hari's named-risk acceptance)** |

## 9. Deferred work

Every item below is authorized only after merge at its listed stage; no pre-merge prerequisite is deferred.

| Item | On verdict path? Why deferral is permitted | Owner / stage | Prerequisites | Workload bound & exhaustion action | Completion evidence | Gate blocked |
|---|---|---|---|---|---|---|
| Apply `infra/persistent` & run `published-inputs-smoke.yml` | Yes; persistent apply is Hari-only (hard safety rule 1) and workflow runs only on `main` (hard safety rule 8) | Hari applies `infra/persistent`; control session / Hari dispatches `published-inputs-smoke.yml` | PR #1025 merged (done); this plan approved with Hari's thumbs-up | Cap: 2 runs (1 + 1 repeat). Exhaustion: stop and hand off to Hari with smoke report | Passing `published-inputs-smoke.json` artifact (`passed: true`, >= 5 GB free) | Blocks `keep-published-inputs.yml` dispatch |
| Run `keep-published-inputs.yml` for pre-PR-2 results | Yes; reaches Azure on `main` only (hard safety rule 8); deadline 2027-02-17T16:06Z (C03 expiry) | Control session / Hari after PR 1 merges | PR 1 merged; smoke run passed | Cap: 3 runs (180 min each). Escalate to Hari by 2027-02-03 if unfinished; exhaustion: hand off to Hari naming unkept phases | Public `keep-report.json` showing all pre-PR-2 phases `kept` with `judge_settings_sha256` | Blocks PR 4 (`judge_settings_sha256` pins) and SC-001 |
| Post-merge mutation acceptance for PR 2 and PR 3 | Yes; mutation acceptance runs on `main` after merge (`docs/agents/factory-scenarios.md`) | Control session / Hari after PR 2 merges and after PR 3 merges | PR 2 (or PR 3) merged with passing pre-merge `c5_runtime.py check` | Standard C5 scoped/full workflow retry policy (`docs/operations/verifier-mutation.md`); exhaustion: open fix issue | Passing `summary.json` (`measurement_complete: true`, `break_passed: true`) covering merge commit | Blocks future verdict publications |
| Run `rejudge.yml` (`all-old`) to prove FR-022 / SC-002 | Yes; reaches `published-inputs` on `main` only (hard safety rule 8) | Control session / Hari after PR 4 merges | PR 4 merged; keep run complete | Cap: 1 `all-old` + up to 3 single-result runs (4 total). Exhaustion: hand off to Hari with reports | Public `report.json` + `report.md` for every pre-PR-2 result; every difference reported to Hari | Blocks closing issue #344 and relying on `--rejudge` |
| Verify SC-003 on first future consumer run | Yes; requires next scheduled consumer run after PR 2 merges | Owner of first post-PR-2 consumer item | PR 2 and PR 4 merged | Bounded by that item's own approved plan | `rejudge.yml` report showing 100% `rechecked` and `differing_count == 0` | SC-003 verification |

## 10. Acceptance commands

On Linux (CI / full gate):
- PR 1:
  - `python3 -m unittest discover -s infra/scripts/tests -p 'test_published_runs.py' -v` (all pass; exit 0)
  - `python3 -m unittest discover -s infra/scripts/tests -p 'test_rejudge_*.py' -v` (all pass; exit 0)
  - `bash infra/scripts/lifecycle/check-offline.sh` (exit 0; validates `keep-published-inputs.yml`)
- PR 2:
  - `dotnet test tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj --filter "FullyQualifiedName~ConsumedMetadataCaptureTests|FullyQualifiedName~ConsumerLiveEvidencePublicationTests"` (all pass; exit 0)
  - `dotnet test tests/Parchwell.ArchitectureTests/Parchwell.ArchitectureTests.csproj` (all pass; exit 0)
  - `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_archive_*.py' -v` (all pass; exit 0)
  - `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (reports `qualified`; exit 0)
- PR 3:
  - `dotnet test tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj --filter "FullyQualifiedName~Rejudge"` (all pass; exit 0)
  - `dotnet test tests/Parchwell.ArchitectureTests/Parchwell.ArchitectureTests.csproj` (all pass; exit 0)
  - `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (reports `qualified`; exit 0)
- PR 4:
  - `python3 -m unittest discover -s infra/scripts/tests -p 'test_rejudge_*.py' -v` (all pass; exit 0)
  - `python3 -m unittest discover -s infra/scripts/tests -p 'test_published_runs.py' -v` (all pass; exit 0)
  - `bash infra/scripts/lifecycle/check-offline.sh` (exit 0; validates `rejudge.yml`)

On macOS (partial local runs only; never cited as the CI gate):
- `./scripts/mac-checks.sh --python infra/scripts/tests/test_published_runs.py --python infra/scripts/tests/test_rejudge_keep.py --python infra/scripts/tests/test_rejudge_workflows.py` (PR 1)
- `./scripts/mac-checks.sh --project Parchwell.Verifier.Tests --project Parchwell.ArchitectureTests --python infra/scripts/phase/tests/test_archive_config.py --python infra/scripts/phase/tests/test_archive_consumer.py` (PR 2)
- `./scripts/mac-checks.sh --project Parchwell.Verifier.Tests --project Parchwell.ArchitectureTests` (PR 3)
- `./scripts/mac-checks.sh --group chart --python infra/scripts/tests/test_rejudge_fetch.py --python infra/scripts/tests/test_rejudge_workflows.py --python infra/scripts/tests/test_published_runs.py` (PR 4)

## 11. Plan-check questions (a) to (f)

- **(a) Scaling with runtime-unknown counts**:
  - `keep.py` scales with object count: known to be 2,874 objects across 14 covered runs (2,920 if Q2 adds `K03-heap-limit`), bounded by 180-minute job timeout, 20-minute pre-phase stop margin, and a cap of 3 runs (exhaustion: hand off to Hari).
  - `rejudge.yml` `all-old` differences count is unknown until run; cap is reporting all differences in `report.json`/`report.md` (no mutation of `results/`), capped at 1 `all-old` + 3 single-result runs (exhaustion: hand off to Hari).
  - PR 2 mutation sizing for `VerifyRunHandler.cs` (1 shard `verify-run-handler` in `c5_workflow.py:58`, currently `estimated_seconds: 3403` vs `budget_seconds: 4500`): measured via hosted `.github/workflows/verifier-c5-sizing.yml` on `main` (cap: 2 dispatches, `timeout-minutes: 90` per shard; exhaustion action: push `-wip` and hand off to Hari with sizing receipts; never raise `budget_seconds`).
- **(b) Stricter or broader than approved outcome**:
  - Keeping `consumer_pod_stop`, `consumer_overlap_start`, `consumer_pause`, and `phase_status` keeps small workflow control files (already verified as part of judge settings provenance in Spec Kit rev 2 check `8063357846`, which found no broadening).
  - Covering `K03-producer`, `K04`, and `C09` is directly required by FR-002 ("each later published result of a covered kind") and FR-011 ("consumer judge and the K03 producer judge").
  - `K03-heap-limit` is NOT added unilaterally; it is placed in Open question Q2 for Hari so the plan does not broaden decision `8062986445` point 8 without approval.
- **(c) Tests depending on code/data/behaviour neither on `main` nor in the PR**:
  - All PR 1-4 automated tests run fully offline with synthetic fixtures and stub `az`/artifact fetchers.
  - Only the deferred live workflow runs (`published-inputs-smoke.yml`, `keep-published-inputs.yml`, `rejudge.yml`) depend on deployed Azure state (D1, D3, D4), explicitly listed in Sections 8 and 9.
- **(d) Routes on `main` (`6ea44b705a55124fc579da789463bc0c899fdee0`)**:
  - Python test discovery: `.github/workflows/dotnet-verification.yml:443` runs `infra/scripts/tests/test_*.py`, and `infra/scripts/tests/test_phase_bridge.py:8-9` discovers `infra/scripts/phase/tests/test_*.py`; accepts all new and updated Python tests.
  - Offline workflow & chart check: `.github/workflows/dotnet-verification.yml:451` runs `infra/scripts/lifecycle/check-offline.sh:96-123` (workflow trigger/environment check + `actionlint`) and `charts/parchwell/tests/test_chart.py:33`; accepts both new `workflow_dispatch`-only workflows and unchanged `ConsumedMetadataOptions`.
  - Azure workflow trigger gate: `.github/workflows/dotnet-verification.yml:310` runs `scripts/azure-trigger-gate.py:1-35`; accepts both new workflows because they carry only `workflow_dispatch`.
  - Build-file gate G4 and mutation gate inputs G3: `.github/workflows/dotnet-verification.yml:191,270-275`, `scripts/build-file-gate.py:1-25`, `scripts/mutation-gate-inputs.py:1-25`; accept because no build file changes, `budget_seconds` is unchanged, and no `.cs` file is renamed into a mutation-excluded path.
  - Startup read budgets: `.github/workflows/dotnet-verification.yml:359`, `docs/engineering/startup-budgets.md:1-40`; accepts because no listed startup file changes.
  - Architecture tests: `tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs:55-81` isolates feature folders while permitting root namespace `Parchwell.Verifier` (`RejudgeHost`, `RejudgeReport`) to coordinate `VerifyRun` and `Judge`, and `Common/` (`IVerifierKafkaSession`, `FileArtifactStores`, `LiveReadings`) to be shared; lines `120-137` keep `ProducerSubject` and `Consumer.Judgement` free of Kafka client dependencies (our `Replay*` types stay in `VerifyRun/Replay`, not `Consumer/Judgement` or `ProducerSubject`).
  - Test weakening gates G2 and G5: `.github/workflows/dotnet-verification.yml:278,281`, `scripts/check-verifier-tests.py:1-25`, `scripts/check-tests.py:1-25`; PR 2 adds a new `[Fact]` in `ConsumedMetadataCaptureTests.cs` without modifying any existing C# test body (zero G2 findings).
  - Mutation qualification & acceptance: `.github/workflows/dotnet-verification.yml:245`, `.github/workflows/verifier-c5-sizing.yml:1-90`, `tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py:1-35`, `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py:58` (`verify-run-handler`), `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:1056-1090` (`input_maps`); PR 2 qualifies `VerifyRunHandler.cs` via hosted `verifier-c5-sizing.yml` (cap 2 dispatches) and layout script, PR 3 renews shared inputs via `c5_runtime.py renew`, and post-merge runs satisfy `docs/agents/factory-scenarios.md`.
  - Validators: `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs:41,452-455` and `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs:104-146`; Section 4.7 synthetic placeholders satisfy every check without modifying either validator.
  - Archive collector: `infra/scripts/phase/archive.py:426-456,548-558,711-712,878-894,2289,2327-2337`; PR 2 updates all sites consistently (R2.5).
  - Scenario workflow dispatch rule: `docs/agents/factory-control.md` "Scenario workflow dispatch"; Section 2 names all workflows, inputs and caps for Hari's thumbs-up approval.
  - Lifecycle deletion rule: `infra/persistent/archive.tf:55`; spares `published-inputs` per D2.
- **(e) Sources of inputs for every check defined by this plan**:
  - `test_published_runs.py`: reads `results/` on `main` and `ConsumerPlanValidation.cs` (independent of `published_runs.json`).
  - `keep.py`: reads pinned manifest SHA-256 from `published_runs.json` (in repo), object digests from verified `archive-manifest.json`, and scan IDs/patterns from workflow secrets and code (all independent of downloaded blobs).
  - `judge_settings.py`: allowlist and forbidden-key sets are fixed constants in code (independent of pod JSON).
  - `archive.py` capture & inventory checks: expected capture ID, window (`start-line.json` / `result.json`), and `live-readings.json` path come from phase status and fixed rules (independent of `capture.json`).
  - `RejudgeHost`: trust starts at `published_runs.json` (in repo) -> verifies `archive-manifest.json` -> verifies every object and `judge-settings.json` (never trusts `kept-manifest.json`). `message_list` mode comes from `published_runs.json`, never inferred from missing files.
  - `RebuiltMessageList`: preconditions 1-3 intentionally check the original `result.json` counts/window, which is circular by design for old results lacking a message list; `RejudgeReport` therefore labels every derived count `rebuilt from the producer's list` and every assumed check `carried over, not rechecked` (FR-015, FR-016), tested by `RebuiltMessageListTests`.
  - `RejudgeReport`: closed label mapping and receipt checks are fixed in code (independent of candidate JSON).
- **(f) Moved startup rule text**: `none`. None of the files changed by this plan appear in the `reads` lists of `docs/engineering/startup-budgets.md` (verified on `main` at `6ea44b705a55124fc579da789463bc0c899fdee0`).

## 12. Sources

- Official documentation:
  - Azure Blob Storage lifecycle prefix matching (`prefixMatch` starts with container name): [Microsoft Learn](https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure) (cited in `docs/operations/published-inputs-smoke.md`, verified in PR #1025).
  - `Confluent.Kafka` `2.16.0` (`Directory.Packages.props:9`): `IConsumer<byte[], byte[]>` usage in `src/Parchwell.Verifier/VerifyRun/Window/WindowConsumer.cs:41-61` (`Assign`, `Position`, `Consume`); no live Kafka or Event Hubs wire behaviour is relied on by `--rejudge` (SC-005).
  - RFC 2606 Section 2: `.invalid` reserved top-level DNS name for `https://rejudge.invalid/`.
- Repository sources read on `main` at `6ea44b705a55124fc579da789463bc0c899fdee0`: listed in Section 13.
- GitHub REST API reads (2026-12-30): issue #344 metadata and decision comments (`scripts/decision-log.py`, `scripts/issue-context.py`), `published-inputs-smoke.yml` runs (`total_count: 0`), `judge-recount.yml` run `52498315626`, archive/pods artifacts and job steps of all 14 covered runs plus `K03-heap-limit`.

## 13. Reading list

```reading-list
base 6ea44b705a55124fc579da789463bc0c899fdee0
change infra/scripts/rejudge/published_runs.json
change infra/scripts/rejudge/judge_settings.py
change infra/scripts/rejudge/keep.py
change infra/scripts/rejudge/fetch.py
change .github/workflows/keep-published-inputs.yml
change .github/workflows/rejudge.yml
change infra/scripts/tests/test_published_runs.py
change infra/scripts/tests/test_rejudge_keep.py
change infra/scripts/tests/test_rejudge_fetch.py
change infra/scripts/tests/test_rejudge_workflows.py
change docs/operations/rejudge.md
change docs/agents/factory-scenarios.md
change src/Parchwell.Verifier/Common/Kafka/IVerifierKafkaSession.cs
change src/Parchwell.Verifier/Common/Phase/LiveReadings.cs
change src/Parchwell.Verifier/Common/Phase/PhasePaths.cs
change src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSession.cs
change src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSessionFactory.cs
change src/Parchwell.Verifier/VerifyRun/Window/ConsumedMetadataCapture.cs
change src/Parchwell.Verifier/VerifyRun/Window/WindowConsumer.cs
change src/Parchwell.Verifier/VerifyRun/VerifyRunHandler.cs
change infra/scripts/phase/archive.py
change tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs
change tests/Parchwell.Verifier.Tests/VerifyRun/ConsumerLiveEvidencePublicationTests.cs
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_consumer.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/layout/344_future_consumer_archive.py
change docs/operations/archive-smoke.md
change docs/operations/verifier-contract.md
change src/Parchwell.Verifier/Program.cs
change src/Parchwell.Verifier/RejudgeHost.cs
change src/Parchwell.Verifier/RejudgeReport.cs
change src/Parchwell.Verifier/Common/Storage/FileArtifactStores.cs
change src/Parchwell.Verifier/VerifyRun/Replay/ReplayConsumer.cs
change src/Parchwell.Verifier/VerifyRun/Replay/ReplayKafkaSession.cs
change src/Parchwell.Verifier/VerifyRun/Replay/ReplayClock.cs
change src/Parchwell.Verifier/VerifyRun/Replay/MessageListReader.cs
change src/Parchwell.Verifier/VerifyRun/Replay/RebuiltMessageList.cs
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/FileProducerSubjectLedger.cs
change tests/Parchwell.Verifier.Tests/Rejudge/RejudgeHostTests.cs
change tests/Parchwell.Verifier.Tests/Rejudge/RejudgeReplayTests.cs
change tests/Parchwell.Verifier.Tests/Rejudge/RebuiltMessageListTests.cs
change tests/Parchwell.Verifier.Tests/Rejudge/RejudgeReportTests.cs
change tests/Parchwell.Verifier.Tests/Rejudge/RejudgeProducerSubjectTests.cs
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/session-rules.md heading Rules
section docs/engineering/startup-budgets.md lines 1-40
section docs/operations/archive-smoke.md lines 105-112
section docs/operations/published-inputs-smoke.md heading What runs
section docs/operations/verifier-contract.md heading Modes and startup options
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section AGENTS.md heading Hard safety rules
section global.json lines 1-5
section Parchwell.slnx lines 1-17
section Directory.Packages.props lines 1-18
section infra/persistent/archive.tf lines 1-60
section .github/workflows/c18-attribution-extract.yml lines 1-60
section .github/workflows/published-inputs-smoke.yml lines 1-67
section .github/workflows/verifier-c5-sizing.yml lines 1-90
section .github/workflows/dotnet-verification.yml lines 190-290
section .github/workflows/dotnet-verification.yml lines 305-365
section .github/workflows/dotnet-verification.yml lines 440-460
section scripts/repository.json lines 1-5
section scripts/repository-settings.py lines 1-30
section scripts/decision-log.py lines 1-25
section scripts/issue-context.py lines 1-25
section scripts/azure-trigger-gate.py lines 1-35
section scripts/build-file-gate.py lines 1-25
section scripts/mutation-gate-inputs.py lines 1-25
section scripts/check-verifier-tests.py lines 1-25
section scripts/check-tests.py lines 1-25
section scripts/mac-checks.sh lines 1-35
section scripts/azure-cli-session/az lines 1-35
section charts/parchwell/templates/jobs.yaml lines 175-190
section charts/parchwell/tests/test_chart.py lines 30-55
section infra/scripts/lifecycle/check-offline.sh lines 90-125
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/phase/archive.py symbol ordinary_fixed_inventory
section infra/scripts/phase/archive.py symbol capture_inventory
section infra/scripts/phase/archive.py symbol capture_name
section infra/scripts/phase/archive.py lines 120-135
section infra/scripts/phase/archive.py lines 700-725
section infra/scripts/phase/archive.py lines 2285-2345
section infra/scripts/phase/tests/test_archive_config.py lines 55-70
section infra/scripts/phase/tests/test_archive_config.py lines 205-245
section infra/scripts/phase/tests/test_archive_consumer.py lines 215-240
section infra/scripts/phase/tests/test_archive_consumer.py lines 1300-1355
section src/Parchwell.Verifier/Program.cs lines 40-70
section src/Parchwell.Verifier/Common/Phase/PhasePaths.cs lines 15-45
section src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSession.cs lines 1-45
section src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSessionFactory.cs lines 1-64
section src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs lines 80-120
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 35-55
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 440-470
section src/Parchwell.Verifier/VerifyRun/VerifyRunHandler.cs lines 110-190
section src/Parchwell.Verifier/VerifyRun/Window/ConsumedMetadataCapture.cs lines 10-55
section src/Parchwell.Verifier/VerifyRun/Window/ConsumedMetadataCapture.cs lines 170-225
section src/Parchwell.Verifier/VerifyRun/Window/WindowConsumer.cs lines 25-95
section src/Parchwell.Verifier/VerifyRun/Consumer/ConsumerRepeatExtension.cs lines 1-62
section src/Parchwell.Verifier/VerifyRun/Consumer/Offsets/ConsumerOffsetRead.cs lines 1-7
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 100-175
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C14Judgement.cs lines 70-108
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs lines 100-150
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs lines 1-60
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs lines 1-30
section src/Parchwell.Verifier/Judge/JudgeHandler.cs lines 1-45
section src/Parchwell.Verifier/Judge/JudgeHandler.cs lines 360-380
section src/Parchwell.Verifier/Judge/PhaseCandidateCodec.cs lines 40-110
section tests/Parchwell.ArchitectureTests/Parchwell.ArchitectureTests.csproj lines 1-20
section tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs lines 50-140
section tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj lines 1-25
section tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs lines 280-305
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 25-70
section tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py lines 1-35
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section results/C01/2026-11-23.json lines 1-30
section results/C02/2026-12-08.json lines 1-30
section results/C03/2026-11-19.json lines 1-30
section results/C04/2026-12-06.json lines 1-30
section results/C06/2026-12-03.json lines 1-30
section results/C07/2026-12-09.json lines 1-30
section results/C09/2026-12-29.json lines 1-30
section results/C10/2026-11-22.json lines 1-30
section results/C14/2026-12-13.json lines 1-30
section results/C18/2026-11-29.json lines 1-30
section results/K02/2026-12-18.json lines 1-30
section results/K03/2026-12-22.json lines 1-30
section results/K03/2026-12-25.json lines 1-30
section results/K03/2026-12-27.json lines 1-30
section results/K04/2026-12-26.json lines 1-30
```

## 14. Open questions for Hari

1. **Q1 (Named-risk acceptance for D7):** Do you accept risk D7 by name -- that up to 16 added archive files per future consumer phase (estimate +75 s on top of the measured 1267 s max, 2026-12-30) fit `ArchiveDeadlineSeconds` (1800 s), with any overrun leaving the scientific result intact and recording an archive gap? Recommended: yes.
2. **Q2 (`K03-heap-limit` coverage):** `results/K03/2026-12-27.json` (`K03-heap-limit`, run `52096352609`, expires 2027-03-27) published after the 2026-12-25 decisions and uses the exact same `ProducerSubjectJudgeHandler` (`ProducerSubjectJudgeOptions.cs:121`) as `K03-producer`. Include `K03-heap-limit` in `covered_producer_scenarios` and `published_runs.json` (15 published runs instead of 14; 46 extra kept objects, 52.48 MB)? Recommended: yes.
3. **Q3 (PR 1 implementation timing vs live smoke run):** May PR 1 (`keep-published-inputs`, which edits no `infra/persistent` files) be built and merged while you apply `infra/persistent` and run `published-inputs-smoke.yml`, keeping the `keep-published-inputs.yml` dispatch gated on the passing smoke run? Recommended: yes, to protect the 2027-02-17 C03 expiry margin.
4. **Q4 (`all-old` scope in `rejudge.yml`):** Should `target: all-old` re-judge all 14 currently published pre-PR-2 results (or 15 if Q2 is yes), or strictly the 11 from 2026-12-25 (with `K03-producer`, `K04`, `C09` run individually)? Recommended: all pre-PR-2 results in `published_runs.json`, proving both consumer and K03 producer judges in one run.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever it needs to change any external contract (Section 4), numbered requirement (Section 5), scope file list (Section 3), safety invariant (Section 6), or workflow run cap (Section 2), or when any open question in Section 14 affecting the selected PR remains unanswered.
