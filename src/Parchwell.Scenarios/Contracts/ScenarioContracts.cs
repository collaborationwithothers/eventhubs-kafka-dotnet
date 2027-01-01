using System.Collections.Immutable;
using Parchwell.Kafka.Configuration;

namespace Parchwell.Scenarios;

/// <summary>
/// Where a value came from: the logical path of its YAML document, such as
/// scenarios/A01/scenario.yaml, and its one-based line and column when known.
/// </summary>
public sealed record SourceLocation(string Path, int? Line = null, int? Column = null);

/// <summary>One validation problem found in a scenario definition or profile.</summary>
/// <remarks>
/// <see cref="ScenarioDiagnostic.Code"/> is a stable identifier that callers may compare. It changes only through a
/// documented migration (docs/operations/scenario-contract.md, "Diagnostic code migration").
/// <see cref="ScenarioDiagnostic.FieldPath"/> names the YAML field, such as configurations.c1.LoadGenProducer.
/// </remarks>
public sealed record ScenarioDiagnostic(string Source, string FieldPath, string Code, string Message,
    int? Line = null, int? Column = null);

/// <summary>
/// An override: one value in a scenario definition that replaces one baseline Kafka setting
/// for one client role, with the place in the file where it was written.
/// </summary>
/// <remarks>
/// The loader stores policy-admitted strings, plain decimal Int32 values, boolean literals, or plain omit. Which keys, roles and ranges are
/// allowed is checked later by <see cref="ScenarioResolver"/>. Overrides are how a scenario expresses
/// its configurations as deltas from the baseline (ADR-014, ADR-015).
/// </remarks>
public sealed record SettingOverride(string Value, SourceLocation Location);

/// <summary>
/// A configuration: one named variant of the experiment, such as a baseline run or a run with a
/// changed timeout. It holds the overrides to apply, grouped by Kafka client role.
/// </summary>
/// <remarks>
/// A configuration with no overrides runs the baseline unchanged, and is valid. The scenario runs
/// each configuration the number of times given by <see cref="ScenarioDefinition.Repeats"/>.
/// The identifier is an ASCII slug that starts with a letter.
/// </remarks>
public sealed record ScenarioConfiguration(string Id,
    ImmutableDictionary<KafkaClientRole, ImmutableDictionary<string, SettingOverride>> Overrides);

/// <summary>
/// A measure: a request that runs of this scenario record one named measurement for one client role,
/// such as verifier.loss for the verifier consumer.
/// </summary>
/// <remarks>
/// The id must be in the declaration catalogue (<see cref="MeasurementCatalog"/>). A valid request does
/// not mean a collector for it exists yet (docs/operations/scenario-contract.md, "Measurements and review boundaries").
/// </remarks>
public sealed record MeasurementRequest(string Id, KafkaClientRole Role);

/// <summary>The fault kinds a scenario may declare for live runs against Event Hubs.</summary>
public enum LiveFaultKind
{
    None,
    Throttling
}

/// <summary>The fault kinds a scenario may declare for component tests against a local broker (ADR-016).</summary>
public enum ComponentFaultKind
{
    None,
    ToxiproxyLatency
}

/// <summary>
/// The live fault: whether, and for which configurations, a live run is declared to run under
/// throttling. This library records the intent only; it does not cause throttling.
/// </summary>
public sealed record LiveFault(LiveFaultKind Kind, ImmutableArray<string> Configurations);

/// <summary>
/// The component fault: whether, and for which configurations, component tests add Toxiproxy latency
/// (ADR-016). <see cref="ComponentFault.Direction"/> and <see cref="ComponentFault.LatencyMs"/> are set only for
/// <see cref="ComponentFaultKind.ToxiproxyLatency"/>.
/// </summary>
public sealed record ComponentFault(ComponentFaultKind Kind, ImmutableArray<string> Configurations,
    string? Direction = null, int? LatencyMs = null);

