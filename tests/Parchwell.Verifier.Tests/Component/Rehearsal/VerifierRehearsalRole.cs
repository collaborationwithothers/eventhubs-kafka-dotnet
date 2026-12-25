using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Configuration;
using Parchwell.Kafka.Statistics;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Kafka;
using Parchwell.Verifier.Common.Scenario;
using Parchwell.Verifier.Common.Serialization;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.VerifyRun.Consumer.Offsets;
using Parchwell.Verifier.VerifyRun.ProducerSubject;
using Parchwell.Verifier.VerifyRun.Storage;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>
/// Runs the production verifier host in mode start-line or consumer-verify with only the replacements of plan section 5.3:
/// transform T at client build, the rehearsal token provider, the file store for every Blob store, and no Azure Monitor
/// telemetry. No verifier judgement code is replaced. It also runs the K03-producer phase judge, with the file store in
/// place of its two Blob stores and no telemetry (plan k03-producer-run 3E).
/// </summary>
/// <remarks>
/// The replacements are registered through the production <c>configureForTests</c> hook, which runs after the mode's own
/// registrations, so each one replaces a registration only when the selected mode made it. The telemetry replacement
/// uses the <c>registerTelemetry</c> parameter of <c>Program.RunAsync</c>, because telemetry cannot be taken out of the
/// service collection afterwards.
/// </remarks>
internal static class VerifierRehearsalRole
{
    internal static readonly string[] SupportedModes = ["start-line", "consumer-verify"];
    internal const string ProducerSubjectJudgeArgument = "--producer-subject-judge";
    // The judge accepts only a GUID tenant. It is synthetic and names no directory.
    private const string SyntheticTenantGuid = "00000000-0000-0000-0000-000000000000";

    /// <summary>The mode named by the Verifier__Mode variable, or null when it is not one this role supports.</summary>
    internal static string? SelectedMode()
    {
        string? mode = Environment.GetEnvironmentVariable("Verifier__Mode");
        return SupportedModes.Contains(mode, StringComparer.Ordinal) ? mode : null;
    }

    /// <summary>Runs the verifier as production does and returns the exit code that production returns.</summary>
    internal static Task<int> RunAsync(RehearsalHostSettings settings)
    {
        ArgumentNullException.ThrowIfNull(settings);
        if (settings.Arguments is [ProducerSubjectJudgeArgument]) return RunProducerSubjectJudgeAsync(settings);
        if (SelectedMode() is null) throw new InvalidOperationException("rehearsal_setting_invalid:Verifier__Mode");
        settings.PrepareSyntheticIdentity();
        return Program.RunAsync(settings.Arguments, services => Configure(services, settings), registerTelemetry: (_, _) => { });
    }

    private static Task<int> RunProducerSubjectJudgeAsync(RehearsalHostSettings settings)
    {
        settings.PrepareSyntheticIdentity();
        // The judge refuses a process whose client id differs from the one it was given, as the workload identity webhook sets both.
        Environment.SetEnvironmentVariable("AZURE_CLIENT_ID", Environment.GetEnvironmentVariable("ProducerSubjectJudge__WorkloadIdentityClientId"));
        Environment.SetEnvironmentVariable("AZURE_TENANT_ID", SyntheticTenantGuid);
        return ProducerSubjectJudgeHost.RunAsync(() => BuildProducerSubjectJudgeHost(settings.StoreRoot));
    }

    /// <summary>
    /// The host of <see cref="ProducerSubjectJudgeHost.BuildHost"/> with the file store in place of the two Blob stores
    /// and no telemetry.
    /// </summary>
    /// <remarks>BuildHost takes no replacements, so this restates it. It must follow that method apart from those registrations.</remarks>
    private static IHost BuildProducerSubjectJudgeHost(string storeRoot)
    {
        ProducerSubjectJudgeOptions options = ProducerSubjectJudgeOptions.Read(Environment.GetEnvironmentVariables());
        HostApplicationBuilder builder = Microsoft.Extensions.Hosting.Host.CreateApplicationBuilder([]);
        builder.Services.Configure<ConsoleLifetimeOptions>(value => value.SuppressStatusMessages = true);
        builder.Services.Configure<HostOptions>(value => value.ShutdownTimeout = TimeSpan.FromSeconds(options.Limits.CleanupSeconds));
        builder.Services.AddSingleton(options);
        builder.Services.AddSingleton<TimeProvider>(TimeProvider.System);
        builder.Services.AddParchwellScenarios(options.CopyTo);
        builder.Services.AddSingleton<IScenarioSource>(_ => new FileSystemScenarioSource(options.ScenarioRoot));
        builder.Services.AddSingleton<IProducerSubjectLedger>(new RehearsalProducerSubjectLedger(new RehearsalFileContainer(storeRoot, options.LedgerContainer)));
        builder.Services.AddSingleton<IVerifierArtifactStore>(new RehearsalVerifierArtifactStore(storeRoot, options.VerifierContainer,
            options.Limits.MaxCandidateBytes, options.Limits.MaxCandidateBytes));
        builder.Services.AddSingleton<ProducerSubjectSettingsResolver>();
        builder.Services.AddSingleton<ProducerSubjectJudgeHandler>();
        return builder.Build();
    }

