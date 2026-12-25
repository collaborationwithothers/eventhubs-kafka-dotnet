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

    internal static Task<int> RunProducerAsync(Action<IServiceCollection>? configureServices = null)
    {
        // The warm-up limit counts from the process start, so the time is taken before the host is built.
        long started = TimeProvider.System.GetTimestamp();
        ProducerSubjectOptions? options = null;
        try
        {
            using IHost host = BuildHost(ProducerSubjectOptions.ProducerRole, configureServices);
            options = host.Services.GetRequiredService<ProducerSubjectOptions>();
            return Task.FromResult(RunProducer(host.Services, started));
        }
        catch (Exception exception)
        {
            Report("k03_producer_subject_failed", exception, options);
            return Task.FromResult(FailureExitCode);
        }
    }

    internal static async Task<int> RunPublisherAsync(Action<IServiceCollection>? configureServices = null)
    {
        ProducerSubjectOptions? options = null;
        try
        {
            using IHost host = BuildHost(ProducerSubjectOptions.PublisherRole, configureServices);
            IServiceProvider services = host.Services;
            options = services.GetRequiredService<ProducerSubjectOptions>();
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
            Report("k03_producer_subject_publisher_failed", exception, options);
            return FailureExitCode;
        }
    }

    internal static int ValidateConfiguration()
    {
        ProducerSubjectOptions? options = null;
        try
        {
            using IHost host = BuildHost(role: null, configureServices: null);
            options = host.Services.GetRequiredService<ProducerSubjectOptions>();
            _ = host.Services.GetRequiredService<KafkaConfigurationFactory>().CreateLoadGenProducer();
            Console.Out.WriteLine("{\"k03_producer_subject_configuration_valid\":true}");
            return 0;
        }
        catch (Exception exception)
        {
            Report("k03_producer_subject_configuration_invalid", exception, options);
            return FailureExitCode;
        }
    }

    /// <summary>
    /// Records a managed out-of-memory ending that no caller caught, as on the delivery and sampler threads.
    /// </summary>
    internal static UnhandledExceptionEventHandler OutOfMemoryHandler(ProducerSubjectJournal journal) => (_, arguments) =>
    {
        if (arguments.ExceptionObject is OutOfMemoryException) journal.RecordOutOfMemory();
    };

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
                // Without a handler the client writes its own lines, with broker host names, to the pod log.
                .SetLogHandler((_, message) => Console.Error.WriteLine(
                    $"k03_producer_subject_client_log:{message.Facility}:{message.Level} scenario_id={options.ScenarioId} run_id={options.RunId}"))
                .Build());
        builder.Services.AddSingleton<IProducerProcessTable>(new ProcProducerProcessTable(ProcProducerProcessTable.ProducerExecutable));
        builder.Services.AddSingleton<IProducerSubjectStore>(_ =>
            new BlobProducerSubjectStore(new Uri(options.BlobEndpoint), options.BlobContainer, new WorkloadIdentityCredential()));
        configureServices?.Invoke(builder.Services);
        return builder.Build();
    }

    private static int RunProducer(IServiceProvider services, long started)
    {
        TimeProvider clock = services.GetRequiredService<TimeProvider>();
        ProducerSubjectOptions options = services.GetRequiredService<ProducerSubjectOptions>();
        ProducerSubjectPaths paths = services.GetRequiredService<ProducerSubjectPaths>();
        using ITimer watchdog = Watchdog(clock, options);
        using var journal = new ProducerSubjectJournal(paths.Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, Environment.Exit);
        UnhandledExceptionEventHandler outOfMemory = OutOfMemoryHandler(journal);
        AppDomain.CurrentDomain.UnhandledException += outOfMemory;
        try
        {
            var cgroup = new ProducerSubjectCgroup(paths.CgroupRoot);
            ProducerConfig configuration = ClientConfiguration(services.GetRequiredService<KafkaConfigurationFactory>(), options);
            KafkaOAuthBearerSession session = services.GetRequiredService<KafkaAuthenticationFactory>()
                .CreateSession(new(options.ScenarioId, options.RunId, KafkaClientRole.LoadGenProducer, options.PodName));
            ProducerSubjectClientFactory factory = services.GetRequiredService<ProducerSubjectClientFactory>();
            var run = new ProducerSubjectRun(options, services.GetRequiredService<ProducerSubjectLoad>(), journal, cgroup, clock,
                wait => Thread.Sleep(wait < TimeSpan.FromMilliseconds(1) ? TimeSpan.FromMilliseconds(1) : wait));
            return run.Execute(callbacks => factory(configuration, session, callbacks),
                json => ProducerSubjectRun.WriteRegistration(json, options, cgroup, Environment.GetEnvironmentVariables(), configuration),
                started);
        }
        // The client settings and session are made before the run, which records its own.
        catch (OutOfMemoryException)
        {
            journal.RecordOutOfMemory();
            return ProducerSubjectJournal.OutOfMemoryExitCode;
        }
        finally { AppDomain.CurrentDomain.UnhandledException -= outOfMemory; }
    }

    /// <summary>The baseline producer settings, with the queue limit replaced when the scenario sets one.</summary>
    internal static ProducerConfig ClientConfiguration(KafkaConfigurationFactory factory, ProducerSubjectOptions options)
    {
        ProducerConfig configuration = factory.CreateLoadGenProducer().Configuration;
        if (options.QueueLimitKbytes is { } kbytes) configuration.QueueBufferingMaxKbytes = kbytes;
        return configuration;
    }

    private static ITimer Watchdog(TimeProvider clock, ProducerSubjectOptions options) => clock.CreateTimer(_ =>
    {
        Console.Error.WriteLine($"k03_producer_subject_lifetime_expired scenario_id={options.ScenarioId} run_id={options.RunId}");
        Environment.Exit(FailureExitCode);
    }, null, TimeSpan.FromSeconds(options.ProcessLifetimeSeconds), Timeout.InfiniteTimeSpan);

    // Only the worker's own failure names are printed. A library's message can name a tenant or an account, and
    // pod logs are published (ADR-020).
    private static void Report(string operation, Exception exception, ProducerSubjectOptions? options)
    {
        string name = exception.Message.StartsWith("k03_producer_subject_", StringComparison.Ordinal) ? ":" + exception.Message : "";
        Console.Error.WriteLine($"{operation}:{exception.GetType().Name}{name} scenario_id={options?.ScenarioId ?? "unknown"} run_id={options?.RunId ?? "unknown"}");
    }
}
