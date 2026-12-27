# K03 producer subject

The producer subject is the producer whose memory K03 studies while its delivery to Event Hubs is stalled.
It runs in one pod beside a publisher container, which uploads the subject's journal after the subject ends, even when the kernel killed it for memory.
This page lists the pod's settings and the three formats it leaves behind: the journal, the manifest and the receipt.

A journal is a file with one JSON record for each thing the producer did.
The design is [ADR-024](../adr/ADR-024.md).
The code is `src/Parchwell.LoadGen/ProducerSubject/`.
The chart Job is described in [chart-contract.md](chart-contract.md), "Producer subject Job".
Nothing here is a measured result.

## Arguments

| Argument | What it does |
|---|---|
| `--k03-producer` | Runs the producer. |
| `--k03-publisher` | Runs the publisher. |
| `--validate-k03-producer-subject-configuration` | Checks the settings, prints `{"k03_producer_subject_configuration_valid":true}` and starts nothing. |

Neither container registers the Azure Monitor exporter or native monitoring.
Both would add memory and network traffic to the container under test.

## Settings

Every setting is an environment variable with the prefix `ProducerSubject__`.
Every name in the first table is required.
The two names in the second table are required for `K03-heap-limit` and refused for `K03-producer`.
A missing, unknown or unaccepted value stops the start with `k03_producer_subject_configuration_invalid:<name>`.
A variable with another worker's prefix stops it the same way.

| Name | Accepted value |
|---|---|
| `Role` | `producer` or `publisher`, matching the argument |
| `RunId` | 1 to 29 lowercase letters, digits and inner hyphens |
| `Phase`, `ConfigurationId` | `C0` or `C1`, both the same |
| `RepeatNumber`, `MemoryLimitMib` | a positive integer |
| `JobName`, `PodName`, `NamespaceName` | a DNS label |
| `PodUid` | not blank |
| `SourceCommit` | 40 lowercase hexadecimal digits |
| `ScenarioId` | `K03-producer` or `K03-heap-limit` |
| `Topic` | `k03-producer` |
| `BlobEndpoint` | an `https` account URL with no path, user, query or fragment |
| `BlobContainer` | `ledger` |
| `StallMode` | `after_warmup` or `from_start` |
| `PayloadBytes`, `RatePerSecond`, `WindowSeconds` | `65536`, `200`, `120` |
| `WarmupCapSeconds`, `WindowDelaySeconds` | `45`, `150` |
| `MemoryIntervalMs`, `PartitionCount` | `1000`, `32` |
| `MaxJournalBytes`, `MaxRecordBytes` | `67108864`, `262144` |
| `ProcessLifetimeSeconds` | `600` for the producer, `840` for the publisher |

`K03-heap-limit` is the harness name of the test of whether a lowered .NET heap limit keeps the producer from being killed for memory: the [cluster trial](k03-heap-cluster-trial.md) and the [scenario run](k03-producer-run.md).
It is not a new inventory item.

| Name, for `K03-heap-limit` only | Accepted value |
|---|---|
| `QueueLimitKbytes` | a decimal integer from 65536 to 1048576 |
| `PayloadMode` | `new_per_message` |

`QueueLimitKbytes` sets the client setting `queue.buffering.max.kbytes`; every other client setting stays the baseline's.
The .NET runtime reads `DOTNET_GCHeapHardLimitPercent` itself, and the registration record shows it in `gc_environment`.

`MemoryLimitMib` is recorded beside the limit the producer reads from its cgroup.
The worker does not enforce it.

The output directory is always `/work/producer-subject`.
It is not a setting, so no environment value can move it.

## Producer

A stall mode says when delivery is cut off relative to the start of the load.
With `after_warmup` the producer first sends one warm-up message to partition 0.
The load window starts 150 s after that message is delivered.
If it is not delivered within 45 s of the process start, or its delivery fails, the producer records `warmup_failed` and exits.
With `from_start` there is no warm-up and the window starts at once.

In the window the producer calls `Produce` every 5 ms for 120 s, whatever earlier calls returned.
Message `i` goes to partition `i` modulo 32.
Every message carries the same 65536 synthetic bytes, with no key and no headers.
`K03-producer` reuses one array for every message.
`K03-heap-limit` gives each message, the warm-up included, an array of its own, allocated before that message's `prepared` record.
At the end the producer is disposed without a flush.

| Exit code | Meaning |
|---|---|
| 0 | The window ran and `producer_end` was written. |
| 3 | The warm-up failed. |
| 70 | A managed out-of-memory error was recorded. |
| 1 | Anything else, including the process lifetime limit. |

## Journal

The file is `/work/producer-subject/journal.jsonl`: UTF-8, one JSON object for each line.
Every record starts with `schema_version` 1, `kind`, `writer`, `sequence` and `written_utc` (`yyyy-MM-ddTHH:mm:ss.fffffffZ`).

A writer is one thread.
Each writer numbers its own records from 1 in steps of 1.

| `writer` | Its record kinds |
|---|---|
| `main` | `registration`, `prepared`, `accepted`, `synchronous_rejection`, `window_start`, `window_end`, `warmup_failed`, `producer_end` |
| `delivery` | `terminal` |
| `sampler` | `memory`, `statistics`, `client_error` |
| `oom` | `managed_out_of_memory`, at most once |

A record is formed before the lock is taken, so records of different writers can be slightly out of time order.
A kill can lose a writer's last record.
It leaves no gap in that writer's numbers.

