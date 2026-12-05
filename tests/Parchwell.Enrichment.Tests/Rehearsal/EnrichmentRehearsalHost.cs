using System.Text;
using System.Text.Json;
using Azure.Storage.Blobs;
using Confluent.Kafka;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Enrichment.Common.NativeMonitoring;
using Parchwell.Enrichment.ConsumerProcessing;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Configuration;
using Parchwell.Kafka.Statistics;
using Xunit;

namespace Parchwell.Enrichment.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
/// <summary>
/// Starts the production Enrichment consumer member or its storage check as a local process, against a local Kafka broker and a
/// local file store, for the rehearsal of issue 736 (plan section 5.3).
/// </summary>
/// <remarks>
/// A rehearsal is a local run of a scenario's configurations. It tests the harness and the scenario's design, never Event Hubs, and
/// its result is never evidence. The runner starts this class as <c>dotnet Parchwell.Enrichment.Tests.dll -class
/// Parchwell.Enrichment.Tests.Rehearsal.EnrichmentRehearsalHost</c> with the variables below. Without PARCHWELL_REHEARSAL_HOST=1 the
/// test method returns at once and passes, so the ordinary test run starts no worker and opens no connection.
/// With it, the host runs the production entry point with only these replacements: the transform T where the consumer client is
/// built, the synthetic token provider, the file store behind every Blob store (native monitoring included), no Azure Monitor
/// telemetry registration, and synthetic workload identity values. The process then ends with the production exit code.
/// <list type="bullet">
/// <item>PARCHWELL_REHEARSAL_HOST: 1 to run the role.</item>
/// <item>PARCHWELL_REHEARSAL_ARGS: the container's args as a JSON array of strings, for example ["--consumer-processing"].</item>
/// <item>PARCHWELL_REHEARSAL_BOOTSTRAP: host:port of the local broker (B of plan section 5.1).</item>
/// <item>PARCHWELL_REHEARSAL_CA: path of the rehearsal certificate PEM file (the source of P).</item>
/// <item>PARCHWELL_REHEARSAL_STORE: path of the file store root.</item>
/// </list>
/// The remaining variables are the ones the chart renders for the container.
/// </remarks>
public sealed class EnrichmentRehearsalHost
{
    internal const string HostVariable = "PARCHWELL_REHEARSAL_HOST";
    internal const string ArgsVariable = "PARCHWELL_REHEARSAL_ARGS";
    internal const string BootstrapVariable = "PARCHWELL_REHEARSAL_BOOTSTRAP";
    internal const string CaVariable = "PARCHWELL_REHEARSAL_CA";
    internal const string StoreVariable = "PARCHWELL_REHEARSAL_STORE";

    /// <summary>The args that make the host end with a given exit code and do nothing else. The exit-code test (R1.7) uses it, so it needs no broker and no Azure.</summary>
    internal const string ExitStubArgument = "--rehearsal-exit-stub";

    /// <summary>The exit code for a host input that is missing or invalid. It is EX_USAGE of sysexits.h, and no role of this repository returns it.</summary>
    internal const int InputInvalidExitCode = 64;

    // The synthetic workload identity values of plan section 5.3 item 5. The production validators run on them unchanged.
    internal const string SyntheticTenant = "rehearsal-tenant";
    internal const string TokenFileName = "rehearsal-token-file";

    // Environment.Exit gives the process the role's exit code, which the test runner would otherwise replace with its own (R1.7).
    [Fact]
    public async Task Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns()
    {
        if (Environment.GetEnvironmentVariable(HostVariable) != "1") return;
        int code = await RunRoleAsync(Console.OpenStandardOutput(), TestContext.Current.CancellationToken);
        Environment.Exit(code);
    }

