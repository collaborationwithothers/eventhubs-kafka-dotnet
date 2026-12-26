using System.Collections.Immutable;
using System.Globalization;
using System.Text.RegularExpressions;
using Parchwell.Kafka.Configuration;

namespace Parchwell.Scenarios;

/// <summary>Checks the closed producer-subject declaration owned by scenario-contract.md, "Producer subject declaration".</summary>
/// <remarks>
/// The producer subject is the producer whose memory K03 studies while its delivery to Event Hubs is stalled
/// (docs/adr/ADR-024.md). The accepted values of the declaration, the roles, repeats, fault, gate and measures are
/// constants here, chosen by the id the caller requests. The profile reference and the set of root configurations are
/// not checked here, except for the Kafka settings each configuration may replace.
/// </remarks>
internal static class ProducerSubjectDefinitionReader
{
    /// <summary>
    /// The harness name of the producer half of inventory item K03. It is not an inventory item of its own, so
    /// <see cref="FrozenInventory"/> does not contain it.
    /// </summary>
    internal const string ScenarioId = "K03-producer";

    /// <summary>
    /// The harness name of K03's heap-limit dispatch, on the same producer subject. Like <see cref="ScenarioId"/> it
    /// is not an inventory item.
    /// </summary>
    internal const string HeapLimitScenarioId = "K03-heap-limit";

    private const string Root = "producer_subject";
    private const string Topic = "k03-producer";
    private const string StallMode = "after_warmup";
    private const int LateDeliveryMs = 0;
    private const int Repeats = 5;

    private static readonly string[] OtherDeclarations = ["single_action", "probe_v2", "idle_observation", "consumer_processing"];

    private sealed record Expected(ImmutableDictionary<string, int> MemoryLimitsMib, ImmutableDictionary<string, int> HeapLimitPercents,
        string? PayloadMode, string? QueueLimitKbytes);

    private static readonly Expected Producer = new(Values(("C0", 4096), ("C1", 512)), Values(), null, null);

    // The values come from the trial on the cluster (ADR-024). C0 has no percent: it runs the runtime's default.
    private static readonly Expected HeapLimit = new(Values(("C0", 512), ("C1", 512)), Values(("C1", 47)), "new_per_message", "217088");

    private static ImmutableDictionary<string, int> Values(params (string Id, int Value)[] entries) =>
        entries.ToImmutableDictionary(entry => entry.Id, entry => entry.Value, StringComparer.Ordinal);

    /// <summary>Whether the requested id is one of the two harness names that take a producer_subject declaration.</summary>
    internal static bool IsScenarioId(string requestedId) => ExpectedFor(requestedId) is not null;

    private static Expected? ExpectedFor(string requestedId) => requestedId switch
    {
        ScenarioId => Producer,
        HeapLimitScenarioId => HeapLimit,
        _ => null
    };

    // The plain scalars that the YAML 1.2.2 core schema (section 10.3.2, tag resolution) reads as null, a boolean, an integer or a float.
    private static readonly Regex NonStringPattern = new(
        @"\A(?:|~|null|Null|NULL|true|True|TRUE|false|False|FALSE" +
        @"|[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?|0o[0-7]+|0x[0-9a-fA-F]+" +
        @"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))\z", RegexOptions.CultureInvariant);

    internal static ProducerSubjectDefinition? Read(NodeValidation validation, MapNode root, ScenarioDefinition definition, string requestedId)
    {
        // The requested id comes from the caller, so a file cannot choose whether these rules apply to it.
        var expected = ExpectedFor(requestedId);
        if (!root.Fields.TryGetValue(Root, out var node))
        {
            if (expected is not null)
                validation.Error(definition.Source, Root, "producer_subject_required", "This scenario requires its producer_subject declaration.");
            return null;
        }
        if (OtherDeclarations.Any(root.Fields.ContainsKey))
            validation.Error(node, Root, "producer_subject_combined", "A producer subject cannot be combined with another experiment declaration.");
        if (expected is null)
        {
            validation.Error(node, Root, "producer_subject_unexpected", "This item cannot declare producer_subject.");
            return null;
        }

        CheckDeclaration(validation, node, expected);
        CheckExperiment(validation, root, definition, expected);
        // The checks above accept only these constants, and the caller throws when any check failed.
        return new ProducerSubjectDefinition(Topic, StallMode, LateDeliveryMs, expected.MemoryLimitsMib)
        {
            PayloadMode = expected.PayloadMode,
            HeapLimitPercents = expected.HeapLimitPercents
        };
    }

