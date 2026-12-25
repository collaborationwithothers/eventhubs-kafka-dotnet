using System.Collections;
using System.Collections.Concurrent;
using System.Runtime;
using System.Text.Json;
using Confluent.Kafka;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>The load and timing of one producer window.</summary>
/// <remarks>Production takes these from <see cref="ProducerSubjectOptions"/>; tests use short ones.</remarks>
internal sealed record ProducerSubjectLoad(int PayloadBytes, int RatePerSecond, TimeSpan Window, TimeSpan WarmupCap,
    TimeSpan WindowDelay, TimeSpan MemoryInterval, int PartitionCount)
{
    internal int MessageCount => checked((int)(Window.Ticks * RatePerSecond / TimeSpan.TicksPerSecond));

    internal static ProducerSubjectLoad From(ProducerSubjectOptions options) => new(options.PayloadBytes, options.RatePerSecond,
        TimeSpan.FromSeconds(options.WindowSeconds), TimeSpan.FromSeconds(options.WarmupCapSeconds),
        TimeSpan.FromSeconds(options.WindowDelaySeconds), TimeSpan.FromMilliseconds(options.MemoryIntervalMs), options.PartitionCount);
}

/// <summary>
/// Holds what the Kafka client reports on its own thread until the sampler thread journals it. The callbacks never
/// wait and never write.
/// </summary>
internal sealed class ProducerSubjectCallbacks(TimeProvider clock)
{
    private const int StatisticsCapacity = 64;
    private const int ErrorCapacity = 1024;

    internal ConcurrentQueue<(string Report, long Received)> Statistics { get; } = new();
    internal ConcurrentQueue<(ErrorCode Code, bool Fatal)> Errors { get; } = new();

    // A full queue drops the item: these records describe the run and decide no ending.
    internal void OnStatistics(string report)
    {
        if (Statistics.Count < StatisticsCapacity) Statistics.Enqueue((report, clock.GetTimestamp()));
    }

    internal void OnError(Error error)
    {
        if (Errors.Count < ErrorCapacity) Errors.Enqueue((error.Code, error.IsFatal));
    }
}

