using System.Reflection;
using System.Text.Json;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Parchwell.LoadGen.SingleActionV2;
using Parchwell.Scenarios;
using Parchwell.Testing;
using Xunit;

namespace Parchwell.LoadGen.Tests.SingleActionV2;

#pragma warning disable CA1707
public sealed class ProbeV2AdminCallsTests
{
    private const string Host = "synthetic-namespace.servicebus.windows.net";

    [Theory]
    [InlineData("C0", 1, "d01-create-r1", 1)]
    [InlineData("C0", 5, "d01-create-r5", 1)]
    [InlineData("C1", 1, "d01-partitions", 2)]
    [InlineData("C1", 5, "d01-partitions", 6)]
    [InlineData("C2", 1, "document-events", null)]
    [InlineData("C2", 5, "document-events", null)]
    public async Task Given_Configuration_When_CallIsBuilt_Then_RequestIsExact(string configuration, int repeat, string target, int? partitions)
    {
        var (admin, recorder) = Admin();
        ProbeV2AdminRepeat call = ProbeV2AdminCalls.Describe(ProbeV2Stage.For("D01", configuration, "action"), repeat, attempted: true);
        await ProbeV2AdminCalls.CallAsync(admin, call);
        (string method, object?[] arguments) = Assert.Single(recorder.Calls);
        Assert.Equal((target, partitions, 60000, configuration == "C0" ? 1 : null), (call.Target, call.RequestedPartitions, call.RequestTimeoutMs, call.ReplicationFactor));
        switch (configuration)
        {
            case "C0":
                Assert.Equal("CreateTopicsAsync", method);
                TopicSpecification topic = Assert.Single((IEnumerable<TopicSpecification>)arguments[0]!);
                Assert.Equal((target, 1, (short)1), (topic.Name, topic.NumPartitions, topic.ReplicationFactor));
                var create = (CreateTopicsOptions)arguments[1]!;
                Assert.Equal((TimeSpan.FromSeconds(60), false), (create.RequestTimeout, create.ValidateOnly));
                break;
            case "C1":
                Assert.Equal("CreatePartitionsAsync", method);
                PartitionsSpecification increase = Assert.Single((IEnumerable<PartitionsSpecification>)arguments[0]!);
                Assert.Equal((target, partitions!.Value), (increase.Topic, increase.IncreaseTo));
                var grow = (CreatePartitionsOptions)arguments[1]!;
                Assert.Equal((TimeSpan.FromSeconds(60), false), (grow.RequestTimeout, grow.ValidateOnly));
                break;
            default:
                Assert.Equal("DescribeConfigsAsync", method);
                ConfigResource resource = Assert.Single((IEnumerable<ConfigResource>)arguments[0]!);
                Assert.Equal((ResourceType.Topic, target), (resource.Type, resource.Name));
                Assert.Equal(TimeSpan.FromSeconds(60), ((DescribeConfigsOptions)arguments[1]!).RequestTimeout);
                break;
        }
    }

    [Theory]
    [InlineData(true, 60000, ErrorCode.Local_UnsupportedFeature)]
    [InlineData(false, 2000, ErrorCode.Local_TimedOut)]
    public async Task Given_MockBroker_When_Called_Then_ErrorIsTheClientsOwn(bool controller, int timeoutMs, ErrorCode expected)
    {
        using var cluster = new ProbeV2MockCluster(1);
        cluster.CreateTopic("document-events", 1);
        if (controller) cluster.SetControllerId(1);
        foreach (string configuration in new[] { "C0", "C1", "C2" })
        {
            using IProducer<byte[], byte[]> producer = new ProducerBuilder<byte[], byte[]>(new ProducerConfig { BootstrapServers = cluster.BootstrapServers }).Build();
            using IAdminClient admin = new DependentAdminClientBuilder(producer.Handle).Build();
            ProbeV2AdminRepeat call = ProbeV2AdminCalls.Describe(ProbeV2Stage.For("D01", configuration, "action"), 1, attempted: true)
                with { RequestTimeoutMs = timeoutMs };
            KafkaException thrown = await Assert.ThrowsAnyAsync<KafkaException>(() => ProbeV2AdminCalls.CallAsync(admin, call));
            Assert.True(ProbeV2AdminCalls.TryGetError(thrown, out Error error));
            Assert.Equal((expected, true), (error.Code, error.IsLocalError));
        }
    }

