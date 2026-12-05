using System.Text.Json;
using System.Text.RegularExpressions;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
[Trait("Tier", "Docker")]
public sealed class VerifierRehearsalStartLineTests
{
    private const string Run = "rehearsal-run";
    private const string Topic = "document-events";
    private const string Namespace = "Parchwell.Verifier.Tests.Component.Rehearsal.";
    private static readonly string Commit = new('a', 40);

    // R1.6: the verifier host must start-line against a local SASL_SSL broker and name each broker as librdkafka does (plan section 2),
    // because the producer's statistics check later compares those names. The names are in the broker inventory the start line writes.
    [Fact]
    public async Task Given_LocalBroker_When_VerifierStartLineRuns_Then_BrokerNamesCarrySaslSsl()
    {
        string directory = Path.Combine(Path.GetTempPath(), "rehearsal-start-line-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        var fixture = new OAuthKafkaFixture();
        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(420));
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(deadline.Token, TestContext.Current.CancellationToken);
        string diagnostics = string.Empty;
        try
        {
            await fixture.StartAsync(linked.Token);
            await CreateTopicAsync(fixture, linked.Token);
            string ca = Path.Combine(directory, "ca.pem");
            string store = Path.Combine(directory, "store");
            await File.WriteAllTextAsync(ca, fixture.Certificate, linked.Token);

            RehearsalHostProcess.Result result = await RehearsalHostProcess.RunAsync(Namespace + nameof(VerifierRehearsalHost), StartLineEnvironment(fixture, ca, store),
                TimeSpan.FromMinutes(5), linked.Token);

            Assert.True(result.ExitCode == 0, $"exit {result.ExitCode}\n{result.Output}\n{result.Error}");
            string prefix = $"{Run}/C0/r1/";
            foreach (string name in new[] { "start-line.json", "consumer-start.json", "broker-inventory.json", "start-line-completion.json" })
                Assert.True(File.Exists(Path.Combine(store, "verifier", prefix + name)), "missing " + name);
            using JsonDocument inventory = JsonDocument.Parse(await File.ReadAllBytesAsync(Path.Combine(store, "verifier", prefix + "broker-inventory.json"), linked.Token));
            JsonElement[] brokers = inventory.RootElement.GetProperty("brokers").EnumerateArray().ToArray();
            Assert.NotEmpty(brokers);
            foreach (JsonElement broker in brokers)
                Assert.Matches(new Regex(@"\Asasl_ssl://127\.0\.0\.1:[0-9]+/1\z", RegexOptions.CultureInvariant, TimeSpan.FromSeconds(1)), broker.GetProperty("name").GetString());
            using JsonDocument startLine = JsonDocument.Parse(await File.ReadAllBytesAsync(Path.Combine(store, "verifier", prefix + "start-line.json"), linked.Token));
            Assert.Equal(32, startLine.RootElement.GetProperty("partition_highs").GetArrayLength());
        }
        finally
        {
            using var diagnosticDeadline = new CancellationTokenSource(TimeSpan.FromSeconds(10));
            diagnostics = await fixture.DiagnosticsAsync(diagnosticDeadline.Token);
            using var cleanupDeadline = new CancellationTokenSource(TimeSpan.FromSeconds(30));
            await fixture.DisposeAsync().AsTask().WaitAsync(cleanupDeadline.Token);
            Directory.Delete(directory, true);
            Assert.NotNull(diagnostics);
        }
    }

    private static async Task CreateTopicAsync(OAuthKafkaFixture fixture, CancellationToken cancellationToken)
    {
        Azure.Core.AccessToken token = new RehearsalTokenProvider(TimeProvider.System).GetToken(string.Empty, cancellationToken);
        var config = new AdminClientConfig
        {
            BootstrapServers = fixture.BootstrapServers,
            SecurityProtocol = SecurityProtocol.SaslSsl,
            SaslMechanism = SaslMechanism.OAuthBearer,
            SslCaPem = fixture.Certificate
        };
        using IAdminClient admin = new AdminClientBuilder(config)
            .SetOAuthBearerTokenRefreshHandler((client, _) => client.OAuthBearerSetToken(token.Token, token.ExpiresOn.ToUnixTimeMilliseconds(), "rehearsal-workload-client"))
            .Build();
        await admin.CreateTopicsAsync([new TopicSpecification { Name = Topic, NumPartitions = 32, ReplicationFactor = 1 }],
            new CreateTopicsOptions { RequestTimeout = TimeSpan.FromSeconds(30), OperationTimeout = TimeSpan.FromSeconds(30) }).WaitAsync(cancellationToken);
    }