| `kind` | Further keys, in order |
|---|---|
| `registration` | `run_id`, `scenario_id`, `configuration_id`, `phase`, `repeat`, `job_name`, `pod_name`, `pod_uid`, `instance_id`, `source_commit`, `topic`, `stall_mode`, `configured_memory_limit_mib`, `cgroup_v2`, `memory_max`, `cpu_max`, `server_gc`, `gc_total_available_memory_bytes`, `managed_version`, `native_version`, `gc_environment`, `effective_settings` |
| `prepared` | `index`, `partition` |
| `accepted` | `index` |
| `synchronous_rejection` | `index`, `error_code` |
| `terminal` | `index`, `error_code`, `persistence_status` |
| `memory` | `memory_current`, `memory_peak`, `memory_stat_anon`, `memory_stat_file`, `gc_heap_size_bytes`, `gc_committed_bytes`, `gc_total_memory_bytes`, `gc_gen0_collections`, `gc_gen1_collections`, `gc_gen2_collections`, `msg_cnt`, `msg_size`, `statistics_age_ms` |
| `statistics` | `report` |
| `client_error` | `error_code`, `is_fatal` |
| `window_start`, `window_end`, `warmup_failed`, `producer_end`, `managed_out_of_memory` | none |

- The warm-up message has `index` -1.
- `error_code` is the `ErrorCode` name, for example `Local_QueueFull` or `NoError`.
- `managed_version` is the version of the Confluent.Kafka assembly, and `native_version` is the version of librdkafka, the native client it loads.
- `gc_environment` holds the `DOTNET_GC*` and `DOTNET_gc*` variables.
- `effective_settings` holds the Kafka client settings without any `sasl.` key.
- Every `memory` value is an integer, or null when it cannot be read.
- `gc_heap_size_bytes` and `gc_committed_bytes` come from `GC.GetGCMemoryInfo()`. They describe the last garbage collection, and [both are 0 before the first one](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo?view=net-10.0#remarks).
- `gc_gen0_collections`, `gc_gen1_collections` and `gc_gen2_collections` are the `GC.CollectionCount` of each generation since the process started. When all three are 0, read the two values above as "no reading", not as an empty heap.
- `gc_total_memory_bytes` is `GC.GetTotalMemory(false)`, the managed heap's size without fragmentation. It does not wait for a collection.
- `msg_cnt` and `msg_size` come from the latest librdkafka statistics report. The baseline reports every 15 s, and `statistics_age_ms` says how old the report is.
- The exact queue depth comes from the `accepted` and `terminal` records.
- `memory_stat_anon` and `memory_stat_file` separate the queue from the journal file's page cache, which `memory_current` also counts.

The producer exits with code 1 when a record would exceed `MaxRecordBytes`, or would take the file past `MaxJournalBytes`.

## Publisher

All blobs go to container `ledger` under `<run_id>/<phase>/r<repeat>/producer-subject/<pod_name>/`.
Each is created once and never overwritten.
The publisher works in this order.

1. It uploads `registration.json`.
2. It reads `oom_kill_before`, its own cgroup's `memory.events` `oom_kill` count.
3. It looks every 250 ms, for at most 120 s, for the process whose first argument is `/app/Parchwell.LoadGen`.
4. It waits until that process is gone, is a zombie, or its ID has another start time.
5. It reads `oom_kill_after`, then the journal.
6. It uploads `journal.jsonl`, then `manifest.json`.
7. It uploads `completion.json` last and exits 0.

Any failure exits 1 with no `completion.json`.

### Identity keys

All three JSON objects start with these keys, in this order: `schema_version` 1, `run_id`, `scenario_id`, `configuration_id`, `phase`, `repeat`, `job_name`, `pod_name`, `pod_uid`, `source_commit`.
`registration.json` adds `role`, which is `publisher`.

### Manifest

`manifest.json` adds these keys, in this order.

| Key | Value |
|---|---|
| `producer_process` | `ended`, or `not_observed` when no producer appeared within 120 s |
| `journal_status` | `published`, `missing`, or `too_large` (over 67108864 bytes) |
| `journal_bytes` | the file's length, or null when missing |
| `journal_sha256` | the published journal's SHA-256, or null |
| `oom_kill_before`, `oom_kill_after` | the publisher's cgroup counts, or null |

No `journal.jsonl` is uploaded unless `journal_status` is `published`.

### Receipt

`completion.json` adds `manifest_sha256`, the SHA-256 of `manifest.json`.
A reader that finds no receipt treats the publication as incomplete.

## Local rehearsal

A rehearsal runs these roles as local processes against a local broker, through the test class `LoadGenRehearsalHost`.
It never reaches Azure and its result is never evidence.
It replaces the token, the broker address and certificate, the Blob store, the two directories and the process search.

| Variable | Needed by | Holds |
|---|---|---|
| `PARCHWELL_REHEARSAL_STORE` | both | the file store's directory |
| `PARCHWELL_REHEARSAL_OUTPUT_ROOT` | both | the directory used in place of `/work/producer-subject` |
| `PARCHWELL_REHEARSAL_CGROUP` | both | the directory used in place of `/sys/fs/cgroup` |
| `PARCHWELL_REHEARSAL_BOOTSTRAP`, `PARCHWELL_REHEARSAL_CA` | producer | the local broker and its certificate file |
| `PARCHWELL_REHEARSAL_PRODUCER_PID_FILE` | publisher | a file with the producer's process ID |

A missing variable ends the host with a non-zero exit code.
