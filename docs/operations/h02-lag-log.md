# H02 lag log

The H02 lag log is a manual, read-only workflow that copies Azure's consumer lag rows for one finished run from Log Analytics. It publishes only their times, partition, consumer group and count. Nothing new runs on Azure Event Hubs for it.

H02 asks whether the client's `consumer_lag` agrees with the lag that Azure logs. Azure's lag is read here from `AzureDiagnostics`, the older log format. `AZMSApplicationMetricLogs`, the table the project normally fills, names neither the partition nor the consumer group ([full log check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147117015)). The rows are evidence for H02 only ([ADR-020](../adr/ADR-020.md)).

## What runs

The workflow [H02 lag log](../../.github/workflows/h02-lag-log.yml) has one trigger, `workflow_dispatch`, with one input, `source_run_id`. It is dispatched only on `main` (AGENTS.md hard safety rules 8 and 9). The script is [`infra/scripts/phase/h02_lag_log.py`](../../infra/scripts/phase/h02_lag_log.py). It changes nothing in Azure.

## The source run

`source_run_id` must match `^(c09s-52369573744-1|h02-[0-9]{1,20}-[1-9][0-9]{0,2})$`. The first form is the finished C09 commit smoke. The second is a scenario run of H02.

The script reads GitHub's record of that run attempt. The run must be `completed`, and must come from `c09-commit-smoke.yml` for the smoke or `scenario.yml` for an `h02-` ID. Any conclusion is accepted. The query covers the time from the run's start to 2 hours after its last update. The script refuses to query before that end, so that late rows can arrive. The 2 hours are a policy value.

## The query

The workspace resource ID is `log_analytics_workspace_id` in the environment secret `PARCHWELL_PERSISTENT_OUTPUTS`. The script runs two commands: `az monitor log-analytics workspace show` for the workspace's `customerId`, then `az rest` against `https://api.loganalytics.azure.com`. The query is:

```kusto
AzureDiagnostics
| where TimeGenerated between (datetime(START) .. datetime(END))
| where ActivityName_s == "ConsumerLag" or TaskName_s == "ConsumerLag"
| where ChildEntityName_s startswith "RUN-c"
| project TimeGenerated, eventTimestamp_s, EntityName_s, ChildEntityType_s, ChildEntityName_s, PartitionId_s, Count_d
| order by ChildEntityName_s asc, PartitionId_s asc, TimeGenerated asc
| take 50001
```

The workflow's `az` wrapper stops each command after 60 s. There is no retry.

## Failures

The script stops at the first failure, prints `h02_lag_log_failed reason=<reason>` to standard error, exits 1 and writes nothing. It never prints the output of `az`.

| Reason | When |
|---|---|
| `source_run_invalid` | The ID does not match the pattern, or the run comes from another workflow or is not completed. |
| `source_run_unreadable` | The GitHub request fails, or its answer lacks a needed value or holds a time that cannot be read. |
| `source_run_too_recent` | The query's end time has not passed. |
| `workspace_id_invalid` | The secret is missing or not a JSON object, the resource ID is absent or has another form, or `customerId` is not a GUID. |
| `query_forbidden` | A command fails and names `InsufficientAccessError` or `AuthorizationFailed`. |
| `query_failed` | A command fails for another reason or runs too long, or the query's answer is not JSON. |
| `query_partial` | The answer has an `error` property. |
| `result_shape_invalid` | The answer does not hold exactly one table with the seven columns of the query, in order. |
| `too_many_rows` | The table has more than 50000 rows. |
| `no_lag_rows` | The table has no row. |
| `row_invalid` | A value breaks a rule under "What it publishes". |

## What it publishes

The artifact `h02-lag-log-<source run ID>-<run id>-<attempt>` is retained 90 days. The data is synthetic.

