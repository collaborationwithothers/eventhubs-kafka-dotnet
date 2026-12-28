using System.Globalization;
using System.Text;
using System.Text.Json;
using Confluent.Kafka;

namespace Parchwell.Enrichment.ConsumerProcessing;

/// <summary>The six values K02's registration marker adds, read once before the consumer is built (ADR-022 Amendment 3, "Resource rows").</summary>
internal sealed record RuntimeFacts(bool CgroupV2, string? CpuMax, string? MemoryMax, int ProcessorCount, int ThreadPoolMinWorkerThreads, int ThreadPoolMaxWorkerThreads);

/// <summary>The five values K03's registration marker adds, read once before the consumer is built (plan k03-memory-smoke 3A.5).</summary>
internal sealed record MemoryRuntimeFacts(bool CgroupV2, string? CpuMax, string? MemoryMax, bool ServerGc, long GcTotalAvailableMemoryBytes);

/// <summary>The six values K04's registration marker adds, read once before the consumer is built (plan k04-dns-smoke 3A.5).</summary>
internal sealed record ResolverFacts(bool CgroupV2, string? CpuMax, string? MemoryMax, int? ResolvNdots, int? ResolvSearchCount, int? ResolvNameserverCount);

internal static class ConsumerRecordCodec
{
    private static readonly UTF8Encoding StrictUtf8 = new(false, true);

    private const int MaximumReasonLength = 1024;
    private const int MaximumRebalanceReasonLength = 256;

    public static byte[] Registration(ConsumerProcessingOptions options, ConsumerProcessingPlan plan,
        ConsumerConfig configuration, DateTimeOffset registered, RuntimeFacts? runtime = null, MemoryRuntimeFacts? memory = null,
        ResolverFacts? resolver = null)
    {
        var effectiveSettings = new SortedDictionary<string, string>(configuration.ToDictionary(
            pair => pair.Key, pair => pair.Value, StringComparer.Ordinal), StringComparer.Ordinal);
        // OrderedDictionary documents that enumeration follows insertion order, which is the key order. shutdown_mode
        // is absent unless a mode is set, so registrations of plans without a stop stay byte-identical.
        var registration = new OrderedDictionary<string, object?>
        {
            ["schema_version"] = 1, ["kind"] = "consumer_registration", ["run_id"] = options.RunId,
            ["scenario_id"] = options.ScenarioId, ["configuration_id"] = plan.ConfigurationId, ["phase"] = options.Phase,
            ["repeat_number"] = options.RepeatNumber, ["role"] = options.Role, ["instance_id"] = options.PodName,
            ["job_name"] = options.JobName, ["pod_name"] = options.PodName, ["pod_uid"] = options.PodUid,
            ["node_name"] = options.NodeName, ["source_commit"] = options.SourceCommit, ["group_id"] = options.GroupId
        };
        if (plan.ShutdownMode is not null) registration["shutdown_mode"] = plan.ShutdownMode;
        // K02 only (ADR-022 Amendment 3, "Resource rows"): what the member read from its own cgroup and runtime before it built its consumer.
        if (runtime is not null)
        {
            registration["cgroup_v2"] = runtime.CgroupV2;
            registration["cpu_max"] = runtime.CpuMax;
            registration["memory_max"] = runtime.MemoryMax;
            registration["processor_count"] = runtime.ProcessorCount;
            registration["thread_pool_min_worker_threads"] = runtime.ThreadPoolMinWorkerThreads;
            registration["thread_pool_max_worker_threads"] = runtime.ThreadPoolMaxWorkerThreads;
        }
        // K03 only (plan k03-memory-smoke 3A.5): what the member read from its own cgroup and garbage collector before it built its consumer.
        if (memory is not null)
        {
            registration["cgroup_v2"] = memory.CgroupV2;
            registration["cpu_max"] = memory.CpuMax;
            registration["memory_max"] = memory.MemoryMax;
            registration["server_gc"] = memory.ServerGc;
            registration["gc_total_available_memory_bytes"] = memory.GcTotalAvailableMemoryBytes;
        }
        // K04 only (plan k04-dns-smoke 3A.5): the cgroup limits and the three counts from resolv.conf.
        if (resolver is not null)
        {
            registration["cgroup_v2"] = resolver.CgroupV2;
            registration["cpu_max"] = resolver.CpuMax;
            registration["memory_max"] = resolver.MemoryMax;
            registration["resolv_ndots"] = resolver.ResolvNdots;
            registration["resolv_search_count"] = resolver.ResolvSearchCount;
            registration["resolv_nameserver_count"] = resolver.ResolvNameserverCount;
        }
        registration["effective_settings"] = effectiveSettings;
        registration["registered_utc"] = Time(registered);
        return Json(registration);
    }

