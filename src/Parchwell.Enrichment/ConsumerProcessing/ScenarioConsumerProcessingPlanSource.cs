using System.Collections.Immutable;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;

namespace Parchwell.Enrichment.ConsumerProcessing;

/// <summary>
/// Builds the worker's plan for C03, C10, C01, C18, C02, C07, C06, C04, C14, K02, K03, K04, C09 or H02 from the packaged scenario files. The subject gets C03's slow message, the kill count
/// of C10, C01 and C04 (C0), or the stop and shutdown mode of C18, C02, C07, C06 and C09, and the configuration's replaced settings; the witness gets the same window and delay
/// and runs the baseline, except in C02, C07 and C09, where the witness runs the configuration's replaced settings too (for C02 and C07, ADR-022 Amendment 2, "Group settings"; for C09, Amendment 4, "Group settings"). In C18, C02, C07, C06 and C04 both members record consumer errors, and in C14 every member does. In a C06 configuration that declares static membership, the subject
/// and the witness each get their own group.instance.id, as in C14's C1; there the subject also ends as a fenced instance on a fatal error. C14's C0 adds a zombie member, which runs the baseline with no group.instance.id.
/// C06 and C04 also give every member the debug contexts of their declarations. In K02 both members record consumer errors and resource rows, and the subject computes on the CPU for each message's processing time instead of waiting
/// (ADR-022 Amendment 3, "CPU-bound processing" and "Resource rows"). In K03 both members record consumer errors and memory resource rows, and both process by waiting, as every item but K02 does
/// (plan k03-memory-smoke 3A.4). In K04 both members record consumer errors and broker connections, and both process by waiting (plan k04-dns-smoke 3A.3); only the subject gets the configuration's replaced settings and idle pauses (plan k04-run 3A.3).
/// In C09 both members get the declared commit mode, commit statistics, debug contexts and replaced settings, and record consumer errors (plan c09-commit-smoke 3A.4, 3A.5).
/// In H02, which has C0 alone, both members run the baseline with the window and the delay and nothing else (ADR-022 Amendment 5).
/// </summary>
internal sealed class ScenarioConsumerProcessingPlanSource(IOptions<ConsumerProcessingOptions> options, string root) : IConsumerProcessingPlanSource
{
    // The scenario_parsing values of docs/operations/a01-runtime-limits.json. The member container is given no
    // parsing budget by the chart, so the source holds them as constants.
    private static readonly ScenarioLoadOptions LoadOptions = new()
    {
        MaxDocumentCharacters = 1048576, MaxNestingDepth = 32, MaxScalarCharacters = 65536, MaxParserEvents = 100000
    };

    public ConsumerProcessingPlan? GetPlan(string scenarioId, string configurationId)
    {
        if (scenarioId is not ("C03" or "C10" or "C01" or "C18" or "C02" or "C07" or "C06" or "C04" or "C14" or "K02" or "K03" or "K04" or "C09" or "H02") || configurationId is not ("C0" or "C1") || scenarioId == "H02" && configurationId != "C0") return null;
        try
        {
            ConsumerProcessingOptions identity = options.Value;
            var loader = new ScenarioLoader(new ScenarioFileSource(root), Options.Create(LoadOptions));
            LoadedScenario scenario = loader.LoadAsync(scenarioId).AsTask().GetAwaiter().GetResult();
            ResolvedScenario resolved = Resolve(scenario, identity);
            ConsumerProcessingDefinition processing = scenario.Definition.ConsumerProcessing!;
            ConsumerProfile consumer = scenario.Profile.Consumer!;
            bool subject = identity.Role == "subject";
            ConsumerSlowMessageDeclaration? slow = processing.Configurations.GetValueOrDefault(configurationId);
            int? killCount = processing.KillCounts.TryGetValue(configurationId, out int declaredKillCount) ? declaredKillCount : null;
            ConsumerStopDeclaration? stop = subject ? processing.Stops.GetValueOrDefault(configurationId) : null;
            ImmutableDictionary<string, ResolvedSetting> settings = resolved.Configurations[configurationId].Roles[KafkaClientRole.EnrichmentConsumer].Settings;
            return new ConsumerProcessingPlan
            {
                ConfigurationId = configurationId,
                ProcessingDelayMs = consumer.ProcessingDelayMs,
                WindowMs = processing.WindowMs,
                SlowMessage = subject && slow is not null ? new ConsumerSlowMessage(slow.Ordinal, slow.DurationMs, slow.Mode) : null,
                KillCount = subject ? killCount : null,
                StopConfigured = stop is not null,
                ShutdownMode = stop?.ShutdownMode,
                RecordsConsumerErrors = scenarioId is "C18" or "C02" or "C07" or "C06" or "C04" or "C14" or "K02" or "K03" or "K04" or "C09",
                RecordsConnections = processing.RecordsConnections.Contains(configurationId),
                IdlePauses = subject ? processing.IdlePauses.GetValueOrDefault(configurationId) : null,
                Zombie = identity.Role == "zombie" && processing.Zombies.Contains(configurationId),
                FencedEnding = scenarioId == "C14" && subject && processing.StaticMemberships.ContainsKey(configurationId),
                // The zombie never holds a group.instance.id, whatever the scenario declares (ADR-022 Amendment 2, "Zombie").
                GroupInstanceId = identity.Role != "zombie" && processing.StaticMemberships.TryGetValue(configurationId, out ConsumerStaticMembershipDeclaration? membership)
                    ? (subject ? membership.SubjectInstanceId : membership.WitnessInstanceId)
                    : null,
                DebugContexts = processing.DebugContexts.GetValueOrDefault(configurationId),
                CpuBound = subject && processing.CpuBound.Contains(configurationId),
                ResourceIntervalMs = processing.ResourceIntervalsMs.TryGetValue(configurationId, out int resourceInterval) ? resourceInterval : null,
                CommitMode = processing.CommitModes.GetValueOrDefault(configurationId),
                RecordsCommitStatistics = processing.RecordsCommitStatistics.Contains(configurationId),
                ConsumerSettings = subject || processing.EveryMemberSettings
                    ? settings.Where(pair => pair.Value.Override is not null).ToDictionary(pair => pair.Key, pair => pair.Value.Value, StringComparer.Ordinal)
                    : new Dictionary<string, string>(StringComparer.Ordinal)
            };
        }
        catch (Exception)
        {
            // A missing file or an invalid declaration is reported by the worker as consumer_plan_invalid.
            return null;
        }
    }

    private static ResolvedScenario Resolve(LoadedScenario scenario, ConsumerProcessingOptions identity)
    {
        var services = new ServiceCollection();
        foreach (KafkaClientRole role in new[] { KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer, KafkaClientRole.VerifierConsumer })
        {
            services.AddParchwellKafka(role, baseline =>
            {
                baseline.NamespaceName = identity.NamespaceName;
                baseline.ClientId = identity.PodName;
                if (role == KafkaClientRole.EnrichmentConsumer) baseline.EnrichmentGroupId = identity.GroupId;
            });
        }
        using ServiceProvider provider = services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
        return new ScenarioResolver(provider.GetRequiredService<KafkaConfigurationFactory>()).Resolve(scenario);
    }
}
