namespace Parchwell.Verifier.Common.Consumer;

/// <summary>
/// What the verifier expects of one consumer pair. <paramref name="WindowMs"/> and <paramref name="SlowMessageMode"/> are set together,
/// for a scenario whose subject processes one slow message, and absent for every other plan except K02, which sets <paramref name="WindowMs"/> alone with its CPU limit. <paramref name="ShutdownMode"/> is set for C18, C06, C07, C02 and C09 alone:
/// the mode (<c>close</c> or <c>dispose</c>) that the subject, and no other member, must register.
/// C06 alone has <paramref name="SubjectInstances"/> 2: the subject is the first instance and a successor Job that replaces it, and both are held to
/// the subject settings. <paramref name="SubjectInstanceId"/> and <paramref name="WitnessInstanceId"/> are its static <c>group.instance.id</c> values (null in C0),
/// <paramref name="DebugContexts"/> the <c>debug</c> contexts every member must hold, and <paramref name="MemberWindowMs"/> the member window that bounds the witness's
/// observed interval. The last is set only with two subject instances.
/// C04 alone sets <paramref name="RebalanceWindowMs"/>, the scenario's window that bounds each member's counted partition events, and has one to three subject instances:
/// with more than one, each subject instance is killed by its own kill count in turn. It has no shutdown mode, no slow message and no member window.
/// C07 alone sets <paramref name="OverlapConfirmed"/> and <paramref name="OverlapStartedUtc"/> in a consumer-verify run: whether the workflow confirmed that the first subject instance
/// still ran when it started the second, and when it applied that second instance's Job. It has two subject instances, a shutdown mode and a member window, as C06 does.
/// C14 C1 sets the same two values with two subject instances and a member window but no shutdown mode, and sets <paramref name="FencedEnding"/>: a subject instance that a fatal error ends writes a fenced receipt.
/// C14 C0 alone sets <paramref name="ZombieSettings"/>, the baseline settings the zombie member must have registered, with no <c>group.instance.id</c>.
/// K02 alone sets <paramref name="SubjectCpuLimitMillicores"/>, the subject's CPU limit from the definition, together with <paramref name="WindowMs"/> and no slow message: it has one subject instance, no kill count, no stop and no rebalance window.
/// K03 alone sets <paramref name="SubjectMemoryLimitMib"/>, the subject's memory limit from the definition, together with <paramref name="WindowMs"/>, and the two OOM values of its consumer-verify run (<paramref name="SubjectOomKilled"/>
/// and <paramref name="WitnessOomKilled"/>: whether the workflow read the member's container as OOM killed): it has one subject instance and the same absences as K02.
/// K04 alone sets <paramref name="DnsEvidence"/>, the DNS query counts the workflow gave its consumer-verify run, together with <paramref name="WindowMs"/>: it has one subject instance and the same absences as K02.
/// </summary>
internal sealed record ConsumerVerificationPlan(int? KillCount, int CompletionDeadlineMs,
    IReadOnlyDictionary<string, string> SubjectSettings, IReadOnlyDictionary<string, string> WitnessSettings,
    int? WindowMs = null, string? SlowMessageMode = null, string? ShutdownMode = null,
    int SubjectInstances = 1, string? SubjectInstanceId = null, string? WitnessInstanceId = null, string? DebugContexts = null, int? MemberWindowMs = null,
    int? RebalanceWindowMs = null, bool? OverlapConfirmed = null, DateTimeOffset? OverlapStartedUtc = null,
    IReadOnlyDictionary<string, string>? ZombieSettings = null, bool FencedEnding = false, int? SubjectCpuLimitMillicores = null,
    int? SubjectMemoryLimitMib = null, bool? SubjectOomKilled = null, bool? WitnessOomKilled = null, ConsumerDnsEvidence? DnsEvidence = null);

internal interface IConsumerVerificationPlanSource
{
    bool TryGetPlan(string scenarioId, string configurationId, out ConsumerVerificationPlan? plan);
}

