using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Results;
using Parchwell.Verifier.VerifyRun.Window;

namespace Parchwell.Verifier.VerifyRun.Consumer.Judgement;

/// <summary>
/// Every rule that judges C09 (ADR-022 Amendment 4; plan c09-run of issue 1066, 3C.2 and 3C.3): whether the explicit commit rows follow the processed rows, the unfinished commit at the stop, the
/// two incomplete reasons of its own, and the block's <c>c09</c> key with the commit rate, what the client saw, the members' rows and the subject's last commit per partition.
/// </summary>
internal static class C09Judgement
{
    internal const string RecordInvalidReason = "consumer_explicit_commit_record_invalid";
    internal const string UnresolvedReason = "consumer_commit_unresolved_at_stop";
    private const string RateNotReachedReason = "consumer_commit_rate_not_reached";
    private const string LastCommitUnavailableReason = "consumer_last_commit_unavailable";

    // ADR-022 Amendment 4, "Commit rate": the limit is 2 calls per second per partition, so 21 calls inside 10 s exceed it. The interval is a policy value.
    private const int CallsOverLimit = 21;
    private const int MaximumCodes = 64;
    private static readonly TimeSpan Interval = TimeSpan.FromSeconds(10);

    private const string AboveLimit = "above_limit";
    private const string DemandAboveLimit = "demand_above_limit";
    private const string NotReached = "not_reached";

    private sealed record Call(int Partition, DateTimeOffset Started, DateTimeOffset Ended, bool Successful, int ErrorCode)
    {
        internal TimeSpan Duration => Ended - Started;
    }

    /// <summary>
    /// The rows of one member that break the ADR's order (3C.2). In C1 each processed row is directly followed, among the processed, explicit commit and stop-observed rows, by one explicit commit
    /// row for its partition and its offset plus 1 that does not end before it starts, and no other explicit row exists. C0 has no explicit row. <paramref name="unfinished"/> exempts the last processed row.
    /// </summary>
    internal static IEnumerable<ConsumerRow> RecordFaults(ConsumerJudgementRequest request, ConsumerMember member, bool unfinished)
    {
        ConsumerRow[] rows = member.Rows.Where(r => r.Kind is "processed" or "stop_observed" || Explicit(r)).OrderBy(r => r.RowSequence).ToArray();
        if (request.ConfigurationId != "C1") return rows.Where(Explicit);
        var faults = new List<ConsumerRow>();
        for (int index = 0; index < rows.Length; index++)
        {
            ConsumerRow row = rows[index];
            if (row.Kind == "processed")
            {
                bool followed = index + 1 < rows.Length && Explicit(rows[index + 1]) && Commits(rows[index + 1], row);
                bool exempt = unfinished && index == rows.Length - 1;
                if (!followed && !exempt) faults.Add(row);
            }
            else if (Explicit(row))
            {
                bool follows = index > 0 && rows[index - 1].Kind == "processed" && Commits(row, rows[index - 1]);
                if (!follows || row.CommitEndedUtc < row.CommitStartedUtc) faults.Add(row);
            }
        }
        return faults;
    }

    /// <summary>
    /// True for a C1 subject that the workflow's delete ended inside a commit (3C.2, "Unfinished commit"): its last row is a processed row, it has no stop row, kill intent or receipt of any ending,
    /// and the pod uid the workflow gave the verify run is the one it registered.
    /// </summary>
    internal static bool Unfinished(ConsumerJudgementRequest request, ConsumerMember member) =>
        request.ConfigurationId == "C1" && member.Registration!.Role == "subject" &&
        member.Rows.Count > 0 && member.Rows[^1].Kind == "processed" &&
        !member.Rows.Any(r => r.Kind is "stop_observed" or "kill_intent") &&
        member.Completion is null && member.StopReceipt is null &&
        request.SubjectPodUid == member.Registration.PodUid;

