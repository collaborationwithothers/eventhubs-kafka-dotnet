using System.Text.Json;
using Confluent.Kafka;
using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerSubjectRunTests : IDisposable
{
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();
    private readonly ManualClock clock = new();

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private string Journal => Path.Combine(directory, "journal.jsonl");

    // Three messages: 200 per second over 15 ms.
    private static ProducerSubjectLoad Load(int milliseconds = 15) => new(64, 200, TimeSpan.FromMilliseconds(milliseconds),
        TimeSpan.FromSeconds(45), TimeSpan.FromSeconds(150), TimeSpan.FromSeconds(1), 32);

    private (int Exit, FakeProducer Producer) Execute(string stallMode = "from_start", ProducerSubjectLoad? load = null,
        Action<FakeProducer>? arrange = null, Action<FakeProducer>? onSleep = null)
    {
        ProducerSubjectOptions options = ProducerSubjectFixture.Options(stallMode: stallMode);
        using var journal = new ProducerSubjectJournal(Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, _ => { });
        (IProducer<byte[], byte[]> client, FakeProducer producer) = FakeProducer.Create(clock);
        arrange?.Invoke(producer);
        var run = new ProducerSubjectRun(options, load ?? Load(), journal, new ProducerSubjectCgroup(directory), clock, wait =>
        {
            clock.Advance(wait);
            onSleep?.Invoke(producer);
        });
        return (run.Execute(_ => client, json => json.WriteString("run_id", options.RunId), clock.GetTimestamp()), producer);
    }

    private List<JsonElement> Main() => [.. ProducerSubjectFixture.Records(Journal).Where(record => record.Text("writer") == "main")];

    private List<JsonElement> MemoryRecords() => [.. ProducerSubjectFixture.Records(Journal).Where(record => record.Text("kind") == "memory")];

    private string[] MainKinds() => [.. Main().Select(record => record.TryGetProperty("index", out JsonElement index)
        ? record.Text("kind") + " " + index.GetInt64() : record.Text("kind"))];

    // The journal's order is what a reader of a killed producer relies on: prepared before the call, accepted after it.
    [Fact]
    public void Given_ThreeMessages_When_WindowRuns_Then_EachCallIsJournaledAroundItAndTheProducerEnds()
    {
        (int exit, FakeProducer producer) = Execute();

        Assert.Equal(0, exit);
        Assert.True(producer.Disposed);
        Assert.Equal(["registration", "window_start", "prepared 0", "accepted 0", "prepared 1", "accepted 1", "prepared 2", "accepted 2",
            "window_end", "producer_end"], MainKinds());
        Assert.Equal([TimeSpan.Zero, TimeSpan.FromMilliseconds(5), TimeSpan.FromMilliseconds(10)], producer.Calls.Select(call => call.At));
        Assert.Equal(Enumerable.Range(1, 10).Select(number => (long)number), Main().Select(record => record.Number("sequence")));
        List<JsonElement> all = ProducerSubjectFixture.Records(Journal);
        Assert.Equal("producer_end", all[^1].Text("kind"));
        Assert.Contains(all, record => record.Text("kind") == "memory" && record.Text("writer") == "sampler");
    }

    // The heap-limit scenario needs real garbage; K03-producer keeps the one array its cluster runs used.
    [Theory]
    [InlineData(true, 4)]
    [InlineData(false, 1)]
    public void Given_AScenario_When_WarmupAndThreeMessagesRun_Then_ItsCallsGetThatManyArrays(bool heapLimit, int arrays)
    {
        ProducerSubjectOptions options = ProducerSubjectOptions.Read(heapLimit
            ? ProducerSubjectFixture.HeapLimitEnvironment(stallMode: "after_warmup")
            : ProducerSubjectFixture.Environment(stallMode: "after_warmup"), "producer");
        using var journal = new ProducerSubjectJournal(Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, _ => { });
        (IProducer<byte[], byte[]> client, FakeProducer producer) = FakeProducer.Create(clock);
        bool delivered = false;
        var run = new ProducerSubjectRun(options, Load(), journal, new ProducerSubjectCgroup(directory), clock, wait =>
        {
            clock.Advance(wait);
            if (delivered || producer.Calls.Count != 1) return;
            delivered = true;
            producer.Deliver(0);
        });

        Assert.Equal(0, run.Execute(_ => client, _ => { }, clock.GetTimestamp()));

        Assert.Equal(4, producer.Values.Count);
        Assert.Equal(arrays, producer.Values.Distinct(ReferenceEqualityComparer.Instance).Count());
        Assert.All(producer.Values, value => Assert.Equal(producer.Values[0], value));
        Assert.Equal(64, producer.Values[0].Length);
    }

    // A full queue is the outcome under study, so the producer records it and keeps to the schedule.
    [Fact]
    public void Given_ProduceThrowsQueueFull_When_WindowRuns_Then_CodeIsJournaledAndTheNextCallKeepsItsTime()
    {
        (int exit, FakeProducer producer) = Execute(arrange: fake => fake.OnProduce = call =>
        {
            if (call == 1) throw new ProduceException<byte[], byte[]>(new Error(ErrorCode.Local_QueueFull), new DeliveryResult<byte[], byte[]>());
        });

        Assert.Equal(0, exit);
        JsonElement rejection = Assert.Single(Main(), record => record.Text("kind") == "synchronous_rejection");
        Assert.Equal(1, rejection.Number("index"));
        Assert.Equal("Local_QueueFull", rejection.Text("error_code"));
        Assert.Equal(TimeSpan.FromMilliseconds(10), producer.Calls[2].At);
    }

    // Every call position in both stall modes (100 and 101 of them): the record must be in the journal, and the exit
    // code given, before the client is shut down.
    [Fact]
    public void Given_OutOfMemoryAtAnyCall_When_Run_Then_TheRecordPrecedesTheClientShutdown()
    {
        int checkedCalls = 0;
        foreach ((string stallMode, int calls) in new[] { ("from_start", 100), ("after_warmup", 101) })
            for (int failing = 0; failing < calls; failing++)
            {
                File.Delete(Journal);
                var exits = new List<int>();
                bool recordedFirst = false;
                ProducerSubjectOptions options = ProducerSubjectFixture.Options(stallMode: stallMode);
                using var journal = new ProducerSubjectJournal(Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, exits.Add);
                (IProducer<byte[], byte[]> client, FakeProducer producer) = FakeProducer.Create(clock);
                int failingCall = failing;
#pragma warning disable CA2201 // The failure under test is exactly this runtime exception.
                producer.OnProduce = call => { if (call == failingCall) throw new OutOfMemoryException(); };
#pragma warning restore CA2201
                producer.OnDispose = () => recordedFirst = exits.Count == 1 &&
                    File.ReadAllText(Journal).Contains("managed_out_of_memory", StringComparison.Ordinal);
                bool delivered = stallMode != "after_warmup";
                var run = new ProducerSubjectRun(options, Load(500), journal, new ProducerSubjectCgroup(directory), clock, wait =>
                {
                    clock.Advance(wait);
                    if (!delivered && producer.Calls.Count == 1)
                    {
                        delivered = true;
                        producer.Deliver(0);
                    }
                });

                Assert.Equal(70, run.Execute(_ => client, _ => { }, clock.GetTimestamp()));
                Assert.True(recordedFirst, $"{stallMode} call {failing}");
                checkedCalls++;
            }

        Assert.Equal(201, checkedCalls);
    }

    // The warm-up limit counts from the process start, and a delivery after it is too late.
    [Fact]
    public void Given_WarmupDeliveredAfterTheLimit_When_Run_Then_WarmupFailed()
    {
        bool delivered = false;
        (int exit, _) = Execute("after_warmup", onSleep: producer =>
        {
            if (delivered || clock.Elapsed < TimeSpan.FromSeconds(44.99)) return;
            delivered = true;
            clock.Advance(TimeSpan.FromSeconds(1));
            producer.Deliver(0);
        });

        Assert.Equal(3, exit);
        Assert.Contains("warmup_failed", MainKinds());
    }

    // Partitions go round robin, so the stalled queue spreads over all 32.
    [Fact]
    public void Given_ThirtyFourMessages_When_WindowRuns_Then_PartitionsAreRoundRobin()
    {
        (_, FakeProducer producer) = Execute(load: Load(170));

        Assert.Equal(34, producer.Calls.Count);
        Assert.Equal(31, producer.Calls[31].Partition);
        Assert.Equal(1, producer.Calls[33].Partition);
    }

    // Skipping a late call would lower the offered rate exactly when the producer is under memory pressure.
    [Fact]
    public void Given_ACallTwelveMillisecondsLate_When_WindowRuns_Then_TheDueCallsAreMadeAtOnce()
    {
        (_, FakeProducer producer) = Execute(load: Load(25), arrange: fake => fake.OnProduce = call =>
        {
            if (call == 0) clock.Advance(TimeSpan.FromMilliseconds(12));
        });

        Assert.Equal([0, 12, 12, 15, 20], producer.Calls.Select(call => (int)call.At.TotalMilliseconds));
    }

    // Delivery reports are journaled by their own thread, with the persistence status.
    [Fact]
    public void Given_Deliveries_When_WindowRuns_Then_TerminalRecordsCarryTheirOutcome()
    {
        ProducerSubjectLoad load = Load();
        FakeProducer? fake = null;
        Execute(load: load, arrange: producer => fake = producer, onSleep: producer =>
        {
            if (producer.Calls.Count == 2) { producer.Deliver(0); producer.Deliver(1, ErrorCode.Local_MsgTimedOut); }
        });

        List<JsonElement> terminals = [.. ProducerSubjectFixture.Records(Journal).Where(record => record.Text("kind") == "terminal")];
        Assert.Equal([0L, 1L], terminals.Select(record => record.Number("index")));
        Assert.Equal(["NoError", "Local_MsgTimedOut"], terminals.Select(record => record.Text("error_code")));
        Assert.All(terminals, record => Assert.Equal("delivery", record.Text("writer")));
        Assert.Equal("Persisted", terminals[0].Text("persistence_status"));
    }

    // In after_warmup the window is timed from the warm-up's delivery, so the policy has time to be applied.
    [Fact]
    public void Given_WarmupDeliveredAt44Point9Seconds_When_Run_Then_WindowStarts150SecondsLater()
    {
        bool delivered = false;
        (int exit, FakeProducer producer) = Execute("after_warmup", onSleep: fake =>
        {
            if (!delivered && clock.Elapsed >= TimeSpan.FromSeconds(44.9)) { delivered = true; fake.Deliver(0); }
        });

        Assert.Equal(0, exit);
        Assert.Equal(TimeSpan.FromSeconds(194.9), producer.Calls[1].At);
        Assert.Equal(["registration", "prepared -1", "accepted -1", "window_start"], MainKinds().Take(4));
    }

    // A warm-up that fails or never arrives means no connection to stall, so no window starts.
    [Theory]
    [InlineData(null, 45)]
    [InlineData(ErrorCode.Local_MsgTimedOut, 1)]
    public void Given_NoSuccessfulWarmup_When_Run_Then_ExitsThreeWithoutAWindow(ErrorCode? failure, int endsBySeconds)
    {
        (int exit, FakeProducer producer) = Execute("after_warmup", onSleep: fake =>
        {
            if (failure is { } code && clock.Elapsed == TimeSpan.FromSeconds(1)) fake.Deliver(0, code);
        });

        Assert.Equal(3, exit);
        Assert.Single(producer.Calls);
        Assert.Equal(["registration", "prepared -1", "accepted -1", "warmup_failed"], MainKinds());
        Assert.InRange(clock.Elapsed, TimeSpan.FromSeconds(endsBySeconds), TimeSpan.FromSeconds(endsBySeconds + 0.1));
        Assert.True(producer.Disposed);
    }

    // Statistics and client errors arrive on the client's thread and are journaled by the sampler.
    [Fact]
    public void Given_CallbacksFromTheClient_When_Run_Then_SamplerJournalsThemAndTheQueueSizes()
    {
        ProducerSubjectOptions options = ProducerSubjectFixture.Options();
        using var journal = new ProducerSubjectJournal(Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, _ => { });
        (IProducer<byte[], byte[]> client, _) = FakeProducer.Create(clock);
        var run = new ProducerSubjectRun(options, Load(), journal, new ProducerSubjectCgroup(directory), clock, clock.Advance);

        run.Execute(callbacks =>
        {
            callbacks.OnStatistics("{\"msg_cnt\":7,\n\"msg_size\":448}");
            callbacks.OnError(new Error(ErrorCode.Local_Transport));
            return client;
        }, _ => { }, clock.GetTimestamp());

        List<JsonElement> records = ProducerSubjectFixture.Records(Journal);
        Assert.Equal(7, Assert.Single(records, record => record.Text("kind") == "statistics").GetProperty("report").Number("msg_cnt"));
        Assert.Equal("Local_Transport", Assert.Single(records, record => record.Text("kind") == "client_error").Text("error_code"));
        Assert.Contains(records, record => record.Text("kind") == "memory" &&
            record.GetProperty("msg_cnt").ValueKind == JsonValueKind.Number && record.Number("msg_size") == 448);
    }

    // The heap figures describe the last collection, so the counts beside them must show whether one has happened.
    [Fact]
    public void Given_ACollectionBetweenTwoSamples_When_Run_Then_MemoryKeysFollowTheContractAndTheCountsRise()
    {
        int[] collected = [];
        (int exit, _) = Execute(onSleep: _ =>
        {
            if (collected.Length > 0) return;
            // The sampler runs on its own thread in real time; the manual clock stands still while this waits.
            Assert.True(SpinWait.SpinUntil(() => MemoryRecords().Count > 0, TimeSpan.FromSeconds(30)));
            // Extra young collections set the generations' counts apart, so a count under another's key is noticed.
            for (int round = 0; round < 5; round++) GC.Collect(0);
            for (int round = 0; round < 5; round++) GC.Collect(1);
            GC.Collect();
            collected = Counts();
        });
        int[] ended = Counts();

        Assert.Equal(0, exit);
        List<JsonElement> samples = MemoryRecords();
        Assert.All(samples, sample => Assert.Equal(["schema_version", "kind", "writer", "sequence", "written_utc", "memory_current",
            "memory_peak", "memory_stat_anon", "memory_stat_file", "gc_heap_size_bytes", "gc_committed_bytes", "gc_total_memory_bytes",
            "gc_gen0_collections", "gc_gen1_collections", "gc_gen2_collections", "msg_cnt", "msg_size", "statistics_age_ms"],
            sample.EnumerateObject().Select(property => property.Name)));
        Assert.True(samples[^1].Number("gc_gen2_collections") >= samples[0].Number("gc_gen2_collections") + 1);
        for (int generation = 0; generation < ended.Length; generation++)
            Assert.InRange(samples[^1].Number($"gc_gen{generation}_collections"), collected[generation], ended[generation]);
        Assert.All(samples, sample => Assert.True(sample.Number("gc_total_memory_bytes") > 0));
        Assert.True(samples[^1].Number("gc_heap_size_bytes") > 0);

        static int[] Counts() => [GC.CollectionCount(0), GC.CollectionCount(1), GC.CollectionCount(2)];
    }

    // The registration record is what the smoke compares with the baseline, without any authentication value.
    [Fact]
    public void Given_Registration_When_Written_Then_KeysFollowTheContractAndAuthenticationIsLeftOut()
    {
        File.WriteAllText(Path.Combine(directory, "cgroup.controllers"), "memory cpu\n");
        File.WriteAllText(Path.Combine(directory, "memory.max"), "536870912\n");
        File.WriteAllText(Path.Combine(directory, "cpu.max"), "200000 100000\n");
        var environment = new System.Collections.Hashtable { ["DOTNET_gcServer"] = "1", ["PATH"] = "/bin" };
        using var stream = new MemoryStream();
        using (var json = new Utf8JsonWriter(stream))
        {
            json.WriteStartObject();
            ProducerSubjectRun.WriteRegistration(json, ProducerSubjectFixture.Options(), new ProducerSubjectCgroup(directory), environment,
                new Dictionary<string, string> { ["sasl.mechanism"] = "OAUTHBEARER", ["queue.buffering.max.kbytes"] = "1048576" });
            json.WriteEndObject();
        }

        JsonElement record = JsonDocument.Parse(stream.ToArray()).RootElement;
        Assert.Equal(["run_id", "scenario_id", "configuration_id", "phase", "repeat", "job_name", "pod_name", "pod_uid", "instance_id",
            "source_commit", "topic", "stall_mode", "configured_memory_limit_mib", "cgroup_v2", "memory_max", "cpu_max", "server_gc",
            "gc_total_available_memory_bytes", "managed_version", "native_version", "gc_environment", "effective_settings"],
            record.EnumerateObject().Select(property => property.Name));
        Assert.Equal(536870912, record.Number("memory_max"));
        Assert.Equal("200000 100000", record.Text("cpu_max"));
        Assert.Equal("2.16.0.0", record.Text("managed_version"));
        Assert.Equal("2.16.0", record.Text("native_version"));
        Assert.Equal("1", record.GetProperty("gc_environment").Text("DOTNET_gcServer"));
        Assert.Equal(["queue.buffering.max.kbytes"], record.GetProperty("effective_settings").EnumerateObject().Select(property => property.Name));
    }

    // Issue #1051 (R2): prepared is already written to the journal before Produce is called, and accepted is not.
    [Fact]
    public void Given_ThreeMessages_When_ProduceIsCalled_Then_PreparedIsAlreadyInTheJournalBeforeAccepted()
    {
        var seen = new List<string[]>();
        (int exit, _) = Execute(arrange: fake => fake.OnProduce = _ => seen.Add(MainKinds()));

        Assert.Equal(0, exit);
        Assert.Equal(3, seen.Count);
        Assert.Equal(["registration", "window_start", "prepared 0"], seen[0]);
        Assert.Equal(["registration", "window_start", "prepared 0", "accepted 0", "prepared 1"], seen[1]);
        Assert.Equal(["registration", "window_start", "prepared 0", "accepted 0", "prepared 1", "accepted 1", "prepared 2"], seen[2]);
    }

    // Issue #1051 (R3): a journal writer failure on a background thread ends the run with an error and writes no producer_end.
    [Theory]
    [InlineData("sampler")]
    [InlineData("delivery")]
    public void Given_ABackgroundWriterFails_When_Run_Then_RunThrowsWriterFailedAndWritesNoProducerEnd(string failingWriter)
    {
        ProducerSubjectOptions options = ProducerSubjectFixture.Options();
        using var faulted = new ManualResetEventSlim();
        using var journal = new ProducerSubjectJournal(Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, _ => { },
            beforeLock: (writer, _) =>
            {
                if (writer == failingWriter)
                {
                    faulted.Set();
                    throw new IOException("synthetic_writer_failure");
                }
            });
        (IProducer<byte[], byte[]> client, FakeProducer producer) = FakeProducer.Create(clock);
        bool delivered = false;
        var run = new ProducerSubjectRun(options, Load(), journal, new ProducerSubjectCgroup(directory), clock, wait =>
        {
            clock.Advance(wait);
            if (failingWriter == "delivery" && !delivered && producer.Calls.Count >= 1)
            {
                delivered = true;
                producer.Deliver(0);
            }
            if (failingWriter == "sampler")
                Assert.True(faulted.Wait(TimeSpan.FromSeconds(30)));
        });

        InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() =>
            run.Execute(_ => client, json => json.WriteString("run_id", options.RunId), clock.GetTimestamp()));

        Assert.Equal("k03_producer_subject_writer_failed", failure.Message);
        IOException inner = Assert.IsType<IOException>(failure.InnerException);
        Assert.Equal("synthetic_writer_failure", inner.Message);
        Assert.True(producer.Disposed);
        Assert.DoesNotContain("producer_end", MainKinds());
    }
}
#pragma warning restore CA1707
