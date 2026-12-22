using System.Globalization;
using Parchwell.Verifier.Common.Consumer;

namespace Parchwell.Verifier.VerifyRun.Consumer.Judgement;

/// <summary>
/// What K03 adds to a consumer block (plan k03-run of issue 946, 3D.2 and 3D.3; ADR-022 Amendment 3): the ending rule for a member that an out-of-memory kill may have ended,
/// the check that each member ran under the memory limit and CPU limit it should have, and, for each member, its consumer errors, its memory readings and its garbage collector figures.
/// </summary>
internal static class K03Judgement
{
    /// <summary>The memory limit the witness must have registered, in bytes: the chart's 4 GiB, which K03 never changes for the witness (#911 decision 7680251244 point 4).</summary>
    private const string WitnessMemoryMax = "4294967296";

    /// <summary>The CPU limit every K03 member must have registered, 1500 millicores in the cgroup's <c>cpu.max</c> form: the chart's value (<c>_consumer.tpl</c>), as for K02's witness.</summary>
    private const string ExpectedCpuMax = "150000 100000";

    private const long BytesPerMebibyte = 1048576;
    private const int MaximumCodes = 64;

    /// <summary>
    /// Whether the member's ending is the one the workflow's reading of its container requires (ADR-022 Amendment 3, "OOM ending"). A subject has no kill-intent row and either a completion receipt
    /// while the plan says it was not OOM killed, or none while the plan says it was. A witness has a completion receipt and the plan says it was not OOM killed.
    /// </summary>
    internal static bool EndingValid(ConsumerMember member, bool subject, ConsumerVerificationPlan plan)
    {
        if (!subject) return member.Completion is not null && plan.WitnessOomKilled == false;
        if (member.Rows.Any(r => r.Kind == "kill_intent")) return false;
        return plan.SubjectOomKilled == true ? member.Completion is null : plan.SubjectOomKilled == false && member.Completion is not null;
    }

    /// <summary>
    /// The registration fields of <paramref name="member"/> that differ from what its role and the plan's subject memory limit require, in the order <c>cgroup_v2</c>, <c>cpu_max</c>, <c>memory_max</c>.
    /// The subject's expected <c>memory_max</c> is its limit in mebibytes times 1048576, as a decimal string; the witness's is <see cref="WitnessMemoryMax"/>.
    /// </summary>
    internal static IEnumerable<string> MemberMismatches(ConsumerMember member, ConsumerVerificationPlan plan)
    {
        ConsumerRegistration registration = member.Registration!;
        string expectedMemoryMax = registration.Role == "subject"
            ? (plan.SubjectMemoryLimitMib!.Value * BytesPerMebibyte).ToString(CultureInfo.InvariantCulture)
            : WitnessMemoryMax;
        if (registration.CgroupV2 != true) yield return "cgroup_v2";
        if (registration.CpuMax != ExpectedCpuMax) yield return "cpu_max";
        if (registration.MemoryMax != expectedMemoryMax) yield return "memory_max";
    }

    /// <summary>Adds <c>k03</c> to <paramref name="block"/>, after every key the other builders added (plan 3D.3).</summary>
    internal static void Block(Dictionary<string, object?> block, ConsumerJudgementRequest request, IReadOnlyList<ConsumerMember> members)
    {
        block["k03"] = new Dictionary<string, object?>
        {
            ["subject"] = Member(members.Single(m => m.Registration!.Role == "subject"), request.Plan.SubjectOomKilled == true),
            ["witness"] = Member(members.Single(m => m.Registration!.Role == "witness"), false)
        };
    }

    private static Dictionary<string, object?> Member(ConsumerMember member, bool oomKilled)
    {
        ConsumerRegistration registration = member.Registration!;
        ConsumerRow[] resources = member.Rows.Where(r => r.Kind == "resource").OrderBy(r => r.RowSequence).ToArray();
        ConsumerRow[] errors = member.Rows.Where(r => r.Kind == "consumer_error").ToArray();
        long? currentMax = Maximum(resources, r => r.MemoryCurrent);
        // The first row, by row sequence, whose memory.current is the largest one read: the memory the cgroup held beyond the garbage collector's committed bytes at that moment.
        ConsumerRow? peakRow = currentMax.HasValue ? resources.First(r => r.MemoryCurrent == currentMax) : null;
        ConsumerRow? last = resources.LastOrDefault();
        return new Dictionary<string, object?>
        {
            ["cgroup_v2"] = registration.CgroupV2,
            ["cpu_max"] = registration.CpuMax,
            ["memory_max"] = registration.MemoryMax,
            ["server_gc"] = registration.ServerGc,
            ["gc_total_available_memory_bytes"] = registration.GcTotalAvailableMemoryBytes,
            ["ending"] = oomKilled ? "oom_killed" : "completion_receipt",
            ["processed_rows"] = (long)member.Rows.Count(r => r.Kind == "processed"),
            // The whole record, not a steady span: H2 asks about any error before the kill, and every row of a killed subject precedes its kill.
            ["consumer_errors"] = new Dictionary<string, object?>
            {
                ["rows"] = (long)errors.Length,
                ["fatal_rows"] = (long)errors.Count(r => r.IsFatal),
                ["codes"] = errors.Select(r => (long)r.ErrorCode).Distinct().Order().Take(MaximumCodes).ToArray()
            },
            ["memory"] = new Dictionary<string, object?>
            {
                ["resource_rows"] = (long)resources.Length,
                ["memory_current_max"] = currentMax,
                ["memory_peak_max"] = Maximum(resources, r => r.MemoryPeak),
                ["gc_committed_bytes_max"] = Maximum(resources, r => r.GcCommittedBytes),
                ["gc_heap_size_bytes_max"] = Maximum(resources, r => r.GcHeapSizeBytes),
                ["gc_total_memory_bytes_max"] = Maximum(resources, r => r.GcTotalMemoryBytes),
                ["outside_gc_bytes"] = peakRow is null ? null : peakRow.MemoryCurrent!.Value - peakRow.GcCommittedBytes!.Value,
                ["events_last"] = new Dictionary<string, object?>
                {
                    ["max"] = last?.MemoryEventsMax,
                    ["oom"] = last?.MemoryEventsOom,
                    ["oom_kill"] = last?.MemoryEventsOomKill
                }
            }
        };
    }

    /// <summary>The largest non-null value of one field of the rows, or null when no row has one.</summary>
    private static long? Maximum(ConsumerRow[] rows, Func<ConsumerRow, long?> field)
    {
        long? maximum = null;
        foreach (ConsumerRow row in rows)
        {
            long? value = field(row);
            if (value.HasValue && (!maximum.HasValue || value.Value > maximum.Value)) maximum = value;
        }
        return maximum;
    }
}
