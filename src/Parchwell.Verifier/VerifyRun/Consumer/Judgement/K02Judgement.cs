using Parchwell.Verifier.Common.Consumer;

namespace Parchwell.Verifier.VerifyRun.Consumer.Judgement;

/// <summary>
/// What K02 adds to a consumer block (plan k02-run of issue 922, 3D.2 and 3D.3; ADR-022 Amendment 3): the check that each member ran under the CPU limit and memory limit it should have,
/// and, for each member, its CPU throttling, its partition events and consumer errors during the steady run, and its librdkafka consumer group statistics.
/// </summary>
internal static class K02Judgement
{
    /// <summary>The memory limit every K02 member must have registered: the chart's 4 GiB (ADR-022 Amendment 3, "Configuration fidelity").</summary>
    private const string ExpectedMemoryMax = "4294967296";

    /// <summary>The witness's CPU limit, 1500 millicores in the cgroup's <c>cpu.max</c> form: the chart's value, which K02 never changes (plan 3D.2 R3).</summary>
    private const string WitnessCpuMax = "150000 100000";

    private const int MaximumCodes = 64;
    private const int MaximumReasons = 16;

    /// <summary>
    /// The registration fields of <paramref name="member"/> that differ from what its role and the plan's subject CPU limit require, in the order <c>cgroup_v2</c>, <c>cpu_max</c>, <c>memory_max</c>.
    /// The subject's expected <c>cpu_max</c> is its limit in millicores times 100, then the 100000 microsecond period; the witness's is <see cref="WitnessCpuMax"/>.
    /// </summary>
    internal static IEnumerable<string> MemberMismatches(ConsumerMember member, ConsumerVerificationPlan plan)
    {
        ConsumerRegistration registration = member.Registration!;
        string expectedCpuMax = registration.Role == "subject"
            ? $"{plan.SubjectCpuLimitMillicores!.Value * 100L} 100000"
            : WitnessCpuMax;
        if (registration.CgroupV2 != true) yield return "cgroup_v2";
        if (registration.CpuMax != expectedCpuMax) yield return "cpu_max";
        if (registration.MemoryMax != ExpectedMemoryMax) yield return "memory_max";
    }

    /// <summary>Adds <c>k02</c> to <paramref name="block"/>, after every key the other builders added (plan 3D.3).</summary>
    internal static void Block(Dictionary<string, object?> block, ConsumerJudgementRequest request, IReadOnlyList<ConsumerMember> members)
    {
        // The steady span ends before boundary B, the earliest registration of the two members plus the window, because no member closes its consumer before it (as C04's boundary does).
        DateTimeOffset boundary = members.Select(m => m.Registration!.RegisteredUtc).Min() + TimeSpan.FromTicks(request.Plan.WindowMs!.Value * TimeSpan.TicksPerMillisecond);
        block["k02"] = new Dictionary<string, object?>
        {
            ["subject"] = Member(request, members.Single(m => m.Registration!.Role == "subject"), boundary),
            ["witness"] = Member(request, members.Single(m => m.Registration!.Role == "witness"), boundary)
        };
    }

    private static Dictionary<string, object?> Member(ConsumerJudgementRequest request, ConsumerMember member, DateTimeOffset boundary)
    {
        ConsumerRegistration registration = member.Registration!;
        // A row is in the member's steady span when it follows the start snapshot's second read and precedes B (as C02's steady run and C04's boundary).
        long snapshot = request.Snapshot!.Members.Single(s => s.InstanceId == registration.InstanceId).SecondReadLastRowSequence;
        ConsumerRow[] span = member.Rows.Where(r => r.RowSequence > snapshot && r.Time < boundary).ToArray();
        ConsumerRow[] resources = member.Rows.Where(r => r.Kind == "resource").OrderBy(r => r.RowSequence).ToArray();
        ConsumerRow[] processed = member.Rows.Where(r => r.Kind == "processed").ToArray();
        ConsumerRow[] errors = span.Where(r => r.Kind == "consumer_error").ToArray();
        ConsumerRow[] statistics = span.Where(r => r.Kind == "statistics").OrderBy(r => r.RowSequence).ToArray();
        ConsumerRow[] events = span.Where(r => r.Kind == "partition_event").ToArray();
        long? lastCount = statistics.LastOrDefault(r => r.RebalanceCount.HasValue)?.RebalanceCount;
        return new Dictionary<string, object?>
        {
            ["cgroup_v2"] = registration.CgroupV2,
            ["cpu_max"] = registration.CpuMax,
            ["memory_max"] = registration.MemoryMax,
            ["processor_count"] = registration.ProcessorCount,
            ["thread_pool_min_worker_threads"] = registration.ThreadPoolMinWorkerThreads,
            ["thread_pool_max_worker_threads"] = registration.ThreadPoolMaxWorkerThreads,
            ["throttling"] = new Dictionary<string, object?>
            {
                ["resource_rows"] = (long)resources.Length,
                ["usage_usec"] = Difference(resources, r => r.UsageUsec),
                ["nr_periods"] = Difference(resources, r => r.NrPeriods),
                ["nr_throttled"] = Difference(resources, r => r.NrThrottled),
                ["throttled_usec"] = Difference(resources, r => r.ThrottledUsec)
            },
            ["processing"] = new Dictionary<string, object?>
            {
                ["rows"] = (long)processed.Length,
                ["duration_microseconds_max"] = processed.Length == 0 ? null : processed.Max(r => FloorMicroseconds(r.Time - r.ProcessingStartedUtc!.Value))
            },
            ["steady_events"] = new Dictionary<string, object?>
            {
                ["assigned"] = (long)events.Count(r => r.Event == "assigned"),
                ["revoked"] = (long)events.Count(r => r.Event == "revoked"),
                ["lost"] = (long)events.Count(r => r.Event == "lost")
            },
            ["steady_errors"] = new Dictionary<string, object?>
            {
                ["rows"] = (long)errors.Length,
                ["fatal_rows"] = (long)errors.Count(r => r.IsFatal),
                ["codes"] = errors.Select(r => (long)r.ErrorCode).Distinct().Order().Take(MaximumCodes).ToArray()
            },
            ["statistics"] = new Dictionary<string, object?>
            {
                ["rows"] = (long)statistics.Length,
                ["last_rebalance_cnt"] = lastCount,
                ["rebalance_reasons"] = statistics.Select(r => r.RebalanceReason).Where(reason => !string.IsNullOrEmpty(reason)).Select(reason => reason!)
                    .Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).Take(MaximumReasons).ToArray()
            }
        };
    }

    /// <summary>
    /// The last value minus the first, by row sequence, of one counter of the member's resource rows, or null when it has fewer than two rows, either value is null, or the difference is negative
    /// (a counter that fell means the cgroup was replaced, not that the member used less).
    /// </summary>
    private static long? Difference(ConsumerRow[] resources, Func<ConsumerRow, long?> counter)
    {
        if (resources.Length < 2) return null;
        long? first = counter(resources[0]), last = counter(resources[^1]);
        return first.HasValue && last.HasValue && last.Value >= first.Value ? last.Value - first.Value : null;
    }

    private static long FloorMicroseconds(TimeSpan span)
    {
        long ticks = span.Ticks, whole = ticks / 10;
        return ticks % 10 < 0 ? whole - 1 : whole;
    }
}
