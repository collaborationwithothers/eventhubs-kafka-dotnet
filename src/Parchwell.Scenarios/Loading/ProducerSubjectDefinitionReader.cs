using System.Collections.Immutable;
using System.Globalization;
using System.Text.RegularExpressions;
using Parchwell.Kafka.Configuration;

namespace Parchwell.Scenarios;

/// <summary>Checks the closed producer-subject declaration owned by scenario-contract.md, "Producer subject declaration".</summary>
/// <remarks>
/// The producer subject is the producer whose memory K03 studies while its delivery to Event Hubs is stalled
/// (docs/adr/ADR-024.md). The accepted values of the declaration, the roles, repeats, fault, gate and measures are
/// constants here. The profile reference and the set of root configurations are not checked here, except that no
/// configuration may replace a Kafka setting.
/// </remarks>
internal static class ProducerSubjectDefinitionReader
{
    /// <summary>
    /// The harness name of the producer half of inventory item K03. It is not an inventory item of its own, so
    /// <see cref="FrozenInventory"/> does not contain it.
    /// </summary>
    internal const string ScenarioId = "K03-producer";

    private const string Root = "producer_subject";
    private const string Topic = "k03-producer";
    private const string StallMode = "after_warmup";
    private const int LateDeliveryMs = 0;
    private const int Repeats = 5;

    private static readonly string[] OtherDeclarations = ["single_action", "probe_v2", "idle_observation", "consumer_processing"];

    private static readonly ImmutableDictionary<string, int> MemoryLimitsMib =
        ImmutableDictionary.CreateRange(StringComparer.Ordinal, new KeyValuePair<string, int>[] { new("C0", 4096), new("C1", 512) });

    // The plain scalars that the YAML 1.2.2 core schema (section 10.3.2, tag resolution) reads as null, a boolean, an integer or a float.
    private static readonly Regex NonStringPattern = new(
        @"\A(?:|~|null|Null|NULL|true|True|TRUE|false|False|FALSE" +
        @"|[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?|0o[0-7]+|0x[0-9a-fA-F]+" +
        @"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))\z", RegexOptions.CultureInvariant);

    internal static ProducerSubjectDefinition? Read(NodeValidation validation, MapNode root, ScenarioDefinition definition, string requestedId)
    {
        // The requested id comes from the caller, so a file cannot choose whether these rules apply to it.
        var isProducerScenario = StringComparer.Ordinal.Equals(requestedId, ScenarioId);
        if (!root.Fields.TryGetValue(Root, out var node))
        {
            if (isProducerScenario)
                validation.Error(definition.Source, Root, "producer_subject_required", "This scenario requires its producer_subject declaration.");
            return null;
        }
        if (OtherDeclarations.Any(root.Fields.ContainsKey))
            validation.Error(node, Root, "producer_subject_combined", "A producer subject cannot be combined with another experiment declaration.");
        if (!isProducerScenario)
        {
            validation.Error(node, Root, "producer_subject_unexpected", "This item cannot declare producer_subject.");
            return null;
        }

        CheckDeclaration(validation, node);
        CheckExperiment(validation, root, definition);
        // The checks above accept only these constants, and the caller throws when any check failed.
        return new ProducerSubjectDefinition(Topic, StallMode, LateDeliveryMs, MemoryLimitsMib);
    }

    private static void CheckDeclaration(NodeValidation validation, InputNode node)
    {
        if (ExactMap(validation, node, Root, ["topic", "stall_mode", "late_delivery_ms", "configurations"]) is not { } map) return;
        CheckString(validation, map.Fields["topic"], Root + ".topic", Topic);
        CheckString(validation, map.Fields["stall_mode"], Root + ".stall_mode", StallMode);
        CheckInteger(validation, map.Fields["late_delivery_ms"], Root + ".late_delivery_ms", LateDeliveryMs);

        const string path = Root + ".configurations";
        if (ExactMap(validation, map.Fields["configurations"], path, [.. MemoryLimitsMib.Keys]) is not { } configurations) return;
        foreach (var (id, limit) in MemoryLimitsMib)
        {
            var entryPath = NodeValidation.Join(path, id);
            if (ExactMap(validation, configurations.Fields[id], entryPath, ["memory_limit_mib"]) is { } entry)
                CheckInteger(validation, entry.Fields["memory_limit_mib"], entryPath + ".memory_limit_mib", limit);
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

    private static void CheckExperiment(NodeValidation validation, MapNode root, ScenarioDefinition definition)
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
            if (!configuration.Overrides.IsEmpty)
                Fail("configurations", "configurations." + id, "The configurations differ only in the memory limit, so none may replace a Kafka setting.");

        void Fail(string field, string path, string message) =>
            validation.Error(root.Fields.GetValueOrDefault(field), path, "producer_subject_experiment", message);
    }
}