/// <summary>
/// The fault of a scenario: the condition deliberately applied to some configurations. It has a live
/// part and a component part, each of which may be none; the two run independently.
/// </summary>
public sealed record FaultDefinition(LiveFault Live, ComponentFault Component);

/// <summary>The supported probe predicate operators.</summary>
public enum ProbeOperator
{
    GreaterThan
}

/// <summary>
/// A gate: a check that must pass before some full runs of a scenario may go ahead. The only kinds are
/// <see cref="NoGate"/> and <see cref="ProbeGate"/>; the private protected constructor keeps the set closed.
/// </summary>
public abstract record ScenarioGate
{
    private protected ScenarioGate() { }
}

/// <summary>An explicit declaration that no gate is required.</summary>
public sealed record NoGate : ScenarioGate;

/// <summary>
/// A probe gate: a separate phase, run before the full runs, that tests a predicate on one
/// measurement. <see cref="ProbeGate.Configuration"/> is the configuration the probe runs, and
/// <see cref="ProbeGate.Repeats"/> is the probe's own repeat count. <see cref="ProbeGate.Configurations"/> lists the full
/// configurations that may run only if the probe passes.
/// </summary>
/// <remarks>
/// What pass, fail and missing evidence mean is fixed by docs/operations/scenario-contract.md,
/// "Scenario schema". This library declares the gate only; it does not run or evaluate a probe.
/// </remarks>
public sealed record ProbeGate(string Configuration, MeasurementRequest Measurement,
    ProbeOperator Operator, int ThresholdMs, int Repeats, ImmutableArray<string> Configurations) : ScenarioGate;

/// <summary>
/// A scenario definition: the validated content of scenarios/&lt;ID&gt;/scenario.yaml, which says
/// what runs for one frozen-inventory item (ADR-014). A scenario is that item's experiment.
/// </summary>
/// <remarks>
/// <para>
/// It names the baseline (always Parchwell.Kafka, see ADR-015), the Kafka client roles taking part,
/// the workload profile, the configurations, the fault, the repeat count, the gate and the measures.
/// </para>
/// <para>
/// <see cref="ScenarioDefinition.Repeats"/> is how many times each configuration's full run is repeated. Each repeat is
/// one run window (ADR-013). It is at least <see cref="ScenarioContract.MinimumRepeats"/>.
/// </para>
/// <para>
/// The predicted outcome lives in a separate protected file, expected.yaml, which this library never
/// reads, so a prediction cannot shape what runs (ADR-014).
/// </para>
/// </remarks>
public sealed record ScenarioDefinition(int SchemaVersion, string Id, string Baseline,
    ImmutableArray<KafkaClientRole> Roles, string Profile,
    ImmutableDictionary<string, ScenarioConfiguration> Configurations, FaultDefinition Fault,
    int Repeats, ScenarioGate Gate, ImmutableArray<MeasurementRequest> Measures, SourceLocation Source,
    SingleActionDefinition? SingleAction = null, ProbeV2Definition? ProbeV2 = null, IdleObservationDefinition? IdleObservation = null,
    ConsumerProcessingDefinition? ConsumerProcessing = null, ProducerSubjectDefinition? ProducerSubject = null);

/// <summary>
/// The validated producer-subject declaration of K03-producer and K03-heap-limit: a producer whose delivery to Event Hubs is stalled, at one
/// memory limit for each configuration (docs/adr/ADR-024.md); owning checks are in scenario-contract.md, "Producer subject declaration".
/// </summary>
/// <param name="Topic">The scenario's own topic.</param>
/// <param name="StallMode">When the network block starts: <c>after_warmup</c>, once one warm-up message is delivered.</param>
/// <param name="LateDeliveryMs">How long after the load starts a message may be prepared and still be delivered without making the repeat invalid (ADR-024, "Invalid repeat"). At 0, any delivered message of the load makes it invalid.</param>
/// <param name="MemoryLimitsMib">The producer container's memory limit in MiB, by configuration ID.</param>
public sealed record ProducerSubjectDefinition(string Topic, string StallMode, int LateDeliveryMs, ImmutableDictionary<string, int> MemoryLimitsMib)
{
    /// <summary>How the producer fills each message: <c>new_per_message</c> gives every message its own array. Null when the declaration does not set it.</summary>
    public string? PayloadMode { get; init; }

