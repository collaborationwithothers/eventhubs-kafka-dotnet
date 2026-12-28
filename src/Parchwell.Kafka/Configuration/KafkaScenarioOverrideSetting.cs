using System.Collections.Immutable;
using System.Diagnostics.CodeAnalysis;

namespace Parchwell.Kafka.Configuration;

/// <summary>Describes an override key admitted by the repository's scenario policy.</summary>
/// <remarks>
/// A scenario override is one baseline setting that a scenario definition changes for its run.
/// Overrides are how a scenario expresses its configurations as deltas from the baseline
/// (ADR-014, ADR-015). Only keys listed in <see cref="KafkaScenarioOverridePolicy"/> may be overridden.
/// The range is the native librdkafka range. <see cref="SupportedRoles"/> is a separate
/// repository policy and does not claim that librdkafka itself restricts the key by role.
/// </remarks>
public sealed class KafkaScenarioOverrideSetting
{
    internal KafkaScenarioOverrideSetting(string key, KafkaScenarioOverrideValueKind valueKind, int minimum, int maximum,
        ImmutableArray<KafkaClientRole> supportedRoles, ImmutableArray<string> inventoryIds,
        ImmutableArray<KafkaSettingSource> sources)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(key);
        if (valueKind is not (KafkaScenarioOverrideValueKind.Integer or KafkaScenarioOverrideValueKind.Boolean)) throw new ArgumentOutOfRangeException(nameof(valueKind));
        if (valueKind == KafkaScenarioOverrideValueKind.Boolean && (minimum != 0 || maximum != 1))
            throw new ArgumentException("A boolean override uses the bounds 0 and 1.", nameof(minimum));
        ArgumentOutOfRangeException.ThrowIfGreaterThan(minimum, maximum);
        if (supportedRoles.IsDefaultOrEmpty || supportedRoles.Any(role => !Enum.IsDefined(role)))
            throw new ArgumentException("At least one defined client role is required.", nameof(supportedRoles));
        if (inventoryIds.IsDefaultOrEmpty || inventoryIds.Any(id => !FrozenInventory.Contains(id)))
            throw new ArgumentException("Every override needs IDs from the frozen inventory.", nameof(inventoryIds));
        if (sources.IsDefaultOrEmpty || sources.Any(source => source is null))
            throw new ArgumentException("Every override needs cited sources.", nameof(sources));