internal static class ConsumerPlanValidation
{
    internal static bool IsValid(ConsumerVerificationPlan? plan, VerifierHostOptions options)
    {
        if (plan is null || plan.KillCount is < 1 or > 1000000 || plan.CompletionDeadlineMs is < 1000 or > 3600000 ||
            plan.SubjectSettings is null || plan.WitnessSettings is null) return false;
        if (plan.WindowMs.HasValue != (plan.SlowMessageMode is not null || plan.SubjectCpuLimitMillicores.HasValue || plan.SubjectMemoryLimitMib.HasValue || plan.DnsEvidence is not null) || plan.WindowMs is < 1 ||
            plan.SlowMessageMode is not (null or "inline" or "pause") || plan.ShutdownMode is not (null or "close" or "dispose") ||
            plan.ShutdownMode is not null && (plan.KillCount is not null || plan.WindowMs is not null)) return false;
        // The two OOM values are set only with the memory limit, and with it both (K03).
        if (plan.SubjectMemoryLimitMib.HasValue != (plan.SubjectOomKilled.HasValue && plan.WitnessOomKilled.HasValue) ||
            (plan.SubjectOomKilled.HasValue || plan.WitnessOomKilled.HasValue) && !plan.SubjectMemoryLimitMib.HasValue) return false;
        if (plan.DnsEvidence is not null)
        {
            // K04: one subject, a window and its DNS evidence, and none of the kill count, slow-message, stop, rebalance, member-window, overlap, zombie, fenced, CPU-limit or memory-limit fields.
            if (plan.SubjectCpuLimitMillicores.HasValue || plan.SubjectMemoryLimitMib.HasValue || plan.SlowMessageMode is not null || plan.ShutdownMode is not null || plan.KillCount.HasValue || plan.RebalanceWindowMs.HasValue ||
                plan.SubjectInstances != 1 || plan.MemberWindowMs.HasValue || plan.OverlapConfirmed.HasValue || plan.OverlapStartedUtc.HasValue || plan.ZombieSettings is not null || plan.FencedEnding) return false;
        }
        else if (plan.SubjectMemoryLimitMib.HasValue)
        {
            // K03: one subject, a window and its memory limit, and none of the kill count, slow-message, stop, rebalance, member-window, overlap, zombie, fenced or CPU-limit fields.
            if (plan.SubjectMemoryLimitMib < 1 || plan.SubjectCpuLimitMillicores.HasValue || plan.SlowMessageMode is not null || plan.ShutdownMode is not null || plan.KillCount.HasValue || plan.RebalanceWindowMs.HasValue ||
                plan.SubjectInstances != 1 || plan.MemberWindowMs.HasValue || plan.OverlapConfirmed.HasValue || plan.OverlapStartedUtc.HasValue || plan.ZombieSettings is not null || plan.FencedEnding) return false;
        }
        else if (plan.SubjectCpuLimitMillicores.HasValue)
        {
            // K02: one subject, a window and its CPU limit, and none of the kill count, slow-message, stop, rebalance, member-window, overlap, zombie or fenced fields.
            if (plan.SubjectCpuLimitMillicores < 1 || plan.SlowMessageMode is not null || plan.ShutdownMode is not null || plan.KillCount.HasValue || plan.RebalanceWindowMs.HasValue ||
                plan.SubjectInstances != 1 || plan.MemberWindowMs.HasValue || plan.OverlapConfirmed.HasValue || plan.OverlapStartedUtc.HasValue || plan.ZombieSettings is not null || plan.FencedEnding) return false;
        }
        else if (plan.RebalanceWindowMs.HasValue)
        {
            // C04: one to three subject instances, each killed in turn, and none of the stop, slow-message or member-window fields.
            if (plan.RebalanceWindowMs < 1 || plan.SubjectInstances is < 1 or > 3 || plan.SubjectInstances > 1 && plan.KillCount is null ||
                plan.ShutdownMode is not null || plan.WindowMs.HasValue || plan.MemberWindowMs.HasValue) return false;
        }
        else if (plan.SubjectInstances is not (1 or 2) || plan.SubjectInstances == 2 && plan.ShutdownMode is null && !plan.FencedEnding ||
            plan.MemberWindowMs.HasValue != (plan.SubjectInstances == 2) || plan.MemberWindowMs is < 1) return false;
        // The witness interval ends at the subject's session timeout minus the heartbeat interval of 3000 ms, so it needs a usable session timeout.
        if (plan.SubjectInstances == 2 && !plan.RebalanceWindowMs.HasValue && (!plan.SubjectSettings.TryGetValue("session.timeout.ms", out string? session) ||
            !int.TryParse(session, System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out int sessionMs) || sessionMs <= 3000)) return false;
        string[] reserved = ["bootstrap.servers", "client.id", "group.id"];
        // The two overlap values come together, and only with the two subject instances and the stop that C07 declares, or C14 C1's two subject instances that end in a fenced receipt.
        if (plan.OverlapConfirmed.HasValue != plan.OverlapStartedUtc.HasValue ||
            plan.OverlapConfirmed.HasValue && (plan.SubjectInstances != 2 || plan.ShutdownMode is null && !plan.FencedEnding || plan.RebalanceWindowMs.HasValue)) return false;
        // C14 C1 has two subject instances and no shutdown mode; its subject instances end in a fenced receipt.
        if (plan.FencedEnding && (plan.SubjectInstances != 2 || plan.ShutdownMode is not null)) return false;
        if (reserved.Any(key => plan.SubjectSettings.ContainsKey(key) || plan.WitnessSettings.ContainsKey(key)) ||
            !plan.SubjectSettings.TryGetValue("isolation.level", out string? subject) ||
            !plan.WitnessSettings.TryGetValue("isolation.level", out string? witness) || subject != witness) return false;
        TimeSpan?[] budgets = [options.CleanupTimeout, options.IoTimeout, options.TokenTimeout,
            options.MetadataTimeout, options.WatermarkTimeout, options.BlobIoTimeout, options.SafetyStop];
        return budgets.All(value => value.HasValue) && VerifierHostOptionsValidator.TrySumBudgetTicks(
            budgets.Select(value => value!.Value).Append(TimeSpan.FromMilliseconds(plan.CompletionDeadlineMs)), out long ticks) &&
            options.ProcessLifetime?.Ticks > ticks;
    }

