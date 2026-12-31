using System.Reflection;
using System.Text.Json;
using Azure.Core;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Authentication;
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
    [InlineData("C3", 1, "d01-create-r1", 1)]
    [InlineData("C3", 5, "d01-create-r5", 1)]
    [InlineData("C4", 1, "d01-partitions", 2)]
    [InlineData("C4", 5, "d01-partitions", 6)]
    [InlineData("C5", 1, "document-events", null)]
    [InlineData("C5", 5, "document-events", null)]
    public async Task Given_Configuration_When_CallIsBuilt_Then_RequestIsExact(string configuration, int repeat, string target, int? partitions)
    {
        var (admin, recorder) = Admin();
        ProbeV2Stage stage = ProbeV2Stage.For("D01", configuration, "action");
        bool owner = configuration is "C3" or "C4" or "C5";
        Assert.Equal((owner ? "probe" : "loadgen", owner), (stage.Account, stage.NeedsControl));
        ProbeV2AdminRepeat call = ProbeV2AdminCalls.Describe(stage, repeat, attempted: true);
        await ProbeV2AdminCalls.CallAsync(admin, call);
        (string method, object?[] arguments) = Assert.Single(recorder.Calls);
        Assert.Equal((target, partitions, 60000, configuration is "C0" or "C3" ? 1 : null), (call.Target, call.RequestedPartitions, call.RequestTimeoutMs, call.ReplicationFactor));
        switch (configuration)
        {
            case "C0" or "C3":
                Assert.Equal("CreateTopicsAsync", method);
                TopicSpecification topic = Assert.Single((IEnumerable<TopicSpecification>)arguments[0]!);
                Assert.Equal((target, 1, (short)1), (topic.Name, topic.NumPartitions, topic.ReplicationFactor));
                var create = (CreateTopicsOptions)arguments[1]!;
                Assert.Equal((TimeSpan.FromSeconds(60), false), (create.RequestTimeout, create.ValidateOnly));
                break;
            case "C1" or "C4":
                Assert.Equal("CreatePartitionsAsync", method);
                PartitionsSpecification increase = Assert.Single((IEnumerable<PartitionsSpecification>)arguments[0]!);
                Assert.Equal((target, partitions!.Value), (increase.Topic, increase.IncreaseTo));
                var grow = (CreatePartitionsOptions)arguments[1]!;
                Assert.Equal((TimeSpan.FromSeconds(60), false), (grow.RequestTimeout, grow.ValidateOnly));
                break;
            default:
                Assert.Equal("DescribeConfigsAsync", method);
                ConfigResource resource = Assert.Single((IEnumerable<ConfigResource>)arguments[0]!);
                Assert.Equal((Confluent.Kafka.Admin.ResourceType.Topic, target), (resource.Type, resource.Name));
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
    [InlineData("C1", 0)]
    [InlineData("C2", 2)]
    public async Task Given_TopicError_When_Captured_Then_InnerErrorIsKept(string configuration, int results)
    {
        var error = new Error(ErrorCode.TopicAuthorizationFailed, "synthetic");
        var run = await RunAsync(configuration, (method, _) => throw (method switch
        {
            "CreateTopicsAsync" => new CreateTopicsException([.. Enumerable.Range(0, results).Select(_ => new CreateTopicReport { Topic = "t", Error = error })]),
            "CreatePartitionsAsync" => new CreatePartitionsException([.. Enumerable.Range(0, results).Select(_ => new CreatePartitionsReport { Topic = "t", Error = error })]),
            _ => (KafkaException)new DescribeConfigsException([.. Enumerable.Range(0, results).Select(_ => new DescribeConfigsReport { ConfigResource = new(), Error = error })])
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

    // Every reply size from none to four, for each call, with no error: only one result is an answer.
    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    [InlineData("C2")]
    public async Task Given_ReplyWithoutError_When_Captured_Then_OnlyOneResultIsSuccess(string configuration)
    {
        foreach (int count in Enumerable.Range(0, 5))
        {
            var run = await RunAsync(configuration, (method, _) => Reply(method, count));
            Assert.All(run.Worker.Repeats, repeat =>
            {
                Assert.Equal(count == 1 ? "success" : null, repeat.Result);
                Assert.Equal(count == 1 ? [] : ["admin_result_count"], repeat.Diagnostics);
            });
        }
    }

    // The second row is a timer that fires 1 ms before the clock reads the whole window.
    [Theory]
    [InlineData(120000, 0)]
    [InlineData(119999, 1)]
    public async Task Given_CallThatDoesNotReturn_When_WindowEnds_Then_RepeatSaysSo(int elapsed, int early)
    {
        var clock = new AutoClock();
        var run = await RunAsync("C0", (_, _) => { clock.Elapse(elapsed, early); return new TaskCompletionSource<List<CreateTopicReport>>().Task; }, clock: clock)
            .WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken);
        Assert.All(run.Worker.Repeats, repeat =>
        {
            Assert.False(repeat.Terminal);
            Assert.Equal(["action_window_elapsed"], repeat.Diagnostics);
        });
        Assert.All(Read(run.Output).Repeats, repeat => Assert.True(repeat.Attempted));
    }

    [Fact]
    public async Task Given_StopWhileTheCallIsPending_When_Captured_Then_RepeatSaysCancelled()
    {
        using var stopping = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        var run = await RunAsync("C0", (_, _) => { stopping.Cancel(); return new TaskCompletionSource<List<CreateTopicReport>>().Task; }, stopping: stopping)
            .WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken);
        Assert.Equal(["action_cancelled"], run.Worker.Repeats[0].Diagnostics);
    }

    [Fact]
    public async Task Given_CallThatCancelsItself_When_WindowIsOpen_Then_RepeatDoesNotSayElapsed()
    {
        var run = await RunAsync("C0", (_, _) => throw new OperationCanceledException("synthetic"));
        Assert.All(run.Worker.Repeats, repeat => Assert.Equal(["action:OperationCanceledException"], repeat.Diagnostics));
    }

    // Construction takes part of the 120000 ms window. A call is made only while some of the window is left.
    [Theory]
    [InlineData(0, true)]
    [InlineData(119999, true)]
    [InlineData(120000, false)]
    [InlineData(120001, false)]
    [InlineData(240000, false)]
    public async Task Given_WindowUsedByConstruction_When_Captured_Then_CallNeedsTimeLeft(int elapsed, bool called)
    {
        var clock = new AutoClock();
        var calls = 0;
        var run = await RunAsync("C0", (method, _) => { calls++; return Reply(method, 1); }, clock: clock,
            construct: () => clock.Elapse(elapsed));
        Assert.Equal(called ? 5 : 0, calls);
        Assert.All(run.Worker.Repeats, repeat => Assert.Equal(called ? [] : ["action_window_elapsed"], repeat.Diagnostics));
        Assert.All(Read(run.Output).Repeats, repeat => Assert.Equal(called, repeat.Attempted));
    }

    [Fact]
    public async Task Given_CleanupFailure_When_WorkerRuns_Then_LaterRepeatsAreNotAttemptedAndOfferRunsOnceAfterThem()
    {
        var events = new List<string>();
        var run = await RunAsync("C0", (method, _) => { events.Add("call"); return Reply(method, 1); },
            offer: log => { events.Add("offer"); return Admin().Client; }, disposeFailure: true);
        Assert.Equal(["call", "offer"], events);
        Assert.Equal([true, false, false, false, false], Read(run.Output).Repeats.Select(repeat => repeat.Attempted));
        events.Clear();
        await RunAsync("C0", (method, _) => { events.Add("call"); return Reply(method, 1); },
            offer: log => { events.Add("offer"); return Admin().Client; });
        Assert.Equal(["call", "call", "call", "call", "call", "offer"], events);
    }

    // The fifth call, the offer client's start and its disposal are the last three places a stop can arrive.
    [Theory]
    [InlineData("fifth call", 0)]
    [InlineData("offer start", 1)]
    [InlineData("offer disposal", 1)]
    public async Task Given_StopLateInTheStage_When_WorkerRuns_Then_ThereIsNoAdminLine(string at, int offers)
    {
        using var stopping = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        int calls = 0, started = 0;
        var run = await RunAsync("C0", (method, _) =>
        {
            if (++calls == 5 && at == "fifth call") stopping.Cancel();
            return Reply(method, 1);
        }, stopping: stopping, offer: log =>
        {
            started++;
            log(Line("ApiKey Metadata (3) Versions 0..9"));
            if (at == "offer start") stopping.Cancel();
            IAdminClient client = Admin().Client;
            if (at == "offer disposal") ((Recorder)(object)client).Disposing = stopping.Cancel;
            return client;
        });
        Assert.Equal((5, offers), (calls, started));
        Assert.DoesNotContain(ProbeV2AdminCalls.Marker, run.Output, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Given_RecordOverTheLimit_When_WorkerRuns_Then_ThereIsNoAdminLineAndRepeatsStand()
    {
        // A non-ASCII character takes six bytes when escaped, so 64 full entries pass the 262144 bytes.
        List<ConfigEntryResult> entries = [.. Enumerable.Range(0, 64).Select(index => new ConfigEntryResult
        { Name = index.ToString(System.Globalization.CultureInfo.InvariantCulture) + new string('\u00e9', 120), Value = new string('\u00e9', 256) })];
        var run = await RunAsync("C2", (_, _) => Task.FromResult(new List<DescribeConfigsResult>
        { new() { ConfigResource = new(), Entries = entries.ToDictionary(entry => entry.Name) } }));
        Assert.DoesNotContain(ProbeV2AdminCalls.Marker, run.Output, StringComparison.Ordinal);
        Assert.Contains("probe_v2_admin_record_failed", run.Logs, StringComparison.Ordinal);
        Assert.All(run.Worker.Repeats, repeat => Assert.Equal("success", repeat.Result));
        Assert.True(run.Worker.CleanupSucceeded);
    }

    [Theory]
    [InlineData("start")]
    [InlineData("disposal")]
    public async Task Given_FailingOfferClient_When_WorkerRuns_Then_TheLineStillFormsAndRepeatsStand(string at)
    {
        var run = await RunAsync("C0", (method, _) => Reply(method, 1), offer: log =>
        {
            if (at == "start") throw new InvalidOperationException("synthetic");
            log(Line("ApiKey Metadata (3) Versions 0..9"));
            IAdminClient client = Admin().Client;
            ((Recorder)(object)client).Disposing = () => throw new InvalidOperationException("synthetic");
            return client;
        });
        Assert.Equal(at == "start" ? "not_observed" : "observed", Read(run.Output).Offer.Status);
        Assert.All(run.Worker.Repeats, repeat => Assert.Equal("success", repeat.Result));
        Assert.True(run.Worker.CleanupSucceeded);
    }

    [Fact]
    public async Task Given_OfferClientThatHangsOnDisposal_When_Read_Then_TheReadStillEnds()
    {
        using var release = new ManualResetEventSlim();
        ProbeV2Offer offer = await ProbeV2AdminCalls.ReadOfferAsync((_, log) =>
        {
            log(Line("ApiKey Metadata (3) Versions 0..9"));
            IAdminClient client = Admin().Client;
            ((Recorder)(object)client).Disposing = () => release.Wait(TimeSpan.FromSeconds(30));
            return client;
        }, new Dictionary<string, string>(), TimeProvider.System, TimeSpan.FromMilliseconds(100), TimeSpan.FromMilliseconds(100),
            TestContext.Current.CancellationToken).WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        release.Set();
        Assert.Equal("observed", offer.Status);
    }

    // The reply's lines come one after another. Stopping at Metadata would report the later calls as not offered.
    [Fact]
    public async Task Given_LaterLineWithinTheQuietPeriod_When_Read_Then_ItIsKeptAndALineAtDisposalIsNot()
    {
        using var clock = new ManualClock();
        Action<LogMessage>? log = null;
        Task<ProbeV2Offer> read = ProbeV2AdminCalls.ReadOfferAsync((_, handler) =>
        {
            log = handler;
            handler(Line("ApiKey Metadata (3) Versions 0..9"));
            IAdminClient client = Admin().Client;
            ((Recorder)(object)client).Disposing = () => handler(Line("ApiKey DescribeConfigs (32) Versions 0..1"));
            return client;
        }, new Dictionary<string, string>(), clock, TimeSpan.FromMilliseconds(100), TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        while (!read.IsCompleted && clock.Now < 900) await clock.StepAsync(100);
        log!(Line("ApiKey CreateTopics (19) Versions 0..4"));
        while (!read.IsCompleted && clock.Now < 5000) await clock.StepAsync(100);
        ProbeV2Offer offer = await read;
        Assert.Equal((new ProbeV2ApiVersions(0, 4), null), (offer.CreateTopics, offer.DescribeConfigs));
        Assert.Equal(1900, clock.Now);
    }

    // The production offer client with the validated producer settings. The mock speaks no TLS, so no version
    // reply arrives here. The test shows that the client's log reaches the reader and not librdkafka's own logger.
    [Fact]
    public async Task Given_ProductionSessionFactory_When_OfferClientStarts_Then_ItsLogGoesToTheReader()
    {
        using var cluster = new ProbeV2MockCluster(1);
        var (factory, settings) = ProductionFactory("C0", cluster);
        settings["client.id"] = "synthetic-offer";
        settings["debug"] = "feature";
        var logged = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        using IDisposable client = factory.OfferClient(settings, _ => logged.TrySetResult(), TestContext.Current.CancellationToken);
        await logged.Task.WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
    }

    private static (ProbeV2SessionFactory Factory, Dictionary<string, string> Settings) ProductionFactory(string configuration, ProbeV2MockCluster cluster)
    {
        ProbeV2Options options = ProbeV2OptionsTests.Options("D01", configuration, "action");
        var services = new ServiceCollection();
        services.AddSingleton<IKafkaTokenProvider, SyntheticTokens>();
        services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, value =>
        { value.NamespaceName = options.NamespaceName; value.ClientId = options.PodName; });
        services.AddParchwellKafkaAuthentication(value =>
        {
            value.ClientId = options.WorkloadIdentityClientId;
            value.TenantId = "00000000-0000-0000-0000-000000000004";
            value.TokenFilePath = "/unopened/synthetic-token";
        });
        ServiceProvider provider = services.BuildServiceProvider();
        var factory = new ProbeV2SessionFactory(provider.GetRequiredService<KafkaAuthenticationFactory>(), options);
        var settings = provider.GetRequiredService<KafkaConfigurationFactory>().CreateLoadGenProducer().Configuration
            .ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal);
        settings["bootstrap.servers"] = cluster.BootstrapServers;
        return (factory, settings);
    }

    [Theory]
    [InlineData(64, 128, 256, false, false)]
    [InlineData(65, 128, 256, false, true)]
    [InlineData(1, 129, 1, false, true)]
    [InlineData(1, 1, 257, false, true)]
    [InlineData(1, 1, 257, true, false)]
    [InlineData(0, 1, 1, false, false)]
    public void Given_ConfigEntries_When_Recorded_Then_LimitsAndFlagsApply(int count, int name, int value, bool sensitive, bool truncated)
    {
        var entries = Enumerable.Range(0, count).Select(index => new ConfigEntryResult
        {
            Name = index.ToString("D" + name.ToString(System.Globalization.CultureInfo.InvariantCulture), System.Globalization.CultureInfo.InvariantCulture),
            Value = new string('v', value), IsSensitive = sensitive, IsDefault = true, IsReadOnly = false
        });
        (IReadOnlyList<ProbeV2ConfigEntry> recorded, bool cut) = ProbeV2AdminCalls.ConfigEntries(
            new() { ConfigResource = new(), Entries = entries.ToDictionary(entry => entry.Name) });
        Assert.Equal((Math.Min(count, 64), truncated), (recorded.Count, cut));
        Assert.All(recorded, entry =>
        {
            Assert.InRange(entry.Name.Length, 1, 128);
            Assert.Equal(sensitive ? null : Math.Min(value, 256), entry.Value?.Length);
            Assert.Equal((true, false, sensitive), (entry.IsDefault, entry.IsReadOnly, entry.IsSensitive));
        });
    }

    [Fact]
    public void Given_SurrogatePairAtTheCut_When_Recorded_Then_ItIsNotSplit()
    {
        var entry = new ConfigEntryResult { Name = "n", Value = new string('v', 255) + "\U0001F600" };
        (IReadOnlyList<ProbeV2ConfigEntry> recorded, _) = ProbeV2AdminCalls.ConfigEntries(
            new() { ConfigResource = new(), Entries = new() { [entry.Name] = entry } });
        Assert.Equal(new string('v', 255), recorded[0].Value);
    }

    // A different range for each call, so that no two keys can change places.
    [Fact]
    public async Task Given_AllFourLines_When_Read_Then_EachCallGetsItsOwnVersions()
    {
        ProbeV2Offer offer = await ProbeV2AdminCalls.ReadOfferAsync((_, log) =>
        {
            log(Line("ApiKey Metadata (3) Versions 1..2"));
            log(Line("ApiKey CreateTopics (19) Versions 3..4"));
            log(Line("ApiKey CreatePartitions (37) Versions 5..6"));
            log(Line("ApiKey DescribeConfigs (32) Versions 7..8"));
            return Admin().Client;
        }, new Dictionary<string, string>(), new AutoClock(), TimeSpan.FromMilliseconds(100), TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        Assert.Equal(new("observed", new(1, 2), new(3, 4), new(5, 6), new(7, 8)), offer);
    }

    [Fact]
    public async Task Given_D01Action_When_WorkerRuns_Then_TheLineAndOfferClientFollowTheContract()
    {
        var run = await RunAsync("C0", (method, _) => Reply(method, 1));
        string line = run.Output.Split('\n').Single(value => value.StartsWith(ProbeV2AdminCalls.Marker, StringComparison.Ordinal));
        using JsonDocument document = JsonDocument.Parse(line[ProbeV2AdminCalls.Marker.Length..]);
        JsonElement root = document.RootElement;
        string[] topKeys = ["schema_version", "mode", "synthetic", "run_id", "scenario_id", "configuration_id", "stage", "source_commit",
            "job_name", "pod_name", "pod_uid", "service_account", "offer", "control", "repeats"];
        string[] offerKeys = ["status", "metadata", "create_topics", "create_partitions", "describe_configs"];
        string[] versionKeys = ["min_version", "max_version"];
        string[] repeatKeys = ["repeat", "call", "target", "requested_partitions", "replication_factor", "request_timeout_ms", "attempted",
            "config_entries", "config_entries_truncated"];
        Assert.Equal(topKeys, Names(root));
        Assert.Equal(offerKeys, Names(root.GetProperty("offer")));
        Assert.Equal(versionKeys, Names(root.GetProperty("offer").GetProperty("metadata")));
        Assert.Equal(repeatKeys, Names(root.GetProperty("repeats")[0]));
        ProbeV2Options options = ProbeV2OptionsTests.Options("D01", "C0", "action");
        Assert.Equal([options.RunId, "D01", "C0", "action", options.SourceCommit, options.JobName, options.PodName, options.PodUid, "loadgen"],
            Names(root).Skip(3).Take(9).Select(name => root.GetProperty(name).GetString()));
        // The offer client has a repeat's settings, its own client id and the debug context.
        var expected = new Dictionary<string, string>(run.Worker.Repeats[0].Settings, StringComparer.Ordinal)
        { ["client.id"] = options.PodName + "-offer", ["debug"] = "feature" };
        Assert.Equal(expected.OrderBy(pair => pair.Key, StringComparer.Ordinal), run.OfferSettings!.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.True(expected.Count > 2);
    }

    [Fact]
    public async Task Given_NoClientCanBeBuilt_When_WorkerRuns_Then_TheLineStillFormsWithoutAnOffer()
    {
        var run = await RunAsync("C0", (method, _) => Reply(method, 1), construct: () => throw new InvalidOperationException("synthetic"));
        ProbeV2AdminRecord record = Read(run.Output);
        Assert.Equal(ProbeV2AdminCalls.NotObserved, record.Offer);
        Assert.Null(run.OfferSettings);
        Assert.All(record.Repeats, repeat => Assert.False(repeat.Attempted));
        Assert.Equal(5, record.Repeats.Count);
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
        using (JsonDocument document = JsonDocument.Parse(lines[1][ProbeV2AdminCalls.Marker.Length..]))
        {
            string[] entryKeys = ["name", "value", "is_default", "is_read_only", "is_sensitive"];
            Assert.Equal(entryKeys, Names(document.RootElement.GetProperty("repeats")[0].GetProperty("config_entries")[0]));
        }
        ProbeV2AdminRecord record = Read(lines[1]);
        Assert.Equal((2, "probe_v2_admin", true, "D01", "C2", "loadgen"),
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
        // A send that never starts, here for want of metadata, keeps the diagnostic it had before D01.
        var unready = await RunAsync("C0", (_, _) => null, item: "B08", partitions: 31);
        Assert.All(unready.Worker.Repeats, repeat => Assert.Equal(["metadata_partition_input", "action_window_elapsed"], repeat.Diagnostics));
    }

    [Fact]
    public async Task Given_OwnerConfiguration_When_WorkerRuns_Then_ControlComesFirst()
    {
        var events = new List<string>();
        IReadOnlyDictionary<string, string>? controlSettings = null;
        List<(string Topic, int Partition, string Key, string Value)> sends = [];
        Func<IReadOnlyDictionary<string, string>, IProducer<byte[], byte[]>> control = settings =>
        {
            controlSettings = settings;
            return ControlClient(arguments =>
            {
                events.Add("control");
                var target = (TopicPartition)arguments[0]!;
                var message = (Message<byte[], byte[]>)arguments[1]!;
                sends.Add((target.Topic, target.Partition.Value, System.Text.Encoding.UTF8.GetString(message.Key), System.Text.Encoding.UTF8.GetString(message.Value)));
                Report((Action<DeliveryReport<byte[], byte[]>>)arguments[2]!, ErrorCode.NoError, PersistenceStatus.Persisted);
            });
        };
        var run = await RunAsync("C3", (method, _) => { events.Add("call"); return Reply(method, 1); }, control: control);
        ProbeV2Options options = ProbeV2OptionsTests.Options("D01", "C3", "action");
        Assert.Equal(["control", "call", "call", "call", "call", "call"], events);
        Assert.Equal(("document-events", 0, $"D01:C3:{options.RunId}:control", $"D01:C3:{options.RunId}:control"), Assert.Single(sends));
        var expected = new Dictionary<string, string>(run.Worker.Repeats[0].Settings, StringComparer.Ordinal)
        { ["client.id"] = options.PodName + "-control" };
        Assert.Equal(expected.OrderBy(pair => pair.Key, StringComparer.Ordinal), controlSettings!.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.Equal(new ProbeV2Control("delivered", null, null), Read(run.Output).Control);

        events.Clear();
        controlSettings = null;
        var plain = await RunAsync("C0", (method, _) => { events.Add("call"); return Reply(method, 1); }, control: control);
        Assert.Equal(["call", "call", "call", "call", "call"], events);
        Assert.Null(controlSettings);
        Assert.Null(Read(plain.Output).Control);
    }

    // The last row has no code, so it stands for a client that cannot be built.
    [Theory]
    [InlineData(ErrorCode.NoError, PersistenceStatus.Persisted, "delivered", null, null)]
    [InlineData(ErrorCode.TopicAuthorizationFailed, PersistenceStatus.NotPersisted, "refused", 29, "broker")]
    [InlineData(ErrorCode.Unknown, PersistenceStatus.NotPersisted, "refused", -1, "broker")]
    [InlineData(ErrorCode.Local_MsgTimedOut, PersistenceStatus.NotPersisted, "no_answer", -192, "local")]
    [InlineData(ErrorCode.NoError, PersistenceStatus.PossiblyPersisted, "no_answer", null, null)]
    [InlineData(null, PersistenceStatus.NotPersisted, "no_answer", null, null)]
    public async Task Given_ControlReport_When_Recorded_Then_OutcomeIsExact(ErrorCode? code, PersistenceStatus status,
        string outcome, int? recorded, string? origin)
    {
        Func<IReadOnlyDictionary<string, string>, IProducer<byte[], byte[]>> control = _ => code is null
            ? throw new InvalidOperationException(Host)
            : ControlClient(arguments => Report((Action<DeliveryReport<byte[], byte[]>>)arguments[2]!, code.Value, status));
        var run = await RunAsync("C3", (method, _) => Reply(method, 1), control: control);
        Assert.Equal(new ProbeV2Control(outcome, recorded, origin), Read(run.Output).Control);
        // The control result changes no repeat and no cleanup state, and the host name stays out of every output.
        Assert.Equal(5, run.Worker.Repeats.Count);
        Assert.All(run.Worker.Repeats, repeat => Assert.Equal("success", repeat.Result));
        Assert.True(run.Worker.CleanupSucceeded);
        Assert.DoesNotContain(Host, run.Output + run.Logs, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData(ErrorCode.Local_QueueFull, -184, "local")]
    [InlineData(ErrorCode.TopicAuthorizationFailed, null, null)]
    public async Task Given_SendThatThrows_When_Recorded_Then_ItIsNotARefusal(ErrorCode thrown, int? code, string? origin)
    {
        ProbeV2Control result = await ProbeV2AdminCalls.SendControlAsync(
            () => ControlClient(_ => throw new KafkaException(new Error(thrown))), "synthetic", new AutoClock(),
            TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        Assert.Equal(new ProbeV2Control("no_answer", code, origin), result);
    }

    [Fact]
    public async Task Given_NoControlReport_When_ThirtySecondsPass_Then_ItIsNoAnswer()
    {
        var clock = new AutoClock();
        bool closed = false;
        Task<ProbeV2Control> send = ProbeV2AdminCalls.SendControlAsync(() =>
        {
            IProducer<byte[], byte[]> client = ControlClient(_ => { });
            ((Recorder)(object)client).Disposing = () => closed = true;
            return client;
        }, "synthetic", clock, TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        clock.Elapse(29999);
        // An early timeout finishes on another thread, after the client is closed. So give it time to do that.
        await Assert.ThrowsAsync<TimeoutException>(() => send.WaitAsync(TimeSpan.FromMilliseconds(500), TestContext.Current.CancellationToken));
        Assert.False(closed);
        clock.Elapse(1);
        Assert.Equal(new ProbeV2Control("no_answer", null, null), await send.WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken));
        Assert.True(closed);
    }

    [Fact]
    public async Task Given_StopWhileTheControlIsPending_When_Sent_Then_ItStops()
    {
        using var stopping = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => ProbeV2AdminCalls.SendControlAsync(
            () => ControlClient(_ => stopping.Cancel()), "synthetic", new AutoClock(), TimeSpan.FromSeconds(10), stopping.Token)
            .WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken));
    }

    [Theory]
    [InlineData("hang")]
    [InlineData("failure")]
    public async Task Given_ControlClientThatDoesNotClose_When_Sent_Then_TheResultStands(string close)
    {
        using var release = new ManualResetEventSlim();
        ProbeV2Control result = await ProbeV2AdminCalls.SendControlAsync(() =>
        {
            IProducer<byte[], byte[]> client = ControlClient(arguments =>
                Report((Action<DeliveryReport<byte[], byte[]>>)arguments[2]!, ErrorCode.NoError, PersistenceStatus.Persisted));
            ((Recorder)(object)client).Disposing = () =>
            {
                if (close == "failure") throw new InvalidOperationException("synthetic");
                release.Wait(TimeSpan.FromSeconds(30));
            };
            return client;
        }, "synthetic", TimeProvider.System, TimeSpan.FromMilliseconds(100), TestContext.Current.CancellationToken)
            .WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        release.Set();
        Assert.Equal(new ProbeV2Control("delivered", null, null), result);
    }

    // The production control client is built by the same factory as the offer client. Its build must not throw.
    [Fact]
    public async Task Given_ProductionSessionFactory_When_ControlClientStarts_Then_ItIsAProducer()
    {
        using var cluster = new ProbeV2MockCluster(1);
        var (factory, settings) = ProductionFactory("C3", cluster);
        using IProducer<byte[], byte[]> client = factory.ControlClient(settings, TestContext.Current.CancellationToken);
        Assert.NotNull(client.Name);
        await Task.CompletedTask;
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
        }, new Dictionary<string, string>(), clock, TimeSpan.FromMilliseconds(300), TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        while (clock.Now < milliseconds && !read.IsCompleted) await clock.StepAsync(Math.Min(100, milliseconds - (int)clock.Now));
        if (ended) Assert.Equal(ProbeV2AdminCalls.NotObserved, await read.WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken));
        else
        {
            Assert.False(read.IsCompleted);
            await clock.StepAsync(1);
            Assert.Equal(ProbeV2AdminCalls.NotObserved, await read.WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken));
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

    private static List<string> Names(JsonElement element) => [.. element.EnumerateObject().Select(property => property.Name)];

    private static object Reply(string method, int count) => method switch
    {
        "CreateTopicsAsync" => Task.FromResult(Enumerable.Range(0, count).Select(_ => new CreateTopicReport()).ToList()),
        "CreatePartitionsAsync" => Task.FromResult(Enumerable.Range(0, count).Select(_ => new CreatePartitionsReport()).ToList()),
        _ => Task.FromResult(Enumerable.Range(0, count).Select(_ => new DescribeConfigsResult { ConfigResource = new(), Entries = [] }).ToList())
    };

    private static IProducer<byte[], byte[]> ControlClient(Action<object?[]> produce)
    {
        IProducer<byte[], byte[]> client = DispatchProxy.Create<IProducer<byte[], byte[]>, Recorder>();
        ((Recorder)(object)client).Answer = (method, arguments) => { if (method == "Produce") produce(arguments); return null; };
        return client;
    }

    private static void Report(Action<DeliveryReport<byte[], byte[]>> handler, ErrorCode code, PersistenceStatus status) =>
        handler(new DeliveryReport<byte[], byte[]> { Error = new Error(code, Host), Status = status });

    private static LogMessage Line(string text) => new("client", SyslogLevel.Debug, "APIVERSION", text);

    private static ProbeV2AdminRecord Read(string output) => ProbeV2Wire.Read<ProbeV2AdminRecord>(
        System.Text.Encoding.UTF8.GetBytes(output.Split('\n').Single(line => line.StartsWith(ProbeV2AdminCalls.Marker, StringComparison.Ordinal))
            [ProbeV2AdminCalls.Marker.Length..].TrimEnd('\r')), ProbeV2AdminCalls.MaxRecordBytes);

    private static (IAdminClient Client, Recorder Recorder) Admin(Func<string, object?[], object?>? answer = null)
    {
        IAdminClient client = DispatchProxy.Create<IAdminClient, Recorder>();
        var recorder = (Recorder)(object)client;
        recorder.Answer = answer ?? ((method, _) => method == "DescribeConfigsAsync" ? Task.FromResult(new List<DescribeConfigsResult>()) : Task.CompletedTask);
        return (client, recorder);
    }

    private static async Task<(ProbeV2Worker Worker, string Output, string Logs, IReadOnlyDictionary<string, string>? OfferSettings)> RunAsync(
        string configuration, Func<string, object?[], object?> answer, string item = "D01", CancellationTokenSource? stopping = null,
        AutoClock? clock = null, Action? construct = null, Func<Action<LogMessage>, IDisposable>? offer = null, bool disposeFailure = false, int partitions = 32,
        Func<IReadOnlyDictionary<string, string>, IProducer<byte[], byte[]>>? control = null)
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
        clock ??= new AutoClock();
        var sessions = new ProbeV2SessionFactory(
            (_, _, _) =>
            {
                construct?.Invoke();
                IProducer<byte[], byte[]> producer = DispatchProxy.Create<IProducer<byte[], byte[]>, Silent>();
                if (disposeFailure) ((Silent)(object)producer).Disposing = () => throw new InvalidOperationException("synthetic");
                return producer;
            },
            (_, _, _) => throw new InvalidOperationException("synthetic"),
            (_, _, _) => [.. Enumerable.Range(0, partitions)],
            admin: _ => Admin(answer).Client,
            offerClient: (settings, log, _) =>
            {
                offerSettings = settings;
                if (offer is not null) return offer(log);
                log(Line($"{Host}:9093 ApiKey Metadata (3) Versions 0..9"));
                log(Line("ApiKey CreateTopics (19) Versions 0..4"));
                return Admin().Client;
            },
            controlClient: (settings, _) => control is not null ? control(settings)
                : ControlClient(arguments => Report((Action<DeliveryReport<byte[], byte[]>>)arguments[2]!, ErrorCode.NoError, PersistenceStatus.Persisted)));
        var worker = new ProbeV2Worker(options, sessions, new ProbeV2Inputs(options, clock), clock);
        using var output = new StringWriter();
        using var logs = new StringWriter();
        CancellationToken token = stopping?.Token ?? TestContext.Current.CancellationToken;
        try { await worker.ExecuteAsync(resolved, output, logs, token); }
        catch (OperationCanceledException) when (stopping is { IsCancellationRequested: true }) { }
        return (worker, output.ToString(), logs.ToString(), offerSettings);
    }

    private sealed class SyntheticTokens : IKafkaTokenProvider
    {
        public AccessToken GetToken(string scope, CancellationToken cancellationToken) => new("synthetic-token", DateTimeOffset.UtcNow.AddHours(1));
    }

    public class Recorder : DispatchProxy
    {
        internal List<(string Method, object?[] Arguments)> Calls { get; } = [];
        internal Func<string, object?[], object?> Answer { get; set; } = (_, _) => null;
        internal Action? Disposing { get; set; }
        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
        {
            if (targetMethod!.Name == "Dispose") { Disposing?.Invoke(); return null; }
            Calls.Add((targetMethod.Name, args!));
            return Answer(targetMethod.Name, args!);
        }
    }

    public class Silent : DispatchProxy
    {
        internal Action? Disposing { get; set; }
        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
        {
            if (targetMethod!.Name == "Dispose") Disposing?.Invoke();
            return null;
        }
    }

    // Every wait of one second or less passes at once. A longer limit fires only when the test elapses it.
    private sealed class AutoClock : TimeProvider
    {
        private long timestamp;
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => Interlocked.Read(ref timestamp);
        private readonly List<Timer> limits = [];
        internal void Elapse(long milliseconds, long early = 0)
        {
            long now = Interlocked.Add(ref timestamp, milliseconds);
            now += early;
            Timer[] due;
            lock (limits)
            {
                due = [.. limits.Where(timer => timer.Due <= now)];
                limits.RemoveAll(timer => timer.Due <= now);
            }
            foreach (Timer timer in due) timer.Fire();
        }
        public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
        {
            if (dueTime >= TimeSpan.Zero && dueTime <= TimeSpan.FromSeconds(1))
            {
                Interlocked.Add(ref timestamp, (long)dueTime.TotalMilliseconds);
                ThreadPool.QueueUserWorkItem(_ => callback(state));
                return new Timer(callback, state, long.MaxValue);
            }
            var limit = new Timer(callback, state, dueTime < TimeSpan.Zero ? long.MaxValue : GetTimestamp() + (long)dueTime.TotalMilliseconds);
            lock (limits) limits.Add(limit);
            return limit;
        }
        private sealed class Timer(TimerCallback callback, object? state, long due) : ITimer
        {
            internal long Due { get; private set; } = due;
            internal void Fire() => callback(state);
            public bool Change(TimeSpan dueTime, TimeSpan period) => true;
            public void Dispose() => Due = long.MaxValue;
            public ValueTask DisposeAsync() { Dispose(); return ValueTask.CompletedTask; }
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