        Key = key;
        ValueKind = valueKind;
        Minimum = minimum;
        Maximum = maximum;
        SupportedRoles = supportedRoles;
        InventoryIds = inventoryIds;
        Sources = sources;
    }

    internal KafkaScenarioOverrideSetting(string key, ImmutableArray<string> allowedValues, bool allowAnyNonemptyValue,
        bool allowActivation, ImmutableArray<KafkaClientRole> supportedRoles, ImmutableArray<string> inventoryIds,
        ImmutableArray<KafkaSettingSource> sources)
        : this(key, KafkaScenarioOverrideValueKind.Integer, 0, 0, supportedRoles, inventoryIds, sources)
    {
        if (allowAnyNonemptyValue ? !allowedValues.IsDefaultOrEmpty : allowedValues.IsDefaultOrEmpty)
            throw new ArgumentException("Specify either allowed values or allow-any.", nameof(allowedValues));
        if (!allowedValues.IsDefaultOrEmpty && (allowedValues.Any(string.IsNullOrWhiteSpace) ||
            allowedValues.Distinct(StringComparer.Ordinal).Count() != allowedValues.Length))
            throw new ArgumentException("String enum values must be nonempty and unique.", nameof(allowedValues));
        ValueKind = KafkaScenarioOverrideValueKind.String;
        AllowedValues = allowedValues.IsDefault ? [] : allowedValues;
        AllowAnyNonemptyValue = allowAnyNonemptyValue;
        AllowActivation = allowActivation;
    }

    internal KafkaScenarioOverrideSetting(string key, ImmutableArray<string> allowedValues,
        ImmutableArray<KafkaClientRole> supportedRoles, ImmutableArray<string> inventoryIds,
        ImmutableArray<string> omissionInventoryIds, ImmutableArray<KafkaSettingSource> sources)
        : this(key, allowedValues, false, false, supportedRoles, inventoryIds, sources)
    {
        // A string key that some items may also omit; each such item must already be one the entry serves.
        if (omissionInventoryIds.IsDefaultOrEmpty || omissionInventoryIds.Any(id => !inventoryIds.Contains(id, StringComparer.Ordinal)))
            throw new ArgumentException("Omission IDs must be a nonempty subset of the entry's inventory IDs.", nameof(omissionInventoryIds));
        OmissionInventoryIds = omissionInventoryIds;
    }

    internal KafkaScenarioOverrideSetting(string key, ImmutableArray<KafkaClientRole> supportedRoles,
        ImmutableArray<string> inventoryIds, ImmutableArray<KafkaSettingSource> sources)
        : this(key, KafkaScenarioOverrideValueKind.Integer, 0, 0, supportedRoles, inventoryIds, sources)
    {
        ValueKind = KafkaScenarioOverrideValueKind.Omission;
    }

    internal KafkaScenarioOverrideSetting(string key, int minimum, int maximum,
        ImmutableArray<KafkaClientRole> supportedRoles, ImmutableArray<string> inventoryIds,
        ImmutableArray<string> omissionInventoryIds, ImmutableArray<KafkaSettingSource> sources)
        : this(key, KafkaScenarioOverrideValueKind.Integer, minimum, maximum, supportedRoles, inventoryIds, sources)
    {
        // An integer key that some items may also omit; each such item must already be one the entry serves.
        if (omissionInventoryIds.IsDefaultOrEmpty || omissionInventoryIds.Any(id => !inventoryIds.Contains(id, StringComparer.Ordinal)))
            throw new ArgumentException("Omission IDs must be a nonempty subset of the entry's inventory IDs.", nameof(omissionInventoryIds));
        OmissionInventoryIds = omissionInventoryIds;
    }

    /// <summary>Gets allowed exact string values; empty for non-enum entries.</summary>
    public ImmutableArray<string> AllowedValues { get; } = [];

    /// <summary>Gets whether any nonempty string within the scenario scalar bounds is allowed.</summary>
    public bool AllowAnyNonemptyValue { get; }

    /// <summary>Gets whether a cited baseline omission can be activated by this entry.</summary>
    public bool AllowActivation { get; }

    /// <summary>Gets the inventory IDs whose scenarios may also remove this key with the plain scalar <c>omit</c>; empty for every other entry.</summary>
    public ImmutableArray<string> OmissionInventoryIds { get; } = [];

    /// <summary>Gets the exact, case-sensitive Kafka configuration key.</summary>
    public string Key { get; }

    /// <summary>Gets the form of value this override accepts.</summary>
    public KafkaScenarioOverrideValueKind ValueKind { get; }

    /// <summary>Gets the native librdkafka minimum accepted value for this setting. For a string or omission entry this is the unused placeholder zero. For a boolean entry this is a fixed placeholder and is not compared with the supplied literal.</summary>
    public int Minimum { get; }

    /// <summary>Gets the native librdkafka maximum accepted value for this setting. For a string or omission entry this is the unused placeholder zero. For a boolean entry this is a fixed placeholder and is not compared with the supplied literal.</summary>
    public int Maximum { get; }

    /// <summary>
    /// Gets the workload roles for which this repository permits scenario overrides.
    /// This is repository policy, independent of the native setting's bounds.
    /// </summary>
    public ImmutableArray<KafkaClientRole> SupportedRoles { get; }

    /// <summary>Gets the frozen-inventory IDs supporting this override.</summary>
    public ImmutableArray<string> InventoryIds { get; }

    /// <summary>Gets the cited sources for this setting's native bounds.</summary>
    public ImmutableArray<KafkaSettingSource> Sources { get; }

    /// <summary>Checks whether repository policy permits this override for a workload role.</summary>
    /// <param name="role">The workload role to check.</param>
    /// <returns><see langword="true"/> when the role is listed in <see cref="SupportedRoles"/>.</returns>
    public bool SupportsRole(KafkaClientRole role) => SupportedRoles.Contains(role);
}