    internal static string GroupId(VerifierHostOptions options) => $"{options.RunId}-{options.Phase!.ToLowerInvariant()}-r{options.Repeat}-consumers";
    internal static bool IsConsumerScenario(string? scenario) => scenario is "C01" or "C02" or "C03" or "C04" or "C06" or "C07" or "C09" or "C10" or "C14" or "C18" or "H02" or "K02" or "K03" or "K04";

    /// <summary>True when a consumer scenario has the configuration: C0 and C1 for each of them, except H02, which has C0 alone (ADR-022 Amendment 5).</summary>
    internal static bool HasConfiguration(string? scenario, string? configuration) => configuration == "C0" || configuration == "C1" && scenario != "H02";

    /// <summary>True for the scenario whose consumer records may hold <c>consumer_error</c> rows and whose blocks count each member's rebalance events without a stop: C04.</summary>
    internal static bool IsRebalanceScenario(string? scenario) => scenario == "C04";

    /// <summary>True for the scenario whose subject runs under a CPU limit and whose records hold <c>resource</c> and <c>statistics</c> rows: K02.</summary>
    internal static bool IsCpuScenario(string? scenario) => scenario == "K02";

    /// <summary>True for the scenario whose subject runs under a memory limit and whose records hold memory <c>resource</c> rows: K03.</summary>
    internal static bool IsMemoryScenario(string? scenario) => scenario == "K03";

    /// <summary>True for the scenario whose members' records hold <c>pause</c>, <c>connections</c> and <c>window_ended</c> rows and whose verify run is given the DNS query counts: K04.</summary>
    internal static bool IsDnsScenario(string? scenario) => scenario == "K04";

    /// <summary>True for the scenario whose records hold timed explicit commit rows, <c>commit_statistics</c> rows and <c>consumer_error</c> rows: C09.</summary>
    internal static bool IsCommitRecordScenario(string? scenario) => scenario == "C09";

    /// <summary>True for a scenario whose subject is stopped by a pod delete and judged from a stop receipt.</summary>
    internal static bool IsStopScenario(string? scenario) => scenario is "C18" or "C06" or "C07" or "C02" or "C09";

    /// <summary>
    /// True for a configuration whose second subject instance starts while the first still runs, and whose verify run is told whether the workflow confirmed that: C07, and C14 in its C1 configuration
    /// (<paramref name="configuration"/> is the configuration ID).
    /// </summary>
    internal static bool IsOverlapScenario(string? scenario, string? configuration) => scenario == "C07" || scenario == "C14" && configuration == "C1";

    /// <summary>True for the configuration that has a zombie member: C14 C0.</summary>
    internal static bool IsZombieScenario(string? scenario, string? configuration) => scenario == "C14" && configuration == "C0";

    /// <summary>True for the configuration whose subject instances end in a fenced receipt when a fatal error ends them: C14 C1.</summary>
    internal static bool IsFencedScenario(string? scenario, string? configuration) => scenario == "C14" && configuration == "C1";
}
