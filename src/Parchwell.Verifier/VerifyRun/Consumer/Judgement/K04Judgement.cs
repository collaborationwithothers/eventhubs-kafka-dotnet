using Parchwell.Verifier.Common.Consumer;

namespace Parchwell.Verifier.VerifyRun.Consumer.Judgement;

/// <summary>
/// What K04 adds to a consumer block (plan k04-run of issue 1023, 3C.3 and 3C.4; ADR-022 Amendment 3): the check that each member ran under the chart's limits and that the DNS evidence is that member's pod,
/// and, for each member, its resolver values, pauses, consumer errors, broker connections and DNS query counts.
/// </summary>
internal static class K04Judgement
{
    /// <summary>The CPU limit every K04 member must have registered: the chart's 1500 millicores in the cgroup's <c>cpu.max</c> form.</summary>
    private const string ExpectedCpuMax = "150000 100000";

    /// <summary>The memory limit every K04 member must have registered: the chart's 4 GiB.</summary>
    private const string ExpectedMemoryMax = "4294967296";

    private const int MaximumCodes = 64;

    /// <summary>
    /// The fields of <paramref name="member"/> that differ from what K04 requires, in the order <c>cgroup_v2</c>, <c>cpu_max</c>, <c>memory_max</c>, <c>pod_uid</c>.
    /// <c>pod_uid</c> differs when the evidence's pod UID for the member's role, which the workflow read from Kubernetes, is not the one the member registered.
    /// </summary>
    internal static IEnumerable<string> MemberMismatches(ConsumerMember member, ConsumerVerificationPlan plan)
    {
        ConsumerRegistration registration = member.Registration!;
        if (registration.CgroupV2 != true) yield return "cgroup_v2";
        if (registration.CpuMax != ExpectedCpuMax) yield return "cpu_max";
        if (registration.MemoryMax != ExpectedMemoryMax) yield return "memory_max";
        if (Evidence(plan, registration.Role).PodUid != registration.PodUid) yield return "pod_uid";
    }

    /// <summary>Adds <c>k04</c> to <paramref name="block"/>, after every key the other builders added.</summary>
    internal static void Block(Dictionary<string, object?> block, ConsumerJudgementRequest request, IReadOnlyList<ConsumerMember> members)
    {
        block["k04"] = new Dictionary<string, object?>
        {
            ["subject"] = Member(members.Single(m => m.Registration!.Role == "subject"), Evidence(request.Plan, "subject")),
            ["witness"] = Member(members.Single(m => m.Registration!.Role == "witness"), Evidence(request.Plan, "witness"))
        };
    }

    private static ConsumerDnsMember Evidence(ConsumerVerificationPlan plan, string role) =>
        role == "subject" ? plan.DnsEvidence!.Subject : plan.DnsEvidence!.Witness;

    private static Dictionary<string, object?> Member(ConsumerMember member, ConsumerDnsMember dns)
    {
        ConsumerRegistration registration = member.Registration!;
        ConsumerRow[] errors = member.Rows.Where(r => r.Kind == "consumer_error").ToArray();
        return new Dictionary<string, object?>
        {
            ["resolv_ndots"] = registration.ResolvNdots,
            ["resolv_search_count"] = registration.ResolvSearchCount,
            ["resolv_nameserver_count"] = registration.ResolvNameserverCount,
            ["pauses"] = new Dictionary<string, object?>
            {
                ["started"] = (long)member.Rows.Count(r => r.Kind == "pause" && r.Event == "started"),
                ["ended"] = (long)member.Rows.Count(r => r.Kind == "pause" && r.Event == "ended")
            },
            ["consumer_errors"] = new Dictionary<string, object?>
            {
                ["rows"] = (long)errors.Length,
                ["fatal_rows"] = (long)errors.Count(r => r.IsFatal),
                ["codes"] = errors.Select(r => (long)r.ErrorCode).Distinct().Order().Take(MaximumCodes).ToArray()
            },
            ["connections"] = Connections(member),
            ["dns"] = Dns(dns)
        };
    }

