using Azure.Identity;
using Azure.Storage.Blobs;
using Confluent.Kafka;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Parchwell.Enrichment.SeedF04;
using Parchwell.Enrichment.ConsumerProcessing;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Configuration;
using Parchwell.Kafka.Telemetry;
using Parchwell.Kafka.Statistics;
using Parchwell.Enrichment.Common.NativeMonitoring;

namespace Parchwell.Enrichment;

internal static class Program
{
    private static Task<int> Main(string[] args) => RunAsync(args);

    internal static async Task<int> RunAsync(string[] args, Action<HostApplicationBuilder>? configure = null,
        TextWriter? output = null, Func<IHost>? hostFactory = null)
    {
        output ??= Console.Out;
        if (args is ["--image-smoke"])
        {
            try
            {
                _ = Library.VersionString;
                await output.WriteLineAsync("{\"mode\":\"single-action-seed-smoke\",\"native_loaded\":true,\"uid_expected\":1654}").ConfigureAwait(false);
                await output.FlushAsync().ConfigureAwait(false);
                return 0;
            }
            catch (Exception) { return 1; }
        }
        if (args is ["--consumer-processing"])
            return await RunConsumerProcessingAsync(configure, hostFactory).ConfigureAwait(false);
        if (args is ["--consumer-storage-check"])
        {
            IConfiguration environment = new ConfigurationBuilder().AddEnvironmentVariables().Build();
            return await ConsumerStorageCheck.RunAsync(environment, options => new BlobContainerClient(
                new Uri(new Uri(options.BlobEndpoint), ConsumerStorageCheck.Container), new WorkloadIdentityCredential(), new BlobClientOptions()),
                output, CancellationToken.None).ConfigureAwait(false);
        }
        bool validation = args is ["--validate-seed-configuration"];
        if (!validation && args is not ["--single-action-seed"]) return 2;
        IHost? host = null;
        ITimer? watchdog = null;
        SeedF04Options? options = null;
        SeedF04Result? result = null;
        TimeProvider clock = TimeProvider.System;
        bool hostCleaned = true;
        bool seedFailed = false;
        KafkaNativeMonitoringCoordinator? seedMonitoring = null;
        Task? seedDrain = null;
        CancellationTokenSource? seedCleanup = null;
        int exitCode = 1;
        try
        {
            host = hostFactory?.Invoke() ?? BuildHost(configure, validation);
            options = host.Services.GetRequiredService<IOptions<SeedF04Options>>().Value;
            clock = host.Services.GetRequiredService<TimeProvider>();
            if (!validation)
                watchdog = clock.CreateTimer(_ => Environment.Exit(124), null,
                    TimeSpan.FromSeconds(options.ProcessLifetimeSeconds), Timeout.InfiniteTimeSpan);
            await host.StartAsync().ConfigureAwait(false);
            if (validation) exitCode = 0;
            else
            {
                CancellationToken stopping = host.Services.GetRequiredService<IHostApplicationLifetime>().ApplicationStopping;
                result = await host.Services.GetRequiredService<SeedF04Worker>().ExecuteAsync(stopping).ConfigureAwait(false);
                exitCode = result.ExitCode;
            }
        }
        catch (Exception)
        {
            seedFailed = true;
            await Console.Error.WriteLineAsync($"seed_startup_or_execution_failed scenario_id=F04 run_id={options?.RunId ?? "unknown"}").ConfigureAwait(false);
        }
        finally
        {
            if (host is not null)
            {
                seedCleanup = new CancellationTokenSource(TimeSpan.FromSeconds(options?.HostCleanupSeconds ?? 10), clock);
                CancellationTokenSource cleanup = seedCleanup;
                try { await host.StopAsync(cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                catch (Exception) { hostCleaned = false; }
                try
                {
                    seedMonitoring = host.Services.GetService<KafkaNativeMonitoringCoordinator>();
                    if (seedFailed && options is not null) seedMonitoring?.MarkIncomplete("host_startup_failed");
                }
                catch (Exception) { }
                seedDrain = seedMonitoring?.DrainAsync(cleanup.Token);
                try { await Task.Run(host.Dispose, CancellationToken.None).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                catch (Exception) { hostCleaned = false; }

            }
        }
        try { watchdog?.Dispose(); }
        catch (Exception) { hostCleaned = false; }
        try
        {
            if (!hostCleaned) exitCode = 1;
            if (!validation && hostCleaned && result is { CleanupCompleted: true } && options is not null)
            {
                using var receiptDeadline = new CancellationTokenSource(TimeSpan.FromSeconds(options.HostCleanupSeconds), clock);
                await output.WriteLineAsync(SeedF04Receipt.CreateLine(options, result))
                    .WaitAsync(receiptDeadline.Token).ConfigureAwait(false);
                await output.FlushAsync().WaitAsync(receiptDeadline.Token).ConfigureAwait(false);
            }
        }
        catch (Exception) { exitCode = 1; }
        try
        {
            if (seedMonitoring is not null && await seedMonitoring.WaitForDrainAsync(seedDrain, seedCleanup!.Token).ConfigureAwait(false))
                await seedMonitoring.CompleteAsync(seedCleanup!.Token).WaitAsync(seedCleanup.Token).ConfigureAwait(false);
        }
        catch (Exception) { seedMonitoring?.MarkIncomplete("host_completion_incomplete"); }
        seedCleanup?.Dispose();
        return exitCode;
    }

    internal static IHost BuildHost(Action<HostApplicationBuilder>? configure = null, bool validationOnly = false)
    {
        HostApplicationBuilder builder = Host.CreateApplicationBuilder([]);
        builder.Logging.ClearProviders();
        configure?.Invoke(builder);
        ConfigurationManager configuration = builder.Configuration;
        builder.Services.AddSingleton(TimeProvider.System);
        builder.Services.AddOptions<SeedF04Options>()
            .Bind(configuration.GetSection(SeedF04Options.SectionName), binding => binding.ErrorOnUnknownConfiguration = true)
            .Validate(options =>
            {
                options.Validate();
                if (!StringComparer.Ordinal.Equals(options.SourceCommit, configuration["PARCHWELL_SOURCE_COMMIT"]) ||
                    !StringComparer.Ordinal.Equals(options.JobName, configuration["PARCHWELL_JOB_NAME"]) ||
                    !StringComparer.Ordinal.Equals(options.PodName, configuration["PARCHWELL_POD_NAME"]) ||
                    !StringComparer.Ordinal.Equals(options.PodUid, configuration["PARCHWELL_POD_UID"]))
                    throw new InvalidOperationException("seed_deployment_identity_mismatch");
                return true;
            }).ValidateOnStart();
        builder.Services.AddParchwellKafka(KafkaClientRole.EnrichmentProducer, options =>
        {
            options.NamespaceName = configuration["SeedF04:NamespaceName"] ?? string.Empty;
            options.ClientId = configuration["SeedF04:PodName"] ?? string.Empty;
        });
        if (!validationOnly)
        {
            RegisterTelemetry(builder.Services, configuration, "F04", configuration["SeedF04:RunId"]);
            RegisterNativeMonitoring(builder.Services, configuration, "F04", configuration["SeedF04:RunId"]);
            builder.Services.AddParchwellKafkaAuthentication(options =>
            {
                options.TenantId = configuration["AZURE_TENANT_ID"];
                options.ClientId = configuration["AZURE_CLIENT_ID"];
                options.TokenFilePath = configuration["AZURE_FEDERATED_TOKEN_FILE"];
            });
            builder.Services.AddSingleton<Func<IProducer<byte[], byte[]>>>(services => () =>
            {
                SeedF04Options options = services.GetRequiredService<IOptions<SeedF04Options>>().Value;
                KafkaAuthenticationFactory authentication = services.GetRequiredService<KafkaAuthenticationFactory>();
                CancellationToken stopping = services.GetRequiredService<IHostApplicationLifetime>().ApplicationStopping;
                KafkaOAuthBearerSession session = authentication.CreateSession(new KafkaAuthenticationIdentity(
                    "F04", options.RunId, KafkaClientRole.EnrichmentProducer, options.PodName), stopping);
                ProducerConfig producer = services.GetRequiredService<KafkaConfigurationFactory>().CreateEnrichmentProducer().Configuration;
                KafkaNativeMonitoringLifetime lifetime = services.GetRequiredService<NativeClientCapture>().Begin(
                    new KafkaStatisticsIdentity("F04", options.RunId, KafkaClientRole.EnrichmentProducer, options.PodName));
                try
                {
                    IProducer<byte[], byte[]> result = authentication.CreateProducerBuilder<byte[], byte[]>(producer, session)
                        .SetStatisticsHandler(NativeClientCapture.ProducerHandler(lifetime)).Build();
                    lifetime.MarkBuilt();
                    return result;
                }
                catch { lifetime.MarkBuildFailed(); lifetime.Complete(false, "unknown"); throw; }
            });
            builder.Services.AddSingleton<SeedF04Worker>();
        }
        return builder.Build();
    }

    private static async Task<int> RunConsumerProcessingAsync(Action<HostApplicationBuilder>? configure, Func<IHost>? hostFactory)
    {
        IHost? host = null;
        ConsumerProcessingOptions? options = null;
        string reason = "consumer_identity_invalid";
        bool identityValidated = false;
        bool hostFailed = false;
        try
        {
            host = hostFactory?.Invoke() ?? BuildConsumerProcessingHost(configure);
            options = host.Services.GetRequiredService<IOptions<ConsumerProcessingOptions>>().Value;
            options.ValidateDeploymentIdentity(host.Services.GetRequiredService<IConfiguration>());
            identityValidated = true;
            reason = "consumer_plan_invalid";
            if (host.Services.GetService<IConsumerProcessingPlanSource>() is null)
                throw new InvalidOperationException(reason);
            await host.StartAsync().ConfigureAwait(false);
            return await host.Services.GetRequiredService<ConsumerProcessingWorker>()
                .ExecuteAsync(host.Services.GetRequiredService<IHostApplicationLifetime>().ApplicationStopping).ConfigureAwait(false);
        }
        catch (Exception exception)
        {
            hostFailed = true;
            await Console.Error.WriteLineAsync($"consumer_processing_failed reason={reason} scenario_id={ConsumerIdentity(options?.ScenarioId)} run_id={ConsumerIdentity(options?.RunId)} role={ConsumerIdentity(options?.Role)} cause={ExceptionSummary.Describe(exception)}").ConfigureAwait(false);
            return 1;
        }
        finally
        {
            if (host is not null)
            {
                TimeProvider clock = host.Services.GetService<TimeProvider>() ?? TimeProvider.System;
                using var cleanup = new CancellationTokenSource(TimeSpan.FromSeconds(10), clock);
                try { await host.StopAsync(cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                catch (Exception) { }
                KafkaNativeMonitoringCoordinator? monitoring = null;
                try
                {
                    monitoring = host.Services.GetService<KafkaNativeMonitoringCoordinator>();
                    if (hostFailed && identityValidated) monitoring?.MarkIncomplete("host_startup_failed");
                }
                catch (Exception) { }
                Task? drain = monitoring?.DrainAsync(cleanup.Token);
                try { await Task.Run(host.Dispose, CancellationToken.None).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                catch (Exception) { }
                try
                {
                    if (monitoring is not null && await monitoring.WaitForDrainAsync(drain, cleanup.Token).ConfigureAwait(false))
                        await monitoring.CompleteAsync(cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false);
                }
                catch (Exception) { monitoring?.MarkIncomplete("host_completion_incomplete"); }
            }
        }
    }

    // Two optional seams for the local rehearsal host (tests/Parchwell.Enrichment.Tests/Rehearsal); a null value keeps the deployed behaviour.
    // registerTelemetry replaces only the Azure Monitor registration (it receives the options to apply); the telemetry identity check
    // still runs, so the host can register no exporter and a wrong identity still fails the start.
    // transformClientConfiguration maps the consumer configuration to the copy the native client is built from, after the worker has
    // recorded the original in its registration, so the rehearsal can point the client at a local broker without changing a recorded setting.
    internal static IHost BuildConsumerProcessingHost(Action<HostApplicationBuilder>? configure = null,
        Action<IServiceCollection, Action<ParchwellTelemetryOptions>>? registerTelemetry = null,
        Func<ConsumerConfig, ConsumerConfig>? transformClientConfiguration = null)
    {
        HostApplicationBuilder builder = Host.CreateApplicationBuilder([]);
        builder.Logging.ClearProviders();
        configure?.Invoke(builder);
        ConfigurationManager configuration = builder.Configuration;
        builder.Services.TryAddSingleton(TimeProvider.System);
        builder.Services.AddOptions<ConsumerProcessingOptions>()
            .Bind(configuration.GetSection(ConsumerProcessingOptions.SectionName), binding => binding.ErrorOnUnknownConfiguration = true)
            .Validate(options => { options.ValidateDeploymentIdentity(configuration); return true; }).ValidateOnStart();
        builder.Services.AddParchwellKafka(KafkaClientRole.EnrichmentConsumer, options =>
        {
            options.NamespaceName = configuration["ConsumerProcessing:NamespaceName"] ?? string.Empty;
            options.ClientId = configuration["ConsumerProcessing:PodName"] ?? string.Empty;
            string run = configuration["ConsumerProcessing:RunId"] ?? string.Empty;
            string phase = configuration["ConsumerProcessing:Phase"] ?? string.Empty;
            string repeat = configuration["ConsumerProcessing:RepeatNumber"] ?? string.Empty;
            options.EnrichmentGroupId = $"{run}-{phase.ToLowerInvariant()}-r{repeat}-consumers";
        });
        RegisterTelemetry(builder.Services, configuration, configuration["ConsumerProcessing:ScenarioId"], configuration["ConsumerProcessing:RunId"], registerTelemetry);
        RegisterNativeMonitoring(builder.Services, configuration, configuration["ConsumerProcessing:ScenarioId"], configuration["ConsumerProcessing:RunId"]);
        builder.Services.AddParchwellKafkaAuthentication(options =>
        {
            options.TenantId = configuration["AZURE_TENANT_ID"];
            options.ClientId = configuration["AZURE_CLIENT_ID"];
            options.TokenFilePath = configuration["AZURE_FEDERATED_TOKEN_FILE"];
        });
        // TryAdd, after configure ran, so a registration made by a test wins.
        builder.Services.TryAddSingleton<IConsumerProcessingPlanSource>(services =>
            new ScenarioConsumerProcessingPlanSource(services.GetRequiredService<IOptions<ConsumerProcessingOptions>>(), AppContext.BaseDirectory));
        builder.Services.TryAddSingleton<Func<ConsumerConfig>>(services =>
            () => services.GetRequiredService<KafkaConfigurationFactory>().CreateEnrichmentConsumer().Configuration);
        builder.Services.TryAddSingleton<Func<IConsumerRecordStore>>(services => () =>
        {
            ConsumerProcessingOptions options = services.GetRequiredService<IOptions<ConsumerProcessingOptions>>().Value;
            var client = new BlobServiceClient(new Uri(options.BlobEndpoint, UriKind.Absolute), new WorkloadIdentityCredential(), new BlobClientOptions());
            return new BlobConsumerRecordStore(client, options.Prefix);
        });
        builder.Services.TryAddSingleton<ConsumerProcessingConsumerFactory>(services => (consumerConfiguration, handlers) =>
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
            ConsumerConfig clientConfiguration = transformClientConfiguration?.Invoke(consumerConfiguration) ?? consumerConfiguration;
            IConsumer<byte[], byte[]> result = ConsumerProcessingBuilderConfiguration.SetHandlers(
                authentication.CreateConsumerBuilder<byte[], byte[]>(clientConfiguration, session),
                handlers, NativeClientCapture.ConsumerHandler(lifetime)).Build();
            lifetime.MarkBuilt();
            return result;
            }
            catch { lifetime.MarkBuildFailed(); lifetime.Complete(false, "unknown"); throw; }
        });
        builder.Services.TryAddSingleton<ICgroupReader>(_ => new CgroupReader(CgroupReader.DefaultRoot));
        builder.Services.TryAddSingleton<IProcessRuntime>(_ => new ProcessRuntime());
        // The memory reads follow the registered cgroup reader, so a host that points that reader at another directory points them there too (plan k03-memory-smoke 3A.5).
        builder.Services.TryAddSingleton<ICgroupMemoryReader>(services => services.GetRequiredService<ICgroupReader>() as ICgroupMemoryReader ?? throw new InvalidOperationException("consumer_memory_reader_unavailable"));
        builder.Services.TryAddSingleton<IGcMemoryRuntime>(_ => new GcMemoryRuntime());
        builder.Services.TryAddSingleton<IResolvConfReader>(_ => new ResolvConfReader(ResolvConfReader.DefaultPath));
        builder.Services.TryAddSingleton<Action<int>>(_ => Environment.Exit);
        builder.Services.TryAddSingleton<ConsumerSignalSender>(_ => ConsumerSelfSignal.Send);
        builder.Services.AddSingleton(services => new ConsumerProcessingWorker(
            services.GetRequiredService<IOptions<ConsumerProcessingOptions>>(), services.GetService<IConsumerProcessingPlanSource>(),
            services.GetRequiredService<Func<ConsumerConfig>>(), services.GetRequiredService<Func<IConsumerRecordStore>>(),
            services.GetRequiredService<ConsumerProcessingConsumerFactory>(), services.GetRequiredService<TimeProvider>(),
            services.GetRequiredService<Action<int>>(), services.GetRequiredService<ConsumerSignalSender>(), monitoring: services.GetRequiredService<NativeClientCapture>(),
            cgroupReader: services.GetRequiredService<ICgroupReader>(), processRuntime: services.GetRequiredService<IProcessRuntime>(),
            memoryReader: services.GetRequiredService<ICgroupMemoryReader>(), gcRuntime: services.GetRequiredService<IGcMemoryRuntime>(),
            resolvReader: services.GetRequiredService<IResolvConfReader>()));
        return builder.Build();
    }

    private static void RegisterNativeMonitoring(IServiceCollection services, ConfigurationManager configuration, string? scenarioId, string? runId)
    {
        services.AddOptions<KafkaNativeMonitoringOptions>()
            .Bind(configuration.GetSection(KafkaNativeMonitoringOptions.SectionName), binding => binding.ErrorOnUnknownConfiguration = true)
            .Validate(options => options.IsValid(out _) && options.RunId == runId && options.ScenarioId == scenarioId &&
                options.BlobEndpoint == (configuration["ConsumerProcessing:BlobEndpoint"] ?? configuration["SeedF04:BlobEndpoint"]) &&
                options.Phase == (configuration["ConsumerProcessing:Phase"] ?? "C2") &&
                options.ConfigurationId == (configuration["ConsumerProcessing:Phase"] ?? "C2") &&
                options.JobName == configuration["PARCHWELL_JOB_NAME"] && options.PodUid == configuration["PARCHWELL_POD_UID"] &&
                options.SourceCommit == configuration["PARCHWELL_SOURCE_COMMIT"], "Native monitoring identity is invalid.").ValidateOnStart();
        services.AddParchwellNativeMonitoring();
        services.TryAddSingleton<IKafkaNativeMonitoringStore>(provider =>
        {
            var options = provider.GetRequiredService<IOptions<KafkaNativeMonitoringOptions>>().Value;
            return new BlobNativeMonitoringStore(new BlobContainerClient(new Uri(new Uri(options.BlobEndpoint), options.BlobContainer),
                new WorkloadIdentityCredential(), new BlobClientOptions()));
        });
        services.AddSingleton(provider => provider.GetRequiredService<KafkaNativeMonitoringFactory>()
            .Create(provider.GetRequiredService<IOptions<KafkaNativeMonitoringOptions>>().Value.CreateIdentity()));
        services.AddSingleton<NativeClientCapture>();
    }

    private static void RegisterTelemetry(IServiceCollection services, ConfigurationManager configuration, string? scenarioId, string? runId,
        Action<IServiceCollection, Action<ParchwellTelemetryOptions>>? registerTelemetry = null)
    {
        string? instance = configuration["Telemetry:ServiceInstanceId"] ?? configuration["PARCHWELL_POD_NAME"];
        if (configuration["Telemetry:ServiceName"] != "Parchwell.Enrichment" ||
            configuration["Telemetry:ScenarioId"] != scenarioId || configuration["Telemetry:RunId"] != runId ||
            string.IsNullOrWhiteSpace(instance))
            throw new InvalidOperationException("enrichment_telemetry_identity_invalid");
        Action<ParchwellTelemetryOptions> configureTelemetry = options =>
        {
            options.ConnectionString = configuration["Telemetry:ConnectionString"] ?? string.Empty;
            options.ServiceName = configuration["Telemetry:ServiceName"] ?? string.Empty;
            options.ServiceInstanceId = instance;
            options.ScenarioId = scenarioId ?? string.Empty;
            options.RunId = runId ?? string.Empty;
        };
        if (registerTelemetry is null) services.AddParchwellTelemetry(new WorkloadIdentityCredential(), configureTelemetry);
        else registerTelemetry(services, configureTelemetry);
    }

    private static string ConsumerIdentity(string? value) => string.IsNullOrEmpty(value) ? "unknown" : value;
}