    [Theory]
    [InlineData("C0", 1)]
    [InlineData("C1", 1)]
    [InlineData("C2", 1)]
    [InlineData("C0", 0)]
    [InlineData("C0", 2)]
    public async Task Given_TopicError_When_Captured_Then_InnerErrorIsKept(string configuration, int results)
    {
        var error = new Error(ErrorCode.TopicAuthorizationFailed, "synthetic");
        var run = await RunAsync(configuration, (method, _) => throw (method switch
        {
            "CreateTopicsAsync" => new CreateTopicsException([.. Enumerable.Range(0, results).Select(_ => new CreateTopicReport { Topic = "t", Error = error })]),
            "CreatePartitionsAsync" => new CreatePartitionsException([new CreatePartitionsReport { Topic = "t", Error = error }]),
            _ => (KafkaException)new DescribeConfigsException([new DescribeConfigsReport { ConfigResource = new(), Error = error }])
        }));
        Assert.All(run.Worker.Repeats, repeat =>
        {
            Assert.Null(repeat.Requested);
            if (results == 1)
            {
                Assert.Equal(("error", 29, "broker"), (repeat.Result, repeat.Error!.Code, repeat.Error.Origin));
                Assert.Empty(repeat.Diagnostics);
            }
            else
            {
                Assert.Null(repeat.Result);
                Assert.Equal(["admin_result_count"], repeat.Diagnostics);
            }
        });
    }

