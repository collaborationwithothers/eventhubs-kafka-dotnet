using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Offsets;

namespace Parchwell.Verifier.VerifyRun.Consumer.Judgement;

/// <summary>
/// What C14 adds to a consumer block (plan c14-run 3D.3 and 3D.4; ADR-022 Amendment 2, "Zombie class" and "Fenced ending"): the messages a zombie member consumed, each member's consumer errors,
/// which subject instance was fenced and how long the others took to hold its partitions, and the partitions the witness gave up while the second instance joined.
/// </summary>
internal static class C14Judgement
{
    /// <summary>
    /// The reasons one member's records add to a C14 block. A zombie that processed a message, or another member that consumed one as a zombie, is invalid; so is a fenced receipt that the member may not write,
    /// that disagrees with the member's first fatal consumer-error row, or that precedes a processed or zombie-consumed row (a fenced instance holds no partition afterwards). So is a subject instance of a
    /// fenced configuration that has a fatal consumer-error row and no fenced receipt: "Fenced ending" has it write one as its last action.
    /// </summary>
    internal static IEnumerable<string> MemberReasons(ConsumerMember member, bool fencedConfiguration)
    {
        if (member.Registration!.Role == "zombie" ? member.Rows.Any(r => r.Kind == "processed") : member.Rows.Any(r => r.Kind == "zombie_consumed")) yield return "consumer_zombie_invalid";
        if (FencedReceiptInvalid(member, fencedConfiguration)) yield return "consumer_fenced_receipt_invalid";
    }

    private static bool FencedReceiptInvalid(ConsumerMember member, bool fencedConfiguration)
    {
        ConsumerFencedReceipt? receipt = member.FencedReceipt;
        if (receipt is null) return fencedConfiguration && member.Registration!.Role == "subject" && FirstFatal(member) is not null;
        if (!fencedConfiguration || member.Registration!.Role != "subject") return true;
        ConsumerRow? fatal = FirstFatal(member);
        return fatal is null || fatal.ErrorCode != receipt.ErrorCode || fatal.Time != receipt.FatalUtc ||
            member.Rows.Any(r => r.Kind is "processed" or "zombie_consumed" && r.RowSequence > fatal.RowSequence);
    }

    /// <summary>
    /// A C14 C1 member's ending. Neither ends at a kill intent. The witness ends by its completion receipt; a subject instance by exactly one of its completion receipt and its fenced receipt.
    /// A stop-observed row cannot reach this check: the reader admits that row kind only in a stop scenario's records.
    /// </summary>
    internal static bool EndingValid(ConsumerMember member, bool subject)
    {
        if (member.Rows.Any(r => r.Kind == "kill_intent")) return false;
        return subject ? (member.Completion is null) != (member.FencedReceipt is null) : member.Completion is not null;
    }

    private static ConsumerRow? FirstFatal(ConsumerMember member) =>
        member.Rows.Where(r => r.Kind == "consumer_error" && r.IsFatal).MinBy(r => r.RowSequence);

    /// <summary>
    /// True for a message with no processed row that a zombie consumed (it has a zombie-consumed row at its partition and offset) and whose partition's observed group offset is greater than its offset,
    /// the "Zombie class" of ADR-022 Amendment 2. Without a zombie nothing is in the class.
    /// </summary>
    internal static Func<int, long, bool> ZombieClass(IReadOnlyList<ConsumerMember> members, ConsumerOffsetRead read)
    {
        ConsumerMember? zombie = members.SingleOrDefault(m => m.Registration!.Role == "zombie");
        if (zombie is null) return (_, _) => false;
        HashSet<(int, long)> consumed = zombie.Rows.Where(r => r.Kind == "zombie_consumed").Select(r => (r.Partition, r.Offset)).ToHashSet();
        var observed = new Dictionary<int, long>();
        foreach (ConsumerObservedOffset offset in read.Offsets) observed[offset.Partition] = offset.Offset;
        return (partition, offset) => consumed.Contains((partition, offset)) && observed.TryGetValue(partition, out long group) && group > offset;
    }