| Column | Rule | Published as |
|---|---|---|
| `TimeGenerated` | `YYYY-MM-DDTHH:MM:SS`, with an optional fraction of 1 to 7 digits, then `Z` | `time_generated` |
| `eventTimestamp_s` | 1 to 40 characters from digits, `A a P p M m T Z z : . / + -` and space, with no GUID | `event_timestamp` |
| `EntityName_s` | `document-events` | not published |
| `ChildEntityType_s` | `ConsumerGroup` | not published |
| `ChildEntityName_s` | the run ID, then `-c<digit>-r<1 to 9>-consumers` | `consumer_group` |
| `PartitionId_s` | a whole number from 0 to 31, without a leading zero | `partition` |
| `Count_d` | a finite whole number; a negative one is accepted | `count_d` |

`count_d` keeps the log's name, because it is an inference that it holds the lag.

`h02-lag-log-rows.json` holds the rows. `read-receipt.json` records this run, the source run, the query time, the table, the exact query, the row count and `repeated_rows`, the number of rows with the same group, partition and event time as an earlier row. A repeated row is kept.

A missing row is never read as lag 0. A row is never turned into a verdict here.

## Runs and the five questions

The first read is of the smoke, `source_run_id` `c09s-52369573744-1`. The cap is 3 runs ([approval 8166251036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166251036)). The control session of issue 1061 dispatches them and records each in a `## Control action` comment.

- After `query_forbidden`, the next run waits until Hari has added a read role on the workspace.
- After a failure before the `extract` step, or `source_run_unreadable` or `query_failed`, the next run may follow at once, one time in total.
- After any other reason, no run follows without a new decision by Hari.
- When the cap is used up, the gap is recorded with the failure names and goes to Hari, and other work continues.

After the first successful run, the control session posts these answers on issue 1078, each with its rows or counts.

