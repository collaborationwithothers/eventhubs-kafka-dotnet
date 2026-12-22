using System.Collections;
using Azure.Identity;
using Confluent.Kafka;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Configuration;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>The entry points of the producer subject's two containers and of their configuration check.</summary>
/// <remarks>
/// Neither container registers the Azure Monitor exporter or native monitoring, which would add memory and network
/// traffic to the container under test. The host is built for dependency injection and never started.
/// </remarks>
internal static class ProducerSubjectHost
{
    private const int FailureExitCode = 1;

    internal static Task<int> RunProducerAsync(Action<IServiceCollection>? configureServices = null) =>
        Task.FromResult(Run("k03_producer_subject_failed", () =>
        {
            using IHost host = BuildHost(ProducerSubjectOptions.ProducerRole, configureServices);
            return RunProducer(host.Services);
        }));

    internal static async Task<int> RunPublisherAsync(Action<IServiceCollection>? configureServices = null)
    {
        try
        {
            using IHost host = BuildHost(ProducerSubjectOptions.PublisherRole, configureServices);
            IServiceProvider services = host.Services;
            ProducerSubjectOptions options = services.GetRequiredService<ProducerSubjectOptions>();
            TimeProvider clock = services.GetRequiredService<TimeProvider>();
            using ITimer watchdog = Watchdog(clock, options);
            var publisher = new ProducerSubjectPublisher(options, services.GetRequiredService<ProducerSubjectPaths>(),
                new ProducerSubjectCgroup(services.GetRequiredService<ProducerSubjectPaths>().CgroupRoot),
                services.GetRequiredService<IProducerProcessTable>(), services.GetRequiredService<IProducerSubjectStore>(),
                clock, (wait, token) => Task.Delay(wait, clock, token));
            await publisher.PublishAsync(CancellationToken.None).ConfigureAwait(false);
            return 0;
        }
        catch (Exception exception)
        {
            Report("k03_producer_subject_publisher_failed", exception);
            return FailureExitCode;
        }
    }

    internal static int ValidateConfiguration() => Run("k03_producer_subject_configuration_invalid", () =>
    {
        using IHost host = BuildHost(role: null, configureServices: null);
        _ = host.Services.GetRequiredService<KafkaConfigurationFactory>().CreateLoadGenProducer();
        Console.Out.WriteLine("{\"k03_producer_subject_configuration_valid\":true}");
        return 0;
    });

    // Enforced check 1 runs first: nothing is registered, built or created for settings it refuses.
    internal static IHost BuildHost(string? role, Action<IServiceCollection>? configureServices)
    {
        ProducerSubjectOptions options = ProducerSubjectOptions.Read(Environment.GetEnvironmentVariables().Cast<DictionaryEntry>()
            .Select(entry => new KeyValuePair<string, string>((string)entry.Key, (string?)entry.Value ?? "")), role);
        HostApplicationBuilder builder = Host.CreateApplicationBuilder([]);
        builder.Services.AddSingleton(options);
        builder.Services.AddSingleton(ProducerSubjectLoad.From(options));
        builder.Services.AddSingleton(ProducerSubjectPaths.Production);
        builder.Services.AddSingleton<TimeProvider>(TimeProvider.System);
        builder.Services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, value =>
        {
            value.NamespaceName = options.NamespaceName;
            value.ClientId = options.PodName;
        });
        builder.Services.AddParchwellKafkaAuthentication(value =>
        {
            value.TenantId = builder.Configuration["AZURE_TENANT_ID"];
            value.ClientId = builder.Configuration["AZURE_CLIENT_ID"];
            value.TokenFilePath = builder.Configuration["AZURE_FEDERATED_TOKEN_FILE"];
            value.TokenScopeOverride = null;
        });
        builder.Services.AddSingleton<ProducerSubjectClientFactory>(provider => (configuration, session, callbacks) =>
            provider.GetRequiredService<KafkaAuthenticationFactory>().CreateProducerBuilder<byte[], byte[]>(configuration, session)
                .SetStatisticsHandler((_, report) => callbacks.OnStatistics(report))
                .SetErrorHandler((_, error) => callbacks.OnError(error))
                .Build());
        builder.Services.AddSingleton<IProducerProcessTable>(new ProcProducerProcessTable(ProcProducerProcessTable.ProducerExecutable));
        builder.Services.AddSingleton<IProducerSubjectStore>(_ =>
            new BlobProducerSubjectStore(new Uri(options.BlobEndpoint), options.BlobContainer, new WorkloadIdentityCredential()));
        configureServices?.Invoke(builder.Services);
        return builder.Build();
    }

    private static int RunProducer(IServiceProvider services)
    {
        TimeProvider clock = services.GetRequiredService<TimeProvider>();
        long started = clock.GetTimestamp();
        ProducerSubjectOptions options = services.GetRequiredService<ProducerSubjectOptions>();
        ProducerSubjectPaths paths = services.GetRequiredService<ProducerSubjectPaths>();
        using ITimer watchdog = Watchdog(clock, options);
        using var journal = new ProducerSubjectJournal(paths.Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, Environment.Exit);
        UnhandledExceptionEventHandler outOfMemory = (_, arguments) =>
        {
            if (arguments.ExceptionObject is OutOfMemoryException) journal.RecordOutOfMemory();
        };
        AppDomain.CurrentDomain.UnhandledException += outOfMemory;
        try
        {
            var cgroup = new ProducerSubjectCgroup(paths.CgroupRoot);
            ProducerConfig configuration = services.GetRequiredService<KafkaConfigurationFactory>().CreateLoadGenProducer().Configuration;
            KafkaOAuthBearerSession session = services.GetRequiredService<KafkaAuthenticationFactory>()
                .CreateSession(new(options.ScenarioId, options.RunId, KafkaClientRole.LoadGenProducer, options.PodName));
            ProducerSubjectClientFactory factory = services.GetRequiredService<ProducerSubjectClientFactory>();
            var run = new ProducerSubjectRun(options, services.GetRequiredService<ProducerSubjectLoad>(), journal, cgroup, clock,
                wait => Thread.Sleep(wait < TimeSpan.FromMilliseconds(1) ? TimeSpan.FromMilliseconds(1) : wait));
            return run.Execute(callbacks => factory(configuration, session, callbacks),
                json => ProducerSubjectRun.WriteRegistration(json, options, cgroup, Environment.GetEnvironmentVariables(), configuration),
                started);
        }
        finally { AppDomain.CurrentDomain.UnhandledException -= outOfMemory; }
    }

    private static ITimer Watchdog(TimeProvider clock, ProducerSubjectOptions options) => clock.CreateTimer(_ =>
    {
        Console.Error.WriteLine($"k03_producer_subject_lifetime_expired scenario_id={options.ScenarioId} run_id={options.RunId}");
        Environment.Exit(FailureExitCode);
    }, null, TimeSpan.FromSeconds(options.ProcessLifetimeSeconds), Timeout.InfiniteTimeSpan);

    private static int Run(string operation, Func<int> action)
    {
        try { return action(); }
        catch (Exception exception)
        {
            Report(operation, exception);
            return FailureExitCode;
        }
    }

    // The settings check's message names only the setting, never its value.
    private static void Report(string operation, Exception exception) =>
        Console.Error.WriteLine($"{operation}:{exception.GetType().Name}:{exception.Message}");
}