    /// <summary>
    /// C09's own incomplete reasons, which apply after every reason the verifier contract already sets (ADR-022 Amendment 4, "Order of incomplete reasons"): the commit rate was not reached (C1), then
    /// no partition that the subject held at the stop had a processed message.
    /// </summary>
    internal static string? IncompleteReason(ConsumerJudgementRequest request, IReadOnlyList<ConsumerMember> members)
    {
        if (request.ConfigurationId == "C1" && Rate(members.Select(Calls).ToArray()).State == NotReached) return RateNotReachedReason;
        return LastCommit(request, Member(members, "subject")).Count == 0 ? LastCommitUnavailableReason : null;
    }

    /// <summary>
    /// Adds <c>c09</c> to <paramref name="block"/>, after every key the other builders added, when the block carries it (3C.3): a complete block, or a C1 block that is incomplete for a short commit
    /// frontier, the completion deadline or a commit rate not reached.
    /// </summary>
    internal static void Block(Dictionary<string, object?> block, ConsumerJudgementRequest request, IReadOnlyList<ConsumerMember> members, VerifierResultStatus status, string? incomplete)
    {
        bool c1 = request.ConfigurationId == "C1";
        bool diagnostic = c1 && status == VerifierResultStatus.Incomplete &&
            incomplete is "consumer_commit_frontier_short" or "consumer_completion_deadline" or RateNotReachedReason;
        if (status != VerifierResultStatus.CompleteValid && !diagnostic) return;
        ConsumerMember subject = Member(members, "subject"), witness = Member(members, "witness");
        ConsumerMember[] both = [subject, witness];
        Call[][] calls = both.Select(Calls).ToArray();
        block["c09"] = new Dictionary<string, object?>
        {
            ["rate"] = c1 ? RateValue(calls) : null,
            ["client"] = c1 ? Client(both, calls) : null,
            ["members"] = new Dictionary<string, object?> { ["subject"] = MemberValue(subject, calls[0]), ["witness"] = MemberValue(witness, calls[1]) },
            ["last_commit"] = LastCommit(request, subject)
        };
    }

    private static ConsumerMember Member(IReadOnlyList<ConsumerMember> members, string role) => members.Single(m => m.Registration!.Role == role);

    private static bool Explicit(ConsumerRow row) => row.Kind == "commit" && row.Source == "explicit";

    private static bool Commits(ConsumerRow commit, ConsumerRow processed)
    {
        ConsumerCommitOffset entry = commit.Submitted![0];
        return entry.Topic == RunWindow.Topic && entry.Partition == processed.Partition && entry.Offset == processed.Offset + 1;
    }

    /// <summary>
    /// One member's explicit commit calls in the order it made them. A member commits one message at a time, so row order is call order. A call that raised a partition error has 0 as its own code,
    /// so it takes the first nonzero code of its entries (3C.3).
    /// </summary>
    private static Call[] Calls(ConsumerMember member) =>
        member.Rows.Where(Explicit).OrderBy(r => r.RowSequence).Select(r => new Call(r.Submitted![0].Partition, r.CommitStartedUtc!.Value, r.CommitEndedUtc!.Value, r.Outcome == "returned",
            r.Outcome == "partition_exception" ? (r.Offsets ?? []).Select(o => o.ErrorCode).FirstOrDefault(code => code != 0) : r.ErrorCode)).ToArray();

    // The largest number of successful calls of one partition that started and ended within one interval of 10 s, both ends included.
    private static int MostSuccessful(IEnumerable<Call> calls)
    {
        Call[] successful = calls.Where(c => c.Successful).ToArray();
        int best = 0, first = 0;
        for (int last = 0; last < successful.Length; last++)
        {
            while (first <= last && successful[last].Ended - successful[first].Started > Interval) first++;
            best = Math.Max(best, last - first + 1);
        }
        return best;
    }

    // The end of the last call of every set of 21 successful calls, for one partition, inside one interval of 10 s.
    private static List<DateTimeOffset> AboveSets(Call[] calls)
    {
        var ends = new List<DateTimeOffset>();
        foreach (IGrouping<int, Call> partition in calls.GroupBy(c => c.Partition))
        {
            Call[] successful = partition.Where(c => c.Successful).ToArray();
            for (int last = CallsOverLimit - 1; last < successful.Length; last++)
                if (successful[last].Ended - successful[last - CallsOverLimit + 1].Started <= Interval) ends.Add(successful[last].Ended);
        }
        return ends;
    }