    private sealed class RehearsalProducerSubjectLedger(RehearsalFileContainer container) : IProducerSubjectLedger
    {
        public Task<byte[]?> ReadAsync(string path, long maximum, CancellationToken token) => container.ReadBoundedAsync(path, maximum, token);
    }

    internal static void Configure(IServiceCollection services, RehearsalHostSettings settings)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentNullException.ThrowIfNull(settings);

        // The token provider: VerifierKafkaTokenProvider.Register has already replaced the shared registration, so this replaces that one.
        services.RemoveAll<IKafkaTokenProvider>();
        services.AddSingleton<IKafkaTokenProvider>(provider => new RehearsalTokenProvider(provider.GetRequiredService<TimeProvider>()));

        services.RemoveAll<ICompletionReceiptPublisher>();
        services.AddSingleton<ICompletionReceiptPublisher>(new RehearsalCompletionReceiptPublisher(settings.StoreRoot));
        services.RemoveAll<IKafkaNativeMonitoringStore>();
        services.AddSingleton<IKafkaNativeMonitoringStore>(provider => new RehearsalNativeMonitoringStore(settings.StoreRoot,
            provider.GetRequiredService<IOptions<KafkaNativeMonitoringOptions>>().Value.BlobContainer));

        if (Registered<IVerifierArtifactStore>(services))
        {
            services.RemoveAll<IVerifierArtifactStore>();
            services.AddSingleton<IVerifierArtifactStore>(provider =>
            {
                VerifierHostOptions options = provider.GetRequiredService<IOptions<VerifierHostOptions>>().Value;
                return new RehearsalVerifierArtifactStore(settings.StoreRoot, options.VerifierContainer!,
                    options.MaxArtifactBytes ?? options.MaxOutputBytes!.Value, options.MaxOutputBytes!.Value);
            });
        }
        if (Registered<ConsumerArtifactReader>(services))
        {
            services.RemoveAll<ConsumerArtifactReader>();
            services.AddSingleton(provider =>
            {
                VerifierHostOptions options = provider.GetRequiredService<IOptions<VerifierHostOptions>>().Value;
                var limits = new InputLimits(options.MaxInputDepth!.Value, options.MaxArtifactBytes ?? ConsumerRecordLimits.MaximumBlobBytes,
                    options.MaxTotalInputBytes ?? long.MaxValue, options.MaxRowBytes ?? ConsumerRecordLimits.MaximumRowBytes,
                    options.MaxRowsPerArtifact ?? ConsumerRecordLimits.MaximumRowsPerBlob, options.MaxInputEntries ?? long.MaxValue, options.MaxDiagnosticBytes!.Value);
                return new ConsumerArtifactReader(new RehearsalProducerArtifactStore(settings.StoreRoot, options.ConsumerRecordContainer!,
                    options.MaxArtifactBytes ?? ConsumerRecordLimits.MaximumBlobBytes), limits, options.BlobIoTimeout!.Value, provider.GetRequiredService<TimeProvider>());
            });
        }
        if (Registered<ILedgerArtifactSource>(services))
        {
            services.RemoveAll<ILedgerArtifactSource>();
            services.AddSingleton<ILedgerArtifactSource>(provider =>
            {
                VerifierHostOptions options = provider.GetRequiredService<IOptions<VerifierHostOptions>>().Value;
                return new RehearsalLedgerArtifactSource(settings.StoreRoot, options.LedgerContainer!, options.ArtifactPrefix!, options.MaxArtifactBytes!.Value);
            });
        }
        if (Registered<IProducerArtifactStore>(services))
        {
            services.RemoveAll<IProducerArtifactStore>();
            services.AddSingleton<IProducerArtifactStore>(provider =>
            {
                VerifierHostOptions options = provider.GetRequiredService<IOptions<VerifierHostOptions>>().Value;
                return new RehearsalProducerArtifactStore(settings.StoreRoot, options.LedgerContainer!, options.MaxArtifactBytes!.Value);
            });
        }