    /// <summary>
    /// Adds <c>partition_events</c> and the five C14 keys after counts, in the order the judge's projection expects. In C0 (<paramref name="first"/> and <paramref name="overlap"/> null) <c>zombie</c> is an object and the three
    /// C1 keys are null; in C1 it is the other way round. <paramref name="first"/> is the subject instance in the start snapshot, <paramref name="overlap"/> the other.
    /// </summary>
    internal static void Block(Dictionary<string, object?> block, ConsumerJudgementRequest request, IReadOnlyList<ConsumerMember> members, long zombieMessages, ConsumerMember? first, ConsumerMember? overlap)
    {
        ConsumerMember witness = members.Single(m => m.Registration!.Role == "witness");
        bool cooperative = ConsumerJudgement.Cooperative(request.Plan);
        var errors = new Dictionary<string, object?>(StringComparer.Ordinal);
        if (first is null)
        {
            ConsumerMember subject = members.Single(m => m.Registration!.Role == "subject"), zombie = members.Single(m => m.Registration!.Role == "zombie");
            errors["subject"] = MemberErrors(subject);
            errors["witness"] = MemberErrors(witness);
            errors["zombie"] = MemberErrors(zombie);
            long snapshotRow = request.Snapshot!.Members.Single(s => s.InstanceId == zombie.Registration!.InstanceId).FirstReadLastRowSequence;
            ConsumerRow[] consumed = zombie.Rows.Where(r => r.Kind == "zombie_consumed").ToArray();
            block["partition_events"] = new Dictionary<string, object?> { ["subject"] = ConsumerJudgement.PartitionEvents(subject), ["witness"] = ConsumerJudgement.PartitionEvents(witness), ["zombie"] = ConsumerJudgement.PartitionEvents(zombie) };
            block["zombie"] = new
            {
                HeldAtStart = (long)ConsumerJudgement.Held(zombie, snapshotRow, cooperative).Count,
                Partitions = consumed.Select(r => r.Partition).Distinct().Order().ToArray(),
                ConsumedRows = (long)consumed.Length,
                ConsumedMessages = zombieMessages
            };
            block["member_errors"] = errors;
            block["fenced"] = null;
            block["fence_takeover"] = null;
            block["witness_revoked"] = null;
            return;
        }
        errors["subject"] = MemberErrors(first);
        errors["witness"] = MemberErrors(witness);
        errors["overlap"] = MemberErrors(overlap!);
        block["partition_events"] = new Dictionary<string, object?> { ["subject"] = ConsumerJudgement.PartitionEvents(first), ["witness"] = ConsumerJudgement.PartitionEvents(witness), ["overlap"] = ConsumerJudgement.PartitionEvents(overlap!) };
        block["zombie"] = null;
        block["member_errors"] = errors;
        block["fenced"] = new { First = Fenced(first), Overlap = Fenced(overlap!) };
        block["fence_takeover"] = FenceTakeover(first, overlap!, witness, cooperative);
        // The overlap instance's registration is written on its node before it constructs its consumer (ADR-022 "Registration"), so it starts the window. The window ends before B, the earliest registration
        // of the three members plus the declared window, because no member closes its consumer before it; the witness's own close at its window end is not counted.
        DateTimeOffset start = overlap!.Registration!.RegisteredUtc;
        DateTimeOffset end = new[] { first, overlap, witness }.Select(m => m.Registration!.RegisteredUtc).Min() + TimeSpan.FromTicks(request.Plan.MemberWindowMs!.Value * TimeSpan.TicksPerMillisecond);
        block["witness_revoked"] = ConsumerJudgement.WitnessRevokedIn(witness, start, end, false);
    }

    /// <summary>
    /// The member's holding at <paramref name="time"/>, empty from the time its fenced receipt was written: after that receipt an instance holds no partition (ADR-022 Amendment 2, "Fenced ending"),
    /// whatever its last assignment row says. A member with no fenced receipt holds what its partition-event rows leave it.
    /// </summary>
    private static HashSet<int> HeldBeforeReceipt(ConsumerMember member, DateTimeOffset time, bool cooperative) =>
        member.FencedReceipt is { } receipt && time >= receipt.ReceiptWrittenUtc ? [] : ConsumerJudgement.HeldAt(member, time, cooperative);

    private static object MemberErrors(ConsumerMember member)
    {
        ConsumerRow[] rows = member.Rows.Where(r => r.Kind == "consumer_error").ToArray();
        return new { Rows = (long)rows.Length, FatalRows = (long)rows.Count(r => r.IsFatal), Codes = rows.Select(r => (long)r.ErrorCode).Distinct().Order().ToArray() };
    }

    private static object? Fenced(ConsumerMember member) =>
        member.FencedReceipt is null ? null : new { member.FencedReceipt.ErrorCode, FatalUtc = ConsumerJudgement.Stamp(member.FencedReceipt.FatalUtc) };

    /// <summary>
    /// The signed time in whole microseconds, truncated toward zero, from the first instance's first fatal consumer-error row to the earliest assigned row at or after the overlap instance's registration,
    /// of the witness or the overlap instance, at which the two together hold every partition the first instance held at that fatal row. An instance holds nothing from the time its fenced receipt was written. It is negative when they held those partitions before the fatal
    /// error. The three members must share a node and the first instance must have been fenced, or the time is not available. Hari chose this anchor (decision 7580778876 point 5).
    /// </summary>
    private static object FenceTakeover(ConsumerMember first, ConsumerMember overlap, ConsumerMember witness, bool cooperative)
    {
        if (first.FencedReceipt is null) return Unavailable("not_fenced");
        string node = first.Registration!.NodeName;
        if (overlap.Registration!.NodeName != node || witness.Registration!.NodeName != node) return Unavailable("different_nodes");
        // A fenced receipt is valid only beside a fatal row, so a complete block has one.
        ConsumerRow fatal = FirstFatal(first)!;
        IReadOnlySet<int> held = ConsumerJudgement.Held(first, fatal.RowSequence, cooperative);
        DateTimeOffset joined = overlap.Registration.RegisteredUtc;
        foreach (ConsumerRow row in witness.Rows.Concat(overlap.Rows).Where(r => r.Kind == "partition_event" && r.Event == "assigned" && r.Time >= joined).OrderBy(r => r.Time))
        {
            HashSet<int> together = new(HeldBeforeReceipt(witness, row.Time, cooperative));
            together.UnionWith(HeldBeforeReceipt(overlap, row.Time, cooperative));
            if (held.All(together.Contains)) return new { Microseconds = (long?)((row.Time - fatal.Time).Ticks / 10), UnavailableReason = (string?)null };
        }
        return Unavailable("no_reassignment");
        static object Unavailable(string reason) => new { Microseconds = (long?)null, UnavailableReason = (string?)reason };
    }
}
