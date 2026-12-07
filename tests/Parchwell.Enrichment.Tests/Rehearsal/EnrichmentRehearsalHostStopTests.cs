using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Xunit;

namespace Parchwell.Enrichment.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
/// <summary>
/// Settles offline that the local rehearsal host turns SIGTERM into the production stop path, which is what the C02 rehearsal relies on:
/// the runner's emulated <c>kubectl delete pod</c> sends SIGTERM to this process (infra/scripts/phase/rehearsal.py, <c>Emulator.delete_pod</c>),
/// as the kubelet does to a container's main process.
/// </summary>
public sealed class EnrichmentRehearsalHostStopTests : IDisposable
{
    private const string RunId = "c02-rehearsal-1";
    private const string Topic = "document-events";
    private readonly string storeRoot = Path.Combine(Path.GetTempPath(), "rehearsal-host-stop-" + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        if (Directory.Exists(storeRoot)) Directory.Delete(storeRoot, recursive: true);
    }

    // The C02 subject has a stop declared (scenarios/C02/scenario.yaml, consumer_processing.configurations.C0.stop), so the worker arms the stop
    // after Subscribe, records stop_observed when the host's stopping token fires, closes the consumer and writes the stop receipt in place of
    // completion.json. The rehearsal's verifier judges the repeat from exactly these files, so a host that ended on SIGTERM without them would
    // make every C02 rehearsal fail. The test starts the production member against a SASL_SSL broker and ends it the way the runner does.
    [Fact]
    [Trait("Tier", "Docker")]
    public async Task Given_C02Subject_When_SentSigterm_Then_WritesStopRowAndReceiptAndExitsZero()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancel);
        deadline.CancelAfter(TimeSpan.FromMinutes(4));
        await using var broker = new RehearsalOAuthKafkaFixture();
        try { await broker.StartAsync(deadline.Token); }
        catch { Assert.Fail(await broker.DiagnosticsAsync(CancellationToken.None)); throw; }
        await CreateTopicAsync(broker, deadline.Token);

        Directory.CreateDirectory(storeRoot);
        string caFile = Path.Combine(storeRoot, "ca.pem");
        await File.WriteAllTextAsync(caFile, broker.Certificate, deadline.Token);
        const string job = RunId + "-c0-r1-consumer-subject";
        const string pod = job + "-abcde";
        using Process host = StartHost(SubjectEnvironment(job, pod, broker.BootstrapServers, caFile));
        var output = new StringBuilder();
        host.OutputDataReceived += (_, data) => { if (data.Data is not null) lock (output) output.AppendLine(data.Data); };
        host.ErrorDataReceived += (_, data) => { if (data.Data is not null) lock (output) output.AppendLine(data.Data); };
        host.BeginOutputReadLine();
        host.BeginErrorReadLine();
        var files = new RehearsalFileStore(storeRoot);
        string prefix = $"{RunId}/C0/r1/consumer/{pod}/";
        try
        {
            while (!Rows(files, prefix).Any(row => Kind(row) == "partition_event"))
            {
                if (host.HasExited) Assert.Fail("host exited " + host.ExitCode + "\n" + Captured(output));
                await Task.Delay(TimeSpan.FromMilliseconds(250), deadline.Token);
            }

            SendSigterm(host.Id);
            using var wait = CancellationTokenSource.CreateLinkedTokenSource(deadline.Token);
            wait.CancelAfter(TimeSpan.FromSeconds(90));
            try { await host.WaitForExitAsync(wait.Token); }
            catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
            {
                Assert.Fail("the host did not end within 90 s of SIGTERM\n" + Captured(output));
            }

            host.WaitForExit();
        }
        finally
        {
            if (!host.HasExited) host.Kill(entireProcessTree: true);
        }

        Assert.True(host.ExitCode == 0, "exit code " + host.ExitCode.ToString(CultureInfo.InvariantCulture) + "\n" + Captured(output));
        List<string> kinds = [.. Rows(files, prefix).Select(Kind)];
        Assert.Single(kinds, kind => kind == "stop_observed");
        // Close hands the consumer's partitions back after the stop row, and its callbacks append partition events behind it.
        Assert.All(kinds[(kinds.IndexOf("stop_observed") + 1)..], kind => Assert.Equal("partition_event", kind));
        using JsonDocument receipt = JsonDocument.Parse(files.ReadAll(FileConsumerRecordStore.Container, prefix + "stop-receipt.json"));
        Assert.Equal("consumer_stop_receipt", receipt.RootElement.GetProperty("kind").GetString());
        Assert.Equal("close", receipt.RootElement.GetProperty("shutdown_mode").GetString());
        Assert.Empty(files.List(FileConsumerRecordStore.Container, prefix + "completion.json"));
    }

    private static string Captured(StringBuilder output)
    {
        lock (output) return output.ToString();
    }

    private static string Kind(string row)
    {
        using JsonDocument document = JsonDocument.Parse(row);
        return document.RootElement.GetProperty("kind").GetString() ?? string.Empty;
    }

    private static List<string> Rows(RehearsalFileStore files, string prefix) =>
        [.. files.List(FileConsumerRecordStore.Container, prefix + "record/")
            // Only whole lines count: the member may be appending while the test reads.
            .SelectMany(name => Encoding.UTF8.GetString(files.ReadAll(FileConsumerRecordStore.Container, name)) is var text
                ? text[..(text.LastIndexOf('\n') + 1)].Split('\n', StringSplitOptions.RemoveEmptyEntries) : [])];

    // The host starts the way the rehearsal runner starts it: dotnet <test assembly> -class <host class>, with the host variables in the environment.
    private static Process StartHost(IReadOnlyDictionary<string, string> environment)
    {
        string assembly = Path.Combine(AppContext.BaseDirectory, "Parchwell.Enrichment.Tests.dll");
        if (!File.Exists(assembly)) throw new FileNotFoundException("rehearsal_host_assembly_missing", assembly);
        var start = new ProcessStartInfo("dotnet") { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
        start.ArgumentList.Add(assembly);
        start.ArgumentList.Add("-noColor");
        start.ArgumentList.Add("-class");
        start.ArgumentList.Add(typeof(EnrichmentRehearsalHost).FullName!);
        start.Environment[EnrichmentRehearsalHost.HostVariable] = "1";
        start.Environment[EnrichmentRehearsalHost.ArgsVariable] = "[\"--consumer-processing\"]";
        foreach (KeyValuePair<string, string> variable in environment) start.Environment[variable.Key] = variable.Value;
        return Process.Start(start) ?? throw new InvalidOperationException("rehearsal_host_start_failed");
    }

    // The runner sends SIGTERM with os.kill. The BCL Process class can only send SIGKILL, so the test calls libc kill, as ConsumerSelfSignal does,
    // instead of starting a CLI tool (docs/adr/ADR-020.md: tests may start only this repository's own built workers).
    private const int Sigterm = 15;

    private static void SendSigterm(int processId) => Assert.Equal(0, Kill(processId, Sigterm));

#pragma warning disable SYSLIB1054
    [System.Runtime.InteropServices.DllImport("libc", EntryPoint = "kill", ExactSpelling = true, SetLastError = true)]
    private static extern int Kill(int pid, int signal);
#pragma warning restore SYSLIB1054

    // The environment the chart renders for a consumer member Job (charts/parchwell/templates/_consumer.tpl), with the pod fields
    // that Kubernetes would fill, plus the rehearsal host variables.
    private Dictionary<string, string> SubjectEnvironment(string job, string pod, string bootstrap, string caFile)
    {
        const string blobEndpoint = "https://rehearsal.blob.core.windows.net/";
        string commit = new('a', 40);
        string uid = Guid.NewGuid().ToString("D");
        return new Dictionary<string, string>
        {
            [EnrichmentRehearsalHost.BootstrapVariable] = bootstrap,
            [EnrichmentRehearsalHost.CaVariable] = caFile,
            [EnrichmentRehearsalHost.StoreVariable] = storeRoot,
            ["NativeMonitoring__BlobEndpoint"] = blobEndpoint,
            ["NativeMonitoring__BlobContainer"] = "native-monitoring",
            ["NativeMonitoring__RunId"] = RunId,
            ["NativeMonitoring__ScenarioId"] = "C02",
            ["NativeMonitoring__JobName"] = job,
            ["NativeMonitoring__PodUid"] = uid,
            ["NativeMonitoring__SourceCommit"] = commit,
            ["NativeMonitoring__Phase"] = "C0",
            ["NativeMonitoring__ConfigurationId"] = "C0",
            ["Telemetry__ConnectionString"] = "InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=https://localhost/",
            ["Telemetry__ServiceName"] = "Parchwell.Enrichment",
            ["Telemetry__ServiceInstanceId"] = pod,
            ["Telemetry__ScenarioId"] = "C02",
            ["Telemetry__RunId"] = RunId,
            ["PARCHWELL_SOURCE_COMMIT"] = commit,
            ["PARCHWELL_JOB_NAME"] = job,
            ["PARCHWELL_POD_NAME"] = pod,
            ["PARCHWELL_POD_UID"] = uid,
            ["PARCHWELL_NODE_NAME"] = "rehearsal-node",
            ["ConsumerProcessing__RunId"] = RunId,
            ["ConsumerProcessing__ScenarioId"] = "C02",
            ["ConsumerProcessing__Phase"] = "C0",
            ["ConsumerProcessing__RepeatNumber"] = "1",
            ["ConsumerProcessing__Role"] = "subject",
            ["ConsumerProcessing__JobName"] = job,
            ["ConsumerProcessing__SourceCommit"] = commit,
            ["ConsumerProcessing__NamespaceName"] = "rehearsal",
            ["ConsumerProcessing__BlobEndpoint"] = blobEndpoint,
            ["ConsumerProcessing__PodName"] = pod,
            ["ConsumerProcessing__PodUid"] = uid,
            ["ConsumerProcessing__NodeName"] = "rehearsal-node"
        };
    }

    // The broker auto-creates one-partition topics, and the member subscribes to the topic by name, so the 32 partitions of the
    // scenario are created first. The admin client authenticates with the same synthetic token the broker's validator accepts.
    private static async Task CreateTopicAsync(RehearsalOAuthKafkaFixture broker, CancellationToken cancellationToken)
    {
        var token = new RehearsalSyntheticToken().GetToken("rehearsal", cancellationToken);
        var configuration = new AdminClientConfig
        {
            BootstrapServers = broker.BootstrapServers,
            SecurityProtocol = SecurityProtocol.SaslSsl,
            SaslMechanism = SaslMechanism.OAuthBearer,
            SslCaPem = broker.Certificate
        };
        using IAdminClient admin = new AdminClientBuilder(configuration)
            .SetOAuthBearerTokenRefreshHandler((client, _) =>
                client.OAuthBearerSetToken(token.Token, token.ExpiresOn.ToUnixTimeMilliseconds(), RehearsalSyntheticToken.Subject))
            .Build();
        await admin.CreateTopicsAsync([new TopicSpecification { Name = Topic, NumPartitions = 32, ReplicationFactor = 1 }]);
        cancellationToken.ThrowIfCancellationRequested();
    }
}
#pragma warning restore CA1707
