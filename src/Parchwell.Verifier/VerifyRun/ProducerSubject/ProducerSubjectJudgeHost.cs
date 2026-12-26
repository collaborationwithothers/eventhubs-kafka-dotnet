using Azure.Identity;
using Azure.Storage.Blobs;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Parchwell.Kafka.Telemetry;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.Scenario;
using Parchwell.Verifier.Common.SingleAction;
using Parchwell.Verifier.Common.Storage;

namespace Parchwell.Verifier.VerifyRun.ProducerSubject;

/// <summary>The entry points of the producer-subject judge (K03-producer and K03-heap-limit) and of its configuration check. It builds no Kafka client.</summary>
internal static class ProducerSubjectJudgeHost
{
    private const int FailureExitCode = 1, InvalidConfigurationExitCode = 2, LifetimeExitCode = 124;

    internal static int ValidateConfiguration()
    {
        try
        {
            _ = ProducerSubjectJudgeOptions.Read(Environment.GetEnvironmentVariables());
            Console.WriteLine("{\"producer_subject_judge_configuration_valid\":true}");
            return 0;
        }
        catch (Exception exception) { Report("producer_subject_judge_configuration_invalid", exception); return InvalidConfigurationExitCode; }
    }

    internal static IHost BuildHost()
    {
        // First, so nothing is registered, read or written for settings it refuses.
        ProducerSubjectJudgeOptions options = ProducerSubjectJudgeOptions.Read(Environment.GetEnvironmentVariables());
        HostApplicationBuilder builder = Host.CreateApplicationBuilder([]);
        builder.Services.Configure<ConsoleLifetimeOptions>(value => value.SuppressStatusMessages = true);
        builder.Services.Configure<HostOptions>(value => value.ShutdownTimeout = TimeSpan.FromSeconds(options.Limits.CleanupSeconds));
        builder.Services.AddSingleton(options);
        builder.Services.AddSingleton<TimeProvider>(TimeProvider.System);
        builder.Services.AddParchwellScenarios(options.CopyTo);
        builder.Services.AddSingleton<IScenarioSource>(_ => new FileSystemScenarioSource(options.ScenarioRoot));
        builder.Services.AddSingleton(_ => new BlobServiceClient(new Uri(options.BlobServiceUri), new WorkloadIdentityCredential(), new BlobClientOptions { Retry = { MaxRetries = 0 } }));
        builder.Services.AddSingleton<IProducerSubjectLedger>(provider =>
            new BlobProducerSubjectLedger(provider.GetRequiredService<BlobServiceClient>().GetBlobContainerClient(options.LedgerContainer)));
        builder.Services.AddSingleton<IVerifierArtifactStore>(provider => new BlobVerifierArtifactStore(
            provider.GetRequiredService<BlobServiceClient>().GetBlobContainerClient(options.VerifierContainer),
            options.Limits.MaxCandidateBytes, options.Limits.MaxCandidateBytes));
        builder.Services.AddParchwellTelemetry(new WorkloadIdentityCredential(), value =>
        {
            value.ConnectionString = builder.Configuration["Telemetry:ConnectionString"] ?? "";
            value.ServiceName = "Parchwell.Verifier";
            value.ServiceInstanceId = options.PodName;
            value.ScenarioId = options.ScenarioId;
            value.RunId = options.RunId;
        });
        builder.Services.AddSingleton<ProducerSubjectSettingsResolver>();
        builder.Services.AddSingleton<ProducerSubjectJudgeHandler>();
        return builder.Build();
    }

    /// <summary>
    /// Judges the phase, stops the host, then writes the receipt. Exits 0 only for a <c>complete_valid</c> phase. An
    /// invalid or incomplete one exits 1 after both files are written (docs/adr/ADR-017.md), so its status is kept.
    /// </summary>
    internal static async Task<int> RunAsync(Func<IHost>? factory = null)
    {
        IHost? host = null;
        ITimer? watchdog = null;
        string ids = "";
        try
        {
            host = factory?.Invoke() ?? BuildHost();
            var options = host.Services.GetRequiredService<ProducerSubjectJudgeOptions>();
            ids = $" scenario_id={options.ScenarioId} run_id={options.RunId}";
            var clock = host.Services.GetRequiredService<TimeProvider>();
            var store = host.Services.GetRequiredService<IVerifierArtifactStore>();
            TimeSpan lifetime = TimeSpan.FromSeconds(options.Limits.ProcessLifetimeSeconds);
            watchdog = clock.CreateTimer(_ => Environment.Exit(LifetimeExitCode), null, lifetime, Timeout.InfiniteTimeSpan);
            using var process = new CancellationTokenSource(lifetime, clock);
            using var stopping = CancellationTokenSource.CreateLinkedTokenSource(process.Token,
                host.Services.GetRequiredService<IHostApplicationLifetime>().ApplicationStopping);
            await host.StartAsync(stopping.Token).ConfigureAwait(false);
            ProducerSubjectCandidateReference candidate = await host.Services.GetRequiredService<ProducerSubjectJudgeHandler>()
                .ExecuteAsync(stopping.Token).ConfigureAwait(false);

            IHost finished = host;
            host = null;
            await StopAsync(finished, options.Limits.CleanupSeconds, clock).ConfigureAwait(false);

            var receipt = new ProducerSubjectJudgeReceipt(1, ProducerSubjectJudgement.Mode, options.RunId, options.ScenarioId, options.Phase,
                options.ConfigurationId, options.SourceCommit, options.JobName, options.PodName, options.PodUid, candidate.CandidateSha256, candidate.Status);
            using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(options.Limits.BlobIoSeconds), clock);
            await store.CreateAsync(PhasePaths.JudgeCompletion(options.RunId, options.Phase), SingleActionWire.Write(receipt, options.Limits.MaxControlBytes), deadline.Token)
                .WaitAsync(deadline.Token).ConfigureAwait(false);
            return candidate.Status == ProducerSubjectJudgement.CompleteValid ? 0 : FailureExitCode;
        }
        catch (Exception exception) { Report("producer_subject_judge_failed", exception, ids); return FailureExitCode; }
        finally
        {
            host?.Dispose();
            watchdog?.Dispose();
        }
    }

    private static async Task StopAsync(IHost host, int cleanupSeconds, TimeProvider clock)
    {
        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(cleanupSeconds), clock);
        try { await host.StopAsync(deadline.Token).WaitAsync(deadline.Token).ConfigureAwait(false); }
        finally { await Task.Run(host.Dispose).WaitAsync(deadline.Token).ConfigureAwait(false); }
    }

    // Only this judge's own failure names are printed. A library's message can name a tenant or an account, and pod
    // logs are published (docs/adr/ADR-020.md).
    private static void Report(string operation, Exception exception, string ids = "") => Console.Error.WriteLine(
        exception.Message.StartsWith("producer_subject_judge_", StringComparison.Ordinal) ? exception.Message : operation + ":" + exception.GetType().Name + ids);
}