    // The end of the last call of every set of 21 calls of one partition, failed ones included, in which the member spent at most 10 s outside commit calls. Every call it made in between, for any
    // partition, is time inside commit calls.
    private static List<DateTimeOffset> DemandSets(Call[] calls)
    {
        var ends = new List<DateTimeOffset>();
        foreach (IGrouping<int, int> partition in Enumerable.Range(0, calls.Length).GroupBy(i => calls[i].Partition))
        {
            int[] indexes = partition.ToArray();
            for (int last = CallsOverLimit - 1; last < indexes.Length; last++)
            {
                int from = indexes[last - CallsOverLimit + 1], to = indexes[last];
                long inside = 0;
                for (int i = from; i <= to; i++) inside += calls[i].Duration.Ticks;
                if (calls[to].Ended - calls[from].Started - TimeSpan.FromTicks(inside) <= Interval) ends.Add(calls[to].Ended);
            }
        }
        return ends;
    }

    // The repeat's rate state (ADR-022 Amendment 4, "Commit rate"), and for each member the ends of its sets of that state.
    private static (string State, List<DateTimeOffset>[] Sets) Rate(Call[][] members)
    {
        List<DateTimeOffset>[] above = members.Select(AboveSets).ToArray();
        if (above.Any(sets => sets.Count > 0)) return (AboveLimit, above);
        List<DateTimeOffset>[] demand = members.Select(DemandSets).ToArray();
        return (demand.Any(sets => sets.Count > 0) ? DemandAboveLimit : NotReached, demand);
    }

    private static Dictionary<string, object?> RateValue(Call[][] calls) => new()
    {
        ["state"] = Rate(calls).State,
        ["max_successful_in_10_s"] = calls.SelectMany(member => member.GroupBy(c => c.Partition)).Select(MostSuccessful).DefaultIfEmpty(0).Max()
    };

    private static Dictionary<string, object?> Client(ConsumerMember[] members, Call[][] calls)
    {
        Call[] all = calls.SelectMany(member => member).ToArray();
        long[] durations = all.Select(c => Microseconds(c.Duration)).Order().ToArray();
        int middle = durations.Length / 2;
        long? median = durations.Length == 0 ? null : durations.Length % 2 == 1 ? durations[middle] : (durations[middle - 1] + durations[middle]) / 2;
        return new Dictionary<string, object?>
        {
            ["failed"] = all.Where(c => !c.Successful).GroupBy(c => c.ErrorCode).OrderBy(g => g.Key)
                .Select(g => new Dictionary<string, object?> { ["error_code"] = g.Key, ["count"] = g.Count() }).ToArray(),
            ["duration_microseconds_median"] = median,
            ["duration_microseconds_max"] = durations.Length == 0 ? null : (long?)durations[^1],
            ["throttle_time"] = ThrottleTime(members, calls)
        };
    }

    // ADR-022 Amendment 4, "What the client saw" and "Commit-statistics rows": the largest throttle time above 0; otherwise none recorded when the rows cover the calls, else unavailable. Never 0.
    private static Dictionary<string, object?> ThrottleTime(ConsumerMember[] members, Call[][] calls)
    {
        long largest = members.SelectMany(Statistics).Select(r => r.ThrottleMaxMs ?? 0).DefaultIfEmpty(0).Max();
        if (largest > 0) return new() { ["state"] = "recorded", ["max_ms"] = largest };
        List<DateTimeOffset>[] sets = Rate(calls).Sets;
        bool covered = sets.Any(ends => ends.Count > 0) && members.Zip(sets).All(pair => pair.Second.Count == 0 || Covers(pair.First, pair.Second.Min()));
        return new() { ["state"] = covered ? "none_recorded" : "unavailable", ["max_ms"] = null };
    }

    // True when the member has a report with the coordinator's three values that was built at or after `end`. The report time is in whole seconds, rounded down.
    private static bool Covers(ConsumerMember member, DateTimeOffset end)
    {
        long seconds = ((end - DateTimeOffset.UnixEpoch).Ticks + TimeSpan.TicksPerSecond - 1) / TimeSpan.TicksPerSecond;
        return Statistics(member).Any(r => r.OffsetCommitRequests is not null && r.ThrottleMaxMs is not null && r.ThrottleCount is not null && r.ReportTime >= seconds);
    }

