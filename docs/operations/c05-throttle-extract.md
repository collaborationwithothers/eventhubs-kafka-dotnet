# C05 throttle extract

The C05 throttle extract copies throttle and fetch counters of one finished run, K03's consumer run 51026268123, out of the private evidence archive. C05 asks about fetch throttling, and these counters are the only consumer-side evidence it uses. Nothing new runs in Azure for it.

## What runs

The workflow [C05 throttle extract](../../.github/workflows/c05-throttle-extract.yml) has one trigger, `workflow_dispatch`. Its only required input is `issue_number`, the number of the GitHub issue that authorizes the run. It is dispatched only on `main` (AGENTS.md hard safety rules 8 and 9). The control session of issue 1061 dispatches it and records the dispatch in a `## Control action` comment. [Approval 8148359518](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1064#issuecomment-8148359518) names the run.

The job is the same as the [C18 attribution extract](c18-attribution-extract.md) job, apart from the script it calls and the artifact it uploads. The script reads from Azure with `az storage blob download` and nothing else. The job creates, changes and deletes nothing in Azure.

The cap is two dispatches. The second is allowed only when the first ended before the `extract` step or with `object_download_failed`. Any other failure goes to Hari.

## What it checks

The script [`infra/scripts/phase/c05_throttle_extract.py`](../../infra/scripts/phase/c05_throttle_extract.py) holds as constants the run ID, the two archive manifest artifact IDs, the SHA-256 of each manifest, and the 15 client statistics objects it may read. It stops at the first failure, prints `c05_throttle_extract_failed reason=<reason>` to standard error, exits 1 and writes nothing. The reasons:

| Reason | When |
|---|---|
| `manifest_hash_mismatch` | A manifest cannot be downloaded or read, or its SHA-256 differs from the constant. |
| `manifest_destination_invalid` | The manifest container is not `run-evidence`, or its account host is not a 3 to 24 character account name on `blob.core.windows.net`. |
| `manifest_object_mismatch` | One of the 15 objects is absent from its manifest, differs in name, size or SHA-256, or has a gap code. |
| `object_download_failed` | `az` exits non-zero for an object. |
| `object_hash_mismatch` | A downloaded object differs in size or SHA-256. |
| `object_parse_failed` | A line is not a JSON object with exactly `client_ordinal`, `report_ordinal` and `raw`, the ordinals are wrong, `raw` does not hold one JSON object, an object has a duplicate key, or the file has no line. |
| `statistics_shape_invalid` | A report is not a consumer report, its `age` does not increase, it lists no broker, a broker `source` is unknown, a published number is absent, not an integer or negative (`nodeid` may be -1), or an empty `throttle` window holds a value. |

A throttle value above zero is not a failure. The script copies it like any other value.

## What it publishes

Only the counters below become public, in the artifact `c05-throttle-51026268123-<run id>-<attempt>` (retained 90 days). The data is synthetic. They are public as soon as the job succeeds, whatever the values are.

`c05-throttle-rows.json` holds one entry per member with `phase`, `repeat`, `role` and `reports`.

- Each report has `report_ordinal`, `time`, `age`, `rxmsgs`, `rxmsg_bytes` and `brokers`.
- Each broker has `handle`, `source`, `nodeid`, `req_fetch`, `rx`, `rxbytes`, `rxerrs`, `req_timeouts`, `rxcorriderrs`, `disconnects`, `throttle_cnt`, `throttle_min`, `throttle_max` and `throttle_sum`.

`time` is the client's clock time in seconds. `age` is the time since the client was created, in microseconds. `req_fetch` is librdkafka's `req.Fetch`, the number of Fetch requests sent. The four `throttle_` fields are `cnt`, `min`, `max` and `sum` of librdkafka's `throttle` window: throttle times in milliseconds recorded since the previous report. Every other value keeps its librdkafka name, and the counters among them are running totals ([STATISTICS.md at v2.16.0](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md)).

`handle` is a number that replaces the broker's name, because the name holds the namespace host name. It is numbered separately for each member, so handle 1 of two members need not be the same broker. No host name, client ID, topic, partition, group, offset or message content is copied.

`extract-receipt.json` records this run, the manifests and, for each object, its name, size, SHA-256 and the number of reports read.

## Deadline

The archive deletes run evidence 90 days after creation ([`infra/persistent/archive.tf`](../../infra/persistent/archive.tf) lines 52 to 56), and the artifacts that hold the manifests expire at 2027-03-22T09:48:22Z. The dispatch must succeed before 2027-03-22.