/// <summary>Exposes the keys, native bounds and role policy supported for scenario overrides.</summary>
/// <remarks>
/// These bounds are verified against librdkafka v2.16.0. Supported roles are repository policy.
/// Each entry must name the frozen inventory items it serves.
/// </remarks>
public static class KafkaScenarioOverridePolicy
{
    private static readonly KafkaSettingSource NativeConfiguration = new(
        new Uri("https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md"), "v2.16.0");

    private static readonly KafkaSettingSource NativeSource = new(
        new Uri("https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c"), "v2.16.0");

    private static readonly ImmutableArray<KafkaScenarioOverrideSetting> Entries =
    [
        new("request.timeout.ms", KafkaScenarioOverrideValueKind.Integer, 1, 900_000, [KafkaClientRole.LoadGenProducer], ["A01"], [NativeConfiguration]),
        new("socket.timeout.ms", KafkaScenarioOverrideValueKind.Integer, 10, 300_000, [KafkaClientRole.LoadGenProducer], ["A01"], [NativeConfiguration]),
        new("enable.idempotence", KafkaScenarioOverrideValueKind.Boolean, 0, 1, [KafkaClientRole.LoadGenProducer], ["B04", "B05", "B10"], [NativeConfiguration]),
        new("max.in.flight", KafkaScenarioOverrideValueKind.Integer, 1, 1_000_000, [KafkaClientRole.LoadGenProducer], ["B04", "B05", "B10"], [NativeConfiguration]),
        new(KafkaSettingKeys.MessageMaxBytes, KafkaScenarioOverrideValueKind.Integer, 1000, 1_000_000_000, [KafkaClientRole.LoadGenProducer], ["B01"], [NativeConfiguration]),
        new(KafkaSettingKeys.MessageTimeoutMs, KafkaScenarioOverrideValueKind.Integer, 0, int.MaxValue, [KafkaClientRole.LoadGenProducer], ["B05", "B10"], [NativeConfiguration]),
        new(KafkaSettingKeys.CompressionType, ["none", "gzip", "snappy", "lz4", "zstd"], false, false, [KafkaClientRole.LoadGenProducer], ["B03"], [NativeConfiguration]),
        new(KafkaSettingKeys.Partitioner, ["consistent_random", "murmur2_random"], false, false, [KafkaClientRole.LoadGenProducer], ["B08"], [NativeConfiguration]),
        new(KafkaSettingKeys.TransactionalId, [], true, true, [KafkaClientRole.LoadGenProducer], ["B05"], [NativeConfiguration, NativeSource]),
        new(KafkaSettingKeys.GroupProtocol, ["classic", "consumer"], false, false, [KafkaClientRole.EnrichmentConsumer], ["C08"], [NativeConfiguration, NativeSource]),
        new(KafkaSettingKeys.GroupId, [], true, false, [KafkaClientRole.EnrichmentConsumer], ["C12"], [NativeConfiguration]),
        new(KafkaSettingKeys.SessionTimeoutMs, 1, 3_600_000, [KafkaClientRole.EnrichmentConsumer], ["C01", "C08"], ["C08"], [NativeConfiguration, NativeSource]),
        new(KafkaSettingKeys.HeartbeatIntervalMs, 1, 3_600_000, [KafkaClientRole.EnrichmentConsumer], ["C02", "C08"], ["C08"], [NativeConfiguration, NativeSource]),
        new(KafkaSettingKeys.PartitionAssignmentStrategy, ["cooperative-sticky"], [KafkaClientRole.EnrichmentConsumer], ["C07", "C08"], ["C08"], [NativeConfiguration, NativeSource]),
        new(KafkaSettingKeys.MaxPollIntervalMs, KafkaScenarioOverrideValueKind.Integer, 1, 86_400_000, [KafkaClientRole.EnrichmentConsumer], ["C03"], [NativeConfiguration]),
        new(KafkaSettingKeys.EnableAutoOffsetStore, KafkaScenarioOverrideValueKind.Boolean, 0, 1, [KafkaClientRole.EnrichmentConsumer], ["C10"], [NativeConfiguration]),
        new(KafkaSettingKeys.EnableAutoCommit, KafkaScenarioOverrideValueKind.Boolean, 0, 1, [KafkaClientRole.EnrichmentConsumer], ["C09"], [NativeConfiguration]),
        new(KafkaSettingKeys.Debug, ["cgrp", "topic,fetch,metadata"], false, true,
            [KafkaClientRole.EnrichmentConsumer, KafkaClientRole.VerifierConsumer], ["C08", "F04"], [NativeConfiguration]),
        new(KafkaSettingKeys.SocketKeepaliveEnable, KafkaScenarioOverrideValueKind.Boolean, 0, 1, [KafkaClientRole.LoadGenProducer], ["A02"], [NativeConfiguration]),
        new(KafkaSettingKeys.MetadataMaxAgeMs, KafkaScenarioOverrideValueKind.Integer, 1, 86_400_000, [KafkaClientRole.LoadGenProducer], ["A02", "A03", "A04"], [NativeConfiguration]),
        new(KafkaSettingKeys.TopicMetadataRefreshIntervalMs, KafkaScenarioOverrideValueKind.Integer, -1, 3_600_000, [KafkaClientRole.LoadGenProducer], ["A02", "A03", "A04"], [NativeConfiguration]),
        new(KafkaSettingKeys.ConnectionsMaxIdleMs, 0, int.MaxValue, [KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer], ["A04", "K04"], ["A04"], [NativeConfiguration, NativeSource]),
        new(KafkaSettingKeys.Acks, KafkaScenarioOverrideValueKind.Integer, -1, 1000, [KafkaClientRole.LoadGenProducer], ["B06"], [NativeConfiguration]),
        // librdkafka types linger.ms as a float from 0 to 900000; this policy admits whole milliseconds in that range only.
        new(KafkaSettingKeys.LingerMs, KafkaScenarioOverrideValueKind.Integer, 0, 900_000, [KafkaClientRole.LoadGenProducer], ["B07"], [NativeConfiguration]),
        new(KafkaSettingKeys.BrokerAddressTtl, KafkaScenarioOverrideValueKind.Integer, 0, 86_400_000, [KafkaClientRole.EnrichmentConsumer], ["K04"], [NativeConfiguration]),
        new(KafkaSettingKeys.QueueBufferingMaxKbytes, KafkaScenarioOverrideValueKind.Integer, 1, int.MaxValue, [KafkaClientRole.LoadGenProducer], ["K03"], [NativeConfiguration])
    ];

    /// <summary>Gets the immutable list of exact keys accepted by the override policy.</summary>
    public static ImmutableArray<KafkaScenarioOverrideSetting> Settings => Entries;

    /// <summary>Checks whether repository policy permits scenario overrides for a workload role.</summary>
    /// <param name="role">The workload role to check.</param>
    /// <returns><see langword="true"/> when at least one override key is permitted for the role.</returns>
    public static bool SupportsRole(KafkaClientRole role) => Entries.Any(entry => entry.SupportsRole(role));

    /// <summary>Finds the policy entry for an exact configuration key.</summary>
    /// <param name="key">The case-sensitive configuration key to find.</param>
    /// <param name="setting">The matching entry, or <see langword="null"/> when the key is unsupported.</param>
    /// <returns><see langword="true"/> when the key is recognized by the override policy.</returns>
    public static bool TryGetSetting(string? key,
        [NotNullWhen(true)] out KafkaScenarioOverrideSetting? setting)
    {
        setting = key is null
            ? null
            : Entries.FirstOrDefault(entry => string.Equals(entry.Key, key, StringComparison.Ordinal));
        return setting is not null;
    }
}
