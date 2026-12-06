using System.Text.Json;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Parchwell.LoadGen.Tests.Host;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
[Trait("Tier", "Docker")]
[Trait("Tier", "Slow")]
public sealed class LoadGenRehearsalDockerTests
{
    private const string RunId = "rehearsal-run";
    private const string Pod = "rehearsal-loadgen-pod";

    // The C01 profile offers 4 attempts per second for 150 seconds. The test proves the production worker, with only
    // the replacements of the rehearsal host, passes its admission check, produces to a SASL_SSL OAUTHBEARER broker,
    // publishes its artifacts and writes the completion receipt that the repeat's later steps read.
    [Fact]
    public async Task Given_C01Repeat_When_LoadGenHostRuns_Then_CompletionWritten()
    {
        string work = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-docker-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(work);
        string store = Path.Combine(work, "store");
        string ca = Path.Combine(work, "ca.pem");
        var broker = new RehearsalOAuthKafkaFixture();
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        deadline.CancelAfter(TimeSpan.FromMinutes(12));
        LoadGenRehearsalProcessTests.ChildResult? result = null;
        try
        {
            await broker.StartAsync(deadline.Token);
            await File.WriteAllTextAsync(ca, broker.Certificate, deadline.Token);
            await CreateTopicAsync(broker, deadline.Token);

            Dictionary<string, string> environment = ChartEnvironment(Path.Combine(work, "output"));
            result = await LoadGenRehearsalProcessTests.RunChildAsync("Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost", child =>
            {
                foreach ((string key, string value) in environment) child[key] = value;
                child[RehearsalEnvironment.HostVariable] = "1";
                child[RehearsalEnvironment.BootstrapVariable] = broker.BootstrapServers;
                child[RehearsalEnvironment.CaVariable] = ca;
                child[RehearsalEnvironment.StoreVariable] = store;
            }, TimeSpan.FromMinutes(10));

            Assert.True(result.ExitCode == 0, "exit " + result.ExitCode + "\n" + result.Output);
            string producer = Path.Combine(store, "ledger", RunId, "C0", "r1", "producer", Pod);
            Assert.True(File.Exists(Path.Combine(producer, "registration.json")), "registration.json missing\n" + result.Output);
            foreach (string name in new[] { "ledger.jsonl", "manifest.json", "statistics.jsonl", "request-lifecycle.jsonl", "capabilities.json", "index.json" })
                Assert.True(File.Exists(Path.Combine(producer, "publication", name)), name + " missing\n" + result.Output);
            using JsonDocument completion = JsonDocument.Parse(await File.ReadAllBytesAsync(Path.Combine(producer, "completion.json"), deadline.Token));
            Assert.Equal("loadgen", completion.RootElement.GetProperty("mode").GetString());
            Assert.Equal(0, completion.RootElement.GetProperty("handler_exit_code").GetInt32());
            Assert.Equal("C01", completion.RootElement.GetProperty("identity").GetProperty("scenario_id").GetString());
            Assert.NotEmpty(Directory.EnumerateFiles(Path.Combine(store, "native-monitoring"), "*", SearchOption.AllDirectories));
        }
        finally
        {
            try
            {
                using var diagnostics = new CancellationTokenSource(TimeSpan.FromSeconds(10));
                if (result is null || result.ExitCode != 0)
                    Console.Error.WriteLine(await broker.DiagnosticsAsync(diagnostics.Token));
            }
            finally
            {
                await broker.DisposeAsync();
                if (Directory.Exists(work)) Directory.Delete(work, recursive: true);
            }
        }
    }

