using System.Text.Json;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class EnrichmentRehearsalHostTests : IDisposable
{
    private const string RunId = "c01-rehearsal-1";
    private const string Topic = "document-events";
    private readonly string storeRoot = Path.Combine(Path.GetTempPath(), "rehearsal-host-" + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        if (Directory.Exists(storeRoot)) Directory.Delete(storeRoot, recursive: true);
    }

    // The runner reads a role's result from the process exit code, so the host process must end with the code the role returned,
    // including 124, which the production worker's watchdog uses for a run that overran its window.
    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    [InlineData(124)]
    public async Task Given_RoleExitCode_When_HostEnds_Then_ProcessExitCodeEqual(int code)
    {
        using RehearsalHostProcess host = RehearsalHostProcess.Start(
            [EnrichmentRehearsalHost.ExitStubArgument, code.ToString(System.Globalization.CultureInfo.InvariantCulture)],
            new Dictionary<string, string> { [EnrichmentRehearsalHost.StoreVariable] = storeRoot });
        bool ended = await host.WaitForExitAsync(TimeSpan.FromMinutes(2), TestContext.Current.CancellationToken);
        Assert.True(ended, host.StandardOutput + host.StandardError);
        Assert.Equal(code, host.ExitCode);
    }

    // Plan k02-run R5-2. The runner writes a cgroup directory for a K02 member, and the member must read its limits there, not from the host's own cgroup.
    [Fact]
    public void Given_CgroupDirectory_When_Registered_Then_MemberReadsLimitsThere()
    {
        string directory = Path.Combine(storeRoot, "cgroup");
        Directory.CreateDirectory(directory);
        File.WriteAllText(Path.Combine(directory, "cgroup.controllers"), "");
        File.WriteAllText(Path.Combine(directory, "cpu.max"), "20000 100000\n");
        File.WriteAllText(Path.Combine(directory, "memory.max"), "4294967296\n");
        var services = new ServiceCollection();
        EnrichmentRehearsalHost.RegisterCgroupReader(services, directory);
        // The production registration of Program.cs uses TryAdd and comes after, so it must not replace this one.
        services.TryAddSingleton<ICgroupReader>(_ => new CgroupReader(CgroupReader.DefaultRoot));
        using ServiceProvider provider = services.BuildServiceProvider();
        CgroupLimits limits = provider.GetRequiredService<ICgroupReader>().ReadLimits();
        Assert.True(limits.CgroupV2);
        Assert.Equal("20000 100000", limits.CpuMax);
        Assert.Equal("4294967296", limits.MemoryMax);
    }

    // The host's own configuration step must make the registration, or a hosted K02 rehearsal would fail limits fidelity and no unit test would show it.
    [Fact]
    public void Given_CgroupRoot_When_HostConfigured_Then_ReaderResolvesFromIt()
    {
        string directory = Path.Combine(storeRoot, "cgroup-configured");
        Directory.CreateDirectory(directory);
        File.WriteAllText(Path.Combine(directory, "cpu.max"), "150000 100000\n");
        HostApplicationBuilder builder = Host.CreateApplicationBuilder();
        EnrichmentRehearsalHost.Configure(builder, new RehearsalFileStore(storeRoot), "token", directory);
        builder.Services.TryAddSingleton<ICgroupReader>(_ => new CgroupReader(CgroupReader.DefaultRoot));
        using ServiceProvider provider = builder.Services.BuildServiceProvider();
        Assert.Equal("150000 100000", provider.GetRequiredService<ICgroupReader>().ReadLimits().CpuMax);
    }

    // The variable the runner sets and the one the host reads are spelled in two languages; an empty value counts as unset.
    [Fact]
    public void Given_CgroupVariable_When_Read_Then_NullWhenUnsetOrEmpty()
    {
        Assert.Equal("PARCHWELL_REHEARSAL_CGROUP", EnrichmentRehearsalHost.CgroupVariable);
        string? before = Environment.GetEnvironmentVariable(EnrichmentRehearsalHost.CgroupVariable);
        try
        {
            Environment.SetEnvironmentVariable(EnrichmentRehearsalHost.CgroupVariable, "/some/dir");
            Assert.Equal("/some/dir", EnrichmentRehearsalHost.CgroupRoot());
            Environment.SetEnvironmentVariable(EnrichmentRehearsalHost.CgroupVariable, "");
            Assert.Null(EnrichmentRehearsalHost.CgroupRoot());
            Environment.SetEnvironmentVariable(EnrichmentRehearsalHost.CgroupVariable, null);
            Assert.Null(EnrichmentRehearsalHost.CgroupRoot());
        }
        finally { Environment.SetEnvironmentVariable(EnrichmentRehearsalHost.CgroupVariable, before); }
    }

    // Without the variable the host registers nothing, so the production reader keeps its root.
    [Fact]
    public void Given_NoCgroupDirectory_When_Registered_Then_ProductionRootKept()
    {
        var services = new ServiceCollection();
        EnrichmentRehearsalHost.RegisterCgroupReader(services, null);
        Assert.Empty(services);
        services.TryAddSingleton<ICgroupReader>(_ => new CgroupReader(CgroupReader.DefaultRoot));
        Assert.Single(services);
    }

    // The storage check proves a fresh role assignment works by writing and deleting one probe blob (ConsumerStorageCheck.cs). Over the file
    // store it must print its one result line and leave no probe behind, or the readiness poll of the repeat would read a stray file.
    [Fact]
    public async Task Given_StorageCheck_When_EnrichmentHostRuns_Then_ResultOk()
    {
        const string job = RunId + "-c0-storage-check-a1";
        using RehearsalHostProcess host = RehearsalHostProcess.Start(["--consumer-storage-check"], new Dictionary<string, string>
        {
            [EnrichmentRehearsalHost.StoreVariable] = storeRoot,
            ["ConsumerStorageCheck__RunId"] = RunId,
            ["ConsumerStorageCheck__Phase"] = "C0",
            ["ConsumerStorageCheck__JobName"] = job,
            ["ConsumerStorageCheck__BlobEndpoint"] = "https://rehearsal.blob.core.windows.net/",
            ["PARCHWELL_JOB_NAME"] = job
        });
        bool ended = await host.WaitForExitAsync(TimeSpan.FromMinutes(2), TestContext.Current.CancellationToken);
        Assert.True(ended, host.StandardOutput + host.StandardError);
        Assert.Equal(0, host.ExitCode);
        string[] results = host.StandardOutput.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Where(line => line.StartsWith("consumer_storage_check ", StringComparison.Ordinal)).ToArray();
        Assert.Equal(["consumer_storage_check result=ok"], results);
        Assert.Empty(new RehearsalFileStore(storeRoot).List(FileConsumerRecordStore.Container, $"{RunId}/C0/storage-check/"));
    }

    // The registration is the member's record of the settings it ran with. A rehearsal that changed the recorded bootstrap address or added the
    // CA would give the verifier a run that no deployed member could produce, so T must stay at client build. The test starts the production
    // member as a process against a SASL_SSL OAUTHBEARER broker and reads what it wrote to the file store.
    [Fact]
    [Trait("Tier", "Docker")]
    public async Task Given_C01Subject_When_EnrichmentHostRuns_Then_RegistrationKeepsProductionSettings()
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
        using RehearsalHostProcess host = RehearsalHostProcess.Start(["--consumer-processing"], C01SubjectEnvironment(job, pod, broker.BootstrapServers, caFile));
        var files = new RehearsalFileStore(storeRoot);
        string prefix = $"{RunId}/C0/r1/consumer/{pod}/";
        try
        {
            while (AssignedRows(files, prefix).Count == 0)
            {
                if (host.HasExited) Assert.Fail("host exited " + host.ExitCode + "\n" + host.StandardOutput + host.StandardError);
                await Task.Delay(TimeSpan.FromMilliseconds(250), deadline.Token);
            }
        }
        finally
        {
            // The subject has a 360 s window and no message to kill itself on. Ending it here is the test's own stop.
            host.Kill();
        }

        using JsonDocument registration = JsonDocument.Parse(files.ReadAll(FileConsumerRecordStore.Container, prefix + "registration.json"));
        JsonElement settings = registration.RootElement.GetProperty("effective_settings");
        Assert.Equal("rehearsal.servicebus.windows.net:9093", settings.GetProperty("bootstrap.servers").GetString());
        Assert.DoesNotContain(settings.EnumerateObject(), property => property.Name == "ssl.ca.pem");
        Assert.Equal("sasl_ssl", settings.GetProperty("security.protocol").GetString());
        Assert.Equal("OAUTHBEARER", settings.GetProperty("sasl.mechanism").GetString());
        Assert.Equal(RunId, registration.RootElement.GetProperty("run_id").GetString());
        using JsonDocument assigned = Assert.Single(AssignedRows(files, prefix));
        Assert.Equal(Enumerable.Range(0, 32), assigned.RootElement.GetProperty("partitions").EnumerateArray().Select(partition => partition.GetInt32()));
    }

    private static List<JsonDocument> AssignedRows(RehearsalFileStore files, string prefix) =>
        [.. files.List(FileConsumerRecordStore.Container, prefix + "record/")
            // Only whole lines count: the member may be appending while the test reads.
            .SelectMany(name => System.Text.Encoding.UTF8.GetString(files.ReadAll(FileConsumerRecordStore.Container, name)) is var text
                ? text[..(text.LastIndexOf('\n') + 1)].Split('\n', StringSplitOptions.RemoveEmptyEntries) : [])
            .Select(line => JsonDocument.Parse(line))
            .Where(row => row.RootElement.GetProperty("kind").GetString() == "partition_event" &&
                row.RootElement.GetProperty("event").GetString() == "assigned")];

    // The environment the chart renders for a consumer member Job (charts/parchwell/templates/_consumer.tpl), with the pod fields
    // that Kubernetes would fill, plus the rehearsal host variables.
    private Dictionary<string, string> C01SubjectEnvironment(string job, string pod, string bootstrap, string caFile)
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
            ["NativeMonitoring__ScenarioId"] = "C01",
            ["NativeMonitoring__JobName"] = job,
            ["NativeMonitoring__PodUid"] = uid,
            ["NativeMonitoring__SourceCommit"] = commit,
            ["NativeMonitoring__Phase"] = "C0",
            ["NativeMonitoring__ConfigurationId"] = "C0",
            ["Telemetry__ConnectionString"] = "InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=https://localhost/",
            ["Telemetry__ServiceName"] = "Parchwell.Enrichment",
            ["Telemetry__ServiceInstanceId"] = pod,
            ["Telemetry__ScenarioId"] = "C01",
            ["Telemetry__RunId"] = RunId,
            ["PARCHWELL_SOURCE_COMMIT"] = commit,
            ["PARCHWELL_JOB_NAME"] = job,
            ["PARCHWELL_POD_NAME"] = pod,
            ["PARCHWELL_POD_UID"] = uid,
            ["PARCHWELL_NODE_NAME"] = "rehearsal-node",
            ["ConsumerProcessing__RunId"] = RunId,
            ["ConsumerProcessing__ScenarioId"] = "C01",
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
