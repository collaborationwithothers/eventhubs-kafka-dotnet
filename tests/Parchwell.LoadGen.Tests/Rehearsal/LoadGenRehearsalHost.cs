using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Statistics;
using Parchwell.Kafka.Telemetry;
using Parchwell.LoadGen.ProducerSubject;
using Parchwell.LoadGen.Run.Evidence;
using Parchwell.LoadGen.Run.Execution;
using Parchwell.LoadGen.Run.Publication;
using Parchwell.LoadGen.Run.Restart;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

using ProducerFactory = Func<ProducerConfig, KafkaStatisticsSession, RunEvidenceSession, KafkaOAuthBearerSession, IProducer<byte[], byte[]>>;

/// <summary>
/// Starts the production load generator as a local process for a rehearsal, against the local SASL_SSL broker.
/// </summary>
/// <remarks>
/// A rehearsal runs a consumer scenario's configurations before an Azure dispatch (issue 736 plan, sections 3 and
/// 5.3). The runner starts this class with <c>dotnet Parchwell.LoadGen.Tests.dll -class
/// Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost</c> and the rendered container environment. The role is
/// the production <c>Program.RunAsync</c>; the host replaces only the transform at the producer build, the token
/// provider, the four Blob-backed stores and the Azure Monitor registration. Without
/// <c>PARCHWELL_REHEARSAL_HOST=1</c> the test returns at once and passes, so ordinary test runs start no worker.
/// </remarks>
#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class LoadGenRehearsalHost
{
    // Without the variable the test returns and passes; with it, the test never returns, because it ends the process.
    [Fact]
    public async Task Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns()
    {
        if (!RehearsalEnvironment.IsHostEnabled) return;
        await RehearsalProcess.RunAndExitAsync(RunRoleAsync);
    }

    internal static async Task<int> RunRoleAsync()
    {
        string[] args = RehearsalEnvironment.ReadArguments();
        if (args is ["--k03-producer" or "--k03-publisher"]) return await RunProducerSubjectAsync(args);
        string bootstrap = RehearsalEnvironment.Required(RehearsalEnvironment.BootstrapVariable);
        string caPem = await File.ReadAllTextAsync(RehearsalEnvironment.Required(RehearsalEnvironment.CaVariable));
        string storeRoot = RehearsalEnvironment.Required(RehearsalEnvironment.StoreVariable);
        RehearsalEnvironment.ApplySyntheticWorkloadIdentity(storeRoot);
        var store = new RehearsalFileStore(storeRoot);
        return await Program.RunAsync(args, hostFactory: () => Program.BuildHostCore(args,
            services => ReplaceServices(services, store, bootstrap, caPem), RegisterNoAzureMonitor));
    }

    // The producer subject (docs/operations/k03-producer-subject.md). Every variable is read before the role starts,
    // so a rehearsal that forgets one fails at once rather than after a trial.
    private static async Task<int> RunProducerSubjectAsync(string[] args)
    {
        bool producer = args[0] == "--k03-producer";
        string storeRoot = RehearsalEnvironment.Required(RehearsalEnvironment.StoreVariable);
        var paths = new ProducerSubjectPaths(RehearsalEnvironment.Required(RehearsalEnvironment.OutputRootVariable),
            RehearsalEnvironment.Required(RehearsalEnvironment.CgroupVariable));
        string? bootstrap = producer ? RehearsalEnvironment.Required(RehearsalEnvironment.BootstrapVariable) : null;
        string? caPem = producer ? await File.ReadAllTextAsync(RehearsalEnvironment.Required(RehearsalEnvironment.CaVariable)) : null;
        string? pidFile = producer ? null : RehearsalEnvironment.Required(RehearsalEnvironment.ProducerPidFileVariable);
        RehearsalEnvironment.ApplySyntheticWorkloadIdentity(storeRoot);
        var store = new RehearsalFileStore(storeRoot);
        return await Program.RunAsync(args, services =>
        {
            services.RemoveAll<IKafkaTokenProvider>();
            services.AddSingleton<IKafkaTokenProvider>(provider => new RehearsalTokenProvider(provider.GetRequiredService<TimeProvider>()));
            services.RemoveAll<ProducerSubjectPaths>();
            services.AddSingleton(paths);
            services.RemoveAll<IProducerSubjectStore>();
            services.AddSingleton<IProducerSubjectStore>(new RehearsalProducerSubjectStore(store));
            if (producer) ReplaceProducerSubjectClient(services, bootstrap!, caPem!);
            else
            {
                services.RemoveAll<IProducerProcessTable>();
                services.AddSingleton<IProducerProcessTable>(new RehearsalProducerProcessTable(pidFile!));
            }
        });
    }

    private static void ReplaceProducerSubjectClient(IServiceCollection services, string bootstrap, string caPem)
    {
        Func<IServiceProvider, object> production = services.Last(descriptor => descriptor.ServiceType == typeof(ProducerSubjectClientFactory))
            .ImplementationFactory ?? throw new InvalidOperationException("rehearsal_producer_factory_registration_changed");
        services.AddSingleton<ProducerSubjectClientFactory>(provider =>
        {
            var inner = (ProducerSubjectClientFactory)production(provider);
            return (configuration, authentication, callbacks) =>
                inner(RehearsalKafka.Apply(configuration, bootstrap, caPem), authentication, callbacks);
        });
    }

    /// <summary>Applies the replacements of plan section 5.3 after the production registrations, so each one wins.</summary>
    internal static void ReplaceServices(IServiceCollection services, RehearsalFileStore store, string bootstrap, string caPem)
    {
        ArgumentNullException.ThrowIfNull(services);
        services.RemoveAll<IKafkaTokenProvider>();
        services.AddSingleton<IKafkaTokenProvider>(provider => new RehearsalTokenProvider(provider.GetRequiredService<TimeProvider>()));
        services.RemoveAll<IRunArtifactPublisher>();
        services.AddSingleton<IRunArtifactPublisher>(new RehearsalRunArtifactPublisher(store));
        services.RemoveAll<IProducerRunLifecycle>();
        services.AddSingleton<IProducerRunLifecycle>(new RehearsalProducerRunLifecycle(store));
        services.RemoveAll<IPredecessorEvidenceSource>();
        services.AddSingleton<IPredecessorEvidenceSource>(new RehearsalPredecessorEvidenceSource(store));
        services.RemoveAll<IKafkaNativeMonitoringStore>();
        services.AddSingleton<IKafkaNativeMonitoringStore>(new RehearsalNativeMonitoringStore(store));

        // The production delegate builds the producer. T wraps it, so the admission check and every recorded
        // setting still see the production configuration, and only the client object gets the local address.
        ServiceDescriptor production = services.Last(descriptor => descriptor.ServiceType == typeof(ProducerFactory));
        Func<IServiceProvider, object> productionFactory = production.ImplementationFactory
            ?? throw new InvalidOperationException("rehearsal_producer_factory_registration_changed");
        services.AddSingleton<ProducerFactory>(provider =>
        {
            var inner = (ProducerFactory)productionFactory(provider);
            return (configuration, statistics, evidence, authentication) =>
                inner(RehearsalKafka.Apply(configuration, bootstrap, caPem), statistics, evidence, authentication);
        });
    }

    internal static void RegisterNoAzureMonitor(IServiceCollection services, Action<ParchwellTelemetryOptions> configure)
    {
        var options = new ParchwellTelemetryOptions();
        configure(options);
        services.AddSingleton<IOptions<ParchwellTelemetryOptions>>(Options.Create(options));
    }
}
#pragma warning restore CA1707