    private static void CheckDeclaration(NodeValidation validation, InputNode node, Expected expected)
    {
        string[] keys = ["topic", "stall_mode", "late_delivery_ms", "configurations"];
        if (expected.PayloadMode is not null) keys = [.. keys, "payload_mode"];
        if (ExactMap(validation, node, Root, keys) is not { } map) return;
        CheckString(validation, map.Fields["topic"], Root + ".topic", Topic);
        CheckString(validation, map.Fields["stall_mode"], Root + ".stall_mode", StallMode);
        CheckInteger(validation, map.Fields["late_delivery_ms"], Root + ".late_delivery_ms", LateDeliveryMs);
        if (expected.PayloadMode is { } payloadMode)
            CheckString(validation, map.Fields["payload_mode"], Root + ".payload_mode", payloadMode);

        const string path = Root + ".configurations";
        if (ExactMap(validation, map.Fields["configurations"], path, [.. expected.MemoryLimitsMib.Keys]) is not { } configurations) return;
        foreach (var (id, limit) in expected.MemoryLimitsMib)
        {
            var entryPath = NodeValidation.Join(path, id);
            var hasPercent = expected.HeapLimitPercents.TryGetValue(id, out var percent);
            string[] entryKeys = hasPercent ? ["memory_limit_mib", "heap_limit_percent"] : ["memory_limit_mib"];
            if (ExactMap(validation, configurations.Fields[id], entryPath, entryKeys) is not { } entry) continue;
            CheckInteger(validation, entry.Fields["memory_limit_mib"], entryPath + ".memory_limit_mib", limit);
            if (hasPercent) CheckInteger(validation, entry.Fields["heap_limit_percent"], entryPath + ".heap_limit_percent", percent);
        }
    }

    private static MapNode? ExactMap(NodeValidation validation, InputNode node, string path, string[] keys)
    {
        if (node is MapNode map && map.Fields.Count == keys.Length && keys.All(map.Fields.ContainsKey)) return map;
        validation.Error(node, path, "producer_subject_shape", "Expected a mapping with exactly these fields: " + string.Join(", ", keys.Order(StringComparer.Ordinal)) + ".");
        return null;
    }

    private static void CheckString(NodeValidation validation, InputNode node, string path, string expected)
    {
        // Quotes make any text a string, so a quoted "5" is a wrong value while a plain 5 is a wrong type.
        if (node is not ScalarNode scalar || (scalar.IsPlain && NonStringPattern.IsMatch(scalar.Value)))
            validation.Error(node, path, "producer_subject_shape", "Expected a string.");
        else if (!StringComparer.Ordinal.Equals(scalar.Value, expected))
            validation.Error(node, path, "producer_subject_literal", $"The value must be {expected}.");
    }

    // The digits are compared as text, so a number too large for Int32 is still a wrong value and not a wrong type.
    private static void CheckInteger(NodeValidation validation, InputNode node, string path, int expected)
    {
        var literal = expected.ToString(CultureInfo.InvariantCulture);
        if (node is not ScalarNode { IsPlain: true } scalar || !IsInteger(scalar.Value))
            validation.Error(node, path, "producer_subject_shape", "Expected a plain decimal integer.");
        else if (!StringComparer.Ordinal.Equals(scalar.Value, literal))
            validation.Error(node, path, "producer_subject_literal", $"The value must be {literal}.");
    }

    private static bool IsInteger(string value)
    {
        var digits = value.StartsWith('-') ? value[1..] : value;
        return digits.Length != 0 && digits.All(char.IsAsciiDigit);
    }

    private static void CheckExperiment(NodeValidation validation, MapNode root, ScenarioDefinition definition, Expected expected)
    {
        if (!definition.Roles.SequenceEqual([KafkaClientRole.LoadGenProducer])) Fail("roles", "roles", "The only role must be LoadGenProducer.");
        if (definition.Repeats != Repeats) Fail("repeats", "repeats", "The scenario must have five repeats.");
        // The network block is declared by stall_mode. The fault kinds of the schema are other faults.
        if (definition.Fault.Live.Kind != LiveFaultKind.None || definition.Fault.Component.Kind != ComponentFaultKind.None)
            Fail("fault", "fault", "The scenario must declare no fault.");
        if (definition.Gate is not NoGate) Fail("gate", "gate", "The scenario must have no gate.");
        if (!definition.Measures.SequenceEqual([new MeasurementRequest("client.fatal_error", KafkaClientRole.LoadGenProducer)]))
            Fail("measures", "measures", "The only measure must be client.fatal_error for LoadGenProducer.");
        foreach (var (id, configuration) in definition.Configurations)
            if (!HasExpectedOverrides(configuration, expected.QueueLimitKbytes))
                Fail("configurations", "configurations." + id, expected.QueueLimitKbytes is null
                    ? "The configurations differ only in the memory limit, so none may replace a Kafka setting."
                    : $"Each configuration must replace only LoadGenProducer queue.buffering.max.kbytes, with {expected.QueueLimitKbytes}.");

        void Fail(string field, string path, string message) =>
            validation.Error(root.Fields.GetValueOrDefault(field), path, "producer_subject_experiment", message);
    }

    private static bool HasExpectedOverrides(ScenarioConfiguration configuration, string? queueLimitKbytes)
    {
        if (queueLimitKbytes is null) return configuration.Overrides.IsEmpty;
        return configuration.Overrides.Count == 1 &&
            configuration.Overrides.TryGetValue(KafkaClientRole.LoadGenProducer, out var settings) && settings.Count == 1 &&
            settings.TryGetValue("queue.buffering.max.kbytes", out var setting) &&
            StringComparer.Ordinal.Equals(setting.Value, queueLimitKbytes);
    }
}
