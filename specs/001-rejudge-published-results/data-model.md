# Data Model: Re-judge published results

## Published run (`infra/scripts/rejudge/published_runs.json`)

| Field | Meaning | Rule |
|---|---|---|
| `scenario_id` | for example `C03` | one of the covered kinds |
| `result_file` | path under `results/` | exists on `main`; each covered result appears once |
| `run_id`, `run_attempt` | the workflow run | integers |
| `source_commit` | commit the run used | 40 lowercase hex characters, equal to the result's `source_commit` |
| `message_list` | `stored` or `missing` | `missing` for the 11 old results; it decides whether the rebuilt list may be used |
| `phases.<C0 or C1>` | `manifest_artifact_id`, `manifest_sha256`, `pods_artifact_id`, `pods_sha256`, `expires_at`, `judge_settings_sha256` | both phases present; the last is needed only when the archive manifest has no `judge_settings` object |

**Covered kinds**: C01, C02, C03, C04, C06, C07, C10, C14, C18, K02, K03 (consumer judge) and K03-producer. A new consumer scenario is added in the pull request that adds it to `ConsumerPlanValidation`. A test compares the two lists.

## Judge input kinds

| Archive kind | Kept | Why |
|---|---|---|
| `producer_registration`, `producer_index`, `producer_completion`, `producer_publication`, `producer_diagnostic` | yes | read from `ledger` |
| `consumer_registration`, `consumer_record`, `consumer_completion`, `consumer_stop_receipt`, `consumer_fenced_receipt` | yes | read from `consumer-record` |
| `verifier_output` | yes | start line, broker inventory, original results and receipts |
| `consumed_capture`, `consumed_metadata` | yes | the message list of future runs |
| `producer_registration`, `producer_journal`, `producer_manifest`, `producer_completion` of K03-producer (`PRODUCER_SUBJECT_OBJECTS`, `archive.py:332`) | yes | read by the K03 producer judge |
| `judge_settings` | yes | future runs |
| `consumer_pod_stop`, `consumer_overlap_start`, `consumer_pause`, `phase_status` | yes | the source of some settings; small, and lets a reader check them |
| `pod_log`, `pod_diagnostics`, `collection_status`, `native_monitoring_index`, `native_monitoring_raw` | no | no judge reads them |

Any other kind stops the phase. The names were compared with the 22 old manifests on 2026-12-25, except the kinds that those runs do not have.

## Kept input set (container `published-inputs`)

```text
<scenario>/<run id>-<attempt>/<phase>/
  archive-manifest.json         the original, byte for byte
  judge-settings.json
  objects/<container>/<name>    the original names
  kept-manifest.json            written last
```

`kept-manifest.json`: `schema_version`, run identity, `archive_manifest_sha256`, `archive_complete`, `gaps` (copied), `objects` (`name`, `bytes`, `sha256`, `kind`) and `not_kept` (`name`, `reason`, `problem_kind`). It is a record for people. The re-judge does not trust it.

**States of a phase**: `not kept`, then `kept` (manifest written, `not_kept` empty) or `partly kept` (manifest written, `not_kept` has entries). A partly kept phase is reported to Hari. It can be judged only if every file the judge asks for is there; a missing one stops it by name.

## Judge settings (`judge-settings.json`)

`schema_version`, run identity, and one map per verify, judge or producer-judge Job. A map holds only allowlisted names:

- `Verifier__*` names that `VerifierHostOptions` binds, except `BlobServiceUri`, `TenantId`, `WorkloadIdentityClientId` and `FederatedTokenFilePath`;
- `ProducerSubjectJudge__*` names that `ProducerSubjectJudgeOptions` reads, except `BlobServiceUri` and `WorkloadIdentityClientId`;
- `PARCHWELL_SOURCE_COMMIT`, `PARCHWELL_JOB_NAME`, `PARCHWELL_POD_NAME` and `PARCHWELL_POD_UID`. A name whose environment entry is only a reference (`valueFrom.fieldRef`: the pod name, the pod UID and `Verifier__VerifierClientId`) is filled from the pod's metadata.

`Verifier__VerifierClientId` is the pod name used as the Kafka client name (`charts/parchwell/templates/jobs.yaml:215`), not an Azure client ID. The scan still covers the file. The names left out get the fixed placeholders of plan.md Part 4.

## Live readings (`<repeat>/live-readings.json`, future runs)

`schema_version`, identity, `watermark_read_started_utc`, `completion_deadline_utc`. The archive kind is `verifier_output`. Written after `result.json`, never during the drain.

## Message list row

The existing capture row (`ConsumedMetadataCapture.cs`): topic, partition, offset, timestamp, key and headers in Base64, decoded identity, payload length and SHA-256. It holds no payload. The replay rebuilds the record from key and headers and gives it an empty value, because `MessageIdentityReader` reads identity only from the key and headers in this path.

`ConsumedRecordBudget` also counts value bytes. The replay therefore checks the budget against the recorded payload length and not the empty value.

## Re-judge report

See [contracts/report-labels.md](./contracts/report-labels.md).
