using System.Globalization;
using Confluent.Kafka;
using Parchwell.Scenarios;

namespace Parchwell.Enrichment.ConsumerProcessing;

internal interface IConsumerProcessingPlanSource
{
    ConsumerProcessingPlan? GetPlan(string scenarioId, string configurationId);
}

internal sealed record ConsumerSlowMessage(int Ordinal, int DurationMs, string Mode);

internal sealed record ConsumerProcessingPlan
{
    public string ConfigurationId { get; init; } = string.Empty;
    public int ProcessingDelayMs { get; init; }
    public int WindowMs { get; init; }
    public ConsumerSlowMessage? SlowMessage { get; init; }
    public int? KillCount { get; init; }
    // The configuration names a stop time. The workflow owns the time; the worker only needs to know one is set.
    public bool StopConfigured { get; init; }
    // "close" or "dispose"; null when no stop time is configured.
    public string? ShutdownMode { get; init; }
    public bool RecordsConsumerErrors { get; init; }
    // The member is C14's zombie: it consumes and records each message but processes none (ADR-022 Amendment 2, "Zombie").
    public bool Zombie { get; init; }
    // The subject ends on a fatal error as a fenced instance: it records the error, disposes its consumer without Close and writes a fenced receipt (ADR-022 Amendment 2, "Fenced ending").
    public bool FencedEnding { get; init; }
    // The static group member ID of C06's and C14's C1 configurations; null for a dynamic member and for the zombie.
    public string? GroupInstanceId { get; init; }
    // The librdkafka debug contexts a scenario declares for its members (C06, C04 and C09). C06's and C04's make each member's log show its group role; C09's make it show the API versions the broker supports. Null when none is declared.
    public string? DebugContexts { get; init; }
    // The subject computes on the CPU for each message's processing time instead of waiting (ADR-022 Amendment 3, "CPU-bound processing"). True only for K02's subject.
    public bool CpuBound { get; init; }
    // The interval at which the member appends resource rows (ADR-022 Amendment 3, "Resource rows"); null when the scenario declares none. K02 sets it for the subject and the witness.
    public int? ResourceIntervalMs { get; init; }
    // The member appends one connections row per statistics callback (plan k04-dns-smoke 3A.5). True only for K04, for both members.
    public bool RecordsConnections { get; init; }
    // The pauses that leave the subject's connections idle (plan k04-run 3A.3). Set only for K04's subject.
    public ConsumerIdlePauseDeclaration? IdlePauses { get; init; }
    // How C09's members commit: "auto" or "explicit" (ADR-022 Amendment 4, "Explicit commit"); null for every other scenario, whose members never call Commit.
    public string? CommitMode { get; init; }
    // The member appends one commit_statistics row per statistics callback (ADR-022 Amendment 4, "Commit-statistics rows"). True only for C09.
    public bool RecordsCommitStatistics { get; init; }
    public IReadOnlyDictionary<string, string> ConsumerSettings { get; init; } = new Dictionary<string, string>(StringComparer.Ordinal);

    public void ApplyAndValidate(ConsumerProcessingOptions options, ConsumerConfig configuration)
    {
        if (!StringComparer.Ordinal.Equals(ConfigurationId, options.Phase) || ProcessingDelayMs is < 0 or > 60000 ||
            WindowMs is < 1000 or > 3600000 || ConsumerSettings is null ||
            SlowMessage is { } slow && (options.Role != "subject" || slow.Ordinal is < 1 or > 1000000 ||
                slow.DurationMs is < 1 or > 3600000 || slow.Mode is not ("inline" or "pause") || WindowMs <= slow.DurationMs) ||
            KillCount is { } kill && (options.Role != "subject" || kill is < 1 or > 1000000 || SlowMessage is not null) ||
            StopConfigured && (options.Role != "subject" || KillCount is not null || SlowMessage is not null ||
                ShutdownMode is not ("close" or "dispose")) ||
            !StopConfigured && ShutdownMode is not null ||
            IdlePauses is { } idle && (options.Role != "subject" || idle.Count < 1 || idle.EveryMs < 1 || idle.DurationMs < 1) ||
            CpuBound && options.Role != "subject" || ResourceIntervalMs is < 1 or > 3600000 ||
            CommitMode is not (null or "auto" or "explicit") ||
            Zombie != (options.Role == "zombie") || FencedEnding && options.Role != "subject" ||
            Zombie && (!RecordsConsumerErrors || GroupInstanceId is not null || DebugContexts is not null || KillCount is not null || SlowMessage is not null || StopConfigured || FencedEnding))
            throw new InvalidOperationException("consumer_plan_invalid");
        foreach ((string key, string value) in ConsumerSettings)
        {
            bool valid = key switch
            {
                "session.timeout.ms" => IntegerInRange(value, 1, 3600000),
                "heartbeat.interval.ms" => IntegerInRange(value, 1, 3600000),
                "max.poll.interval.ms" => IntegerInRange(value, 1, 86400000),
                "enable.auto.offset.store" => value is "true" or "false",
                "enable.auto.commit" => value is "false",
                "partition.assignment.strategy" => value is "cooperative-sticky",
                "broker.address.ttl" => IntegerInRange(value, 0, 86400000),
                "connections.max.idle.ms" => IntegerInRange(value, 0, int.MaxValue),
                _ => throw new InvalidOperationException("consumer_setting_not_supported")
            };
            if (!valid) throw new InvalidOperationException("consumer_plan_invalid");
            configuration.Set(key, value);
        }
        if ((configuration.MaxPollIntervalMs ?? 300000) < (configuration.SessionTimeoutMs ?? 30000) ||
            SlowMessage?.Mode == "pause" && configuration.EnableAutoOffsetStore != false)
            throw new InvalidOperationException("consumer_plan_invalid");
        // The declared mode and the effective setting must agree, or a member would commit twice or never (plan c09-commit-smoke 3A.5).
        if (CommitMode is not null && (CommitMode == "explicit") != (configuration.EnableAutoCommit == false))
            throw new InvalidOperationException("consumer_plan_invalid");
        if (GroupInstanceId is not null)
        {
            if (!ValidInstanceId(GroupInstanceId)) throw new InvalidOperationException("consumer_plan_invalid");
            configuration.GroupInstanceId = GroupInstanceId;
        }
        if (DebugContexts is not null)
        {
            if (DebugContexts is not ("cgrp" or "feature")) throw new InvalidOperationException("consumer_plan_invalid");
            configuration.Set("debug", DebugContexts);
        }
        configuration.GroupId = options.GroupId;
        configuration.ClientId = options.PodName;
    }

    private static bool ValidInstanceId(string value) =>
        value.Length is >= 1 and <= 64 && value.All(character => character is >= 'a' and <= 'z' or >= '0' and <= '9' or '-');

    private static bool IntegerInRange(string value, int minimum, int maximum) =>
        int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out int number) && number >= minimum && number <= maximum;
}
