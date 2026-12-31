# Judge recount

The judge recount counts the consumer results of two finished runs a second time, with a counter that shares no code with the judge program, and compares the two answers. The judge is the program that produced the counts behind the published C03 and C01 reports. An equal answer shows that two separate programs read the same stored rows the same way, not that the stored rows are complete.

## What runs

The workflow [Judge recount](../../.github/workflows/judge-recount.yml) has one trigger, `workflow_dispatch`. Its only required input is `issue_number`, the number of the GitHub issue that authorizes the run. It is dispatched only on `main` (AGENTS.md hard safety rules 8 and 9). The work belongs to [issue 1056](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056). [Decision 8180850643](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8180850643) allows one dispatch, and a second only when the first ended before the `recount` step or with `object_download_failed`. Any other failure goes to Hari. No dispatch is made before Hari's thumbs-up on that comment.

The job runs on `${{ vars.PARCHWELL_RUNNER_LABEL }}` in the environment `parchwell-scenarios`, with the same OIDC login and renewable Azure CLI session wrapper as the [C18 attribution extract](c18-attribution-extract.md). It reads only. The script calls `az storage blob download` and nothing else. Around it, the job signs in and the session wrapper renews that sign-in. The job creates, changes and deletes nothing in Azure.

| Scenario | Run | Configurations |
|---|---|---|
| C03 | 44562323424 | C0, C1 |
| C01 | 45124695288 | C0, C1 |

Each configuration has 5 repeats. A repeat is one run of the same experiment.

## What it checks

For each configuration, the script [`infra/scripts/phase/judge_recount.py`](../../infra/scripts/phase/judge_recount.py):

1. Fetches the archive manifest and the `candidate.json` file of the run, and checks the size and SHA-256 of each against constants. `candidate.json` holds the judge's counts.
2. Takes from the checked manifest the consumer rows, registrations and completion receipts, the producer ledger, the start-line snapshot and the judge's `result.json`. The manifest gives each object's name, size and SHA-256. An object with a gap code (the archive's mark for an object it could not copy) stops the run.
3. Downloads each object and checks its size and SHA-256.
4. Runs [`infra/scripts/phase/judge_recount_counter.py`](../../infra/scripts/phase/judge_recount_counter.py) on each repeat. From `result.json` it takes only what was read from the broker: each partition's start and end offset, and the stored offsets.
5. Compares the status, the counts, the C03 membership values (what happened to the slow message) and the C01 reassignment time (how long until the second consumer took over). The counter counts twice, once by offset and once by producer attempt. Both must match the judge's counts.

A difference is a finding, not a failure. The job still succeeds. The log has one line per configuration with the number of equal repeats.

The script stops at the first failure, prints `judge_recount_failed reason=<reason>` to standard error, exits 1 and writes nothing. The reasons:

| Reason | When |
|---|---|
| `manifest_hash_mismatch` | A manifest cannot be downloaded or read, or differs from its constant. |
| `candidate_hash_mismatch` | The same for a `candidate.json`. |
| `manifest_destination_invalid` | The manifest container is not `run-evidence`, or its account host is not a storage account on `blob.core.windows.net`. |
| `manifest_object_mismatch` | A needed object is missing from a manifest, is listed twice, has a gap code or has an unexpected name. |
| `candidate_parse_failed` | A `candidate.json` does not have the expected shape. |
| `object_download_failed` | `az` exits non-zero for an object three times in a row. |
| `object_hash_mismatch` | A downloaded object differs in size or SHA-256. |
| `object_parse_failed` | The broker values cannot be read from a `result.json`, or the rows behind a difference cannot be read. |
| `count_failed` | The counter cannot process a repeat. |
| `unexpected_error` | Anything else. The error text is not printed, because the log is public. |

## What becomes public

The artifact `judge-recount-<run id>-<attempt>` (retained 90 days) holds two files. The data is synthetic.

- `judge-recount.json`: for each configuration and repeat, the judge's values, the counter's values with its fixed reason words, and `equal`. Only when they differ, `explain` adds:
  - each partition's start, end and stored offset;
  - the offsets that do not have exactly one processed row, with each row's member role, row sequence number and times;
  - the members' partition assignment rows;
  - the row of the slow message, and the C01 kill row (the last row the subject writes before it kills itself);
  - the members' commit rows, each with its partitions, offsets and error codes;
  - whether the two members ran on the same node, as yes or no.

  Each list stops at 200 entries and says when it was cut.
- `recount-receipt.json`: this workflow run, the manifests, the candidate files and, for each object read, its repeat, member role, kind, file name, size and SHA-256.

Neither file holds message keys, attempt or instance IDs, pod, node, host or account names, client settings or the judge's reason text.

## Limits

- An equal status does not confirm that a repeat was valid. The counter applies only part of the validity rules of [ADR-022](../adr/ADR-022.md). A repeat that breaks one of these ADR-022 rules still counts as valid here:
  - the producer side was invalid or incomplete, or a completion deadline had passed;
  - a client setting other than `session.timeout.ms`, `heartbeat.interval.ms` and `max.poll.interval.ms` was wrong. Three more settings are compared only when the registration holds them, and the rest are not compared;
  - the C01 subject was killed at another message than the first one.
- The judge also makes checks of its own that ADR-022 does not name and the counter does not repeat, among them:
  - exactly one slow message on the C03 subject and none on the witness;
  - no partition event between the two reads of the start line;
  - no kill row from the witness;
  - each processed row names the offset at which the verifier read that same message;
  - the run, scenario, repeat and group in the registrations and receipts are the expected ones.
- Lost and duplicated messages on the producer side cannot be recounted. The rows the verifier read from Kafka are not stored.
- The counter covers C03 and C01 only.
- Both counts start from the same stored rows. A row that was never written is missing from both.
- The broker offsets are taken as given, from the judge's `result.json`.

## Deadline

The archive deletes run evidence 90 days after creation ([`infra/persistent/archive.tf`](../../infra/persistent/archive.tf), rule `delete-run-evidence-after-90-days`). The C03 run was on 2026-11-19, so the dispatch must succeed before 2027-02-17. The run artifacts the script fetches from GitHub expire from 2027-02-17T16:06:29Z (C03), as the artifacts API showed on 2026-12-29.
