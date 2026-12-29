using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Scenario;

namespace Parchwell.Verifier.Common.Consumer;

/// <summary>
/// Builds the verifier's plan for C03, C10, C01, C18, C02, C06, C07, C04, C09, C14, K02, K03, K04 or H02 from the packaged scenario files: the effective settings each member must have
/// registered, and the completion deadline. The subject carries the configuration's replaced setting; the witness runs the baseline, except in C02 and C07, whose
/// definitions state that every member runs the configuration's replacements (ADR-022 Amendment 2, "Group settings"), so their witnesses expect the subject's settings. C10 and C01 add the subject's kill count; C18 and C09 add the subject's shutdown mode. C09's definition also states that every member runs the configuration's replacements.
/// C06 adds the shutdown mode, its two subject instances and its member window, and holds every member to its <c>debug</c> contexts and, in C1, to its static <c>group.instance.id</c>.
/// C07 has C06's two subject instances, shutdown mode and member window and adds the two overlap values of its consumer-verify run (the second instance is the overlap, not a successor).
/// C14 C0 adds the zombie's settings, the baseline with no <c>group.instance.id</c>; C14 C1 has C07's two subject instances, overlap values and member window with no shutdown mode, and a fenced ending.
/// K02 adds the window and the subject's CPU limit in millicores from its definition; its members run the baseline settings (K02's configurations are empty), with one subject instance and no stop, kill count or slow message.
/// K03 adds the window, the subject's memory limit in MiB from its definition and the two OOM values of its consumer-verify run; its members run the baseline settings, with one subject instance and no stop, kill count or slow message.
/// K04 adds the window and the DNS query counts of its consumer-verify run; the subject's two overrides reach its expected settings from the packaged scenario file.
/// C04 adds its subject instances (three in C0, each with the kill count, one in C1) and the scenario's window, which bounds each member's counted rebalance events, and holds every member to its <c>debug</c> contexts.
/// </summary>
internal sealed class ScenarioConsumerVerificationPlanSource(VerifierHostOptions options, ScenarioLoadOptions loadOptions, string root) : IConsumerVerificationPlanSource
{
    private static readonly string[] Reserved = ["bootstrap.servers", "client.id", "group.id"];