    /// <summary>The GC heap hard limit as a percent of the container's limit, by configuration ID. A configuration with no entry runs the runtime's default.</summary>
    public ImmutableDictionary<string, int> HeapLimitPercents { get; init; } = ImmutableDictionary<string, int>.Empty;
}

/// <summary>The validated probe-v2 rows of B08, E01, F06, A05 and A06; owning checks are in scenario-contract.md.</summary>
public sealed record ProbeV2Definition(ImmutableDictionary<string, ProbeV2Configuration> Configurations);

/// <summary>One probe action with its fixed identity, location, value and network rules.</summary>
public sealed record ProbeV2Configuration(string Action, KafkaClientRole Role, string ServiceAccount, string Topic,
    string PartitionMode, int? Partition, string ValueKind, int WindowMs, string KeyRule, string ReadRule,
    int BootstrapPort, string NetworkPath)
{
    /// <summary>The <c>reconnect.backoff.ms</c> the client of the action stage sets. Holds 2000 for A06 and is null for every other item, whose client keeps the librdkafka default.</summary>
    public int? ReconnectBackoffMs { get; init; }
}

/// <summary>The validated idle-observation declaration of A02, A03 or A04, with its fixed timing literals; owning checks are in scenario-contract.md, "Idle observation declarations".</summary>
public sealed record IdleObservationDefinition(string Action, KafkaClientRole Role, int IdleSeconds, int StatisticsIntervalMs, int MaxStatisticsReports);