    public static byte[] StopReceipt(ConsumerProcessingOptions options, ConsumerProcessingPlan plan, long rows,
        long messagesProcessed, DateTimeOffset stopObserved, DateTimeOffset shutdownStarted, DateTimeOffset shutdownEnded,
        string shutdownOutcome, DateTimeOffset written) => Json(new
        {
            schema_version = 1, kind = "consumer_stop_receipt", run_id = options.RunId,
            scenario_id = options.ScenarioId, configuration_id = plan.ConfigurationId, phase = options.Phase,
            repeat_number = options.RepeatNumber, role = options.Role, instance_id = options.PodName,
            job_name = options.JobName, pod_uid = options.PodUid, source_commit = options.SourceCommit,
            rows, record_blobs = (rows + 39999) / 40000, messages_processed = messagesProcessed,
            stop_observed_utc = Time(stopObserved), shutdown_mode = plan.ShutdownMode,
            shutdown_started_utc = Time(shutdownStarted), shutdown_ended_utc = Time(shutdownEnded),
            shutdown_outcome = shutdownOutcome, receipt_written_utc = Time(written)
        });

    // The receipt of a fenced subject instance: the completion receipt's keys with its own kind and without closed_utc, then the first fatal row's error and the write time (ADR-022 Amendment 2, "Fenced ending").
    public static byte[] FencedReceipt(ConsumerProcessingOptions options, ConsumerProcessingPlan plan, long rows,
        long messagesProcessed, Error error, DateTimeOffset fatal, DateTimeOffset written) => Json(new
        {
            schema_version = 1, kind = "consumer_fenced_receipt", run_id = options.RunId,
            scenario_id = options.ScenarioId, configuration_id = plan.ConfigurationId, phase = options.Phase,
            repeat_number = options.RepeatNumber, role = options.Role, instance_id = options.PodName,
            job_name = options.JobName, pod_uid = options.PodUid, source_commit = options.SourceCommit,
            rows, record_blobs = (rows + 39999) / 40000, messages_processed = messagesProcessed,
            error_code = (int)error.Code, error_reason = CutReason(error.Reason), fatal_utc = Time(fatal), receipt_written_utc = Time(written)
        });