    /// <summary>Runs the role named by PARCHWELL_REHEARSAL_ARGS and returns the exit code the production entry point returns for it.</summary>
    internal static async Task<int> RunRoleAsync(Stream standardOutput, CancellationToken cancellationToken)
    {
        using var output = new StreamWriter(standardOutput, new UTF8Encoding(false), leaveOpen: true) { AutoFlush = true };
        string[] args;
        try
        {
            args = JsonSerializer.Deserialize<string[]>(Required(ArgsVariable)) ?? throw new InvalidOperationException(ArgsVariable);
        }
        catch (Exception exception) when (exception is JsonException or InvalidOperationException)
        {
            await Console.Error.WriteLineAsync("rehearsal_host_input_invalid variable=" + ArgsVariable).ConfigureAwait(false);
            return InputInvalidExitCode;
        }
        if (args is [ExitStubArgument, var stubCode] && int.TryParse(stubCode, System.Globalization.CultureInfo.InvariantCulture, out int stubExit))
            return stubExit;

        string storeRoot;
        try { storeRoot = Required(StoreVariable); }
        catch (InvalidOperationException)
        {
            await Console.Error.WriteLineAsync("rehearsal_host_input_invalid variable=" + StoreVariable).ConfigureAwait(false);
            return InputInvalidExitCode;
        }
        var files = new RehearsalFileStore(storeRoot);

        switch (args)
        {
            case ["--consumer-processing"]:
                string bootstrap, caPem;
                try
                {
                    bootstrap = Required(BootstrapVariable);
                    caPem = await File.ReadAllTextAsync(Required(CaVariable), cancellationToken).ConfigureAwait(false);
                }
                catch (Exception exception) when (exception is InvalidOperationException or IOException)
                {
                    await Console.Error.WriteLineAsync("rehearsal_host_input_invalid variable=" + BootstrapVariable + "," + CaVariable).ConfigureAwait(false);
                    return InputInvalidExitCode;
                }
                // An empty file: no worker reads it, because the token provider is replaced, but the production validators require a path.
                string tokenFile = Path.Combine(files.Root, TokenFileName);
                if (!File.Exists(tokenFile)) await File.WriteAllBytesAsync(tokenFile, [], cancellationToken).ConfigureAwait(false);
                Action<HostApplicationBuilder> configure = builder => Configure(builder, files, bootstrap, caPem, tokenFile);
                // The production entry point and the production host builder, with telemetry registration replaced by none.
                return await Program.RunAsync(args, hostFactory: () => Program.BuildConsumerProcessingHost(configure, registerTelemetry: _ => { }))
                    .ConfigureAwait(false);
            case ["--consumer-storage-check"]:
                // The production check on the production configuration source. Only the container client's transport is replaced.
                IConfiguration environment = new ConfigurationBuilder().AddEnvironmentVariables().Build();
                var transport = new RehearsalBlobTransport(files);
                return await ConsumerStorageCheck.RunAsync(environment, options => new BlobContainerClient(
                    new Uri(new Uri(options.BlobEndpoint), ConsumerStorageCheck.Container), transport.ClientOptions()),
                    output, cancellationToken).ConfigureAwait(false);
            default:
                // The production entry point returns 2 for arguments it does not know.
                await Console.Error.WriteLineAsync("rehearsal_host_arguments_unsupported").ConfigureAwait(false);
                return 2;
        }
    }

    private static void Configure(HostApplicationBuilder builder, RehearsalFileStore files, string bootstrap, string caPem, string tokenFile)
    {
        // Added last, so it wins over the environment variables that a cluster would set from the workload identity webhook.
        builder.Configuration.AddInMemoryCollection(new Dictionary<string, string?>(StringComparer.Ordinal)
        {
            ["AZURE_TENANT_ID"] = SyntheticTenant,
            ["AZURE_CLIENT_ID"] = RehearsalSyntheticToken.Subject,
            ["AZURE_FEDERATED_TOKEN_FILE"] = tokenFile
        });
        // Each registration below is made before the production registration of the same service, which uses TryAdd, so these win.
        IServiceCollection services = builder.Services;
        services.AddSingleton<IKafkaTokenProvider>(new RehearsalSyntheticToken());
        services.AddSingleton<IKafkaNativeMonitoringStore>(new FileNativeMonitoringStore(files));
        services.AddSingleton<Func<IConsumerRecordStore>>(provider => () => new FileConsumerRecordStore(
            files, provider.GetRequiredService<IOptions<ConsumerProcessingOptions>>().Value.Prefix));
        services.AddSingleton<ConsumerProcessingConsumerFactory>(provider => ConsumerFactory(provider, bootstrap, caPem));
    }

    // The production factory of src/Parchwell.Enrichment/Program.cs (registered there with TryAdd), with T applied to the copy of the
    // configuration that the native client is built from. The worker has already recorded the production configuration in registration.json
    // by the time it calls this factory, so T never reaches a recorded setting.
    private static ConsumerProcessingConsumerFactory ConsumerFactory(IServiceProvider services, string bootstrap, string caPem) =>
        (consumerConfiguration, handlers) =>
        {
            ConsumerProcessingOptions options = services.GetRequiredService<IOptions<ConsumerProcessingOptions>>().Value;
            KafkaAuthenticationFactory authentication = services.GetRequiredService<KafkaAuthenticationFactory>();
            CancellationToken stopping = services.GetRequiredService<IHostApplicationLifetime>().ApplicationStopping;
            KafkaOAuthBearerSession session = authentication.CreateSession(new KafkaAuthenticationIdentity(
                options.ScenarioId, options.RunId, KafkaClientRole.EnrichmentConsumer, options.PodName), stopping);
            KafkaNativeMonitoringLifetime lifetime = services.GetRequiredService<NativeClientCapture>().Begin(
                new KafkaStatisticsIdentity(options.ScenarioId, options.RunId, KafkaClientRole.EnrichmentConsumer, options.PodName));
            try
            {
                ConsumerConfig clientConfiguration = RehearsalTransform.Apply(consumerConfiguration, bootstrap, caPem);
                IConsumer<byte[], byte[]> result = ConsumerProcessingBuilderConfiguration.SetHandlers(
                    authentication.CreateConsumerBuilder<byte[], byte[]>(clientConfiguration, session),
                    handlers, NativeClientCapture.ConsumerHandler(lifetime)).Build();
                lifetime.MarkBuilt();
                return result;
            }
            catch { lifetime.MarkBuildFailed(); lifetime.Complete(false, "unknown"); throw; }
        };

    private static string Required(string variable)
    {
        string? value = Environment.GetEnvironmentVariable(variable);
        return string.IsNullOrEmpty(value) ? throw new InvalidOperationException(variable) : value;
    }
}
#pragma warning restore CA1707