    [Fact]
    public async Task Given_D01Action_When_WorkerRuns_Then_OneAdminLineFollowsRegistration()
    {
        List<ConfigEntryResult> entries = [.. Enumerable.Range(0, 65).Select(index => new ConfigEntryResult
        {
            Name = "n" + index.ToString(System.Globalization.CultureInfo.InvariantCulture),
            Value = index == 0 ? new string('v', 257) : "secret",
            IsSensitive = index == 1
        })];
        var run = await RunAsync("C2", (_, _) => Task.FromResult(new List<DescribeConfigsResult>
        {
            new() { ConfigResource = new(), Entries = entries.ToDictionary(entry => entry.Name) }
        }));
        string[] lines = run.Output.Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(2, lines.Length);
        Assert.StartsWith("PARCHWELL_PROBE_V2_REGISTRATION ", lines[0], StringComparison.Ordinal);
        Assert.StartsWith(ProbeV2AdminCalls.Marker, lines[1], StringComparison.Ordinal);
        ProbeV2AdminRecord record = Read(lines[1]);
        Assert.Equal((1, "probe_v2_admin", true, "D01", "C2", "loadgen"),
            (record.SchemaVersion, record.Mode, record.Synthetic, record.ScenarioId, record.ConfigurationId, record.ServiceAccount));
        Assert.Equal([1, 2, 3, 4, 5], record.Repeats.Select(repeat => repeat.Repeat));
        Assert.All(record.Repeats, repeat =>
        {
            Assert.Equal(("describe_configs", "document-events", null, null, 60000, true),
                (repeat.Call, repeat.Target, repeat.RequestedPartitions, repeat.ReplicationFactor, repeat.RequestTimeoutMs, repeat.Attempted));
            Assert.Equal(64, repeat.ConfigEntries!.Count);
            Assert.Equal(256, repeat.ConfigEntries[0].Value!.Length);
            Assert.Null(repeat.ConfigEntries[1].Value);
            Assert.True(repeat.ConfigEntriesTruncated);
        });
        Assert.All(run.Worker.Repeats, repeat => Assert.Equal(("success", "describe_configs"), (repeat.Result, repeat.Action)));
        // The offer client logged the host name. No output may hold it.
        Assert.Equal(("observed", new ProbeV2ApiVersions(0, 9), new ProbeV2ApiVersions(0, 4)), (record.Offer.Status, record.Offer.Metadata, record.Offer.CreateTopics));
        Assert.Equal("feature", run.OfferSettings!["debug"]);
        Assert.All(run.Worker.Repeats, repeat => Assert.False(repeat.Settings.ContainsKey("debug")));
        Assert.DoesNotContain(Host, run.Output + run.Logs, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Given_OtherItemOrStoppingProcess_When_WorkerRuns_Then_ThereIsNoAdminLine()
    {
        using var stopping = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        var stopped = await RunAsync("C0", (_, _) => { stopping.Cancel(); return Task.CompletedTask; }, stopping: stopping);
        Assert.DoesNotContain(ProbeV2AdminCalls.Marker, stopped.Output, StringComparison.Ordinal);
        var other = await RunAsync("C0", (_, _) => throw new InvalidOperationException("synthetic"), item: "B08");
        Assert.DoesNotContain(ProbeV2AdminCalls.Marker, other.Output, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Given_MockBroker_When_OfferIsRead_Then_OnlyMetadataIsOffered()
    {
        using var cluster = new ProbeV2MockCluster(1);
        ProbeV2Offer offer = await ProbeV2AdminCalls.ReadOfferAsync(
            (settings, log) => new ProducerBuilder<byte[], byte[]>(new ProducerConfig(new Dictionary<string, string>(settings)))
                .SetLogHandler((_, message) => log(message)).Build(),
            new Dictionary<string, string> { ["bootstrap.servers"] = cluster.BootstrapServers },
            TimeProvider.System, TimeSpan.FromMilliseconds(100), TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        Assert.Equal("observed", offer.Status);
        Assert.NotNull(offer.Metadata);
        Assert.Equal((null, null, null), (offer.CreateTopics, offer.CreatePartitions, offer.DescribeConfigs));
    }

    [Theory]
    [InlineData(19999, false)]
    [InlineData(20000, true)]
    public async Task Given_NoVersionLines_When_TimePasses_Then_OfferEndsAtTheLimit(int milliseconds, bool ended)
    {
        using var clock = new ManualClock();
        Task<ProbeV2Offer> read = ProbeV2AdminCalls.ReadOfferAsync((_, log) =>
        {
            log(Line("ApiKey CreateTopics (19) Versions 0..4"));
            return Admin().Client;
        }, new Dictionary<string, string>(), clock, TimeSpan.FromMilliseconds(100), TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        while (clock.Now < milliseconds && !read.IsCompleted) await clock.StepAsync(Math.Min(100, milliseconds - (int)clock.Now));
        if (ended) Assert.Equal(ProbeV2AdminCalls.NotObserved, await read);
        else
        {
            Assert.False(read.IsCompleted);
            await clock.StepAsync(1);
            Assert.Equal(ProbeV2AdminCalls.NotObserved, await read);
        }
    }

    [Theory]
    [InlineData("ApiKey CreateTopics (19) Versions 0..4", 19, 0, 4)]
    [InlineData("  ApiKey Metadata (3) Versions 0..9", 3, 0, 9)]
    [InlineData("Feature X: CreateTopics (0..32767) supported by broker", null, null, null)]
    public void Given_LogLines_When_Parsed_Then_VersionsAreRead(string line, int? key, int? min, int? max)
    {
        bool parsed = ProbeV2AdminCalls.TryParseVersions(line, out int actual, out ProbeV2ApiVersions? versions);
        Assert.Equal(key is not null, parsed);
        if (parsed) Assert.Equal((key, min, max), (actual, versions!.MinVersion, versions.MaxVersion));
    }

    private static LogMessage Line(string text) => new("client", SyslogLevel.Debug, "APIVERSION", text);

    private static ProbeV2AdminRecord Read(string line) => ProbeV2Wire.Read<ProbeV2AdminRecord>(
        System.Text.Encoding.UTF8.GetBytes(line[ProbeV2AdminCalls.Marker.Length..]), ProbeV2AdminCalls.MaxRecordBytes);

    private static (IAdminClient Client, Recorder Recorder) Admin(Func<string, object?[], object?>? answer = null)
    {
        IAdminClient client = DispatchProxy.Create<IAdminClient, Recorder>();
        var recorder = (Recorder)(object)client;
        recorder.Answer = answer ?? ((method, _) => method == "DescribeConfigsAsync" ? Task.FromResult(new List<DescribeConfigsResult>()) : Task.CompletedTask);
        return (client, recorder);
    }

    private static async Task<(ProbeV2Worker Worker, string Output, string Logs, IReadOnlyDictionary<string, string>? OfferSettings)> RunAsync(
        string configuration, Func<string, object?[], object?> answer, string item = "D01", CancellationTokenSource? stopping = null)
    {
        string root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "Parchwell.slnx"))) root = Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        ProbeV2Options options = ProbeV2OptionsTests.Options(item, configuration, "action");
        var services = new ServiceCollection();
        services.AddParchwellScenarios(value =>
        {
            value.MaxDocumentCharacters = 1048576; value.MaxNestingDepth = 32;
            value.MaxScalarCharacters = 65536; value.MaxParserEvents = 100000;
        });
        services.AddSingleton<IScenarioSource>(new ProbeV2ScenarioSource(root));
        foreach (KafkaClientRole role in Enum.GetValues<KafkaClientRole>()) services.AddParchwellKafka(role, value =>
        { value.NamespaceName = options.NamespaceName; value.ClientId = options.PodName; value.EnrichmentGroupId = "probe-v2-group"; });
        await using ServiceProvider provider = services.BuildServiceProvider();
        ResolvedScenario resolved = provider.GetRequiredService<ScenarioResolver>().Resolve(
            await provider.GetRequiredService<ScenarioLoader>().LoadAsync(item, TestContext.Current.CancellationToken));
        IReadOnlyDictionary<string, string>? offerSettings = null;
        var clock = new AutoClock();
        var sessions = new ProbeV2SessionFactory(
            (_, _, _) => DispatchProxy.Create<IProducer<byte[], byte[]>, Silent>(),
            (_, _, _) => throw new InvalidOperationException("synthetic"),
            (_, _, _) => [.. Enumerable.Range(0, 32)],
            admin: _ => Admin(answer).Client,
            offerClient: (settings, log, _) =>
            {
                offerSettings = settings;
                log(Line($"{Host}:9093 ApiKey Metadata (3) Versions 0..9"));
                log(Line("ApiKey CreateTopics (19) Versions 0..4"));
                return Admin().Client;
            });
        var worker = new ProbeV2Worker(options, sessions, new ProbeV2Inputs(options, clock), clock);
        using var output = new StringWriter();
        using var logs = new StringWriter();
        CancellationToken token = stopping?.Token ?? TestContext.Current.CancellationToken;
        try { await worker.ExecuteAsync(resolved, output, logs, token); }
        catch (OperationCanceledException) when (stopping is { IsCancellationRequested: true }) { }
        return (worker, output.ToString(), logs.ToString(), offerSettings);
    }

    public class Recorder : DispatchProxy
    {
        internal List<(string Method, object?[] Arguments)> Calls { get; } = [];
        internal Func<string, object?[], object?> Answer { get; set; } = (_, _) => null;
        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
        {
            if (targetMethod!.Name == "Dispose") return null;
            Calls.Add((targetMethod.Name, args!));
            return Answer(targetMethod.Name, args!);
        }
    }

    public class Silent : DispatchProxy
    {
        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args) => null;
    }

    // Every wait of one second or less passes at once. Longer limits never fire.
    private sealed class AutoClock : TimeProvider
    {
        private long timestamp;
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => Interlocked.Read(ref timestamp);
        public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
        {
            if (dueTime >= TimeSpan.Zero && dueTime <= TimeSpan.FromSeconds(1))
            {
                Interlocked.Add(ref timestamp, (long)dueTime.TotalMilliseconds);
                ThreadPool.QueueUserWorkItem(_ => callback(state));
            }
            return new Timer();
        }
        private sealed class Timer : ITimer
        {
            public bool Change(TimeSpan dueTime, TimeSpan period) => true;
            public void Dispose() { }
            public ValueTask DisposeAsync() => ValueTask.CompletedTask;
        }
    }

    // Time moves only when the test steps it, one pending wait at a time.
    private sealed class ManualClock : TimeProvider, IDisposable
    {
        private readonly SemaphoreSlim waiting = new(0);
        private Pending? pending;
        internal long Now { get; private set; }
        public void Dispose() => waiting.Dispose();
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => Now;
        public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
        {
            var timer = new Pending(callback, state, Now + (long)dueTime.TotalMilliseconds);
            if (dueTime < TimeSpan.FromSeconds(1)) { pending = timer; waiting.Release(); }
            return timer;
        }
        internal async Task StepAsync(int milliseconds)
        {
            if (pending is null || pending.Fired) return;
            if (!pending.Counted) { await waiting.WaitAsync(TestContext.Current.CancellationToken); pending.Counted = true; }
            Now += milliseconds;
            if (Now < pending.Due) return;
            pending.Fired = true;
            Pending due = pending;
            due.Callback(due.State);
            // The next wait, or the end of the read, follows on another thread.
            await Task.Delay(1, TestContext.Current.CancellationToken);
        }
        private sealed class Pending(TimerCallback callback, object? state, long due) : ITimer
        {
            internal TimerCallback Callback => callback;
            internal object? State => state;
            internal long Due => due;
            internal bool Counted { get; set; }
            internal bool Fired { get; set; }
            public bool Change(TimeSpan dueTime, TimeSpan period) => true;
            public void Dispose() { }
            public ValueTask DisposeAsync() => ValueTask.CompletedTask;
        }
    }
}