/// <summary>
/// The validated consumer-processing declaration of C03, C10, C01, C18, C02, C07, C06, C04, C14, K02, K03, K04, C09 or H02, with its fixed literals; owning checks are in
/// scenario-contract.md, "Consumer processing declarations". <c>Configurations</c> holds C03's slow messages and is empty
/// for C10, C01, C18, C02, C07, C06 and C04; <c>KillCounts</c> holds the subject's kill count of each configuration of C10, C01 and C04 (C0 only) and is empty
/// for C03, C18, C02, C07 and C06; <c>Stops</c> holds the stop of each configuration of C18, C02, C07, C06 and C09 and is empty for C03, C10, C01 and C04;
/// <c>SubjectInstances</c> holds the count of C06, C07, C04 and C14 (C1 only) for each configuration; <c>Overlaps</c> holds the overlap of each configuration of C07 and of C14's C1; <c>StaticMemberships</c> holds C06's C1 entry and C14's C1 entry;
/// <c>Zombies</c> holds the configuration IDs that name a zombie member, C14's C0 only;
/// <c>DebugContexts</c> holds the librdkafka debug contexts of C06, C04 and C09 for each configuration, applied to every member. <c>StaticMemberships</c> is empty for C04 as well. <c>StaticMemberships</c>, <c>DebugContexts</c> and <c>Overlaps</c>
/// are empty for C03, C10, C01, C18 and C02, <c>StaticMemberships</c> and <c>DebugContexts</c> are empty for C07, and <c>DebugContexts</c> is empty for C14.
/// </summary>
public sealed record ConsumerProcessingDefinition(int WindowMs, int CompletionDeadlineMs, ImmutableDictionary<string, ConsumerSlowMessageDeclaration> Configurations,
    ImmutableDictionary<string, int> KillCounts)
{
    public ImmutableDictionary<string, ConsumerStopDeclaration> Stops { get; init; } = ImmutableDictionary<string, ConsumerStopDeclaration>.Empty;
    public ImmutableDictionary<string, int> SubjectInstances { get; init; } = ImmutableDictionary<string, int>.Empty;
    public ImmutableDictionary<string, ConsumerStaticMembershipDeclaration> StaticMemberships { get; init; } = ImmutableDictionary<string, ConsumerStaticMembershipDeclaration>.Empty;
    public ImmutableDictionary<string, string> DebugContexts { get; init; } = ImmutableDictionary<string, string>.Empty;
    public ImmutableDictionary<string, ConsumerPauseDeclaration> Pauses { get; init; } = ImmutableDictionary<string, ConsumerPauseDeclaration>.Empty;

    /// <summary>The IDs of the configurations that name a zombie member: one that joins the group and consumes but never hands work to the application (ADR-022 Amendment 2, "Zombie"). Holds C14's C0 and is empty for every other item.</summary>
    public ImmutableHashSet<string> Zombies { get; init; } = ImmutableHashSet<string>.Empty;

    /// <summary>The IDs of the configurations whose subject spends each message's processing time computing on the CPU instead of waiting (ADR-022 Amendment 3, "CPU-bound processing"). Holds K02's C0 and C1 and is empty for every other item.</summary>
    public ImmutableHashSet<string> CpuBound { get; init; } = ImmutableHashSet<string>.Empty;

    /// <summary>The interval in milliseconds at which every member of a configuration appends a resource row (ADR-022 Amendment 3, "Resource rows"). Holds K02's and K03's C0 and C1 and is empty for every other item.</summary>
    public ImmutableDictionary<string, int> ResourceIntervalsMs { get; init; } = ImmutableDictionary<string, int>.Empty;

    /// <summary>The CPU limit in millicores of the subject of each configuration (ADR-022 Amendment 3, "Subject resources"; plan k02-run of issue 922). Holds K02's C0 (1500) and C1 (200) and is empty for every other item.</summary>
    public ImmutableDictionary<string, int> SubjectCpuLimitsMillicores { get; init; } = ImmutableDictionary<string, int>.Empty;

    /// <summary>The memory limit in MiB of the subject of each configuration (ADR-022 Amendment 3, "Subject resources"; plan k03-run of issue 946). Holds K03's C0 (4096, the chart's limit) and C1 (192) and is empty for every other item. The witness keeps the chart's limit.</summary>
    public ImmutableDictionary<string, int> SubjectMemoryLimitsMib { get; init; } = ImmutableDictionary<string, int>.Empty;

    /// <summary>The IDs of the configurations whose members record their broker connections from librdkafka's statistics (plan k04-dns-smoke 3A.2). Holds K04's C0 and C1 and is empty for every other item.</summary>
    public ImmutableHashSet<string> RecordsConnections { get; init; } = ImmutableHashSet<string>.Empty;

    /// <summary>The pauses the subject of each configuration makes so that its broker connections go idle (plan k04-run 3A.2). Holds K04's C0 and C1 and is empty for every other item. The witness never pauses.</summary>
    public ImmutableDictionary<string, ConsumerIdlePauseDeclaration> IdlePauses { get; init; } = ImmutableDictionary<string, ConsumerIdlePauseDeclaration>.Empty;

    /// <summary>How the members of a configuration commit offsets: <c>auto</c> or <c>explicit</c> (ADR-022 Amendment 4, "Explicit commit"). Holds C09's C0 and C1 and is empty for every other item.</summary>
    public ImmutableDictionary<string, string> CommitModes { get; init; } = ImmutableDictionary<string, string>.Empty;

    /// <summary>The IDs of the configurations whose members record offset commit statistics (ADR-022 Amendment 4, "Commit-statistics rows"). Holds C09's C0 and C1 and is empty for every other item.</summary>
    public ImmutableHashSet<string> RecordsCommitStatistics { get; init; } = ImmutableHashSet<string>.Empty;

    /// <summary>True for C02, C07 and C09: the configuration's <c>EnrichmentConsumer</c> settings apply to every member, the witness included (for C02 and C07, ADR-022 Amendment 2, "Group settings"; for C09, Amendment 4, "Group settings"). False for every other item, whose witness keeps the baseline settings.</summary>
    public bool EveryMemberSettings { get; init; }

    /// <summary>The overlap of each configuration of C07: how long after the start line the workflow starts the second subject instance while the first runs (ADR-022 Amendment 2, "Overlap"). Empty for every other item.</summary>
    public ImmutableDictionary<string, ConsumerOverlapDeclaration> Overlaps { get; init; } = ImmutableDictionary<string, ConsumerOverlapDeclaration>.Empty;
}

