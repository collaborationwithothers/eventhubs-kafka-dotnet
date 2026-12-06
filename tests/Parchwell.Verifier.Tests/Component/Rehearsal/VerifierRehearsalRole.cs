using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Configuration;
using Parchwell.Kafka.Statistics;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Kafka;
using Parchwell.Verifier.Common.Serialization;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.VerifyRun.Consumer.Offsets;
using Parchwell.Verifier.VerifyRun.Storage;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>
/// Runs the production verifier host in mode start-line or consumer-verify with only the replacements of plan section 5.3:
/// transform T at client build, the rehearsal token provider, the file store for every Blob store, and no Azure Monitor
/// telemetry. No verifier judgement code is replaced.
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
        if (SelectedMode() is null) throw new InvalidOperationException("rehearsal_setting_invalid:Verifier__Mode");
        settings.PrepareSyntheticIdentity();
        return Program.RunAsync(settings.Arguments, services => Configure(services, settings), registerTelemetry: (_, _) => { });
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