The smoke's figures below come from artifact `c09-commit-smoke-52369573744-1` of [run 52369573744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52369573744). In each of its two trials, partition 0 got 590 messages and partition 16 got 610, with one commit per message. Trial 1's load ran from 20:08:29Z to 20:09:33Z and trial 2's from 20:16:49Z to 20:17:52Z, on 2026-12-28. Trial 1's members sent their last statistics reports at 20:16:11Z (subject) and 20:15:57Z (witness). By an estimate of 2026-12-28 (load end plus messages times the artifact's median cycle time), the two groups had committed everything by about 20:10:46Z and 20:19:04Z.

1. Time. How precise is `event_timestamp`, and how far is it from `time_generated`? Give the largest and smallest difference when both can be read as times.
2. Definition. What does the log give for trial 1's group (`...-c1-r1-consumers`) in rows whose `time_generated` is 20:19:00Z or later? 589 and 609 mean one less than the client's definition. 590 and 610 mean equal. Any other value, or no such row, is recorded as it is, and neither is concluded.
3. Caught up. What does the log give for a group that has committed every message: 0, -1 or something else? Read trial 1's group from 20:12:00Z to 20:16:48Z, and trial 2's group (`...-c1-r2-consumers`) from 20:20:00Z.
4. Coverage. For each group and partition, give the first and last row, and every gap of more than 90 s between two rows. The 90 s is a policy value.
5. After the stop. Did rows for trial 1's group continue after 20:16:12Z, and until when?

## Deadline

The workspace keeps a row for 30 days after it arrives ([`infra/persistent/observability.tf`](../../infra/persistent/observability.tf)). The smoke's rows start to expire on 2027-01-27.

## The client's lag and the comparison

The client's side of the comparison comes from a second read-only workflow, and one offline script compares the two sides. Nothing new runs on Azure Event Hubs for either.

### The extract

The workflow [H02 client lag](../../.github/workflows/h02-client-lag.yml) takes one input, `source_run_id`, and runs on `main` only. The script is [`infra/scripts/phase/h02_client_lag.py`](../../infra/scripts/phase/h02_client_lag.py). The ID must match `^(k04-51993562432-1|h02-[0-9]{1,20}-[1-9][0-9]{0,2})$`. The first form is K04's finished run, a trial of the extract before any environment time is spent. Only phase `C0` is read.

The script takes the run's one unexpired artifact `<h02 or k04>-C0-archive-<run>-<attempt>` and checks its ZIP against GitHub's digest. For each repeat 1 to 5 and each member it takes the one verified raw statistics object from the archive manifest, downloads it and checks its size and SHA-256. A member without exactly one is listed under `missing_members`.

From each report it keeps `time`, and for each active partition of `document-events`: `partition`, `ls_offset`, `hi_offset`, `committed_offset` and `consumer_lag`. librdkafka gives `consumer_lag` as `ls_offset` less `committed_offset`, and -1 when either is unknown or the committed offset is above the end ([librdkafka v2.16.0 `src/rdkafka.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c)). A report that breaks this is refused. No client, broker or host name is published.

The artifact `h02-client-lag-<source run ID>-<run id>-<attempt>` holds `h02-client-lag-rows.json` and `extract-receipt.json`, and is retained 90 days.

On the first failure the script prints `h02_client_lag_failed reason=<reason>` to standard error, exits 1 and writes nothing.

| Reason | When |
|---|---|
| `source_run_invalid` | The ID does not match the pattern. |
| `manifest_unavailable` | No single artifact of that name, or it is expired or cannot be read. |
| `manifest_hash_mismatch` | The ZIP does not have GitHub's digest. |
| `manifest_destination_invalid` | The manifest names another container, or an account host of another form. |
| `member_statistics_missing` | No member has a statistics object. |
| `object_download_failed` | The download fails. |
| `object_hash_mismatch` | The object's size or SHA-256 differs from the manifest. |
| `object_parse_failed` | A line is not a statistics row of the expected form. |
| `statistics_shape_invalid` | A report is not a consumer's, its time falls or is not positive, or a value breaks a rule above. |

### The comparison

```bash
python3 infra/scripts/phase/h02_lag_compare.py --candidate <candidate.json> --client <h02-client-lag-rows.json> \
  --log <h02-lag-log-rows.json> --out <file>
```

`candidate.json` is the `C0` candidate of the H02 run. The three files must name the same run. A log row's consumer group must be `<run ID>-c0-r<1 to 5>-consumers`, and its event time must look like `12/28/2026 8:10:08.012 PM +00:00`. Two rows with the same group, partition and event time count once when their counts are equal. Only partitions 0 and 16 are compared. Rows of other partitions are counted as `other_partition_rows`. Only repeats whose consumer status is `complete_valid` are judged.

The client's lag is the end offset less the committed offset. The log's is defined as the last sequence number less the committed offset, so it is expected to be 1 less, and 0 at the least. Both offsets only rise. So the client reports just before and just after a log row's event time give the smallest and largest lag that was possible. The lower report is the newest that is at least 2 s before the time, and the upper one the oldest at least 1 s after it. Both must be from one member, and no report between them may lack the partition.

A row is a **stopped** row when its event time is later than the end of the repeat's offset read. Every other row of the repeat's group is a **live** row.

| Live class | When |
|---|---|
| `not_compared` | `no_bracket`: no bracket at the event time or 60 s earlier. `offset_unknown`: an offset in those reports is negative. |
| `caught_up` | End less committed is below 2 at both reports of the bracket. The count is recorded and not judged. |
| `at_event_time` | The count is in the range that the bracket at the event time gives. |
| `within_minute` | It is only in the range of the bracket that starts 60 s earlier. |
| `disagrees` | It is in neither. |

A stopped row uses the reports of a later repeat, starting 60 s before its time, and the committed offset that the verifier read.

| Stopped class | When |
|---|---|
| `not_compared` | `no_bracket`: no later repeat's reports surround the row. Repeat 5 has no later repeat. `offset_unknown`: an end offset in those reports, or the verifier's offset, is negative. |
| `equal`, `different` | The end offset is the same in both reports and at least 2 above the committed offset. The expected count is end less committed less 1. |
| `moving` | Any other row. It is recorded with its possible range and is not judged. |

The output also counts `narrow` rows (a range at most 8 wide) and `while_growing` rows (the client's lag rose between the two reports). The 1 s guard, the 60 s, the width of 8 and the limit of 2 are policy values. No decision rule is applied here; a verdict is a separate step.

On the first failure it prints `h02_lag_compare_failed reason=<reason>`, exits 1 and writes nothing: `input_unreadable`, `input_shape_invalid`, `run_mismatch`, `event_time_invalid` or `log_rows_conflict`.