/// <summary>
/// The producer container's work: register, optionally warm up, then call <c>Produce</c> on a fixed schedule whatever
/// earlier calls returned, journalling every step (docs/adr/ADR-024.md, "Producer" and "Journal").
/// </summary>
/// <remarks>
/// Three threads write the journal: the calling thread produces (writer <c>main</c>), one drains delivery reports
/// (<c>delivery</c>) and one samples memory and drains the client's statistics and errors (<c>sampler</c>).
/// </remarks>
internal sealed class ProducerSubjectRun(ProducerSubjectOptions options, ProducerSubjectLoad load, ProducerSubjectJournal journal,
    ProducerSubjectCgroup cgroup, TimeProvider clock, Action<TimeSpan> sleep, Func<byte[], byte[]>? copyPayload = null)
{
    internal const int CompletedExitCode = 0;
    internal const int WarmupFailedExitCode = 3;
    private const long WarmupIndex = -1;
    private static readonly TimeSpan SamplerSlice = TimeSpan.FromMilliseconds(50);

    private readonly ProducerSubjectCallbacks callbacks = new(clock);
    private BlockingCollection<(long Index, ErrorCode Code, PersistenceStatus Status)> deliveries = null!;
    private volatile Exception? writerFault;
    private Tuple<ErrorCode, long>? warmupResult;
    private (long Received, long? Count, long? Size)? latestStatistics;

    /// <summary>Runs the producer to its end and returns the process exit code.</summary>
    /// <param name="createProducer">Builds the Kafka client with these callbacks attached.</param>
    /// <param name="registration">Writes the keys of the registration record.</param>
    /// <param name="processStarted">The clock timestamp of the process start, which bounds the warm-up.</param>
    internal int Execute(Func<ProducerSubjectCallbacks, IProducer<byte[], byte[]>> createProducer, Action<Utf8JsonWriter> registration, long processStarted)
    {
        try { return Produce(createProducer, registration, processStarted); }
        catch (OutOfMemoryException)
        {
            journal.RecordOutOfMemory();
            return ProducerSubjectJournal.OutOfMemoryExitCode;
        }
    }

    private int Produce(Func<ProducerSubjectCallbacks, IProducer<byte[], byte[]>> createProducer, Action<Utf8JsonWriter> registration, long processStarted)
    {
        ProducerSubjectJournal.Writer main = journal.CreateWriter("main");
        main.Append("registration", registration, static (json, write) => write(json));

        // Room for every message and the warm-up, so a delivery callback never has to wait.
        using var queue = new BlockingCollection<(long, ErrorCode, PersistenceStatus)>(load.MessageCount + 1);
        deliveries = queue;
        IProducer<byte[], byte[]> producer = createProducer(callbacks);
        var delivery = new Thread(DrainDeliveries) { IsBackground = true, Name = "k03-delivery" };
        using var samplerStop = new ManualResetEventSlim();
        var sampler = new Thread(() => Sample(samplerStop)) { IsBackground = true, Name = "k03-sampler" };
        delivery.Start();
        sampler.Start();
        bool stopped = false;
        try
        {
            byte[] content = new byte[load.PayloadBytes];
            new Random(0).NextBytes(content); // synthetic payload
            long start = clock.GetTimestamp();
            if (options.StartsAfterWarmup)
            {
                Send(producer, main, WarmupIndex, 0, Payload(content));
                while (Volatile.Read(ref warmupResult) is null && writerFault is null && clock.GetElapsedTime(processStarted) < load.WarmupCap)
                    sleep(SamplerSlice);
                ThrowIfWriterFaulted();
                Tuple<ErrorCode, long>? warmup = Volatile.Read(ref warmupResult);
                // A delivery that lands during the last sleep, after the limit, is too late as well.
                if (warmup is null || warmup.Item1 != ErrorCode.NoError || clock.GetElapsedTime(processStarted, warmup.Item2) > load.WarmupCap)
                {
                    main.Append("warmup_failed");
                    return WarmupFailedExitCode;
                }
                start = warmup.Item2 + (long)(load.WindowDelay.TotalSeconds * clock.TimestampFrequency);
                WaitUntil(start);
                start = clock.GetTimestamp();
            }

            main.Append("window_start");
            double ticksPerMessage = (double)clock.TimestampFrequency / load.RatePerSecond;
            for (int index = 0; index < load.MessageCount; index++)
            {
                WaitUntil(start + (long)(index * ticksPerMessage));
                ThrowIfWriterFaulted();
                Send(producer, main, index, index % load.PartitionCount, Payload(content));
            }
            WaitUntil(start + (long)(load.Window.TotalSeconds * clock.TimestampFrequency));
            main.Append("window_end");

            stopped = true;
            Stop(producer, delivery, sampler, samplerStop);
            ThrowIfWriterFaulted();
            main.Append("producer_end");
            return CompletedExitCode;
        }
        // Before the finally block: the record is written and the process exits without shutting the client down,
        // which would need memory and could replace the exception with another (ADR-024 "Journal").
        catch (OutOfMemoryException)
        {
            journal.RecordOutOfMemory();
            return ProducerSubjectJournal.OutOfMemoryExitCode;
        }
        finally
        {
            if (!stopped) Stop(producer, delivery, sampler, samplerStop);
        }
    }

    // The producer is disposed first and without a flush, so queued messages are dropped and no callback follows.
    private void Stop(IProducer<byte[], byte[]> producer, Thread delivery, Thread sampler, ManualResetEventSlim samplerStop)
    {
        producer.Dispose();
        deliveries.CompleteAdding();
        delivery.Join();
        samplerStop.Set();
        sampler.Join();
    }

    // Called as an argument of Send, so a failed allocation leaves no "prepared" record for its message.
    private byte[] Payload(byte[] content) =>
        !options.NewPayloadPerMessage ? content : copyPayload is null ? content.AsSpan().ToArray() : copyPayload(content);

    private void Send(IProducer<byte[], byte[]> producer, ProducerSubjectJournal.Writer main, long index, int partition, byte[] value)
    {
        main.Append("prepared", (index, partition), static (json, state) =>
        {
            json.WriteNumber("index", state.index);
            json.WriteNumber("partition", state.partition);
        });
        try
        {
            producer.Produce(new TopicPartition(options.Topic, new Partition(partition)), new Message<byte[], byte[]> { Value = value },
                report => OnDelivery(index, report));
        }
        catch (KafkaException exception)
        {
            main.Append("synchronous_rejection", (index, code: exception.Error.Code), static (json, state) =>
            {
                json.WriteNumber("index", state.index);
                json.WriteString("error_code", state.code.ToString());
            });
            if (index == WarmupIndex) Volatile.Write(ref warmupResult, Tuple.Create(exception.Error.Code, clock.GetTimestamp()));
            return;
        }
        main.Append("accepted", index, static (json, state) => json.WriteNumber("index", state));
    }

    private void OnDelivery(long index, DeliveryReport<byte[], byte[]> report)
    {
        if (deliveries.IsAddingCompleted) return;
        if (!deliveries.TryAdd((index, report.Error.Code, report.Status)))
            writerFault = new InvalidOperationException("k03_producer_subject_delivery_queue_full");
        if (index == WarmupIndex) Volatile.Write(ref warmupResult, Tuple.Create(report.Error.Code, clock.GetTimestamp()));
    }

    // An OutOfMemoryException is left to escape both writer threads, so the unhandled-exception handler records it.
    private void DrainDeliveries()
    {
        try
        {
            ProducerSubjectJournal.Writer writer = journal.CreateWriter("delivery");
            foreach ((long Index, ErrorCode Code, PersistenceStatus Status) item in deliveries.GetConsumingEnumerable())
                writer.Append("terminal", item, static (json, state) =>
                {
                    json.WriteNumber("index", state.Index);
                    json.WriteString("error_code", state.Code.ToString());
                    json.WriteString("persistence_status", state.Status.ToString());
                });
        }
        catch (Exception exception) when (exception is not OutOfMemoryException) { writerFault = exception; }
    }

    private void Sample(ManualResetEventSlim samplerStop)
    {
        try
        {
            ProducerSubjectJournal.Writer writer = journal.CreateWriter("sampler");
            long next = clock.GetTimestamp();
            bool last;
            do
            {
                last = samplerStop.Wait(SamplerSlice);
                DrainCallbacks(writer);
                if (last || clock.GetTimestamp() >= next)
                {
                    AppendMemory(writer);
                    next = clock.GetTimestamp() + (long)(load.MemoryInterval.TotalSeconds * clock.TimestampFrequency);
                }
            }
            while (!last);
        }
        catch (Exception exception) when (exception is not OutOfMemoryException) { writerFault = exception; }
    }

    private void DrainCallbacks(ProducerSubjectJournal.Writer writer)
    {
        while (callbacks.Statistics.TryDequeue(out (string Report, long Received) statistics))
        {
            using JsonDocument document = JsonDocument.Parse(statistics.Report);
            latestStatistics = (statistics.Received, Count(document.RootElement, "msg_cnt"), Count(document.RootElement, "msg_size"));
            writer.Append("statistics", document.RootElement, static (json, report) =>
            {
                json.WritePropertyName("report");
                report.WriteTo(json);
            });
        }
        while (callbacks.Errors.TryDequeue(out (ErrorCode Code, bool Fatal) error))
            writer.Append("client_error", error, static (json, state) =>
            {
                json.WriteString("error_code", state.Code.ToString());
                json.WriteBoolean("is_fatal", state.Fatal);
            });
    }

    private static long? Count(JsonElement report, string name) =>
        report.ValueKind == JsonValueKind.Object && report.TryGetProperty(name, out JsonElement value) && value.TryGetInt64(out long count) ? count : null;

    private void AppendMemory(ProducerSubjectJournal.Writer writer)
    {
        // Read before the heap figures, which describe the last collection: a collection that falls between the two
        // reads then cannot put its count beside figures from before it.
        (int gen0, int gen1, int gen2) = (GC.CollectionCount(0), GC.CollectionCount(1), GC.CollectionCount(2));
        GCMemoryInfo memory = GC.GetGCMemoryInfo();
        writer.Append("memory", (
            current: cgroup.MemoryCurrent,
            peak: cgroup.MemoryPeak,
            anon: cgroup.MemoryStat("anon"),
            file: cgroup.MemoryStat("file"),
            heap: memory.HeapSizeBytes,
            committed: memory.TotalCommittedBytes,
            total: GC.GetTotalMemory(forceFullCollection: false),
            gen0,
            gen1,
            gen2,
            statistics: latestStatistics,
            age: latestStatistics is { } latest ? (long?)clock.GetElapsedTime(latest.Received).TotalMilliseconds : null),
            static (json, state) =>
            {
                Number(json, "memory_current", state.current);
                Number(json, "memory_peak", state.peak);
                Number(json, "memory_stat_anon", state.anon);
                Number(json, "memory_stat_file", state.file);
                Number(json, "gc_heap_size_bytes", state.heap);
                Number(json, "gc_committed_bytes", state.committed);
                Number(json, "gc_total_memory_bytes", state.total);
                Number(json, "gc_gen0_collections", state.gen0);
                Number(json, "gc_gen1_collections", state.gen1);
                Number(json, "gc_gen2_collections", state.gen2);
                Number(json, "msg_cnt", state.statistics?.Count);
                Number(json, "msg_size", state.statistics?.Size);
                Number(json, "statistics_age_ms", state.age);
            });
    }

    private static void Number(Utf8JsonWriter json, string name, long? value)
    {
        if (value is { } number) json.WriteNumber(name, number);
        else json.WriteNull(name);
    }

    private void WaitUntil(long timestamp)
    {
        while (writerFault is null)
        {
            long remaining = timestamp - clock.GetTimestamp();
            if (remaining <= 0) return;
            sleep(TimeSpan.FromSeconds((double)remaining / clock.TimestampFrequency));
        }
    }

    private void ThrowIfWriterFaulted()
    {
        if (writerFault is { } fault) throw new InvalidOperationException("k03_producer_subject_writer_failed", fault);
    }

    /// <summary>Writes the registration record's keys from the running process.</summary>
    internal static void WriteRegistration(Utf8JsonWriter json, ProducerSubjectOptions options, ProducerSubjectCgroup cgroup,
        IDictionary environment, IEnumerable<KeyValuePair<string, string>> effectiveSettings)
    {
        ProducerSubjectIdentity.WriteKeys(json, options, ("instance_id", options.PodName));
        json.WriteString("topic", options.Topic);
        json.WriteString("stall_mode", options.StallMode);
        json.WriteNumber("configured_memory_limit_mib", options.MemoryLimitMib);
        json.WriteBoolean("cgroup_v2", cgroup.IsVersion2);
        Number(json, "memory_max", cgroup.MemoryMax);
        json.WriteString("cpu_max", cgroup.CpuMax);
        json.WriteBoolean("server_gc", GCSettings.IsServerGC);
        json.WriteNumber("gc_total_available_memory_bytes", GC.GetGCMemoryInfo().TotalAvailableMemoryBytes);
        json.WriteString("managed_version", typeof(ProducerConfig).Assembly.GetName().Version!.ToString());
        json.WriteString("native_version", Library.VersionString);
        json.WriteStartObject("gc_environment");
        foreach (string name in environment.Keys.Cast<string>().Where(name => name.StartsWith("DOTNET_GC", StringComparison.Ordinal) ||
                     name.StartsWith("DOTNET_gc", StringComparison.Ordinal)).Order(StringComparer.Ordinal))
            json.WriteString(name, (string?)environment[name]);
        json.WriteEndObject();
        json.WriteStartObject("effective_settings");
        // Authentication values are left out of every record.
        foreach ((string key, string value) in effectiveSettings.Where(pair => !pair.Key.StartsWith("sasl.", StringComparison.Ordinal))
                     .OrderBy(pair => pair.Key, StringComparer.Ordinal))
            json.WriteString(key, value);
        json.WriteEndObject();
    }
}
