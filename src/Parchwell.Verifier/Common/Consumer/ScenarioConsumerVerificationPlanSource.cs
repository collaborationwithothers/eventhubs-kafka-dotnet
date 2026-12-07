using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Scenario;

namespace Parchwell.Verifier.Common.Consumer;

/// <summary>
/// Builds the verifier's plan for C03, C10, C01, C18, C02, C06 or C04 from the packaged scenario files: the effective settings each member must have
/// registered, and the completion deadline. The subject carries the configuration's replaced setting; the witness runs the baseline, except in C02, whose
/// definition states that every member runs the configuration's replacements (ADR-022 Amendment 2, "Group settings"), so its witness expects the subject's settings. C10 and C01 add the subject's kill count; C18 adds the subject's shutdown mode.
/// C06 adds the shutdown mode, its two subject instances and its member window, and holds every member to its <c>debug</c> contexts and, in C1, to its static <c>group.instance.id</c>.
/// C04 adds its subject instances (three in C0, each with the kill count, one in C1) and the scenario's window, which bounds each member's counted rebalance events, and holds every member to its <c>debug</c> contexts.
/// </summary>
internal sealed class ScenarioConsumerVerificationPlanSource(VerifierHostOptions options, ScenarioLoadOptions loadOptions, string root) : IConsumerVerificationPlanSource
{
    private static readonly string[] Reserved = ["bootstrap.servers", "client.id", "group.id"];

    public bool TryGetPlan(string scenarioId, string configurationId, out ConsumerVerificationPlan? plan)
    {
        plan = null;
        if (scenarioId is not ("C03" or "C10" or "C01" or "C18" or "C02" or "C06" or "C04") || configurationId is not ("C0" or "C1")) return false;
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
            plan = scenarioId == "C04"
                ? new ConsumerVerificationPlan(processing.KillCounts.TryGetValue(configurationId, out int rebalanceKillCount) ? rebalanceKillCount : null,
                    processing.CompletionDeadlineMs, subject, witness, null, null, null, instances, null, null, debug, null, processing.WindowMs)
                : processing.Stops.TryGetValue(configurationId, out ConsumerStopDeclaration? stop)
                ? new ConsumerVerificationPlan(null, processing.CompletionDeadlineMs, subject, witness, null, null, stop.ShutdownMode,
                    instances, membership?.SubjectInstanceId, membership?.WitnessInstanceId, debug, instances == 2 ? processing.WindowMs : null)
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