    // The chart's loadgen Job environment for one C01 C0 repeat. Fixed bounds are the values of
    // charts/parchwell/values.yaml, runtime.bounds.loadgen and scenario_parsing, which the rendered Job copies as
    // LoadGen__<key>; pod identity is the pod name, as the chart's field references set it. The Blob endpoint is a
    // synthetic account address that no host contacts.
    private static Dictionary<string, string> ChartEnvironment(string output)
    {
        Dictionary<string, string> values = LoadGenHostProcessTests.CreateInputs(output);
        foreach (string key in new[] { "AZURE_TENANT_ID", "AZURE_CLIENT_ID", "AZURE_FEDERATED_TOKEN_FILE" }) values.Remove(key);
        var bounds = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["MaxDocumentCharacters"] = "1048576", ["MaxNestingDepth"] = "32", ["MaxScalarCharacters"] = "65536", ["MaxParserEvents"] = "100000",
            ["MaxAttempts"] = "186000", ["MaxPayloadBytes"] = "900000", ["MaxRowBytes"] = "16384", ["MaxManifestBytes"] = "67108864",
            ["MaxLedgerBytes"] = "268435456", ["MaxLedgerReadbackBytes"] = "268435456", ["LedgerQueueCapacity"] = "8192",
            ["EvidenceQueueCapacity"] = "2048", ["MaxReportBytes"] = "1048576", ["MaxSnapshotCharacters"] = "1048576",
            ["MaxEvidenceFileBytes"] = "134217728", ["MaxDiagnostics"] = "100", ["MaxBrokerSeries"] = "64",
            ["MaxArtifactBytes"] = "268435456", ["MaxAggregateArtifactBytes"] = "1073741824", ["MaxScheduleLateness"] = "00:00:01",
            ["ProducerDrainTimeout"] = "00:05:00", ["LedgerDrainTimeout"] = "00:00:10", ["EvidenceCompletionTimeout"] = "00:00:20",
            ["StatisticsCompletionTimeout"] = "00:00:20", ["UploadTimeout"] = "00:00:30", ["CleanupTimeout"] = "00:00:10",
            ["ProcessLifetimeTimeout"] = "00:15:00", ["RequireStatisticsEvidence"] = "true", ["RequireRequestEvidence"] = "false",
            ["EnrichmentGroupId"] = "a01-unused-enrichment"
        };
        foreach ((string key, string value) in bounds) values["LoadGen__" + key] = value;
        foreach (string key in new[] { "ExpectedInstanceId", "ActualInstanceId", "PodName", "ClientId" }) values["LoadGen__" + key] = Pod;
        values["LoadGen__ScenarioId"] = "C01";
        values["LoadGen__ConfigurationId"] = "C0";
        values["LoadGen__Phase"] = "C0";
        values["LoadGen__RunId"] = RunId;
        values["LoadGen__RepeatNumber"] = "1";
        values["LoadGen__JobName"] = RunId + "-c0-r1-loadgen";
        values["LoadGen__PodUid"] = "rehearsal-pod-uid";
        values["LoadGen__NamespaceName"] = "rehearsal";
        values["LoadGen__BlobEndpoint"] = "https://rehearsal.blob.core.windows.net";
        LoadGenHostProcessTests.SyncNativeMonitoring(values);
        return values;
    }

    private static async Task CreateTopicAsync(RehearsalOAuthKafkaFixture broker, CancellationToken cancellationToken)
    {
        var tokens = new RehearsalTokenProvider(TimeProvider.System);
        var configuration = new AdminClientConfig
        {
            BootstrapServers = broker.BootstrapServers,
            SecurityProtocol = SecurityProtocol.SaslSsl,
            SaslMechanism = SaslMechanism.OAuthBearer,
            SslCaPem = broker.Certificate
        };
        using IAdminClient admin = new AdminClientBuilder(configuration)
            .SetOAuthBearerTokenRefreshHandler((client, _) =>
            {
                Azure.Core.AccessToken token = tokens.GetToken(string.Empty, CancellationToken.None);
                client.OAuthBearerSetToken(token.Token, token.ExpiresOn.ToUnixTimeMilliseconds(), RehearsalKafka.WorkloadClientId,
                    new Dictionary<string, string>(StringComparer.Ordinal));
            })
            .Build();
        await admin.CreateTopicsAsync([new TopicSpecification { Name = "document-events", NumPartitions = 32, ReplicationFactor = 1 }],
            new CreateTopicsOptions { RequestTimeout = TimeSpan.FromSeconds(20), OperationTimeout = TimeSpan.FromSeconds(20) })
            .WaitAsync(cancellationToken);
    }
}
#pragma warning restore CA1707
