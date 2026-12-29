using System.Collections.Immutable;
using Parchwell.Kafka.Configuration;

namespace Parchwell.Scenarios;

/// <summary>Checks the closed consumer-processing declaration owned by scenario-contract.md, "Consumer processing declarations".</summary>
internal static class ConsumerProcessingDefinitionReader
{
    private const string Root = "consumer_processing";
    private const int WindowMs = 360000;
    private const int C04WindowMs = 420000;
    private const int CompletionDeadlineMs = 30000;
    private const int SlowOrdinal = 100;
    private const int SlowDurationMs = 90000;
    private const int C10KillCount = 110;
    private const int C01KillCount = 1;
    private const int StopAfterStartLineMs = 60000;
    private const int C07StopAfterStartLineMs = 180000;
    private const int C07OverlapAfterStartLineMs = 60000;
    private const int C07WindowMs = 900000;
    private const int K02WindowMs = 480000;
    private const int K03WindowMs = 480000;
    private const int C14OverlapAfterStartLineMs = 60000;
    private const string C14SubjectInstanceId = "c14-subject";
    private const string C14WitnessInstanceId = "c14-witness";
    private const int SubjectInstances = 2;
    private const string SubjectInstanceId = "c06-subject";
    private const string WitnessInstanceId = "c06-witness";
    private const string DebugContexts = "cgrp";
    private const int C04KillCount = 20;
    private const int C04CrashInstances = 3;
    private const int PauseDurationMs = 15000;
    private const int K02ResourceIntervalMs = 1000;
    private const int K02C0SubjectCpuLimitMillicores = 1500;
    private const int K02C1SubjectCpuLimitMillicores = 200;
    private const int K03ResourceIntervalMs = 1000;
    private const int K03C0SubjectMemoryLimitMib = 4096;
    private const int K03C1SubjectMemoryLimitMib = 192;
    private const int K04WindowMs = 480000;
    private const int C09WindowMs = 900000;
    private const string C09DebugContexts = "feature";
    private const int H02WindowMs = 900000;
    private const int K04PauseCount = 5;
    private const int K04PauseEveryMs = 60000;
    private const int K04PauseDurationMs = 20000;
    private static readonly int[] PauseStartsMs = [60000, 150000];