/// <summary>The overlap of a configuration of C07 or C14's C1: how long after the start line the workflow starts the second subject instance as a new Job while the first still runs.</summary>
public sealed record ConsumerOverlapDeclaration(int AfterStartLineMs);

/// <summary>The pauses of C04's C1: how long after the start line the workflow stops the subject's process with SIGSTOP, one entry per pause, and how long each stop lasts before SIGCONT (ADR-022 Amendment 1, "Pause").</summary>
public sealed record ConsumerPauseDeclaration(ImmutableArray<int> AfterStartLineMs, int DurationMs);

/// <summary>K04's idle pauses of a configuration: how many there are, how far apart their starts are from the window start, and how long each lasts.</summary>
public sealed record ConsumerIdlePauseDeclaration(int Count, int EveryMs, int DurationMs);

/// <summary>C06's static membership of a configuration: the <c>group.instance.id</c> of every subject instance and the different one of the witness (ADR-022 Amendment 1, "Static membership").</summary>
public sealed record ConsumerStaticMembershipDeclaration(string SubjectInstanceId, string WitnessInstanceId);

/// <summary>The stop of a configuration of C18, C02, C07, C06 or C09: how long after the start line the workflow deletes the subject's pod, and how the subject shuts its consumer down (<c>close</c> or <c>dispose</c>).</summary>
public sealed record ConsumerStopDeclaration(int AfterStartLineMs, string ShutdownMode);

/// <summary>The one slow message of a configuration: its ordinal in the subject's processing order, how long it takes, and whether the subject keeps calling Consume (<c>pause</c>) or not (<c>inline</c>).</summary>
public sealed record ConsumerSlowMessageDeclaration(int Ordinal, int DurationMs, string Mode);

/// <summary>The validated fixed single-action rows; owning checks are in scenario-contract.md.</summary>
public sealed record SingleActionDefinition(ImmutableDictionary<string, SingleActionConfiguration> Configurations);

/// <summary>One fresh-client action with its literal declared inputs.</summary>
public sealed record SingleActionConfiguration(string Action, KafkaClientRole Role, string Topic, int Partition,
    int PayloadBytes, int WindowMs, string TokenScope, string Match, string TerminalRule = "standard");

/// <summary>
/// A synthetic tenant, standing for one firm in the workload, and its share of traffic relative to the
/// other tenants' weights.
/// </summary>
public sealed record TenantWeight(string Id, int Weight);

/// <summary>One payload size in bytes for one lifecycle event type, and how often it is chosen relative to the other sizes.</summary>
public sealed record PayloadBucket(int SizeBytes, int Weight);

/// <summary>
/// A stage: one step of the load schedule, offering a fixed number of produce attempts per second for
/// a fixed time. Stages run in order and never change in response to what is observed.
/// </summary>
public sealed record LoadStage(string Id, int OfferedAttemptsPerSecond, int DurationSeconds);

/// <summary>
/// A workload profile: the synthetic input a scenario generates, read from
/// scenarios/profiles/&lt;slug&gt;.yaml. Several scenarios may share one profile (ADR-014).
/// </summary>
/// <remarks>
/// The seed, tenant weights, burst size and payload sizes make the input reproducible, and the stages
/// fix the offered load in advance (ADR-008). Payload keys are the five document lifecycle events in
/// docs/blueprint.md section 2, "Workload". The values are synthetic planning inputs, not measurements.
/// <c>TargetPartitions</c>, when the profile declares it, lists in file order the partitions the load generator sends to;
/// when null, the client's partitioner chooses.
/// </remarks>
public sealed record WorkloadProfile(int SchemaVersion, string Id, int Seed,
    ImmutableArray<TenantWeight> Tenants, int DocumentsPerBurst,
    ImmutableDictionary<string, ImmutableArray<PayloadBucket>> Payloads,
    ImmutableArray<LoadStage> Stages, SourceLocation Source, ConsumerProfile? Consumer = null,
    ImmutableArray<int>? TargetPartitions = null);