        if (Registered<VerifierKafkaSessionFactory>(services))
        {
            services.RemoveAll<VerifierKafkaSessionFactory>();
            services.AddSingleton(provider => CreateSessionFactory(provider, settings));
        }
        if (Registered<ConsumerCommittedOffsetReader>(services))
        {
            services.RemoveAll<ConsumerCommittedOffsetReader>();
            services.AddSingleton(provider => new ConsumerCommittedOffsetReader(
                provider.GetRequiredService<KafkaConfigurationFactory>(), provider.GetRequiredService<KafkaAuthenticationFactory>(),
                provider.GetRequiredService<IOptions<VerifierHostOptions>>(), provider.GetRequiredService<ConsumerVerificationPlan>(),
                provider.GetRequiredService<TimeProvider>(),
                (config, session, lifetime) => provider.GetRequiredService<KafkaAuthenticationFactory>()
                    .CreateConsumerBuilder<byte[], byte[]>(RehearsalTransform.Apply(config, settings.Bootstrap, settings.CaPem), session)
                    .SetKeyDeserializer(Deserializers.ByteArray).SetValueDeserializer(Deserializers.ByteArray)
                    .SetStatisticsHandler(VerifierKafkaSessionFactory.StatisticsHandler(lifetime!)).Build(),
                provider.GetRequiredService<KafkaNativeMonitoringCoordinator>()));
        }
    }

    /// <summary>
    /// Builds the session factory of VerifierKafkaSessionFactory's public constructor, with T applied to the consumer
    /// configuration copy at the one point where the native consumer is built.
    /// </summary>
    /// <remarks>
    /// The factory's only seam is a constructor that takes the whole session delegate, so this restates that delegate.
    /// It must follow VerifierKafkaSessionFactory.cs line for line except for the T call.
    /// </remarks>
    private static VerifierKafkaSessionFactory CreateSessionFactory(IServiceProvider provider, RehearsalHostSettings rehearsal)
    {
        KafkaConfigurationFactory configurations = provider.GetRequiredService<KafkaConfigurationFactory>();
        KafkaAuthenticationFactory authentication = provider.GetRequiredService<KafkaAuthenticationFactory>();
        IOptions<VerifierHostOptions> options = provider.GetRequiredService<IOptions<VerifierHostOptions>>();
        TimeProvider clock = provider.GetRequiredService<TimeProvider>();
        KafkaNativeMonitoringCoordinator monitoring = provider.GetRequiredService<KafkaNativeMonitoringCoordinator>();
        return new VerifierKafkaSessionFactory(cancellationToken =>
        {
            VerifierHostOptions settings = options.Value;
            var acquisition = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            IConsumer<byte[], byte[]>? consumer = null;
            KafkaNativeMonitoringLifetime lifetime = monitoring.CreateLifetime(new KafkaStatisticsIdentity(settings.ScenarioId!, settings.RunId!,
                KafkaClientRole.VerifierConsumer, settings.VerifierClientId!));
            bool built = false;
            try
            {
                var identity = new KafkaAuthenticationIdentity(settings.ScenarioId!, settings.RunId!,
                    KafkaClientRole.VerifierConsumer, settings.VerifierClientId!);
                KafkaOAuthBearerSession authenticationSession = authentication.CreateSession(identity, acquisition.Token);
                consumer = authentication.CreateConsumerBuilder<byte[], byte[]>(
                        RehearsalTransform.Apply(configurations.CreateVerifierConsumer().Configuration, rehearsal.Bootstrap, rehearsal.CaPem),
                        authenticationSession)
                    .SetKeyDeserializer(Deserializers.ByteArray)
                    .SetValueDeserializer(Deserializers.ByteArray)
                    .SetStatisticsHandler(VerifierKafkaSessionFactory.StatisticsHandler(lifetime))
                    .Build();
                built = true;
                lifetime.MarkBuilt();
                IAdminClient admin = new DependentAdminClientBuilder(consumer.Handle).Build();
                return new VerifierKafkaSession(consumer, admin, authenticationSession, clock, settings, acquisition, lifetime);
            }
            catch
            {
                if (!built) lifetime.MarkBuildFailed();
                try { consumer?.Dispose(); }
                finally { lifetime.Complete(false, "unknown"); acquisition.Dispose(); }
                throw;
            }
        });
    }

    private static bool Registered<T>(IServiceCollection services) => services.Any(descriptor => descriptor.ServiceType == typeof(T));
}