    // The member's connections rows, one report per broker handle per row. A handle is one (source, node_id) pair.
    private static Dictionary<string, object?> Connections(ConsumerMember member)
    {
        ConsumerRow[] rows = member.Rows.Where(r => r.Kind == "connections").OrderBy(r => r.RowSequence).ToArray();
        ConsumerRow[] ends = member.Rows.Where(r => r.Kind == "window_ended").ToArray();
        // The bootstrap handle (source "configured") is left out: the client resolves the name once more for it (plan 1b).
        ConsumerBrokerStats[][] handles = rows.SelectMany(r => r.Brokers!)
            .Where(b => b.Source != "configured")
            .GroupBy(b => (b.Source, b.NodeId))
            .Select(g => g.ToArray())
            .ToArray();
        long? connects = 0, reconnects = 0;
        long connected = 0;
        foreach (ConsumerBrokerStats[] reports in handles)
        {
            long? last = reports[^1].Connects;
            if (last >= 1) connected++;
            bool counters = Rising(reports, b => b.Connects) && Rising(reports, b => b.Disconnects);
            connects = counters ? connects + last : null;
            reconnects += Reconnects(reports, counters);
        }
        return new Dictionary<string, object?>
        {
            ["reports"] = (long)rows.Length,
            ["final_report"] = ends.Length == 1 && rows.Any(r => r.RowSequence > ends[0].RowSequence),
            ["handles"] = connected,
            ["connects"] = connects,
            ["reconnects"] = reconnects
        };
    }

    // True when the counter is present in every report and never falls.
    private static bool Rising(ConsumerBrokerStats[] reports, Func<ConsumerBrokerStats, long?> counter) =>
        reports.All(b => counter(b).HasValue) && reports.Zip(reports.Skip(1)).All(pair => counter(pair.Second) >= counter(pair.First));

    /// <summary>
    /// How often one handle reconnected, or null when its counters cannot say (plan k04-dns-smoke 3B.5): the number of <c>UP</c> reports whose <c>disconnects</c> is higher than in the <c>UP</c> report before.
    /// A disconnection alone is never counted. Several between two reports count once, so the number is a lower bound. The last <c>connects</c> must be at least that number plus 1.
    /// </summary>
    private static long? Reconnects(ConsumerBrokerStats[] reports, bool counters)
    {
        if (!counters) return null;
        long[] up = reports.Where(b => b.State == "UP").Select(b => b.Disconnects!.Value).ToArray();
        long found = up.Zip(up.Skip(1)).Count(pair => pair.Second > pair.First);
        return reports[^1].Connects < found + 1 ? null : found;
    }

    private static Dictionary<string, object?> Dns(ConsumerDnsMember dns)
    {
        long Sum(Func<ConsumerDnsRow, bool> match) => dns.Rows.Where(match).Sum(row => (long)row.Count);
        long absoluteA = Sum(row => row is { Class: "absolute", Type: "A" });
        return new Dictionary<string, object?>
        {
            ["resolutions"] = absoluteA,
            ["event_hubs"] = Sum(row => row.Class is "absolute" or "search"),
            ["absolute_a"] = absoluteA,
            ["absolute_aaaa"] = Sum(row => row is { Class: "absolute", Type: "AAAA" }),
            ["search_a"] = Sum(row => row is { Class: "search", Type: "A" }),
            ["search_aaaa"] = Sum(row => row is { Class: "search", Type: "AAAA" }),
            ["other"] = Sum(row => row.Class == "other"),
            ["unparsed"] = dns.Unparsed,
            ["distinct_search_names"] = dns.DistinctSearchNames,
            ["rows"] = dns.Rows.Select(row => new Dictionary<string, object?> { ["class"] = row.Class, ["type"] = row.Type, ["rcode"] = row.Rcode, ["count"] = row.Count }).ToArray()
        };
    }
}