/// <summary>The optional consumer section of a workload profile: how long a consumer takes to process each message, in milliseconds.</summary>
public sealed record ConsumerProfile(int ProcessingDelayMs);

/// <summary>
/// A scenario definition and its profile, both fully validated. The constructor is internal and only
/// <see cref="ScenarioLoader"/> calls it, so holding one means loading succeeded.
/// </summary>
public sealed class LoadedScenario
{
    internal LoadedScenario(ScenarioDefinition definition, WorkloadProfile profile)
    {
        Definition = definition;
        Profile = profile;
    }

    public ScenarioDefinition Definition { get; }
    public WorkloadProfile Profile { get; }
}

/// <summary>
/// Provenance of an override: the scenario (inventory id), configuration and file position that
/// replaced a baseline value.
/// </summary>
public sealed record OverrideOrigin(string ScenarioId, string ConfigurationId, SourceLocation Location);

/// <summary>
/// One effective Kafka setting after resolution. <see cref="ResolvedSetting.Baseline"/> still describes the value the
/// baseline first emitted, even when <see cref="ResolvedSetting.Override"/> shows that a configuration replaced it.
/// </summary>
public sealed record ResolvedSetting(string Value, KafkaSettingMetadata Baseline, OverrideOrigin? Override);

/// <summary>
/// The effective settings for one client role in one configuration, the remaining baseline omissions,
/// and scenario removals retaining their emitted baseline provenance.
/// </summary>
public sealed record ResolvedRoleConfiguration(KafkaClientRole Role,
    ImmutableDictionary<string, ResolvedSetting> Settings, ImmutableArray<KafkaSettingMetadata> Omissions,
    ImmutableArray<ResolvedOmission> ScenarioOmissions = default)
{
    /// <summary>Gets scenario removals, empty when the configuration emits every baseline key.</summary>
    public ImmutableArray<ResolvedOmission> ScenarioOmissions { get; init; } = ScenarioOmissions.IsDefault ? [] : ScenarioOmissions;
}

/// <summary>A scenario removal retaining the original emitted metadata and YAML provenance.</summary>
public sealed record ResolvedOmission(string Key, KafkaSettingMetadata Baseline, OverrideOrigin Origin);

/// <summary>One configuration after its overrides were applied to a fresh baseline for every declared role.</summary>
public sealed record ResolvedConfiguration(string Id,
    ImmutableDictionary<KafkaClientRole, ResolvedRoleConfiguration> Roles);

/// <summary>
/// A resolved scenario: the definition, profile and effective settings of every configuration.
/// It is a run plan only; it says nothing about whether a worker can run it or what the result is.
/// </summary>
public sealed class ResolvedScenario
{
    internal ResolvedScenario(LoadedScenario loaded, ImmutableDictionary<string, ResolvedConfiguration> configurations)
    {
        Definition = loaded.Definition;
        Profile = loaded.Profile;
        Configurations = configurations;
    }

    public ScenarioDefinition Definition { get; }
    public WorkloadProfile Profile { get; }
    public ImmutableDictionary<string, ResolvedConfiguration> Configurations { get; }
}

/// <summary>The contract version literals and the repository's minimum repeat count.</summary>
/// <remarks>
/// <see cref="ScenarioContract.SchemaVersion"/> is the schema_version that scenario and profile files must declare.
/// Changing it is a contract change (docs/operations/scenario-contract.md).
/// </remarks>
public static class ScenarioContract
{
    public const int SchemaVersion = 1;
    // docs/agents/factory.md, Plan template: at least five repeats per configuration.
    public const int MinimumRepeats = 5;
}