    public bool TryGetPlan(string scenarioId, string configurationId, out ConsumerVerificationPlan? plan)
    {
        plan = null;
        if (scenarioId is not ("C03" or "C10" or "C01" or "C18" or "C02" or "C06" or "C07" or "C04" or "C09" or "C14" or "K02" or "K03" or "K04" or "H02") || !ConsumerPlanValidation.HasConfiguration(scenarioId, configurationId)) return false;
        try
        {
            var loader = new ScenarioLoader(new FileSystemScenarioSource(root), Options.Create(loadOptions));
            LoadedScenario scenario = loader.LoadAsync(scenarioId).AsTask().GetAwaiter().GetResult();
            ServiceCollection services = new();
            ConsumerPlanRoles.Register(services, options, options.VerifierClientId!);
            using ServiceProvider provider = services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
            KafkaConfigurationFactory factory = provider.GetRequiredService<KafkaConfigurationFactory>();
            ResolvedScenario resolved = new ScenarioResolver(factory).Resolve(scenario);
            Dictionary<string, string> subject = resolved.Configurations[configurationId].Roles[KafkaClientRole.EnrichmentConsumer].Settings
                .Where(pair => !Reserved.Contains(pair.Key)).ToDictionary(pair => pair.Key, pair => pair.Value.Value, StringComparer.Ordinal);
            ConsumerProcessingDefinition processing = scenario.Definition.ConsumerProcessing!;
            Dictionary<string, string> witness = processing.EveryMemberSettings
                ? new Dictionary<string, string>(subject, StringComparer.Ordinal)
                : factory.CreateEnrichmentConsumer().Configuration
                    .Where(pair => !Reserved.Contains(pair.Key)).ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal);
            int instances = processing.SubjectInstances.GetValueOrDefault(configurationId, 1);
            string? debug = processing.DebugContexts.GetValueOrDefault(configurationId);
            ConsumerStaticMembershipDeclaration? membership = processing.StaticMemberships.GetValueOrDefault(configurationId);
            if (debug is not null) { subject["debug"] = debug; witness["debug"] = debug; }
            if (membership is not null) { subject["group.instance.id"] = membership.SubjectInstanceId; witness["group.instance.id"] = membership.WitnessInstanceId; }
            bool zombie = ConsumerPlanValidation.IsZombieScenario(scenarioId, configurationId), fenced = ConsumerPlanValidation.IsFencedScenario(scenarioId, configurationId);
            plan = scenarioId == "C14"
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness, SubjectInstances: instances,
                    SubjectInstanceId: membership?.SubjectInstanceId, WitnessInstanceId: membership?.WitnessInstanceId, DebugContexts: debug,
                    MemberWindowMs: instances == 2 ? processing.WindowMs : null,
                    OverlapConfirmed: fenced ? options.ConsumerOverlapConfirmed : null, OverlapStartedUtc: fenced ? OverlapStarted(options) : null,
                    ZombieSettings: zombie ? new Dictionary<string, string>(witness, StringComparer.Ordinal) : null, FencedEnding: fenced)
                : scenarioId == "K02"
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness, processing.WindowMs, null, null, 1, null, null, null, null, null, null, null, null, false,
                    processing.SubjectCpuLimitsMillicores[configurationId])
                : scenarioId == "K03"
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness, processing.WindowMs, null, null, 1, null, null, null, null, null, null, null, null, false,
                    null, processing.SubjectMemoryLimitsMib[configurationId], options.ConsumerSubjectOomKilled, options.ConsumerWitnessOomKilled)
                : scenarioId == "K04"
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness, processing.WindowMs,
                    DnsEvidence: ConsumerDnsEvidence.TryParse(options.ConsumerDnsEvidence, out ConsumerDnsEvidence? dns) ? dns : null)
                : scenarioId == "C04"
                ? new ConsumerVerificationPlan(processing.KillCounts.TryGetValue(configurationId, out int rebalanceKillCount) ? rebalanceKillCount : null,
                    processing.CompletionDeadlineMs, subject, witness, null, null, null, instances, null, null, debug, null, processing.WindowMs)
                : processing.Stops.TryGetValue(configurationId, out ConsumerStopDeclaration? stop)
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness, null, null, stop.ShutdownMode,
                    instances, membership?.SubjectInstanceId, membership?.WitnessInstanceId, debug, instances == 2 ? processing.WindowMs : null, null,
                    ConsumerPlanValidation.IsOverlapScenario(scenarioId, configurationId) ? options.ConsumerOverlapConfirmed : null, ConsumerPlanValidation.IsOverlapScenario(scenarioId, configurationId) ? OverlapStarted(options) : null)
                : scenarioId == "H02"
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness)
                : processing.KillCounts.TryGetValue(configurationId, out int killCount)
                ? new ConsumerVerificationPlan(killCount, processing.CompletionDeadlineMs, subject, witness, null, null)
                : new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness,
                    processing.WindowMs, processing.Configurations[configurationId].Mode);
            return true;
        }
        catch (Exception)
        {
            // A missing file or an invalid declaration surfaces as consumer_plan_invalid at startup.
            plan = null;
            return false;
        }
    }

    /// <summary>The overlap Job's apply time as the verify run was given it, or null when it was not given or does not parse; the host options validator rejects the latter.</summary>
    private static DateTimeOffset? OverlapStarted(VerifierHostOptions options) =>
        DateTimeOffset.TryParseExact(options.ConsumerOverlapStartedUtc, ["yyyy-MM-dd'T'HH:mm:ss'Z'", "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'"], System.Globalization.CultureInfo.InvariantCulture,
            System.Globalization.DateTimeStyles.AssumeUniversal | System.Globalization.DateTimeStyles.AdjustToUniversal, out DateTimeOffset value) ? value : null;
}

/// <summary>Registers the three Kafka roles a consumer scenario declares, so its scenario resolves in a verifier process.</summary>
internal static class ConsumerPlanRoles
{
    internal static void Register(IServiceCollection services, VerifierHostOptions options, string producerClientId)
    {
        services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, baseline =>
        {
            baseline.NamespaceName = options.NamespaceName!;
            baseline.ClientId = producerClientId;
        });
        services.AddParchwellKafka(KafkaClientRole.VerifierConsumer, baseline =>
        {
            baseline.NamespaceName = options.NamespaceName!;
            baseline.ClientId = options.VerifierClientId!;
        });
        services.AddParchwellKafka(KafkaClientRole.EnrichmentConsumer, baseline =>
        {
            baseline.NamespaceName = options.NamespaceName!;
            baseline.ClientId = options.VerifierClientId!;
            baseline.EnrichmentGroupId = ConsumerPlanValidation.GroupId(options);
        });
    }
}
