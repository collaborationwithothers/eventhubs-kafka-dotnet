# C18 attribution extract

The C18 attribution extract copies a small set of consumer rows out of the private evidence archive for C18 run 46239450604. The C18 verdict needs those rows to say, message by message, why some messages were marked done without being processed, and nobody can read the archive by hand.

## What runs

The workflow [C18 attribution extract](../../.github/workflows/c18-attribution-extract.yml) has one trigger, `workflow_dispatch`. Its only required input is `issue_number`, the number of the GitHub issue that authorizes the run. It is dispatched only on `main` (AGENTS.md hard safety rules 8 and 9). The dispatch is decided by [decision 7255375561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561) point 1 and recorded by the control session of issue 649 in a `## Control action` comment. One dispatch is allowed. A failed run goes back to Hari with its failure reason.

The job runs on `${{ vars.PARCHWELL_RUNNER_LABEL }}` in the environment `parchwell-scenarios`, with the same OIDC login and renewable Azure CLI session wrapper as the scenario workflow ([`scenario.yml`](../../.github/workflows/scenario.yml) archive steps). The archive account accepts traffic only through its private endpoint (`public_network_access_enabled = false`, [`infra/persistent/archive.tf`](../../infra/persistent/archive.tf) line 11), and the workflow identity holds `Storage Blob Data Contributor` on the `run-evidence` container (same file, lines 19 to 28). The job reads only. The script calls `az storage blob download` and nothing else. Around it, the job signs in with `azure/login`, and the session wrapper renews that sign-in with `az login` and `az account set` (`scripts/azure-cli-session/az`). The job creates, changes and deletes nothing in Azure.

## What it checks

The script [`infra/scripts/phase/c18_attribution_extract.py`](../../infra/scripts/phase/c18_attribution_extract.py) holds as constants the run ID, the two archive manifest artifact IDs, the SHA-256 of each manifest, and the 18 objects it may read: the subject and witness record of C0 repeat 1 and of C1 repeats 1 to 5, and each of their six verifier results. It stops at the first failure, prints `c18_attribution_extract_failed reason=<reason>` to standard error, exits 1 and writes nothing. The reasons:

| Reason | When |
|---|---|
| `manifest_hash_mismatch` | A manifest cannot be downloaded or read, or its SHA-256 differs from the constant. |
| `manifest_destination_invalid` | The manifest container is not `run-evidence`, or its account host is not a 3 to 24 character account name on `blob.core.windows.net`. |
| `manifest_object_mismatch` | One of the 18 objects is absent from its manifest, differs in name, size or SHA-256, or has a gap code. |
| `object_download_failed` | `az` exits non-zero for an object. |
| `object_hash_mismatch` | A downloaded object differs in size or SHA-256. |
| `object_parse_failed` | An object is not the JSON lines or JSON it should be. |

## What it publishes

Only the projection below becomes public, in the artifact `c18-attribution-46239450604-<run id>-<attempt>` (retained 90 days). The data is synthetic. Hari accepted by name that these rows become public ([decision 7255375561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561) point 1).

`c18-attribution-rows.json` holds one entry per repeat with `phase`, `repeat`, `partitions`, `subject` and `witness`.
- `partitions` is the verifier result's `consumer.partitions`, each entry reduced to `partition`, `start`, `end` and `observed`.
- `subject` and `witness` keep the member's rows in file order, and only these kinds and keys:
  - `processed`: `row_sequence`, `kind`, `partition`, `offset`, `processing_started_utc`, `processing_ended_utc`;
  - `commit`: `row_sequence`, `kind`, `error_code`, `offsets` (each entry `topic`, `partition`, `offset`, `error_code`), `event_utc`;
  - `partition_event`: `row_sequence`, `kind`, `event`, `partitions`, `event_utc`;
  - `stop_observed`: `row_sequence`, `kind`, `event_utc`.

Every other row kind and key is dropped. No registration, completion or stop receipt object is read. `extract-receipt.json` records this run, the manifests and, for each object, its name, size, SHA-256 and the rows read and kept (`null` for the six verifier results, which are not row files).

## Deadline

The archive deletes run evidence 90 days after creation, and the run's GitHub artifacts expire on 2027-02-27T07:45:34Z. The dispatch must succeed before 2027-02-27. The extract artifact is itself retained 90 days from its own run, so the C18 verdict pull request must take its inputs before that artifact expires.