    internal static ConsumerProcessingDefinition? Read(NodeValidation validation, InputNode? node, ScenarioDefinition definition, bool combined)
    {
        // The items that declare a consumer experiment: C03 (slow message), C10 and C01 (kill count), C18 and C02 (stop), C07 (stop, overlap and subject instances), and C06 (stop, subject instances and static membership), and C04 (kill count, subject instances, debug contexts and, in C1, the pause), and C14 (in C0 a zombie member; in C1 an overlap, subject instances and static membership), and K02 (CPU-bound processing and a resource interval), and K03 (a resource interval), and K04 (connection records and idle pauses), and C09 (commit mode, commit statistics, debug contexts and stop), and H02 (an empty entry for C0 alone).
        var isKillItem = definition.Id is "C10" or "C01";
        var isStopItem = definition.Id is "C18" or "C02";
        var isOverlapItem = definition.Id == "C07";
        var isStaticItem = definition.Id == "C06";
        var isCrashLoopItem = definition.Id == "C04";
        var isZombieItem = definition.Id == "C14";
        var isCpuItem = definition.Id == "K02";
        var isMemoryItem = definition.Id == "K03";
        var isConnectionItem = definition.Id == "K04";
        var isCommitItem = definition.Id == "C09";
        var isLagItem = definition.Id == "H02";
        var modes = Modes(definition.Id);
        var declares = isKillItem || isStopItem || isOverlapItem || isStaticItem || isCrashLoopItem || isZombieItem || isCpuItem || isMemoryItem || isConnectionItem || isCommitItem || isLagItem || modes.Count != 0;
        if (node is null)
        {
            if (declares)
                validation.Error(definition.Source, Root, "consumer_processing_required", "This item requires its consumer_processing declaration.");
            return null;
        }
        if (!declares)
        {
            validation.Error(node, Root, "consumer_processing_unexpected", "This item cannot declare consumer_processing.");
            return null;
        }
        if (combined)
        {
            validation.Error(node, Root, "consumer_processing_combined", "Consumer processing cannot be combined with another probe generation.");
            return null;
        }
        if (node is not MapNode map || map.Fields.Count != 3 ||
            !map.Fields.TryGetValue("window_ms", out var windowNode) || !map.Fields.TryGetValue("completion_deadline_ms", out var deadlineNode) ||
            !map.Fields.TryGetValue("configurations", out var configurationsNode))
        {
            validation.Error(node, Root, "consumer_processing_shape", "Expected exactly the window_ms, completion_deadline_ms and configurations fields.");
            return null;
        }
        var windowMs = isCrashLoopItem ? C04WindowMs : isOverlapItem ? C07WindowMs : isCpuItem ? K02WindowMs : isMemoryItem ? K03WindowMs : isConnectionItem ? K04WindowMs : isCommitItem ? C09WindowMs : isLagItem ? H02WindowMs : WindowMs;
        if (windowNode is not ScalarNode { IsPlain: true } window || window.Value != windowMs.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(windowNode, Root + ".window_ms", "consumer_processing_literal", $"The window must be {windowMs} milliseconds.");
        if (deadlineNode is not ScalarNode { IsPlain: true, Value: "30000" })
            validation.Error(deadlineNode, Root + ".completion_deadline_ms", "consumer_processing_literal", "The completion deadline must be 30000 milliseconds.");
        if (configurationsNode is not MapNode configurationsMap ||
            !configurationsMap.Fields.Keys.ToHashSet(StringComparer.Ordinal).SetEquals(definition.Configurations.Keys))
        {
            validation.Error(configurationsNode, Root + ".configurations", "consumer_processing_configurations", "The configurations must equal the scenario's configurations.");
            return null;
        }
        // H02 has one configuration, so a scenario and a declaration that agree on any other set are still refused.
        if (isLagItem && !(configurationsMap.Fields.Count == 1 && configurationsMap.Fields.ContainsKey("C0")))
        {
            validation.Error(configurationsNode, Root + ".configurations", "consumer_processing_configurations", "The configurations of H02 must be exactly C0.");
            return null;
        }
        var slowMessages = ImmutableDictionary.CreateBuilder<string, ConsumerSlowMessageDeclaration>(StringComparer.Ordinal);
        var killCounts = ImmutableDictionary.CreateBuilder<string, int>(StringComparer.Ordinal);
        var stops = ImmutableDictionary.CreateBuilder<string, ConsumerStopDeclaration>(StringComparer.Ordinal);
        var subjectInstances = ImmutableDictionary.CreateBuilder<string, int>(StringComparer.Ordinal);
        var staticMemberships = ImmutableDictionary.CreateBuilder<string, ConsumerStaticMembershipDeclaration>(StringComparer.Ordinal);
        var debugContexts = ImmutableDictionary.CreateBuilder<string, string>(StringComparer.Ordinal);
        var pauses = ImmutableDictionary.CreateBuilder<string, ConsumerPauseDeclaration>(StringComparer.Ordinal);
        var overlaps = ImmutableDictionary.CreateBuilder<string, ConsumerOverlapDeclaration>(StringComparer.Ordinal);
        var zombies = ImmutableHashSet.CreateBuilder<string>(StringComparer.Ordinal);
        var cpuBound = ImmutableHashSet.CreateBuilder<string>(StringComparer.Ordinal);
        var resourceIntervals = ImmutableDictionary.CreateBuilder<string, int>(StringComparer.Ordinal);
        var subjectCpuLimits = ImmutableDictionary.CreateBuilder<string, int>(StringComparer.Ordinal);
        var subjectMemoryLimits = ImmutableDictionary.CreateBuilder<string, int>(StringComparer.Ordinal);
        var recordsConnections = ImmutableHashSet.CreateBuilder<string>(StringComparer.Ordinal);
        var idlePauses = ImmutableDictionary.CreateBuilder<string, ConsumerIdlePauseDeclaration>(StringComparer.Ordinal);
        var commitModes = ImmutableDictionary.CreateBuilder<string, string>(StringComparer.Ordinal);
        var recordsCommitStatistics = ImmutableHashSet.CreateBuilder<string>(StringComparer.Ordinal);
        foreach (var (id, entry) in configurationsMap.Fields)
        {
            var path = Root + ".configurations." + id;
            if (isKillItem)
            {
                ReadKillEntry(validation, definition.Id, id, entry, path, killCounts);
                continue;
            }
            if (isStopItem)
            {
                ReadStopEntry(validation, definition.Id, id, entry, path, stops);
                continue;
            }
            if (isOverlapItem)
            {
                ReadOverlapEntry(validation, id, entry, path, stops, overlaps, subjectInstances);
                continue;
            }
            if (isCrashLoopItem)
            {
                ReadCrashLoopEntry(validation, id, entry, path, killCounts, subjectInstances, debugContexts, pauses);
                continue;
            }
            if (isZombieItem)
            {
                ReadZombieEntry(validation, id, entry, path, overlaps, subjectInstances, staticMemberships, zombies);
                continue;
            }
            if (isCpuItem)
            {
                ReadCpuEntry(validation, id, entry, path, cpuBound, resourceIntervals, subjectCpuLimits);
                continue;
            }
            if (isMemoryItem)
            {
                ReadMemoryEntry(validation, id, entry, path, resourceIntervals, subjectMemoryLimits);
                continue;
            }
            if (isConnectionItem)
            {
                ReadConnectionEntry(validation, id, entry, path, recordsConnections, idlePauses);
                continue;
            }
            if (isCommitItem)
            {
                ReadCommitEntry(validation, id, entry, path, commitModes, recordsCommitStatistics, debugContexts, stops);
                continue;
            }
            if (isLagItem)
            {
                // The entry declares nothing: both members run the baseline with the profile's delay (ADR-022 Amendment 5).
                if (entry is not MapNode { Fields.Count: 0 })
                    validation.Error(entry, path, "consumer_processing_shape", "Expected an empty mapping.");
                continue;
            }
            if (isStaticItem)
            {
                ReadStaticEntry(validation, id, entry, path, stops, subjectInstances, staticMemberships, debugContexts);
                continue;
            }
            if (entry is not MapNode entryMap || entryMap.Fields.Count != 1 || !entryMap.Fields.TryGetValue("slow_message", out var slowNode) ||
                slowNode is not MapNode slowMap || slowMap.Fields.Count != 3 ||
                !slowMap.Fields.TryGetValue("ordinal", out var ordinalNode) || !slowMap.Fields.TryGetValue("duration_ms", out var durationNode) ||
                !slowMap.Fields.TryGetValue("mode", out var modeNode))
            {
                validation.Error(entry, path, "consumer_processing_shape", "Expected exactly one slow_message with the ordinal, duration_ms and mode fields.");
                continue;
            }
            var expectedMode = modes.GetValueOrDefault(id);
            if (ordinalNode is not ScalarNode { IsPlain: true, Value: "100" })
                validation.Error(ordinalNode, path + ".slow_message.ordinal", "consumer_processing_literal", "The slow message ordinal must be 100.");
            if (durationNode is not ScalarNode { IsPlain: true, Value: "90000" })
                validation.Error(durationNode, path + ".slow_message.duration_ms", "consumer_processing_literal", "The slow message duration must be 90000 milliseconds.");
            if (modeNode is not ScalarNode { Value: var mode } || !StringComparer.Ordinal.Equals(mode, expectedMode))
                validation.Error(modeNode, path + ".slow_message.mode", "consumer_processing_literal", $"The slow message mode must be {expectedMode}.");
            slowMessages[id] = new ConsumerSlowMessageDeclaration(SlowOrdinal, SlowDurationMs, expectedMode ?? "");
        }
        if (definition.Repeats != 5 || definition.Fault.Live.Kind != LiveFaultKind.None ||
            definition.Fault.Component.Kind != ComponentFaultKind.None || definition.Gate is not NoGate ||
            !definition.Roles.SequenceEqual([KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer, KafkaClientRole.VerifierConsumer]) ||
            !MeasuresAreFixed(definition) || !OverridesAreFixed(definition))
            validation.Error(node, Root, "consumer_processing_experiment", "Repeats, faults, gate, roles, measures and overrides must equal the fixed experiment.");
        return new ConsumerProcessingDefinition(windowMs, CompletionDeadlineMs, slowMessages.ToImmutable(), killCounts.ToImmutable())
        {
            EveryMemberSettings = definition.Id is "C02" or "C07" or "C09",
            Stops = stops.ToImmutable(),
            Overlaps = overlaps.ToImmutable(),
            SubjectInstances = subjectInstances.ToImmutable(),
            StaticMemberships = staticMemberships.ToImmutable(),
            DebugContexts = debugContexts.ToImmutable(),
            Pauses = pauses.ToImmutable(),
            Zombies = zombies.ToImmutable(),
            CpuBound = cpuBound.ToImmutable(),
            ResourceIntervalsMs = resourceIntervals.ToImmutable(),
            SubjectCpuLimitsMillicores = subjectCpuLimits.ToImmutable(),
            SubjectMemoryLimitsMib = subjectMemoryLimits.ToImmutable(),
            RecordsConnections = recordsConnections.ToImmutable(),
            IdlePauses = idlePauses.ToImmutable(),
            CommitModes = commitModes.ToImmutable(),
            RecordsCommitStatistics = recordsCommitStatistics.ToImmutable()
        };
    }

    private static bool MeasuresAreFixed(ScenarioDefinition definition)
    {
        ImmutableArray<MeasurementRequest> expected =
        [
            new("ledger.delivery_error_code", KafkaClientRole.LoadGenProducer),
            new("client.fatal_error", KafkaClientRole.LoadGenProducer),
            new("verifier.ok", KafkaClientRole.VerifierConsumer),
            new("verifier.loss", KafkaClientRole.VerifierConsumer),
            new("verifier.phantom", KafkaClientRole.VerifierConsumer),
            new("verifier.reported_failure", KafkaClientRole.VerifierConsumer),
            new("verifier.duplicate", KafkaClientRole.VerifierConsumer),
            new("verifier.reorder", KafkaClientRole.VerifierConsumer)
        ];
        return definition.Measures.SequenceEqual(expected);
    }

    // Each configuration's replacements must be exactly the item's row, in the form <role>:<key>=<value>, listed here in ordinal order.
    private static bool OverridesAreFixed(ScenarioDefinition definition) =>
        definition.Configurations.All(pair => pair.Value.Overrides
            .SelectMany(role => role.Value.Select(setting => $"{role.Key}:{setting.Key}={setting.Value.Value}"))
            // The maps have no fixed order, so two replacements are compared sorted.
            .Order(StringComparer.Ordinal)
            .SequenceEqual(ExpectedOverrides(definition.Id, pair.Key), StringComparer.Ordinal));

    private static string[] ExpectedOverrides(string item, string configuration) => (item, configuration) switch
    {
        ("C03", _) => ["EnrichmentConsumer:max.poll.interval.ms=60000"],
        ("C10", "C1") => ["EnrichmentConsumer:enable.auto.offset.store=true"],
        ("C01", "C1") => ["EnrichmentConsumer:session.timeout.ms=45000"],
        ("C06", _) => ["EnrichmentConsumer:session.timeout.ms=120000"],
        ("C04", "C1") => ["EnrichmentConsumer:session.timeout.ms=6000"],
        ("C02", "C1") => ["EnrichmentConsumer:heartbeat.interval.ms=10000"],
        ("C07", "C1") => ["EnrichmentConsumer:partition.assignment.strategy=cooperative-sticky"],
        ("C14", "C1") => ["EnrichmentConsumer:session.timeout.ms=120000"],
        ("C09", "C1") => ["EnrichmentConsumer:enable.auto.commit=false"],
        ("K04", "C0") => ["EnrichmentConsumer:connections.max.idle.ms=10000"],
        ("K04", "C1") => ["EnrichmentConsumer:broker.address.ttl=0", "EnrichmentConsumer:connections.max.idle.ms=10000"],
        _ => []
    };

    // C10 and C01: an entry holds exactly kill_count, the plain scalar the item fixes.
    private static void ReadKillEntry(NodeValidation validation, string item, string id, InputNode entry, string path, ImmutableDictionary<string, int>.Builder killCounts)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 1 || !entryMap.Fields.TryGetValue("kill_count", out var killNode))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly the kill_count field.");
            return;
        }
        var expected = item == "C10" ? C10KillCount : C01KillCount;
        if (killNode is not ScalarNode { IsPlain: true } scalar || scalar.Value != expected.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(killNode, path + ".kill_count", "consumer_processing_literal", $"The kill count must be {expected}.");
        killCounts[id] = expected;
    }

    // C18 and C02: an entry holds exactly stop, a mapping with exactly after_start_line_ms and shutdown_mode.
    private static void ReadStopEntry(NodeValidation validation, string item, string id, InputNode entry, string path, ImmutableDictionary<string, ConsumerStopDeclaration>.Builder stops)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 1 || !entryMap.Fields.TryGetValue("stop", out var stopNode) ||
            stopNode is not MapNode stopMap || stopMap.Fields.Count != 2 ||
            !stopMap.Fields.TryGetValue("after_start_line_ms", out var afterNode) || !stopMap.Fields.TryGetValue("shutdown_mode", out var modeNode))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly one stop with the after_start_line_ms and shutdown_mode fields.");
            return;
        }
        var expectedMode = item == "C02" || id == "C0" ? "close" : "dispose";
        if (afterNode is not ScalarNode { IsPlain: true, Value: "60000" })
            validation.Error(afterNode, path + ".stop.after_start_line_ms", "consumer_processing_literal", "The stop must come 60000 milliseconds after the start line.");
        if (modeNode is not ScalarNode { IsPlain: true, Value: var mode } || !StringComparer.Ordinal.Equals(mode, expectedMode))
            validation.Error(modeNode, path + ".stop.shutdown_mode", "consumer_processing_literal", $"The shutdown mode must be {expectedMode}.");
        stops[id] = new ConsumerStopDeclaration(StopAfterStartLineMs, expectedMode);
    }

    // C07: an entry holds exactly stop, overlap and subject_instances. The stop is read as C18's and C02's are, with its own literal. The overlap holds exactly after_start_line_ms.
    private static void ReadOverlapEntry(NodeValidation validation, string id, InputNode entry, string path, ImmutableDictionary<string, ConsumerStopDeclaration>.Builder stops,
        ImmutableDictionary<string, ConsumerOverlapDeclaration>.Builder overlaps, ImmutableDictionary<string, int>.Builder subjectInstances)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 3 ||
            !entryMap.Fields.TryGetValue("stop", out var stopNode) || stopNode is not MapNode stopMap || stopMap.Fields.Count != 2 ||
            !stopMap.Fields.TryGetValue("after_start_line_ms", out var afterNode) || !stopMap.Fields.TryGetValue("shutdown_mode", out var modeNode) ||
            !entryMap.Fields.TryGetValue("overlap", out var overlapNode) || overlapNode is not MapNode overlapMap || overlapMap.Fields.Count != 1 ||
            !overlapMap.Fields.TryGetValue("after_start_line_ms", out var overlapAfterNode) ||
            !entryMap.Fields.TryGetValue("subject_instances", out var instancesNode))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly stop with the after_start_line_ms and shutdown_mode fields, overlap with the after_start_line_ms field, and subject_instances.");
            return;
        }
        if (afterNode is not ScalarNode { IsPlain: true, Value: "180000" })
            validation.Error(afterNode, path + ".stop.after_start_line_ms", "consumer_processing_literal", "The stop must come 180000 milliseconds after the start line.");
        if (modeNode is not ScalarNode { IsPlain: true, Value: "close" })
            validation.Error(modeNode, path + ".stop.shutdown_mode", "consumer_processing_literal", "The shutdown mode must be close.");
        if (overlapAfterNode is not ScalarNode { IsPlain: true, Value: "60000" })
            validation.Error(overlapAfterNode, path + ".overlap.after_start_line_ms", "consumer_processing_literal", "The second subject instance must start 60000 milliseconds after the start line.");
        if (instancesNode is not ScalarNode { IsPlain: true, Value: "2" })
            validation.Error(instancesNode, path + ".subject_instances", "consumer_processing_literal", "The number of subject instances must be 2.");
        stops[id] = new ConsumerStopDeclaration(C07StopAfterStartLineMs, "close");
        overlaps[id] = new ConsumerOverlapDeclaration(C07OverlapAfterStartLineMs);
        subjectInstances[id] = SubjectInstances;
    }

    // K02: an entry holds exactly processing, the string cpu_bound, resource_interval_ms, the plain integer 1000, and subject_cpu_limit_millicores, a plain integer fixed per configuration (ADR-022 Amendment 3, "Subject resources", "CPU-bound processing" and "Resource rows").
    private static void ReadCpuEntry(NodeValidation validation, string id, InputNode entry, string path,
        ImmutableHashSet<string>.Builder cpuBound, ImmutableDictionary<string, int>.Builder resourceIntervals, ImmutableDictionary<string, int>.Builder subjectCpuLimits)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 3 ||
            !entryMap.Fields.TryGetValue("processing", out var processingNode) || processingNode is not ScalarNode processing || IsNonString(processing) ||
            !entryMap.Fields.TryGetValue("resource_interval_ms", out var intervalNode) || intervalNode is not ScalarNode { IsPlain: true } interval ||
            !System.Text.RegularExpressions.Regex.IsMatch(interval.Value, @"\A-?[0-9]+\z") ||
            !entryMap.Fields.TryGetValue("subject_cpu_limit_millicores", out var limitNode) || limitNode is not ScalarNode { IsPlain: true } limit ||
            !System.Text.RegularExpressions.Regex.IsMatch(limit.Value, @"\A-?[0-9]+\z"))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly the processing field, a string, and the resource_interval_ms and subject_cpu_limit_millicores fields, integers.");
            return;
        }
        if (!StringComparer.Ordinal.Equals(processing.Value, "cpu_bound"))
            validation.Error(processingNode, path + ".processing", "consumer_processing_literal", "The processing must be cpu_bound.");
        if (interval.Value != K02ResourceIntervalMs.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(intervalNode, path + ".resource_interval_ms", "consumer_processing_literal", $"The resource interval must be {K02ResourceIntervalMs} milliseconds.");
        // The expected limit is a constant of the reader keyed by configuration ID, not read from the entry it judges.
        var expectedLimit = id == "C0" ? K02C0SubjectCpuLimitMillicores : K02C1SubjectCpuLimitMillicores;
        if (limit.Value != expectedLimit.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(limitNode, path + ".subject_cpu_limit_millicores", "consumer_processing_literal", $"The subject CPU limit must be {expectedLimit} millicores.");
        cpuBound.Add(id);
        resourceIntervals[id] = K02ResourceIntervalMs;
        subjectCpuLimits[id] = expectedLimit;
    }

    // K03: an entry holds exactly resource_interval_ms, the plain integer 1000, and subject_memory_limit_mib, a plain integer (ADR-022 Amendment 3, "Resource rows" and "Subject resources"; plan k03-run 3A.3). The expected values are constants of the reader keyed by configuration ID, not read from the entry they judge.
    private static void ReadMemoryEntry(NodeValidation validation, string id, InputNode entry, string path,
        ImmutableDictionary<string, int>.Builder resourceIntervals, ImmutableDictionary<string, int>.Builder subjectMemoryLimits)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 2 ||
            !entryMap.Fields.TryGetValue("resource_interval_ms", out var intervalNode) || intervalNode is not ScalarNode { IsPlain: true } interval ||
            !System.Text.RegularExpressions.Regex.IsMatch(interval.Value, @"\A-?[0-9]+\z") ||
            !entryMap.Fields.TryGetValue("subject_memory_limit_mib", out var limitNode) || limitNode is not ScalarNode { IsPlain: true } limit ||
            !System.Text.RegularExpressions.Regex.IsMatch(limit.Value, @"\A-?[0-9]+\z"))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly the resource_interval_ms and subject_memory_limit_mib fields, integers.");
            return;
        }
        if (interval.Value != K03ResourceIntervalMs.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(intervalNode, path + ".resource_interval_ms", "consumer_processing_literal", $"The resource interval must be {K03ResourceIntervalMs} milliseconds.");
        var expectedLimit = id == "C0" ? K03C0SubjectMemoryLimitMib : K03C1SubjectMemoryLimitMib;
        if (limit.Value != expectedLimit.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(limitNode, path + ".subject_memory_limit_mib", "consumer_processing_literal", $"The subject memory limit must be {expectedLimit} MiB.");
        resourceIntervals[id] = K03ResourceIntervalMs;
        subjectMemoryLimits[id] = expectedLimit;
    }

    // K04: an entry holds exactly record_connections, the plain boolean true, and idle_pauses, a mapping with exactly the plain integers count, every_ms and duration_ms (plan k04-run 3A.2). A value that is not a plain boolean or integer is the wrong type.
    private static void ReadConnectionEntry(NodeValidation validation, string id, InputNode entry, string path, ImmutableHashSet<string>.Builder recordsConnections,
        ImmutableDictionary<string, ConsumerIdlePauseDeclaration>.Builder idlePauses)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 2 || !entryMap.Fields.TryGetValue("record_connections", out var recordNode) ||
            recordNode is not ScalarNode { IsPlain: true, Value: "true" or "True" or "TRUE" or "false" or "False" or "FALSE" } record ||
            !entryMap.Fields.TryGetValue("idle_pauses", out var pausesNode) || pausesNode is not MapNode pausesMap || pausesMap.Fields.Count != 3 ||
            !TryPlainInteger(pausesMap, "count", out var count) || !TryPlainInteger(pausesMap, "every_ms", out var every) ||
            !TryPlainInteger(pausesMap, "duration_ms", out var duration))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly the record_connections field, a boolean, and idle_pauses with the count, every_ms and duration_ms fields, integers.");
            return;
        }
        if (record.Value != "true")
            validation.Error(recordNode, path + ".record_connections", "consumer_processing_literal", "The record_connections declaration must be true.");
        // The expected values are constants of the reader, not read from the entry they judge.
        CheckPause(count, "count", K04PauseCount);
        CheckPause(every, "every_ms", K04PauseEveryMs);
        CheckPause(duration, "duration_ms", K04PauseDurationMs);
        recordsConnections.Add(id);
        idlePauses[id] = new ConsumerIdlePauseDeclaration(K04PauseCount, K04PauseEveryMs, K04PauseDurationMs);

        void CheckPause(ScalarNode node, string key, int expected)
        {
            if (node.Value != expected.ToString(System.Globalization.CultureInfo.InvariantCulture))
                validation.Error(node, path + ".idle_pauses." + key, "consumer_processing_literal", $"The idle pause {key} must be {expected}.");
        }
    }

    // C09: an entry holds exactly commit_mode, record_commit_statistics, debug (plan c09-commit-smoke 3A.4) and stop, shaped as C18's (plan c09-run 3A.2). The expected values are constants of the reader keyed by configuration ID, not read from the entry they judge.
    private static void ReadCommitEntry(NodeValidation validation, string id, InputNode entry, string path, ImmutableDictionary<string, string>.Builder commitModes,
        ImmutableHashSet<string>.Builder recordsCommitStatistics, ImmutableDictionary<string, string>.Builder debugContexts,
        ImmutableDictionary<string, ConsumerStopDeclaration>.Builder stops)
    {
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 4 ||
            !entryMap.Fields.TryGetValue("stop", out var stopNode) || stopNode is not MapNode stopMap || stopMap.Fields.Count != 2 ||
            !TryPlainInteger(stopMap, "after_start_line_ms", out var after) ||
            !stopMap.Fields.TryGetValue("shutdown_mode", out var shutdownNode) || shutdownNode is not ScalarNode shutdown || IsNonString(shutdown) ||
            !entryMap.Fields.TryGetValue("commit_mode", out var modeNode) || modeNode is not ScalarNode mode || IsNonString(mode) ||
            !entryMap.Fields.TryGetValue("record_commit_statistics", out var recordNode) ||
            recordNode is not ScalarNode { IsPlain: true, Value: "true" or "True" or "TRUE" or "false" or "False" or "FALSE" } record ||
            !entryMap.Fields.TryGetValue("debug", out var debugNode) || debugNode is not ScalarNode debug || IsNonString(debug))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly the commit_mode and debug fields, strings, record_commit_statistics, a boolean, and one stop with the after_start_line_ms field, an integer, and the shutdown_mode field, a string.");
            return;
        }
        var expectedMode = id == "C0" ? "auto" : "explicit";
        if (!StringComparer.Ordinal.Equals(mode.Value, expectedMode))
            validation.Error(modeNode, path + ".commit_mode", "consumer_processing_literal", $"The commit mode must be {expectedMode}.");
        if (record.Value != "true")
            validation.Error(recordNode, path + ".record_commit_statistics", "consumer_processing_literal", "The record_commit_statistics declaration must be true.");
        if (!StringComparer.Ordinal.Equals(debug.Value, C09DebugContexts))
            validation.Error(debugNode, path + ".debug", "consumer_processing_literal", "The debug contexts must be feature.");
        if (after.Value != "60000")
            validation.Error(after, path + ".stop.after_start_line_ms", "consumer_processing_literal", "The stop must come 60000 milliseconds after the start line.");
        if (shutdown is not { IsPlain: true, Value: "close" })
            validation.Error(shutdown, path + ".stop.shutdown_mode", "consumer_processing_literal", "The shutdown mode must be close.");
        stops[id] = new ConsumerStopDeclaration(StopAfterStartLineMs, "close");
        commitModes[id] = expectedMode;
        recordsCommitStatistics.Add(id);
        debugContexts[id] = C09DebugContexts;
    }

    private static bool TryPlainInteger(MapNode map, string key, out ScalarNode scalar)
    {
        scalar = map.Fields.TryGetValue(key, out var node) && node is ScalarNode { IsPlain: true } found &&
            System.Text.RegularExpressions.Regex.IsMatch(found.Value, @"\A-?[0-9]+\z") ? found : null!;
        return scalar is not null;
    }

    // A plain scalar that YAML reads as a null, a boolean or a number is not a string, so it is the wrong type, not the wrong value.
    private static bool IsNonString(ScalarNode scalar) => scalar.IsPlain &&
        (scalar.Value is "" or "~" or "null" or "Null" or "NULL" or "true" or "True" or "TRUE" or "false" or "False" or "FALSE" ||
         System.Text.RegularExpressions.Regex.IsMatch(scalar.Value, @"\A[-+]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?\z"));

    // C14: the C0 entry holds exactly zombie, the plain scalar true. The C1 entry holds exactly overlap (with exactly after_start_line_ms), subject_instances and static_membership (with exactly subject and witness). Neither has a stop or debug contexts.
    private static void ReadZombieEntry(NodeValidation validation, string id, InputNode entry, string path,
        ImmutableDictionary<string, ConsumerOverlapDeclaration>.Builder overlaps, ImmutableDictionary<string, int>.Builder subjectInstances,
        ImmutableDictionary<string, ConsumerStaticMembershipDeclaration>.Builder staticMemberships, ImmutableHashSet<string>.Builder zombies)
    {
        const string C0Shape = "Expected exactly the zombie field.";
        const string C1Shape = "Expected exactly overlap with the after_start_line_ms field, subject_instances, and static_membership with exactly subject and witness.";
        if (id == "C0")
        {
            if (entry is not MapNode zombieMap || zombieMap.Fields.Count != 1 || !zombieMap.Fields.TryGetValue("zombie", out var zombieNode))
            {
                validation.Error(entry, path, "consumer_processing_shape", C0Shape);
                return;
            }
            if (zombieNode is not ScalarNode { IsPlain: true, Value: "true" })
                validation.Error(zombieNode, path + ".zombie", "consumer_processing_literal", "The zombie declaration must be true.");
            zombies.Add(id);
            return;
        }
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 3 ||
            !entryMap.Fields.TryGetValue("overlap", out var overlapNode) || overlapNode is not MapNode overlapMap || overlapMap.Fields.Count != 1 ||
            !overlapMap.Fields.TryGetValue("after_start_line_ms", out var afterNode) ||
            !entryMap.Fields.TryGetValue("subject_instances", out var instancesNode) ||
            !entryMap.Fields.TryGetValue("static_membership", out var membershipNode) || membershipNode is not MapNode membershipMap ||
            membershipMap.Fields.Count != 2 || !membershipMap.Fields.TryGetValue("subject", out var subjectNode) || !membershipMap.Fields.TryGetValue("witness", out var witnessNode))
        {
            validation.Error(entry, path, "consumer_processing_shape", C1Shape);
            return;
        }
        if (afterNode is not ScalarNode { IsPlain: true, Value: "60000" })
            validation.Error(afterNode, path + ".overlap.after_start_line_ms", "consumer_processing_literal", "The second subject instance must start 60000 milliseconds after the start line.");
        if (instancesNode is not ScalarNode { IsPlain: true, Value: "2" })
            validation.Error(instancesNode, path + ".subject_instances", "consumer_processing_literal", "The number of subject instances must be 2.");
        if (subjectNode is not ScalarNode { IsPlain: true, Value: C14SubjectInstanceId })
            validation.Error(subjectNode, path + ".static_membership.subject", "consumer_processing_literal", "The subject's group.instance.id must be c14-subject.");
        if (witnessNode is not ScalarNode { IsPlain: true, Value: C14WitnessInstanceId })
            validation.Error(witnessNode, path + ".static_membership.witness", "consumer_processing_literal", "The witness's group.instance.id must be c14-witness.");
        overlaps[id] = new ConsumerOverlapDeclaration(C14OverlapAfterStartLineMs);
        subjectInstances[id] = SubjectInstances;
        staticMemberships[id] = new ConsumerStaticMembershipDeclaration(C14SubjectInstanceId, C14WitnessInstanceId);
    }

    // C06: an entry holds exactly stop, subject_instances and debug, and C1 also static_membership with exactly subject and witness.
    private static void ReadStaticEntry(NodeValidation validation, string id, InputNode entry, string path,
        ImmutableDictionary<string, ConsumerStopDeclaration>.Builder stops, ImmutableDictionary<string, int>.Builder subjectInstances,
        ImmutableDictionary<string, ConsumerStaticMembershipDeclaration>.Builder staticMemberships, ImmutableDictionary<string, string>.Builder debugContexts)
    {
        var isStatic = id == "C1";
        if (entry is not MapNode entryMap || entryMap.Fields.Count != (isStatic ? 4 : 3) ||
            !entryMap.Fields.TryGetValue("stop", out var stopNode) || stopNode is not MapNode stopMap || stopMap.Fields.Count != 2 ||
            !stopMap.Fields.TryGetValue("after_start_line_ms", out var afterNode) || !stopMap.Fields.TryGetValue("shutdown_mode", out var modeNode) ||
            !entryMap.Fields.TryGetValue("subject_instances", out var instancesNode) || !entryMap.Fields.TryGetValue("debug", out var debugNode))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly stop, subject_instances and debug, and in C1 also static_membership with exactly subject and witness.");
            return;
        }
        InputNode? subjectNode = null;
        InputNode? witnessNode = null;
        if (isStatic && (!entryMap.Fields.TryGetValue("static_membership", out var membershipNode) || membershipNode is not MapNode membershipMap ||
            membershipMap.Fields.Count != 2 || !membershipMap.Fields.TryGetValue("subject", out subjectNode) || !membershipMap.Fields.TryGetValue("witness", out witnessNode)))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly stop, subject_instances and debug, and in C1 also static_membership with exactly subject and witness.");
            return;
        }
        if (afterNode is not ScalarNode { IsPlain: true, Value: "60000" })
            validation.Error(afterNode, path + ".stop.after_start_line_ms", "consumer_processing_literal", "The stop must come 60000 milliseconds after the start line.");
        if (modeNode is not ScalarNode { IsPlain: true, Value: "close" })
            validation.Error(modeNode, path + ".stop.shutdown_mode", "consumer_processing_literal", "The shutdown mode must be close.");
        if (instancesNode is not ScalarNode { IsPlain: true, Value: "2" })
            validation.Error(instancesNode, path + ".subject_instances", "consumer_processing_literal", "The number of subject instances must be 2.");
        if (debugNode is not ScalarNode { IsPlain: true, Value: DebugContexts })
            validation.Error(debugNode, path + ".debug", "consumer_processing_literal", "The debug contexts must be cgrp.");
        if (isStatic)
        {
            if (subjectNode is not ScalarNode { IsPlain: true, Value: SubjectInstanceId })
                validation.Error(subjectNode!, path + ".static_membership.subject", "consumer_processing_literal", "The subject's group.instance.id must be c06-subject.");
            if (witnessNode is not ScalarNode { IsPlain: true, Value: WitnessInstanceId })
                validation.Error(witnessNode!, path + ".static_membership.witness", "consumer_processing_literal", "The witness's group.instance.id must be c06-witness.");
            staticMemberships[id] = new ConsumerStaticMembershipDeclaration(SubjectInstanceId, WitnessInstanceId);
        }
        stops[id] = new ConsumerStopDeclaration(StopAfterStartLineMs, "close");
        subjectInstances[id] = SubjectInstances;
        debugContexts[id] = DebugContexts;
    }

    // C04: the C0 entry holds exactly kill_count, subject_instances and debug; the C1 entry holds exactly subject_instances, debug and pause.
    private static void ReadCrashLoopEntry(NodeValidation validation, string id, InputNode entry, string path, ImmutableDictionary<string, int>.Builder killCounts,
        ImmutableDictionary<string, int>.Builder subjectInstances, ImmutableDictionary<string, string>.Builder debugContexts,
        ImmutableDictionary<string, ConsumerPauseDeclaration>.Builder pauses)
    {
        var crashes = id == "C0";
        InputNode? killNode = null;
        InputNode? pauseNode = null;
        if (entry is not MapNode entryMap || entryMap.Fields.Count != 3 ||
            !entryMap.Fields.TryGetValue("subject_instances", out var instancesNode) || !entryMap.Fields.TryGetValue("debug", out var debugNode) ||
            (crashes && !entryMap.Fields.TryGetValue("kill_count", out killNode)) ||
            (!crashes && !entryMap.Fields.TryGetValue("pause", out pauseNode)))
        {
            validation.Error(entry, path, "consumer_processing_shape", "Expected exactly kill_count, subject_instances and debug in C0, and exactly subject_instances, debug and pause in C1.");
            return;
        }
        if (pauseNode is not null)
        {
            var pause = ReadPause(validation, pauseNode, path + ".pause");
            if (pause is null)
                return;
            pauses[id] = pause;
        }
        var expectedInstances = crashes ? C04CrashInstances : 1;
        if (crashes && killNode is not ScalarNode { IsPlain: true, Value: "20" })
            validation.Error(killNode!, path + ".kill_count", "consumer_processing_literal", $"The kill count must be {C04KillCount}.");
        if (instancesNode is not ScalarNode { IsPlain: true } instances || instances.Value != expectedInstances.ToString(System.Globalization.CultureInfo.InvariantCulture))
            validation.Error(instancesNode, path + ".subject_instances", "consumer_processing_literal", $"The number of subject instances must be {expectedInstances}.");
        if (debugNode is not ScalarNode { IsPlain: true, Value: DebugContexts })
            validation.Error(debugNode, path + ".debug", "consumer_processing_literal", "The debug contexts must be cgrp.");
        if (crashes)
            killCounts[id] = C04KillCount;
        subjectInstances[id] = expectedInstances;
        debugContexts[id] = DebugContexts;
    }

    // C04 C1: pause holds exactly after_start_line_ms, the sequence of the two start offsets, and duration_ms.
    private static ConsumerPauseDeclaration? ReadPause(NodeValidation validation, InputNode node, string path)
    {
        if (node is not MapNode pauseMap || pauseMap.Fields.Count != 2 ||
            !pauseMap.Fields.TryGetValue("after_start_line_ms", out var startsNode) || !pauseMap.Fields.TryGetValue("duration_ms", out var durationNode))
        {
            validation.Error(node, path, "consumer_processing_shape", "Expected exactly the after_start_line_ms and duration_ms fields.");
            return null;
        }
        var startsMatch = startsNode is SequenceNode sequence && sequence.Items.Length == PauseStartsMs.Length &&
            sequence.Items.Select((item, index) => item is ScalarNode { IsPlain: true } scalar && scalar.Value == PauseStartsMs[index].ToString(System.Globalization.CultureInfo.InvariantCulture)).All(matches => matches);
        if (!startsMatch)
            validation.Error(startsNode, path + ".after_start_line_ms", "consumer_processing_literal", "The pauses must start 60000 and 150000 milliseconds after the start line.");
        var durationMatches = durationNode is ScalarNode { IsPlain: true } duration && duration.Value == PauseDurationMs.ToString(System.Globalization.CultureInfo.InvariantCulture);
        if (!durationMatches)
            validation.Error(durationNode, path + ".duration_ms", "consumer_processing_literal", "The pause must last 15000 milliseconds.");
        return new ConsumerPauseDeclaration([.. PauseStartsMs], PauseDurationMs);
    }

    // The slow-message mode each configuration of an item that declares consumer_processing must use.
    private static ImmutableDictionary<string, string> Modes(string item)
    {
        var rows = ImmutableDictionary.CreateBuilder<string, string>(StringComparer.Ordinal);
        if (item == "C03")
        {
            rows.Add("C0", "inline");
            rows.Add("C1", "pause");
        }
        return rows.ToImmutable();
    }
}