    // The values of the rendered start-line Job of a consumer scenario (charts/parchwell values.yaml, runtime.bounds), with a synthetic namespace.
    private static Dictionary<string, string?> StartLineEnvironment(OAuthKafkaFixture fixture, string ca, string store)
    {
        string loadgenJob = $"{Run}-c0-r1-loadgen", job = $"{Run}-c0-r1-start-line", repeat = $"{Run}/C0/r1/";
        string blob = "https://rehearsal.blob.core.windows.net/";
        return new Dictionary<string, string?>
        {
            [RehearsalHostSettings.HostVariable] = "1",
            [RehearsalHostSettings.BootstrapVariable] = fixture.BootstrapServers,
            [RehearsalHostSettings.CaVariable] = ca,
            [RehearsalHostSettings.StoreVariable] = store,
            [RehearsalHostSettings.ArgumentsVariable] = "[]",
            ["Verifier__MaxOutputBytes"] = "16777216", ["Verifier__MaxDiagnosticsPerCheck"] = "100", ["Verifier__MaxDiagnosticBytes"] = "2048",
            ["Verifier__CleanupTimeout"] = "00:00:10", ["Verifier__IoTimeout"] = "00:00:10", ["Verifier__MaxInputDepth"] = "32",
            ["Verifier__ScenarioLoadOptions__MaxDocumentCharacters"] = "1048576", ["Verifier__ScenarioLoadOptions__MaxNestingDepth"] = "32",
            ["Verifier__ScenarioLoadOptions__MaxScalarCharacters"] = "65536", ["Verifier__ScenarioLoadOptions__MaxParserEvents"] = "100000",
            ["Verifier__Mode"] = "start-line", ["Verifier__ScenarioId"] = "C01", ["Verifier__ConfigurationId"] = "C0", ["Verifier__RunId"] = Run,
            ["Verifier__Phase"] = "C0", ["Verifier__JobName"] = job, ["Verifier__VerifierCommit"] = Commit, ["Verifier__BlobServiceUri"] = blob,
            ["Verifier__VerifierContainer"] = "verifier", ["Verifier__LedgerContainer"] = "ledger", ["Verifier__ConsumerRecordContainer"] = "consumer-record",
            ["Verifier__VerifierClientId"] = "rehearsal-verifier-pod",
            ["Verifier__TokenTimeout"] = "00:00:10", ["Verifier__MetadataTimeout"] = "00:00:10", ["Verifier__WatermarkTimeout"] = "00:00:10",
            ["Verifier__PollSlice"] = "00:00:00.100", ["Verifier__BlobIoTimeout"] = "00:00:30", ["Verifier__MaxPartitions"] = "32", ["Verifier__ScenarioRoot"] = "/app",
            ["Verifier__NamespaceName"] = "rehearsal", ["Verifier__Repeat"] = "1", ["Verifier__ExpectedInstanceId"] = loadgenJob,
            ["Verifier__RepeatPrefix"] = repeat, ["Verifier__ArtifactPrefix"] = repeat + "producer/",
            ["Verifier__StartLineOutputName"] = repeat + "start-line.json", ["Verifier__BrokerInventoryOutputName"] = repeat + "broker-inventory.json",
            ["Verifier__StartLineInputName"] = repeat + "start-line.json", ["Verifier__ResultOutputName"] = repeat + "result.json",
            ["Verifier__ProcessLifetime"] = "00:02:00",
            ["PARCHWELL_SOURCE_COMMIT"] = Commit, ["PARCHWELL_JOB_NAME"] = job, ["PARCHWELL_POD_NAME"] = "rehearsal-verifier-pod", ["PARCHWELL_POD_UID"] = "rehearsal-verifier-uid",
            ["Telemetry__ConnectionString"] = "InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=http://127.0.0.1:1/",
            ["Telemetry__ServiceName"] = "Parchwell.Verifier", ["Telemetry__ServiceInstanceId"] = "rehearsal-verifier-pod", ["Telemetry__ScenarioId"] = "C01", ["Telemetry__RunId"] = Run,
            ["NativeMonitoring__BlobEndpoint"] = blob, ["NativeMonitoring__BlobContainer"] = "native-monitoring", ["NativeMonitoring__RunId"] = Run,
            ["NativeMonitoring__Phase"] = "C0", ["NativeMonitoring__ScenarioId"] = "C01", ["NativeMonitoring__ConfigurationId"] = "C0", ["NativeMonitoring__JobName"] = job,
            ["NativeMonitoring__PodUid"] = "rehearsal-verifier-uid", ["NativeMonitoring__SourceCommit"] = Commit
        };
    }
}
#pragma warning restore CA1707
