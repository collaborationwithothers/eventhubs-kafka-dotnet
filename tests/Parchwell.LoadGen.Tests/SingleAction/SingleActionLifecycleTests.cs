using Parchwell.LoadGen.Tests.Host;
using System.Reflection;
using System.Text.Json;
using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Configuration;
using Parchwell.Kafka.Statistics;
using Parchwell.LoadGen.Common.Monitoring;
using Parchwell.LoadGen.SingleAction;
using Parchwell.Scenarios;
using Xunit;

namespace Parchwell.LoadGen.Tests.SingleAction;

#pragma warning disable CA1707
public sealed class SingleActionLifecycleTests
{
    [Fact]
    public async Task Given_FiveFreshClients_When_HostSucceeds_Then_CapturePrecedesStopDisposeAndLastReceipt()
    {
        using var fixture = new Fixture();
        int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host);
        Assert.Equal(0, exit);
        Assert.Equal(5, fixture.NativeClients.Count);
        Assert.All(fixture.NativeClients, native => { Assert.Equal(1, native.ProduceCalls); Assert.Equal(1, native.DisposeCalls); });
        Assert.Equal(["registration", "client-1", "client-2", "client-3", "client-4", "client-5", "capture", "stop", "dispose", "completion"], fixture.Events);
        using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
        JsonElement[] repeats = capture.RootElement.GetProperty("repeats").EnumerateArray().ToArray();
        Assert.Equal([1, 2, 3, 4, 5], repeats.Select(repeat => repeat.GetProperty("repeat").GetInt32()));
        Assert.Equal(["pod-1-r1", "pod-1-r2", "pod-1-r3", "pod-1-r4", "pod-1-r5"], repeats.Select(repeat => repeat.GetProperty("client_id").GetString()));
        Assert.All(repeats, repeat => Assert.Equal("success", repeat.GetProperty("result").GetString()));
        Assert.All(repeats, repeat => Assert.Equal(0, repeat.GetProperty("client_errors_dropped").GetInt64()));
        using JsonDocument completion = JsonDocument.Parse(fixture.Publication.Completion!);
        Assert.Equal(5, completion.RootElement.GetProperty("repeats_attempted").GetInt32());
        Assert.Equal(0, completion.RootElement.GetProperty("handler_exit_code").GetInt32());
        Assert.True(completion.RootElement.GetProperty("cleanup_completed").GetBoolean());
    }

    [Fact]
    public async Task Given_stalled_monitoring_drain_When_host_finishes_Then_scientific_cleanup_and_receipt_succeed()
    {
        using var fixture = new Fixture(holdMonitoring: true);
        try
        {
            await fixture.MonitorStarted.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
            int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host)
                .WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
            Assert.Equal(0, exit);
            Assert.Equal(["registration", "client-1", "client-2", "client-3", "client-4", "client-5", "capture", "stop", "dispose", "completion"], fixture.Events);
            Assert.NotNull(fixture.Publication.Completion);
            Assert.Empty(fixture.MonitorStore!.Objects);
        }
        finally { fixture.ReleaseMonitor.TrySetResult(); }
    }

    [Theory]
    [InlineData("registration")]
    [InlineData("capture")]
    [InlineData("stop")]
    [InlineData("dispose")]
    [InlineData("client_cleanup")]
    [InlineData("capture_limit")]
    [InlineData("completion")]
    public async Task Given_PublicationOrCleanupFailure_When_HostEnds_Then_NoSuccessfulFinalReceipt(string failure)
    {
        using var fixture = new Fixture(failure);
        int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host);
        Assert.Equal(1, exit);
        Assert.Null(fixture.Publication.Completion);
        Assert.Contains("stop", fixture.Events);
        Assert.Contains("dispose", fixture.Events);
        if (failure == "client_cleanup")
        {
            Assert.Single(fixture.NativeClients);
            using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
            Assert.Equal(5, capture.RootElement.GetProperty("repeats").GetArrayLength());
        }
        if (failure == "capture_limit")
        {
            Assert.Equal(5, fixture.NativeClients.Count);
            using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
            Assert.Equal(5, capture.RootElement.GetProperty("repeats").GetArrayLength());
            Assert.All(capture.RootElement.GetProperty("repeats").EnumerateArray(), repeat =>
            {
                Assert.True(repeat.GetProperty("terminal").GetBoolean());
                Assert.Equal("success", repeat.GetProperty("result").GetString());
                Assert.Contains(repeat.GetProperty("diagnostics").EnumerateArray(), diagnostic => diagnostic.GetString() == "capture_limit");
            });
        }
    }

    [Fact]
    public async Task Given_PostDeliveryErrorBursts_When_HostEnds_Then_EachRepeatCountsItsOwnOmissionAndCompletes()
    {
        using var fixture = new Fixture("error_burst");
        int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host);
        Assert.Equal(0, exit);
        Assert.Equal(5, fixture.NativeClients.Count);
        Assert.All(fixture.NativeClients, native => Assert.Equal(1, native.DisposeCalls));
        using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
        var repeats = capture.RootElement.GetProperty("repeats");
        Assert.Equal(5, repeats.GetArrayLength());
        Assert.All(repeats.EnumerateArray(), repeat =>
        {
            Assert.True(repeat.GetProperty("terminal").GetBoolean());
            Assert.Equal("success", repeat.GetProperty("result").GetString());
            Assert.Equal(64, repeat.GetProperty("client_errors").GetArrayLength());
            Assert.Equal(1, repeat.GetProperty("client_errors_dropped").GetInt64());
            Assert.DoesNotContain(repeat.GetProperty("diagnostics").EnumerateArray(), diagnostic => diagnostic.GetString() == "capture_limit");
        });
        using JsonDocument completion = JsonDocument.Parse(fixture.Publication.Completion!);
        Assert.Equal(5, completion.RootElement.GetProperty("repeats_attempted").GetInt32());
        Assert.Equal(0, completion.RootElement.GetProperty("handler_exit_code").GetInt32());
        Assert.True(completion.RootElement.GetProperty("cleanup_completed").GetBoolean());
    }

    [Fact]
    public async Task Given_BrokerDenial_When_AllCaptureAndCleanupSucceed_Then_StillPublishesCompletion()
    {
        using var fixture = new Fixture("broker");
        int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host);
        Assert.Equal(0, exit);
        Assert.NotNull(fixture.Publication.Completion);
        using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
        Assert.All(capture.RootElement.GetProperty("repeats").EnumerateArray(), repeat => Assert.Equal("error", repeat.GetProperty("result").GetString()));
        Assert.Equal(5, fixture.NativeClients.Sum(native => native.ProduceCalls));
    }

    [Theory]
    [InlineData("ProcessLifetimeSeconds", 1919)]
    [InlineData("PostTerminalStatisticsSeconds", 19)]
    [InlineData("CleanupSeconds", 9)]
    [InlineData("RegistrationUploadSeconds", 29)]
    [InlineData("CaptureUploadSeconds", 29)]
    [InlineData("HostCleanupSeconds", 9)]
    [InlineData("ReceiptUploadSeconds", 29)]
    [InlineData("PollSliceMs", 99)]
    [InlineData("MaxCaptureBytes", 134217727)]
    [InlineData("MaxRegistrationBytes", 65535)]
    [InlineData("MaxCompletionBytes", 65535)]
    [InlineData("MaxStatisticsReportBytes", 262143)]
    [InlineData("MaxStatisticsReports", 63)]
    [InlineData("MaxClientErrors", 63)]
    [InlineData("MaxErrorBytes", 4095)]
    [InlineData("MaxDiagnostics", 99)]
    [InlineData("MaxDiagnosticBytes", 2047)]
    [InlineData("CallbackQueueCapacity", 127)]
    [InlineData("MaxSettingsKeys", 127)]
    [InlineData("MaxSettingsBytes", 16383)]
    [InlineData("MaxNonmatchingRecords", 4095)]
    [InlineData("MaxInputDepth", 31)]
    public void Given_ChangedFixedBudget_When_Validating_Then_RejectsEveryLiteral(string property, int wrong)
    {
        var options = SingleActionCaptureTests.Options();
        options.Validate();
        typeof(SingleActionHostOptions).GetProperty(property)!.SetValue(options, wrong);
        Assert.Throws<InvalidOperationException>(options.Validate);
    }

    [Theory]
    [InlineData("RunId", "Run")]
    [InlineData("SourceCommit", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")]
    [InlineData("ScenarioId", "A01")]
    [InlineData("ConfigurationId", "C9")]
    [InlineData("JobName", "another-job")]
    [InlineData("PodName", "Invalid")]
    [InlineData("PodUid", "")]
    [InlineData("BlobContainer", "ledger")]
    [InlineData("BlobEndpoint", "http://example.blob.core.windows.net/")]
    [InlineData("NamespaceName", "azure-reserved")]
    public void Given_InvalidCoordinate_When_Validating_Then_Rejects(string property, string wrong)
    {
        var options = SingleActionCaptureTests.Options();
        typeof(SingleActionHostOptions).GetProperty(property)!.SetValue(options, wrong);
        Assert.Throws<InvalidOperationException>(options.Validate);
    }

    [Fact]
    public async Task Given_CommittedF04C3With66CallbacksAndNoDelivery_When_HostCaptures_Then_CountsDroppedErrorsAndPublishesCompletion()
    {
        using var fixture = new Fixture(firstRule: true);
        int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host);
        Assert.Equal(0, exit);
        Assert.Equal(5, fixture.NativeClients.Count);
        Assert.All(fixture.NativeClients, native =>
        {
            Assert.Equal(1, native.ProduceCalls);
            Assert.Equal(1, native.DisposeCalls);
        });
        using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
        JsonElement[] repeats = capture.RootElement.GetProperty("repeats").EnumerateArray().ToArray();
        Assert.Equal(5, repeats.Length);
        Assert.All(repeats, repeat =>
        {
            Assert.True(repeat.GetProperty("terminal").GetBoolean());
            Assert.Equal("error", repeat.GetProperty("result").GetString());
            Assert.Equal(-196, repeat.GetProperty("error").GetProperty("code").GetInt32());
            Assert.Equal(64, repeat.GetProperty("client_errors").GetArrayLength());
            Assert.Equal(2, repeat.GetProperty("client_errors_dropped").GetInt64());
            Assert.DoesNotContain(repeat.GetProperty("diagnostics").EnumerateArray(), diagnostic => diagnostic.GetString() == "capture_limit");
        });
        using JsonDocument completion = JsonDocument.Parse(fixture.Publication.Completion!);
        Assert.Equal(5, completion.RootElement.GetProperty("repeats_attempted").GetInt32());
        Assert.Equal(0, completion.RootElement.GetProperty("handler_exit_code").GetInt32());
        Assert.True(completion.RootElement.GetProperty("cleanup_completed").GetBoolean());
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task Given_LogCapDuringCleanup_When_HostEnds_Then_OnlyCleanupFailurePreventsCompletion(bool cleanupThrows)
    {
        using var fixture = new Fixture(cleanupThrows ? "client_cleanup_logs" : "log_cap");
        int exit = await SingleActionHost.RunAsync(hostFactory: () => fixture.Host);
        Assert.Equal(cleanupThrows ? 1 : 0, exit);
        Assert.Equal(cleanupThrows, fixture.Publication.Completion is null);
        Assert.Equal(cleanupThrows ? 1 : 5, fixture.NativeClients.Count);
        string output = fixture.Logs.ToString();
        Assert.Equal(cleanupThrows ? 1 : 5, output.Split("single_action_client_log_capped", StringSplitOptions.None).Length - 1);
        string frozen = fixture.Logs.ToString();
        foreach (var native in fixture.NativeClients) native.Capture.Log(new("N", SyslogLevel.Error, "F", "after freeze"));
        Assert.Equal(frozen, fixture.Logs.ToString());
        using JsonDocument capture = JsonDocument.Parse(fixture.Publication.Capture!);
        Assert.All(capture.RootElement.GetProperty("repeats").EnumerateArray(), repeat =>
            Assert.DoesNotContain(repeat.GetProperty("diagnostics").EnumerateArray(), diagnostic => diagnostic.GetString() == "capture_limit"));
    }

    private sealed class Fixture : IDisposable
    {
        internal List<string> Events { get; } = [];
        internal List<NativeProducer> NativeClients { get; } = [];
        internal RecordingPublication Publication { get; }
        internal TestHost Host { get; }
        internal StringWriter Logs { get; } = new();
        internal TaskCompletionSource MonitorStarted { get; } = new(TaskCreationOptions.RunContinuationsAsynchronously);
        internal TaskCompletionSource ReleaseMonitor { get; } = new(TaskCreationOptions.RunContinuationsAsynchronously);
        internal NativeMonitoringFixture? MonitorStore { get; private set; }
        internal Fixture(string? failure = null, bool firstRule = false, bool holdMonitoring = false)
        {
            var clock = new SingleActionCaptureTests.AdvancingClock();
            var options = SingleActionCaptureTests.Options();
            if (holdMonitoring) options.HostCleanupSeconds = 1;
            options.ScenarioId = "F04";
            options.ConfigurationId = firstRule ? "C3" : "C1";
            options.JobName = firstRule ? "run-1-f04-c3-single" : "run-1-f04-c1-single";
            options.BlobContainer = "ledger";
            string root = AppContext.BaseDirectory;
            while (!File.Exists(Path.Combine(root, "Parchwell.slnx"))) root = Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
            options.ScenarioRoot = root;
            Publication = new RecordingPublication(Events, failure);
            var services = new ServiceCollection();
            services.AddSingleton<IOptions<SingleActionHostOptions>>(Microsoft.Extensions.Options.Options.Create(options));
            services.AddSingleton(options);
            services.AddSingleton<TimeProvider>(holdMonitoring ? new DeadlineClock(clock) : clock);
            MonitorStore = NativeMonitoringFixture.Register(services, options.RunId, options.ScenarioId, options.ConfigurationId,
                options.JobName, options.PodUid, options.SourceCommit, "ledger/synthetic/capture.json");
            if (holdMonitoring)
            {
                var identity = new KafkaNativeMonitoringIdentity(options.RunId, options.ConfigurationId, options.ScenarioId,
                    options.ConfigurationId, options.JobName, options.PodUid, options.SourceCommit);
                var coordinator = new KafkaNativeMonitoringCoordinator(MonitorStore!, new KafkaStatisticsMetrics(), clock, identity,
                    () => { MonitorStarted.TrySetResult(); return ReleaseMonitor.Task; });
                var monitoring = new NativeMonitoringHost(coordinator, "ledger/synthetic/capture.json");
                KafkaNativeMonitoringLifetime lifetime = monitoring.Begin(new KafkaStatisticsIdentity(options.ScenarioId, options.RunId,
                    KafkaClientRole.LoadGenProducer, "synthetic-client"))!;
                lifetime.MarkBuilt();
                monitoring.Capture(lifetime, "{}", 1);
                services.AddSingleton(monitoring);
            }
            services.AddSingleton<ISingleActionPublication>(Publication);
            services.AddSingleton<IHostApplicationLifetime, Lifetime>();
            services.AddParchwellScenarios(value =>
            {
                value.MaxDocumentCharacters = 1048576; value.MaxNestingDepth = 32;
                value.MaxScalarCharacters = 65536; value.MaxParserEvents = 100000;
            });
            services.AddSingleton<IScenarioSource>(new SingleActionScenarioSource(root));
            foreach (KafkaClientRole role in Enum.GetValues<KafkaClientRole>()) services.AddParchwellKafka(role, value =>
            { value.NamespaceName = options.NamespaceName; value.ClientId = options.PodName; value.EnrichmentGroupId = "single-action-run-1-f04-c1"; });
            services.AddSingleton(new SingleActionSessionFactory((_, capture, _) =>
            {
                IProducer<byte[], byte[]> producer = DispatchProxy.Create<IProducer<byte[], byte[]>, NativeProducer>();
                var native = (NativeProducer)(object)producer;
                native.Capture = capture;
                native.ThrowCleanup = failure is "client_cleanup" or "client_cleanup_logs";
                native.LogOnCleanup = failure is "log_cap" or "client_cleanup_logs";
                native.FirstRule = firstRule;
                native.BrokerError = failure == "broker";
                native.StatisticsOverflowAfterDelivery = failure == "capture_limit";
                native.ErrorBurstAfterDelivery = failure == "error_burst";
                NativeClients.Add(native);
                native.Ordinal = NativeClients.Count;
                Events.Add("client-" + NativeClients.Count);
                return producer;
            }, (_, _, _) => throw new InvalidOperationException("unexpected_consumer")));
            services.AddSingleton(provider => new SingleActionWorker(options, provider.GetRequiredService<SingleActionSessionFactory>(),
                Publication, clock, clientLogOutput: Logs));
            Host = new(services.BuildServiceProvider(), Events, failure);
        }
        public void Dispose() { Host.DisposeProvider(); Logs.Dispose(); }
    }
    private sealed class DeadlineClock(SingleActionCaptureTests.AdvancingClock clock) : TimeProvider
    {
        public override long TimestampFrequency => clock.TimestampFrequency;
        public override long GetTimestamp() => clock.GetTimestamp();
        public override DateTimeOffset GetUtcNow() => clock.GetUtcNow();
        public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period) =>
            dueTime == TimeSpan.FromMilliseconds(100)
                ? clock.CreateTimer(callback, state, dueTime, period)
                : TimeProvider.System.CreateTimer(callback, state, dueTime, period);
    }
    internal sealed class RecordingPublication(List<string> events, string? failure) : ISingleActionPublication
    {
        internal byte[]? Capture;
        internal byte[]? Completion;
        public Task WriteAsync(string path, ReadOnlyMemory<byte> bytes, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            string kind = path.Contains("registrations/", StringComparison.Ordinal) ? "registration" : path.EndsWith("capture.json", StringComparison.Ordinal) ? "capture" : "completion";
            events.Add(kind);
            if (failure == kind) throw new IOException("synthetic_write_failure");
            if (kind == "capture") Capture = bytes.ToArray();
            if (kind == "completion") Completion = bytes.ToArray();
            return Task.CompletedTask;
        }
    }
    internal sealed class TestHost(ServiceProvider services, List<string> events, string? failure) : IHost
    {
        public IServiceProvider Services => services;
        public Task StartAsync(CancellationToken cancellationToken = default) => Task.CompletedTask;
        public Task StopAsync(CancellationToken cancellationToken = default)
        {
            events.Add("stop");
            return failure == "stop" ? Task.FromException(new IOException("synthetic_stop_failure")) : Task.CompletedTask;
        }
        public void Dispose()
        {
            events.Add("dispose");
            if (failure == "dispose") throw new IOException("synthetic_dispose_failure");
            services.Dispose();
        }
        internal void DisposeProvider() => services.Dispose();
    }
    private sealed class Lifetime : IHostApplicationLifetime
    {
        public CancellationToken ApplicationStarted => CancellationToken.None;
        public CancellationToken ApplicationStopping => CancellationToken.None;
        public CancellationToken ApplicationStopped => CancellationToken.None;
        public void StopApplication() { }
    }
    public class NativeProducer : DispatchProxy
    {
        internal SingleActionCapture Capture = null!;
        internal int ProduceCalls, DisposeCalls;
        internal int Ordinal;
        internal bool ThrowCleanup, BrokerError, StatisticsOverflowAfterDelivery, ErrorBurstAfterDelivery, FirstRule, LogOnCleanup;
        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
        {
            if (targetMethod?.Name == "Produce")
            {
                ProduceCalls++;
                Assert.Equal(new TopicPartition(FirstRule ? "document-events" : "document-state", new Partition(0)), args![0]);
                var message = (Message<byte[], byte[]>)args[1]!;
                Assert.Equal($"F04:{(FirstRule ? "C3" : "C1")}:run-1:r{Ordinal}", System.Text.Encoding.UTF8.GetString(message.Key));
                Assert.Equal(1000, message.Value.Length);
                if (FirstRule)
                {
                    for (int index = 0; index < 66; index++) Capture.Error(new Error(ErrorCode.Local_Fail));
                    return null;
                }
                ((Action<DeliveryReport<byte[], byte[]>>)args[2]!)(new() { Error = new Error(BrokerError ? ErrorCode.TopicAuthorizationFailed : ErrorCode.NoError) });
                if (StatisticsOverflowAfterDelivery)
                    for (int index = 0; index < 65; index++) Capture.Statistics("{}");
                if (ErrorBurstAfterDelivery)
                    for (int index = 0; index < 65; index++) Capture.Error(new Error(ErrorCode.Local_Fail));
                return null;
            }
            if (targetMethod?.Name == "Dispose")
            {
                DisposeCalls++;
                if (LogOnCleanup) Task.Run(() =>
                {
                    for (int index = 0; index < 161; index++) Capture.Log(new("N", SyslogLevel.Error, "F", new string('x', 988)));
                }).GetAwaiter().GetResult();
                if (ThrowCleanup) throw new IOException("synthetic_client_cleanup_failure");
                return null;
            }
            throw new NotSupportedException(targetMethod?.Name);
        }
    }
}