    private static IEnumerable<ConsumerRow> Statistics(ConsumerMember member) => member.Rows.Where(r => r.Kind == "commit_statistics");

    private static Dictionary<string, object?> MemberValue(ConsumerMember member, Call[] calls)
    {
        ConsumerRow[] statistics = Statistics(member).ToArray();
        return new Dictionary<string, object?>
        {
            ["explicit_rows"] = calls.Length,
            ["callback_rows"] = member.Rows.Count(r => r.Kind == "commit" && r.Source == "callback"),
            ["consumer_error_codes"] = member.Rows.Where(r => r.Kind == "consumer_error").Select(r => r.ErrorCode).Distinct().Order().Take(MaximumCodes).ToArray(),
            ["partitions"] = calls.GroupBy(c => c.Partition).OrderBy(g => g.Key).Select(g => new Dictionary<string, object?>
            {
                ["partition"] = g.Key,
                ["calls"] = g.Count(),
                ["successful"] = g.Count(c => c.Successful),
                ["max_successful_in_10_s"] = MostSuccessful(g),
                ["span_microseconds"] = Microseconds(g.Last().Ended - g.First().Started)
            }).ToArray(),
            ["statistics"] = new Dictionary<string, object?>
            {
                ["rows"] = statistics.Length,
                ["last_report_time"] = statistics.Max(r => r.ReportTime),
                ["offset_commit_requests_max"] = statistics.Max(r => r.OffsetCommitRequests)
            }
        };
    }

    // ADR-022 Amendment 4, "Last commit": one entry for each partition that the subject held when it observed the stop and on which it had processed a message.
    private static List<Dictionary<string, object?>> LastCommit(ConsumerJudgementRequest request, ConsumerMember subject)
    {
        ConsumerRow stop = subject.Rows.Single(r => r.Kind == "stop_observed");
        IReadOnlySet<int> held = ConsumerJudgement.Held(subject, stop.RowSequence, ConsumerJudgement.Cooperative(request.Plan));
        bool explicitCommits = request.ConfigurationId == "C1";
        Call[] calls = Calls(subject);
        var entries = new List<Dictionary<string, object?>>();
        foreach (IGrouping<int, ConsumerRow> partition in subject.Rows.Where(r => r.Kind == "processed" && r.RowSequence < stop.RowSequence && held.Contains(r.Partition))
            .GroupBy(r => r.Partition).OrderBy(g => g.Key))
        {
            long highest = partition.Max(r => r.Offset);
            long? committed = subject.Rows.Where(r => r.Kind == "commit" && r.ErrorCode == 0).SelectMany(r => r.Offsets ?? [])
                .Where(o => o.Topic == RunWindow.Topic && o.Partition == partition.Key && o.Offset >= 0 && o.ErrorCode == 0).Max(o => (long?)o.Offset);
            Call[] own = calls.Where(c => c.Partition == partition.Key).ToArray();
            entries.Add(new Dictionary<string, object?>
            {
                ["partition"] = partition.Key,
                ["highest_processed_offset"] = highest,
                ["highest_committed_offset"] = committed,
                ["processed_not_committed"] = partition.Select(r => r.Offset).Distinct().Count(offset => committed is null || offset >= committed),
                ["not_processed_by_subject"] = request.Window.Partitions.Single(p => p.Partition == partition.Key).End - highest - 1,
                ["last_commit_microseconds"] = explicitCommits && own.Length > 0 ? Microseconds(own[^1].Duration) : (long?)null,
                // The commit of the message in progress ends after the stop, so it is not counted.
                ["successful_in_last_10_s"] = explicitCommits ? own.Count(c => c.Successful && c.Started >= stop.Time - Interval && c.Ended <= stop.Time) : (int?)null
            });
        }
        return entries;
    }

    private static long Microseconds(TimeSpan span) => span.Ticks / TimeSpan.TicksPerMicrosecond;
}
