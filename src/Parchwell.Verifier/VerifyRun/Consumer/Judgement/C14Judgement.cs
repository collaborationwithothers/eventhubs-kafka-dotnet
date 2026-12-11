using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Judge;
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
    /// that disagrees with the member's first fatal consumer-error row, or that precedes a processed or zombie-consumed row (a fenced instance holds no partition afterwards).
    /// </summary>
    internal static IEnumerable<string> MemberReasons(ConsumerMember member, bool fencedConfiguration)
    {
        if (member.Registration!.Role == "zombie" ? member.Rows.Any(r => r.Kind == "processed") : member.Rows.Any(r => r.Kind == "zombie_consumed")) yield return "consumer_zombie_invalid";
        if (FencedReceiptInvalid(member, fencedConfiguration)) yield return "consumer_fenced_receipt_invalid";
    }

    private static bool FencedReceiptInvalid(ConsumerMember member, bool fencedConfiguration)
    {
        ConsumerFencedReceipt? receipt = member.FencedReceipt;
        if (receipt is null) return false;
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
    /// Adds the five C14 keys after counts, in the order the judge's projection expects. In C0 (<paramref name="first"/> and <paramref name="overlap"/> null) <c>zombie</c> is an object and the three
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

    private static object MemberErrors(ConsumerMember member)
    {
        ConsumerRow[] rows = member.Rows.Where(r => r.Kind == "consumer_error").ToArray();
        return new { Rows = (long)rows.Length, FatalRows = (long)rows.Count(r => r.IsFatal), Codes = rows.Select(r => (long)r.ErrorCode).Distinct().Order().ToArray() };
    }

    private static object? Fenced(ConsumerMember member) =>
        member.FencedReceipt is null ? null : new { member.FencedReceipt.ErrorCode, FatalUtc = ConsumerJudgement.Stamp(member.FencedReceipt.FatalUtc) };

    /// <summary>
    /// The signed time in whole microseconds, truncated toward zero, from the first instance's first fatal consumer-error row to the earliest assigned row at or after the overlap instance's registration,
    /// of the witness or the overlap instance, at which the two together hold every partition the first instance held at that fatal row. It is negative when they held those partitions before the fatal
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
            HashSet<int> together = new(ConsumerJudgement.HeldAt(witness, row.Time, cooperative));
            together.UnionWith(ConsumerJudgement.HeldAt(overlap, row.Time, cooperative));
            if (held.All(together.Contains)) return new { Microseconds = (long?)((row.Time - fatal.Time).Ticks / 10), UnavailableReason = (string?)null };
        }
        return Unavailable("no_reassignment");
        static object Unavailable(string reason) => new { Microseconds = (long?)null, UnavailableReason = (string?)reason };
    }

    /// <summary>
    /// The five keys of C14 (plan c14-run 3D.3). A block is C0 when <c>zombie</c> is an object, and then <c>fenced</c>, <c>fence_takeover</c> and <c>witness_revoked</c> are null and <c>member_errors</c> names the
    /// subject, the witness and the zombie; otherwise it is C1, <c>zombie</c> is null, those three keys are objects and <c>member_errors</c> names the subject, the witness and the overlap instance.
    /// </summary>
    internal static bool ValidKeys(JsonElement e, string[] names, string? configurationId = null)
    {
        // The five keys follow each other in the order of `names`, whatever else the block holds between them (R4-5).
        if (!e.EnumerateObject().Select(property => property.Name).Where(names.Contains).SequenceEqual(names)) return false;
        JsonElement zombie = e.GetProperty("zombie"), errors = e.GetProperty("member_errors"), fenced = e.GetProperty("fenced"), takeover = e.GetProperty("fence_takeover"), revoked = e.GetProperty("witness_revoked");
        bool zombieBlock = zombie.ValueKind != JsonValueKind.Null;
        // A block has the shape of its run's configuration: the zombie shape in C0, the other in C1.
        if (configurationId is not null && zombieBlock != (configurationId == "C0")) return false;
        if (!ConsumerEvidenceRules.HasExactly(errors, ["subject", "witness", zombieBlock ? "zombie" : "overlap"]) || !errors.EnumerateObject().All(member => ValidMemberErrors(member.Value))) return false;
        if (zombieBlock)
        {
            if (!ConsumerEvidenceRules.HasExactly(zombie, ["held_at_start", "partitions", "consumed_rows", "consumed_messages"]) || !ConsumerEvidenceRules.NonnegativeCount(zombie.GetProperty("held_at_start")) ||
                !ConsumerEvidenceRules.TryReadPartitions(zombie.GetProperty("partitions"), out _) || !ConsumerEvidenceRules.NonnegativeCount(zombie.GetProperty("consumed_rows")) || !ConsumerEvidenceRules.NonnegativeCount(zombie.GetProperty("consumed_messages"))) return false;
            return fenced.ValueKind == JsonValueKind.Null && takeover.ValueKind == JsonValueKind.Null && revoked.ValueKind == JsonValueKind.Null;
        }
        if (!ConsumerEvidenceRules.HasExactly(fenced, ["first", "overlap"]) || !ValidFencedInstance(fenced.GetProperty("first")) || !ValidFencedInstance(fenced.GetProperty("overlap"))) return false;
        if (!ConsumerEvidenceRules.HasExactly(takeover, ["microseconds", "unavailable_reason"])) return false;
        JsonElement microseconds = takeover.GetProperty("microseconds"), reason = takeover.GetProperty("unavailable_reason");
        if ((microseconds.ValueKind != JsonValueKind.Null) == (reason.ValueKind != JsonValueKind.Null)) return false;
        if (microseconds.ValueKind != JsonValueKind.Null ? microseconds.ValueKind != JsonValueKind.Number || !microseconds.TryGetInt64(out _) :
            reason.ValueKind != JsonValueKind.String || reason.GetString() is not ("not_fenced" or "different_nodes" or "no_reassignment")) return false;
        // The time is unavailable as "not_fenced" exactly when the first instance has no fenced receipt.
        if ((fenced.GetProperty("first").ValueKind == JsonValueKind.Null) != (reason.ValueKind == JsonValueKind.String && reason.GetString() == "not_fenced")) return false;
        return ConsumerEvidenceRules.ValidRevokedCounts(revoked);
    }

    private static bool ValidMemberErrors(JsonElement e)
    {
        if (!ConsumerEvidenceRules.HasExactly(e, ["rows", "fatal_rows", "codes"]) || !ConsumerEvidenceRules.NonnegativeCount(e.GetProperty("rows")) || !ConsumerEvidenceRules.NonnegativeCount(e.GetProperty("fatal_rows"))) return false;
        JsonElement codes = e.GetProperty("codes");
        if (codes.ValueKind != JsonValueKind.Array) return false;
        long? previous = null;
        foreach (JsonElement code in codes.EnumerateArray())
        {
            if (code.ValueKind != JsonValueKind.Number || !code.TryGetInt64(out long value) || previous.HasValue && value <= previous) return false;
            previous = value;
        }
        return true;
    }

    private static bool ValidFencedInstance(JsonElement e) =>
        e.ValueKind == JsonValueKind.Null || ConsumerEvidenceRules.HasExactly(e, ["error_code", "fatal_utc"]) && e.GetProperty("error_code").ValueKind == JsonValueKind.Number &&
        e.GetProperty("error_code").TryGetInt64(out _) && e.GetProperty("fatal_utc").ValueKind == JsonValueKind.String && ConsumerEvidenceRules.NullOrTimestamp(e.GetProperty("fatal_utc"));
}