    // One read of the member's cgroup cpu.stat, at the time of that read (ADR-022 Amendment 3, "Resource rows").
    public static byte[] Resource(string instanceId, long rowSequence, CgroupCpuStat stat, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "resource", instance_id = instanceId, row_sequence = rowSequence,
        usage_usec = stat.UsageUsec, nr_periods = stat.NrPeriods, nr_throttled = stat.NrThrottled, throttled_usec = stat.ThrottledUsec,
        event_utc = Time(time)
    });

    // One read of the member's cgroup memory files and of the garbage collector, at the time of those reads (plan k03-memory-smoke 3A.5).
    public static byte[] MemoryResource(string instanceId, long rowSequence, CgroupMemoryStat stat, GcMemoryFigures gc, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "resource", instance_id = instanceId, row_sequence = rowSequence,
        memory_current = stat.Current, memory_peak = stat.Peak, memory_events_max = stat.EventsMax, memory_events_oom = stat.EventsOom,
        memory_events_oom_kill = stat.EventsOomKill, gc_total_memory_bytes = gc.TotalMemory, gc_heap_size_bytes = gc.HeapSizeBytes,
        gc_committed_bytes = gc.TotalCommittedBytes, event_utc = Time(time)
    });

    // A message that a zombie member consumed and did not process (ADR-022 Amendment 2, "Zombie").
    public static byte[] ZombieConsumed(string instanceId, long rowSequence, ConsumeResult<byte[], byte[]> message, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "zombie_consumed", instance_id = instanceId, row_sequence = rowSequence,
        partition = message.Partition.Value, offset = message.Offset.Value, event_utc = Time(time)
    });

    public static byte[] StopObserved(string instanceId, long rowSequence, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "stop_observed", instance_id = instanceId, row_sequence = rowSequence, event_utc = Time(time)
    });

    public static byte[] ConsumerError(string instanceId, long rowSequence, string source, Error error, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "consumer_error", instance_id = instanceId, row_sequence = rowSequence, source,
        error_code = (int)error.Code, is_fatal = error.IsFatal, reason = CutReason(error.Reason), event_utc = Time(time)
    });

    // One librdkafka statistics callback of a K02 member: the seven consumer group fields of its cgrp object, each null when the object or the field is absent or has another type (plan k02-run of issue 922, 3A.3).
    // Never throws for the callback's text: text that is not a JSON object gives seven nulls.
    public static byte[] Statistics(string instanceId, long rowSequence, string raw, DateTimeOffset time)
    {
        JsonElement cgrp = default;
        bool hasCgrp = false;
        try
        {
            using JsonDocument document = JsonDocument.Parse(raw);
            if (document.RootElement.ValueKind == JsonValueKind.Object && document.RootElement.TryGetProperty("cgrp", out JsonElement found) && found.ValueKind == JsonValueKind.Object)
            {
                cgrp = found.Clone();
                hasCgrp = true;
            }
        }
        catch (Exception exception) when (exception is JsonException or ArgumentException or InvalidOperationException) { }
        string? Text(string name)
        {
            if (!hasCgrp || !cgrp.TryGetProperty(name, out JsonElement value) || value.ValueKind != JsonValueKind.String) return null;
            // A JSON string holding a lone UTF-16 surrogate escape cannot be read as text; its field is null.
            try { return value.GetString(); }
            catch (InvalidOperationException) { return null; }
        }
        long? Integer(string name) => hasCgrp && cgrp.TryGetProperty(name, out JsonElement value) && value.ValueKind == JsonValueKind.Number && value.TryGetInt64(out long number) ? number : null;
        string? reason = Text("rebalance_reason");
        return Line(new
        {
            schema_version = 1, kind = "statistics", instance_id = instanceId, row_sequence = rowSequence,
            cgrp_state = Text("state"), cgrp_join_state = Text("join_state"), cgrp_stateage_ms = Integer("stateage"),
            cgrp_rebalance_cnt = Integer("rebalance_cnt"), cgrp_rebalance_age_ms = Integer("rebalance_age"),
            cgrp_rebalance_reason = reason is null ? null : CutReason(reason, MaximumRebalanceReasonLength),
            cgrp_assignment_size = Integer("assignment_size"), event_utc = Time(time)
        });
    }

    // One librdkafka statistics callback of a K04 member: one item per broker handle, ordered by source then node_id, without the broker's name, which can hold the namespace host (plan k04-dns-smoke 3A.5).
    // Handles with source "internal" are left out. A missing or mistyped field is null, and text that is not a JSON object gives an empty list.
    public static byte[] Connections(string instanceId, long rowSequence, string raw, DateTimeOffset time)
    {
        var brokers = new List<BrokerConnection>();
        try
        {
            using JsonDocument document = JsonDocument.Parse(raw);
            if (document.RootElement.ValueKind == JsonValueKind.Object && document.RootElement.TryGetProperty("brokers", out JsonElement found) && found.ValueKind == JsonValueKind.Object)
            {
                foreach (JsonProperty entry in found.EnumerateObject())
                {
                    JsonElement broker = entry.Value;
                    if (broker.ValueKind != JsonValueKind.Object) continue;
                    string? source = Text(broker, "source");
                    if (source == "internal") continue;
                    brokers.Add(new BrokerConnection(source, Integer(broker, "nodeid"), Text(broker, "state"), Integer(broker, "connects"),
                        Integer(broker, "disconnects"), Integer(broker, "txidle"), Integer(broker, "rxidle")));
                }
            }
        }
        catch (Exception exception) when (exception is JsonException or ArgumentException or InvalidOperationException) { brokers.Clear(); }
        return Line(new
        {
            schema_version = 1, kind = "connections", instance_id = instanceId, row_sequence = rowSequence,
            brokers = brokers.OrderBy(broker => broker.source, StringComparer.Ordinal).ThenBy(broker => broker.node_id).ToArray(),
            event_utc = Time(time)
        });

        static string? Text(JsonElement broker, string name)
        {
            if (!broker.TryGetProperty(name, out JsonElement value) || value.ValueKind != JsonValueKind.String) return null;
            // A JSON string holding a lone UTF-16 surrogate escape cannot be read as text; its field is null.
            try { return value.GetString(); }
            catch (InvalidOperationException) { return null; }
        }
        static long? Integer(JsonElement broker, string name) =>
            broker.TryGetProperty(name, out JsonElement value) && value.ValueKind == JsonValueKind.Number && value.TryGetInt64(out long number) ? number : null;
    }

    private sealed record BrokerConnection(string? source, long? node_id, string? state, long? connects, long? disconnects, long? txidle_us, long? rxidle_us);

    // One end of a K04 pause (plan k04-dns-smoke 3A.4).
    public static byte[] Pause(string instanceId, long rowSequence, string eventName, int pauseNumber, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "pause", instance_id = instanceId, row_sequence = rowSequence,
        @event = eventName, pause_number = pauseNumber, event_utc = Time(time)
    });

    // The K04 member's window has elapsed; it then waits for one more statistics report (plan k04-run 3A.4).
    public static byte[] WindowEnded(string instanceId, long rowSequence, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "window_ended", instance_id = instanceId, row_sequence = rowSequence, event_utc = Time(time)
    });

    // Keeps the row inside the line limit. A cut that falls inside a surrogate pair leaves a lone surrogate,
    // which the JSON serializer writes as U+FFFD, so the row stays valid and the reason keeps the maximum number of UTF-16 units (1024 for an error reason, 256 for a rebalance reason).
    private static string CutReason(string? reason, int maximum = MaximumReasonLength) =>
        reason is null ? string.Empty : reason.Length <= maximum ? reason : reason[..maximum];

    public static byte[] Completion(ConsumerProcessingOptions options, ConsumerProcessingPlan plan,
        long rows, long messagesProcessed, DateTimeOffset closed) => Json(new
        {
            schema_version = 1, kind = "consumer_completion", run_id = options.RunId,
            scenario_id = options.ScenarioId, configuration_id = plan.ConfigurationId, phase = options.Phase,
            repeat_number = options.RepeatNumber, role = options.Role, instance_id = options.PodName,
            job_name = options.JobName, pod_uid = options.PodUid, source_commit = options.SourceCommit,
            rows, record_blobs = (rows + 39999) / 40000, messages_processed = messagesProcessed, closed_utc = Time(closed)
        });

    public static byte[] Processed(string instanceId, long rowSequence, ConsumeResult<byte[], byte[]> message,
        bool slow, DateTimeOffset started, DateTimeOffset ended)
    {
        string? sequence = Header(message.Message.Headers, "sequence");
        long? number = long.TryParse(sequence, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out long value) ? value : null;
        return Line(new
        {
            schema_version = 1, kind = "processed", instance_id = instanceId, row_sequence = rowSequence,
            topic = message.Topic, partition = message.Partition.Value, offset = message.Offset.Value,
            producer_instance_id = Header(message.Message.Headers, "instance-id"),
            attempt_id = Header(message.Message.Headers, "attempt-id"), key = Decode(message.Message.Key),
            sequence = number, slow, processing_started_utc = Time(started), processing_ended_utc = Time(ended)
        });
    }

    public static byte[] PartitionEvent(string instanceId, long rowSequence, string eventName,
        IEnumerable<int> partitions, DateTimeOffset time) => Line(new
        {
            schema_version = 1, kind = "partition_event", instance_id = instanceId, row_sequence = rowSequence,
            @event = eventName, partitions = partitions.Distinct().Order().ToArray(), event_utc = Time(time)
        });

    public static byte[] Commit(string instanceId, long rowSequence, CommittedOffsets committed, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "commit", instance_id = instanceId, row_sequence = rowSequence,
        source = "callback", outcome = "callback", error_code = (int)committed.Error.Code,
        error_reason = committed.Error.Code == ErrorCode.NoError ? null : committed.Error.Reason,
        submitted = (object?)null,
        offsets = committed.Offsets.OrderBy(entry => entry.Topic, StringComparer.Ordinal).ThenBy(entry => entry.Partition.Value)
            .Select(entry => new { topic = entry.Topic, partition = entry.Partition.Value, offset = entry.Offset.Value, error_code = (int)entry.Error.Code }).ToArray(),
        event_utc = Time(time)
    });

    // One Commit(ConsumeResult) call of a C09 member (ADR-022 Amendment 4, "Explicit commit" and "Failed commit"). Without a failure the submitted entry is
    // reported back with error code 0; a TopicPartitionOffsetException gives its own results; any other KafkaException gives the request's error and no offsets.
    public static byte[] ExplicitCommit(string instanceId, long rowSequence, TopicPartitionOffset submitted, KafkaException? failure,
        DateTimeOffset started, DateTimeOffset ended, DateTimeOffset time)
    {
        TopicPartitionOffsetException? partition = failure as TopicPartitionOffsetException;
        Error? request = partition is null ? failure?.Error : null;
        IEnumerable<(string Topic, int Partition, long Offset, int ErrorCode)> offsets =
            partition is not null ? partition.Results.Select(result => (result.Topic, result.Partition.Value, result.Offset.Value, (int)result.Error.Code))
            : request is not null ? []
            : [(submitted.Topic, submitted.Partition.Value, submitted.Offset.Value, (int)ErrorCode.NoError)];
        return Line(new
        {
            schema_version = 1, kind = "commit", instance_id = instanceId, row_sequence = rowSequence,
            source = "explicit", outcome = partition is not null ? "partition_exception" : request is not null ? "request_exception" : "returned",
            error_code = request is null ? 0 : (int)request.Code, error_reason = request is null ? null : CutReason(request.Reason),
            submitted = new { topic = submitted.Topic, partition = submitted.Partition.Value, offset = submitted.Offset.Value },
            offsets = offsets.OrderBy(entry => entry.Topic, StringComparer.Ordinal).ThenBy(entry => entry.Partition)
                .Select(entry => new { topic = entry.Topic, partition = entry.Partition, offset = entry.Offset, error_code = entry.ErrorCode }).ToArray(),
            commit_started_utc = Time(started), commit_ended_utc = Time(ended), event_utc = Time(time)
        });
    }

    // One librdkafka statistics callback of a C09 member (ADR-022 Amendment 4, "Commit-statistics rows"): the report's time and, from the GroupCoordinator broker entry,
    // the OffsetCommit request count and the throttle time. Without that entry the last three are null. The row never holds a broker or host name.
    public static byte[] CommitStatistics(string instanceId, long rowSequence, string raw, DateTimeOffset time)
    {
        long? reportTime = null, requests = null, throttleMax = null, throttleCount = null;
        try
        {
            using JsonDocument document = JsonDocument.Parse(raw);
            if (document.RootElement.ValueKind == JsonValueKind.Object)
            {
                reportTime = Integer(document.RootElement, "time");
                if (document.RootElement.TryGetProperty("brokers", out JsonElement brokers) && brokers.ValueKind == JsonValueKind.Object)
                {
                    JsonElement coordinator = brokers.EnumerateObject().Select(entry => entry.Value)
                        .FirstOrDefault(broker => broker.ValueKind == JsonValueKind.Object && broker.TryGetProperty("name", out JsonElement name) &&
                            name.ValueKind == JsonValueKind.String && name.ValueEquals("GroupCoordinator"));
                    if (coordinator.ValueKind == JsonValueKind.Object)
                    {
                        if (coordinator.TryGetProperty("req", out JsonElement req) && req.ValueKind == JsonValueKind.Object) requests = Integer(req, "OffsetCommit");
                        if (coordinator.TryGetProperty("throttle", out JsonElement throttle) && throttle.ValueKind == JsonValueKind.Object)
                        {
                            throttleMax = Integer(throttle, "max");
                            throttleCount = Integer(throttle, "cnt");
                        }
                    }
                }
            }
        }
        catch (Exception exception) when (exception is JsonException or ArgumentException or InvalidOperationException)
        {
            reportTime = requests = throttleMax = throttleCount = null;
        }
        return Line(new
        {
            schema_version = 1, kind = "commit_statistics", instance_id = instanceId, row_sequence = rowSequence,
            report_time = reportTime, offset_commit_requests = requests, throttle_max_ms = throttleMax, throttle_count = throttleCount, event_utc = Time(time)
        });

        static long? Integer(JsonElement parent, string name) =>
            parent.TryGetProperty(name, out JsonElement value) && value.ValueKind == JsonValueKind.Number && value.TryGetInt64(out long number) ? number : null;
    }

    public static byte[] KillIntent(string instanceId, long rowSequence, int partition, long offset, DateTimeOffset time) => Line(new
    {
        schema_version = 1, kind = "kill_intent", instance_id = instanceId, row_sequence = rowSequence,
        partition, offset, event_utc = Time(time)
    });

    private static string Time(DateTimeOffset value) => value.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'", CultureInfo.InvariantCulture);

    private static byte[] Json<T>(T value)
    {
        byte[] json = JsonSerializer.SerializeToUtf8Bytes(value);
        if (json.Length > 65536) throw new InvalidOperationException("consumer_record_append_failed");
        return json;
    }

    private static byte[] Line<T>(T value)
    {
        byte[] json = Json(value);
        if (json.Length >= 65536) throw new InvalidOperationException("consumer_record_append_failed");
        byte[] line = new byte[json.Length + 1];
        json.CopyTo(line, 0);
        line[^1] = (byte)'\n';
        return line;
    }

    private static string? Header(Headers? headers, string name)
    {
        if (headers is null) return null;
        IHeader[] matching = headers.Where(header => StringComparer.Ordinal.Equals(header.Key, name)).ToArray();
        return matching.Length == 1 ? Decode(matching[0].GetValueBytes()) : null;
    }

    private static string? Decode(byte[]? bytes)
    {
        if (bytes is null) return null;
        try { return StrictUtf8.GetString(bytes); }
        catch (DecoderFallbackException) { return null; }
    }
}
