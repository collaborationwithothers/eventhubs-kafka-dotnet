using System.Buffers;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Parchwell.Verifier.Judge;

/// <summary>The four consumer outcome counts of one repeat or, summed, of one phase.</summary>
internal sealed record ConsumerCounts(long ProcessedOnce, long ProcessedAgain, long ProcessedAgainExtraRows, long CommittedNeverProcessed);

/// <summary>
/// One repeat's judged consumer evidence: the typed fields the phase result needs and the
/// candidate JSON of docs/operations/verifier-contract.md "C5 phase, blob and receipt contract".
/// </summary>
internal sealed record ConsumerProjection(string Status, IReadOnlyList<string> Reasons, ConsumerCounts? Counts, JsonElement Json);

/// <summary>The phase-level consumer object and the root status and reasons it feeds.</summary>
internal sealed record ConsumerPhaseResult(string Status, IReadOnlyList<string> Reasons, ConsumerCounts? Counts,
    string RootStatus, IReadOnlyList<string> RootReasons);

/// <summary>
/// Reads the <c>consumer</c> block that <c>consumer-verify</c> writes into a result, and the
/// projection of it that a candidate carries. The result codec keeps the block as unchecked JSON.
/// </summary>
internal static partial class ConsumerEvidenceRules
{
    internal const string CountsUnavailableReason = "j10_consumer_counts_unavailable";
    internal const string ProducerSideReason = "producer_side_not_complete_valid";

    private static readonly string[] ReasonNames =
    [
        ProducerSideReason, "consumer_registration_invalid", "consumer_record_invalid", "consumer_start_assignment_invalid",
        "consumer_processed_outside_window", "consumer_processed_unjoined", "consumer_stop_invalid",
        "consumer_configuration_mismatch", "consumer_commit_record_disagreement", "consumer_record_unavailable",
        "consumer_commit_evidence_unavailable", "consumer_completion_deadline", "consumer_commit_frontier_short",
        "consumer_slow_message_invalid", "consumer_stop_receipt_missing", "consumer_stop_before_processing", "consumer_successor_invalid"
    ];

    private static readonly string[] ProjectedNames = ["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "membership", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", "witness_rebalance", "successor_same_partitions", "subject_commit_coverage"];

    private static readonly string[] MembershipNames =
    [
        "slow_partition", "slow_offset", "slow_processed_rows", "subject_lost_rows", "subject_revoked_rows", "witness_assigned_rows",
        "witness_assigned_slow_partition_during_slow", "witness_takeover_microseconds", "subject_commit_entries_after_lost"
    ];

    /// <summary>The three keys of C04, projected after those of <c>ProjectedNames</c>.</summary>
    private static readonly string[] RebalanceNames = ["member_consumer_errors", "rebalance_events", "restart_rebalance"];

    /// <summary>The two keys of C02, projected after those of <c>RebalanceNames</c>: the members' steady-run counts before the stop and what the witness's commits returned until its takeover.</summary>
    private static readonly string[] HeartbeatNames = ["steady_run", "witness_rejoin"];

    /// <summary>
    /// The four keys of C07, projected after those of <c>HeartbeatNames</c>: whether the second subject instance held a partition before the first stopped, how many partitions the witness held at the
    /// start line, the partitions it gave up in the join window and the leave window, and the longest time it processed nothing in each.
    /// </summary>
    private static readonly string[] OverlapNames = ["overlap_assigned_before_stop", "witness_held_at_start", "witness_revoked", "witness_gap"];

    /// <summary>The four counts of one <c>witness_revoked</c> window.</summary>
    private static readonly string[] RevokedCountNames = ["revoked_rows", "revoked_partitions", "lost_rows", "lost_partitions"];

    /// <summary>
    /// The one reason a C07 block adds to <c>ReasonNames</c>: the workflow did not confirm that the first subject instance still ran when it started the second. It is kept here, not in that array,
    /// so that the bytes before <c>RebalanceNames</c>, which the typed mutation cohorts of this file pin by coordinates and identities, do not change (plan c07-run 3D.4 and 3D.6 M3).
    /// </summary>
    private static readonly string[] OverlapReasonNames = ["consumer_overlap_unconfirmed"];

    /// <summary>
    /// The five keys of C14, projected after those of <c>OverlapNames</c>: the zombie's consumption (C0), each member's consumer errors, which subject instance was fenced, the signed time from the fatal error to
    /// the others holding the fenced instance's partitions, and the partitions the witness gave up while the second instance joined (C1). A key that does not apply to the configuration is null (plan c14-run 3D.3).
    /// Both C14 name lists are properties, not static fields: a static field's mutants run in isolation, about 180 s each (docs/operations/verifier-c5-sizing.md, run 47959645275), which would fill a shard of the sizing target. This is an implementer's choice under plan c14-run 3D.6 M1.
    /// </summary>
    private static string[] C14Names => ["zombie", "member_errors", "fenced", "fence_takeover", "witness_revoked"];

    /// <summary>
    /// The two reasons a C14 block adds to <c>ReasonNames</c>, kept here for the reason <c>OverlapReasonNames</c> gives: a fenced receipt that its member may not write or that disagrees with the member's
    /// record, and a zombie that processed a message or another member that consumed one as a zombie (plan c14-run 3D.4).
    /// </summary>
    private static string[] C14ReasonNames => ["consumer_fenced_receipt_invalid", "consumer_zombie_invalid"];

    /// <summary>
    /// The one key of K02, projected after the C14 or overlap group: each member's CPU limit values, CPU throttling, processing, steady-run partition events and consumer errors, and consumer group statistics (plan k02-run of issue 922, 3D.3).
    /// It is a property for the reason <c>C14Names</c> gives, and sits after <c>C14ReasonNames</c> so that the bytes before it, which the typed mutation cohorts of this file pin, do not change.
    /// </summary>
    private static string[] K02Names => ["k02"];

    /// <summary>
    /// The one key of K03, projected after <c>k02</c>: each member's registration values, ending, processed rows, consumer errors, and memory readings with the memory outside the garbage collector heap (plan k03-run of issue 946, 3D.3).
    /// It is a property for the reason <c>C14Names</c> gives, and is declared after <c>K02Names</c> so that every byte before it, which the typed mutation cohorts of this file pin, does not change.
    /// </summary>
    private static string[] K03Names => ["k03"];

    /// <summary>
    /// The one key of K04, projected after <c>k03</c>: each member's resolver values, pauses, consumer errors, connections and DNS query counts (plan k04-run of issue 1023, 3C.4).
    /// It is a property for the reason <c>C14Names</c> gives, and is declared after <c>K03Names</c> so that every byte before it, which the typed mutation cohorts of this file pin, does not change.
    /// </summary>
    private static string[] K04Names => ["k04"];

    /// <summary>
    /// The one key of C09, projected after <c>k04</c>: the commit rate, what the client saw, each member's commit rows and the subject's last commit (plan c09-run of issue 1066, 3C.3).
    /// It is a property for the reason <c>C14Names</c> gives, and is declared after <c>K04Names</c> so that every byte before it, which the typed mutation cohorts of this file pin, does not change.
    /// </summary>
    private static string[] C09Names => ["c09"];

    /// <summary>The four reasons only a C09 block may hold (ADR-022 Amendment 4), kept here for the reason <c>OverlapReasonNames</c> gives.</summary>
    private static string[] C09ReasonNames => ["consumer_explicit_commit_record_invalid", "consumer_commit_unresolved_at_stop", "consumer_commit_rate_not_reached", "consumer_last_commit_unavailable"];

    /// <summary>True for the scenario whose complete blocks, and some incomplete C1 blocks, also carry <c>c09</c> after every other key: C09.</summary>
    internal static bool CarriesC09(string? scenarioId) => scenarioId == "C09";

    /// <summary>
    /// True when an incomplete C09 block must hold <c>c09</c>: a C1 block whose reason is a short commit frontier, the completion deadline or a commit rate not reached. A candidate's projection is
    /// checked without its configuration, so there the rate reason, which only C1 has, requires the key, and for the other two reasons a key that is present is checked.
    /// </summary>
    private static bool DiagnosticC09(JsonElement e, string status, string? configurationId)
    {
        if (status != "incomplete" || !e.TryGetProperty("reasons", out JsonElement reasons) || !TryReadReasons(reasons, out string[]? values) || values!.Length != 1) return false;
        if (values[0] is not ("consumer_commit_frontier_short" or "consumer_completion_deadline" or "consumer_commit_rate_not_reached")) return false;
        return configurationId == "C1" || configurationId is null && (values[0] == "consumer_commit_rate_not_reached" || e.TryGetProperty("c09", out _));
    }

    /// <summary>
    /// The <c>c09</c> key (plan c09-run of issue 1066, 3C.3 and 3C.4), closed at every level. <c>rate</c> and <c>client</c> are objects in C1 and null in C0. An incomplete block that holds the key is
    /// a C1 block. A complete C1 block reached its rate and has a last commit.
    /// </summary>
    private static bool ValidC09Key(JsonElement e, bool complete, string? configurationId)
    {
        if (!HasExactly(e, ["rate", "client", "members", "last_commit"])) return false;
        JsonElement rate = e.GetProperty("rate"), client = e.GetProperty("client"), members = e.GetProperty("members"), lastCommit = e.GetProperty("last_commit");
        bool explicitCommits = rate.ValueKind != JsonValueKind.Null;
        if (explicitCommits != (client.ValueKind != JsonValueKind.Null)) return false;
        if (configurationId == "C0" && explicitCommits || (configurationId == "C1" || !complete) && !explicitCommits) return false;
        if (!HasExactly(members, ["subject", "witness"])) return false;
        long largest = 0;
        foreach (string member in new[] { "subject", "witness" })
            if (!ValidC09Member(members.GetProperty(member), ref largest)) return false;
        if (!ValidC09LastCommit(lastCommit)) return false;
        if (!explicitCommits) return true;
        if (!HasExactly(rate, ["state", "max_successful_in_10_s"]) || rate.GetProperty("state").ValueKind != JsonValueKind.String) return false;
        string? state = rate.GetProperty("state").GetString();
        if (state is not ("above_limit" or "demand_above_limit" or "not_reached")) return false;
        JsonElement maximum = rate.GetProperty("max_successful_in_10_s");
        if (!NonnegativeCount(maximum) || maximum.GetInt64() != largest) return false;
        if (complete && (state == "not_reached" || lastCommit.GetArrayLength() == 0)) return false;
        return ValidC09Client(client);
    }

    private static bool ValidC09Client(JsonElement e)
    {
        if (!HasExactly(e, ["failed", "duration_microseconds_median", "duration_microseconds_max", "throttle_time"])) return false;
        if (!NullOrNonnegativeCount(e.GetProperty("duration_microseconds_median")) || !NullOrNonnegativeCount(e.GetProperty("duration_microseconds_max"))) return false;
        JsonElement failed = e.GetProperty("failed"), throttle = e.GetProperty("throttle_time");
        if (failed.ValueKind != JsonValueKind.Array) return false;
        long? previous = null;
        foreach (JsonElement entry in failed.EnumerateArray())
        {
            if (!HasExactly(entry, ["error_code", "count"]) || !NonnegativeCount(entry.GetProperty("count"))) return false;
            JsonElement code = entry.GetProperty("error_code");
            if (code.ValueKind != JsonValueKind.Number || !code.TryGetInt64(out long value) || previous.HasValue && value <= previous) return false;
            previous = value;
        }
        if (!HasExactly(throttle, ["state", "max_ms"]) || throttle.GetProperty("state").ValueKind != JsonValueKind.String) return false;
        string? state = throttle.GetProperty("state").GetString();
        if (state is not ("recorded" or "none_recorded" or "unavailable")) return false;
        JsonElement max = throttle.GetProperty("max_ms");
        return state == "recorded" ? NonnegativeCount(max) && max.GetInt64() > 0 : max.ValueKind == JsonValueKind.Null;
    }

    /// <summary>One member of <c>c09</c>. <paramref name="largest"/> becomes the largest <c>max_successful_in_10_s</c> of the partitions read so far.</summary>
    private static bool ValidC09Member(JsonElement e, ref long largest)
    {
        if (!HasExactly(e, ["explicit_rows", "callback_rows", "consumer_error_codes", "partitions", "statistics"])) return false;
        if (!NonnegativeCount(e.GetProperty("explicit_rows")) || !NonnegativeCount(e.GetProperty("callback_rows"))) return false;
        JsonElement codes = e.GetProperty("consumer_error_codes"), partitions = e.GetProperty("partitions"), statistics = e.GetProperty("statistics");
        if (!SortedUniqueIntegers(codes) || codes.GetArrayLength() > 64 || partitions.ValueKind != JsonValueKind.Array) return false;
        long previous = -1;
        foreach (JsonElement entry in partitions.EnumerateArray())
        {
            string[] names = ["partition", "calls", "successful", "max_successful_in_10_s", "span_microseconds"];
            if (!HasExactly(entry, names) || names.Any(name => !NonnegativeCount(entry.GetProperty(name)))) return false;
            long partition = entry.GetProperty("partition").GetInt64();
            if (partition <= previous || entry.GetProperty("successful").GetInt64() > entry.GetProperty("calls").GetInt64()) return false;
            previous = partition;
            largest = Math.Max(largest, entry.GetProperty("max_successful_in_10_s").GetInt64());
        }
        return HasExactly(statistics, ["rows", "last_report_time", "offset_commit_requests_max"]) && NonnegativeCount(statistics.GetProperty("rows")) &&
            NullOrNonnegativeCount(statistics.GetProperty("last_report_time")) && NullOrNonnegativeCount(statistics.GetProperty("offset_commit_requests_max"));
    }

    private static bool ValidC09LastCommit(JsonElement e)
    {
        if (e.ValueKind != JsonValueKind.Array) return false;
        string[] counts = ["partition", "highest_processed_offset", "processed_not_committed", "not_processed_by_subject"];
        string[] optional = ["highest_committed_offset", "last_commit_microseconds", "successful_in_last_10_s"];
        long previous = -1;
        foreach (JsonElement entry in e.EnumerateArray())
        {
            if (!HasExactly(entry, [.. counts, .. optional]) || counts.Any(name => !NonnegativeCount(entry.GetProperty(name))) ||
                optional.Any(name => !NullOrNonnegativeCount(entry.GetProperty(name)))) return false;
            long partition = entry.GetProperty("partition").GetInt64();
            if (partition <= previous) return false;
            previous = partition;
        }
        return true;
    }

    /// <summary>True for the scenario whose complete blocks also carry <c>k04</c> after every other key: K04.</summary>
    internal static bool CarriesK04(string? scenarioId) => scenarioId == "K04";

    /// <summary>True for the scenario whose complete blocks also carry <c>k03</c> after every other key: K03.</summary>
    internal static bool CarriesK03(string? scenarioId) => scenarioId == "K03";

    /// <summary>True for the scenario whose complete blocks also carry <c>k02</c> after every other key: K02.</summary>
    internal static bool CarriesK02(string? scenarioId) => scenarioId == "K02";

    /// <summary>True for the scenario whose complete blocks also carry the five <c>C14Names</c> keys after the C07 keys: C14.</summary>
    internal static bool CarriesC14(string? scenarioId) => scenarioId == "C14";

    /// <summary>True for the scenario whose complete blocks also carry the four <c>OverlapNames</c> keys after the C02 keys, and whose invalid blocks the workflow can mark <c>consumer_overlap_unconfirmed</c>: C07. J3 accepts that reason for any scenario's invalid block.</summary>
    internal static bool CarriesOverlap(string? scenarioId) => scenarioId == "C07";

    /// <summary>True for the scenario whose complete blocks also carry <c>steady_run</c> and <c>witness_rejoin</c> after the stop keys: C02.</summary>
    internal static bool CarriesHeartbeat(string? scenarioId) => scenarioId == "C02";

    /// <summary>True for a scenario whose consumer blocks carry the <c>membership</c> object of C03.</summary>
    internal static bool CarriesMembership(string? scenarioId) => scenarioId == "C03";

    /// <summary>True for a scenario whose complete blocks carry <c>reassignment</c> and the four stop keys, though it has no kill count: C18, C06, C02, C07 and C09.</summary>
    internal static bool CarriesStop(string? scenarioId) => scenarioId is "C18" or "C06" or "C02" or "C07" or "C09";

    /// <summary>True for the scenario whose subject is replaced by a successor: its stop blocks have three members and carry <c>witness_rebalance</c> and <c>successor_same_partitions</c>. C07 also has three members and no such keys.</summary>
    internal static bool CarriesSuccessor(string? scenarioId) => scenarioId == "C06";

    /// <summary>
    /// True for the scenario whose complete blocks carry <c>member_consumer_errors</c> and <c>rebalance_events</c>, and, with a kill count, <c>restart_rebalance</c>, in place of <c>reassignment</c>: C04.
    /// </summary>
    internal static bool CarriesRebalance(string? scenarioId) => scenarioId == "C04";

    /// <summary>True for a scenario whose complete kill blocks carry <c>subject_commit_coverage</c>.</summary>
    internal static bool CarriesCommitCoverage(string? scenarioId) => scenarioId == "C10";

    [GeneratedRegex(@"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{7}Z$")]
    private static partial Regex TimestampRegex();

    /// <summary>The group ID of one consumer pair repeat.</summary>
    internal static string GroupId(string runId, string phase, int repeat) => $"{runId}-{phase.ToLowerInvariant()}-r{repeat}-consumers";

    /// <summary>Checks a full result block and builds its candidate projection. <paramref name="configurationId"/>, when given, must match the shape of a C14 block (plan c14-run 3D.3).</summary>
    internal static ConsumerProjection? ReadBlock(JsonElement block, string groupId, string? scenarioId, string? configurationId = null) => Read(block, groupId, scenarioId, fullBlock: true, configurationId);

    /// <summary>Checks a candidate's per-repeat projection.</summary>
    internal static ConsumerProjection? ReadProjection(JsonElement projection, string groupId, string? scenarioId) => Read(projection, groupId, scenarioId, fullBlock: false);

    /// <summary>Checks the counts object of 3.3 rule 5.</summary>
    internal static ConsumerCounts? ReadCounts(JsonElement counts)
    {
        if (!HasExactly(counts, ["processed_once", "processed_again", "processed_again_extra_rows", "committed_never_processed"])) return null;
        long[] values = new long[4];
        string[] names = ["processed_once", "processed_again", "processed_again_extra_rows", "committed_never_processed"];
        for (int index = 0; index < names.Length; index++)
        {
            JsonElement value = counts.GetProperty(names[index]);
            if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt64(out values[index]) || values[index] < 0) return null;
        }
        return values[2] >= values[1] ? new(values[0], values[1], values[2], values[3]) : null;
    }

    private static ConsumerProjection? Read(JsonElement e, string groupId, string? scenarioId, bool fullBlock, string? configurationId = null)
    {
        if (e.ValueKind != JsonValueKind.Object || !e.TryGetProperty("status", out JsonElement statusElement) ||
            statusElement.ValueKind != JsonValueKind.String) return null;
        string status = statusElement.GetString()!;
        if (status is not ("complete_valid" or "invalid" or "incomplete")) return null;
        if (!e.TryGetProperty("kill_count", out JsonElement kill)) return null;
        bool hasKill = kill.ValueKind != JsonValueKind.Null;
        if (hasKill && (kill.ValueKind != JsonValueKind.Number || !kill.TryGetInt64(out long killCount) || killCount is < 1 or > 1_000_000)) return null;
        bool complete = status == "complete_valid";
        var expected = new List<string> { "status", "reasons", "group_id", "kill_count", "offset_read" };
        if (fullBlock) expected.AddRange(["schema_version", "members", "partitions", "diagnostics"]);
        if (complete) expected.Add("counts");
        if (complete && CarriesMembership(scenarioId)) expected.Add("membership");
        if (complete && (hasKill && !CarriesRebalance(scenarioId) || CarriesStop(scenarioId))) expected.Add("reassignment");
        if (complete && CarriesStop(scenarioId)) expected.AddRange(["shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop"]);
        if (complete && CarriesSuccessor(scenarioId)) expected.AddRange(["witness_rebalance", "successor_same_partitions"]);
        if (complete && hasKill && CarriesCommitCoverage(scenarioId)) expected.Add("subject_commit_coverage");
        if (complete && CarriesRebalance(scenarioId)) expected.AddRange(hasKill ? ["member_consumer_errors", "rebalance_events", "restart_rebalance"] : ["member_consumer_errors", "rebalance_events"]);
        if (complete && CarriesHeartbeat(scenarioId)) expected.AddRange(HeartbeatNames);
        if (complete && CarriesOverlap(scenarioId)) expected.AddRange(OverlapNames);
        if (complete && CarriesC14(scenarioId)) expected.AddRange(C14Names.Prepend("partition_events"));
        if (complete && CarriesK02(scenarioId)) expected.AddRange(K02Names);
        if (complete && CarriesK03(scenarioId)) expected.AddRange(K03Names);
        if (complete && CarriesK04(scenarioId)) expected.AddRange(K04Names);
        if (CarriesC09(scenarioId) && (complete || DiagnosticC09(e, status, configurationId))) expected.AddRange(C09Names);
        if (!HasExactly(e, expected.ToArray())) return null;
        if (fullBlock)
        {
            JsonElement schema = e.GetProperty("schema_version");
            if (schema.ValueKind != JsonValueKind.Number || !schema.TryGetInt32(out int version) || version != 1) return null;
            foreach (string array in new[] { "members", "partitions", "diagnostics" })
                if (e.GetProperty(array).ValueKind != JsonValueKind.Array) return null;
        }
        JsonElement reasonsElement = e.GetProperty("reasons");
        if (!TryReadReasons(reasonsElement, out string[]? reasons) || (reasons!.Length == 0) != complete) return null;
        if (reasons.Any(reason => !ReasonNames.Contains(reason, StringComparer.Ordinal) && !OverlapReasonNames.Contains(reason, StringComparer.Ordinal) && !C14ReasonNames.Contains(reason, StringComparer.Ordinal) &&
            !(CarriesC09(scenarioId) && C09ReasonNames.Contains(reason, StringComparer.Ordinal)))) return null;
        JsonElement group = e.GetProperty("group_id");
        if (group.ValueKind != JsonValueKind.String || group.GetString() != groupId) return null;
        ConsumerCounts? counts = null;
        if (complete)
        {
            counts = ReadCounts(e.GetProperty("counts"));
            if (counts is null) return null;
            if (CarriesMembership(scenarioId) && !ValidMembership(e.GetProperty("membership"))) return null;
            if ((hasKill && !CarriesRebalance(scenarioId) || CarriesStop(scenarioId)) && !ValidReassignment(e.GetProperty("reassignment"), CarriesSuccessor(scenarioId))) return null;
            if (CarriesStop(scenarioId) && !ValidStopKeys(e, CarriesSuccessor(scenarioId) || CarriesOverlap(scenarioId))) return null;
            if (CarriesSuccessor(scenarioId) && !ValidSuccessorKeys(e)) return null;
            if (hasKill && CarriesCommitCoverage(scenarioId) && !ValidCommitCoverage(e.GetProperty("subject_commit_coverage"))) return null;
            if (CarriesRebalance(scenarioId) && !ValidRebalanceKeys(e, hasKill)) return null;
            if (CarriesHeartbeat(scenarioId) && !ValidHeartbeatKeys(e)) return null;
            if (CarriesOverlap(scenarioId) && !ValidOverlapKeys(e)) return null;
            if (CarriesC14(scenarioId) && !ValidC14Keys(e, configurationId)) return null;
            if (CarriesK02(scenarioId) && !ValidK02Key(e.GetProperty("k02"))) return null;
            if (CarriesK03(scenarioId) && !ValidK03Key(e.GetProperty("k03"))) return null;
            if (CarriesK04(scenarioId) && !ValidK04Key(e.GetProperty("k04"))) return null;
        }
        if (CarriesC09(scenarioId) && e.TryGetProperty("c09", out JsonElement c09) && !ValidC09Key(c09, complete, configurationId)) return null;
        if (!ValidOffsetRead(e.GetProperty("offset_read"))) return null;
        return new(status, reasons, counts, Project(e, CarriesC14(scenarioId)));
    }

    private static bool TryReadReasons(JsonElement element, out string[]? reasons)
    {
        reasons = null;
        if (element.ValueKind != JsonValueKind.Array) return false;
        var values = new List<string>();
        foreach (JsonElement item in element.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.String) return false;
            values.Add(item.GetString()!);
        }
        for (int index = 1; index < values.Count; index++)
            if (string.CompareOrdinal(values[index - 1], values[index]) >= 0) return false;
        reasons = values.ToArray();
        return true;
    }

    private static bool ValidMembership(JsonElement e)
    {
        if (e.ValueKind != JsonValueKind.Object || !e.EnumerateObject().Select(property => property.Name).SequenceEqual(MembershipNames)) return false;
        foreach (string name in MembershipNames.Where(name => name != "witness_assigned_slow_partition_during_slow" && name != "witness_takeover_microseconds"))
        {
            JsonElement value = e.GetProperty(name);
            if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt64(out long number) || number < 0) return false;
        }
        if (e.GetProperty("slow_processed_rows").GetInt64() < 1) return false;
        if (e.GetProperty("witness_assigned_slow_partition_during_slow").ValueKind is not (JsonValueKind.True or JsonValueKind.False)) return false;
        JsonElement takeover = e.GetProperty("witness_takeover_microseconds");
        return takeover.ValueKind == JsonValueKind.Null || takeover.ValueKind == JsonValueKind.Number && takeover.TryGetInt64(out long microseconds) && microseconds >= 0;
    }

    private static bool ValidReassignment(JsonElement e, bool withMember = false)
    {
        if (!HasExactly(e, withMember ? ["microseconds", "unavailable_reason", "member"] : ["microseconds", "unavailable_reason"])) return false;
        JsonElement microseconds = e.GetProperty("microseconds"), reason = e.GetProperty("unavailable_reason");
        bool hasMicroseconds = microseconds.ValueKind != JsonValueKind.Null, hasReason = reason.ValueKind != JsonValueKind.Null;
        if (hasMicroseconds == hasReason) return false;
        if (withMember)
        {
            // The member that took the partitions is named exactly when the time is available.
            JsonElement member = e.GetProperty("member");
            if (hasMicroseconds != (member.ValueKind != JsonValueKind.Null)) return false;
            if (hasMicroseconds && (member.ValueKind != JsonValueKind.String || member.GetString() is not ("witness" or "successor"))) return false;
        }
        if (hasMicroseconds) return microseconds.ValueKind == JsonValueKind.Number && microseconds.TryGetInt64(out long value) && value >= 0;
        return reason.ValueKind == JsonValueKind.String && reason.GetString() is "different_nodes" or "no_reassignment";
    }

    private static bool ValidStopKeys(JsonElement e, bool withSuccessor = false)
    {
        string[] members = withSuccessor ? ["subject", "successor", "witness"] : ["subject", "witness"];
        JsonElement margin = e.GetProperty("shutdown_margin");
        if (!HasExactly(margin, ["shutdown_outcome", "receipt_microseconds", "process_end_microseconds"])) return false;
        JsonElement outcome = margin.GetProperty("shutdown_outcome"), receipt = margin.GetProperty("receipt_microseconds"), end = margin.GetProperty("process_end_microseconds");
        if (outcome.ValueKind != JsonValueKind.String || outcome.GetString() is not ("ok" or "failed" or "timed_out")) return false;
        if (receipt.ValueKind != JsonValueKind.Number || !receipt.TryGetInt64(out long receiptValue) || receiptValue < 0) return false;
        if (end.ValueKind != JsonValueKind.Null && (end.ValueKind != JsonValueKind.Number || !end.TryGetInt64(out _))) return false;
        JsonElement errors = e.GetProperty("consumer_errors");
        if (!HasExactly(errors, members) || members.Any(member => !NonnegativeCount(errors.GetProperty(member)))) return false;
        JsonElement events = e.GetProperty("partition_events");
        if (!HasExactly(events, members)) return false;
        foreach (string member in members)
        {
            JsonElement counts = events.GetProperty(member);
            if (!HasExactly(counts, ["assigned", "revoked", "lost"]) || !NonnegativeCount(counts.GetProperty("assigned")) ||
                !NonnegativeCount(counts.GetProperty("revoked")) || !NonnegativeCount(counts.GetProperty("lost"))) return false;
        }
        return NonnegativeCount(e.GetProperty("subject_commit_entries_after_stop"));
    }

    /// <summary>The two keys of a stop item with a successor: the witness's partition events in its interval, and whether the successor took the first instance's partitions.</summary>
    private static bool ValidSuccessorKeys(JsonElement e)
    {
        JsonElement rebalance = e.GetProperty("witness_rebalance");
        if (!HasExactly(rebalance, ["assigned", "revoked", "lost", "observed_microseconds"]) || !NonnegativeCount(rebalance.GetProperty("assigned")) ||
            !NonnegativeCount(rebalance.GetProperty("revoked")) || !NonnegativeCount(rebalance.GetProperty("lost")) ||
            !NonnegativeCount(rebalance.GetProperty("observed_microseconds"))) return false;
        return e.GetProperty("successor_same_partitions").ValueKind is JsonValueKind.True or JsonValueKind.False or JsonValueKind.Null;
    }

    /// <summary>
    /// The three keys of C04: <c>member_consumer_errors</c> and <c>rebalance_events</c> keyed by the witness and subject instances 1 to S, and, with a kill count,
    /// <c>restart_rebalance</c> with one entry for each of instances 2 to S in order.
    /// </summary>
    private static bool ValidRebalanceKeys(JsonElement e, bool withRestarts)
    {
        JsonElement errors = e.GetProperty("member_consumer_errors"), events = e.GetProperty("rebalance_events");
        if (errors.ValueKind != JsonValueKind.Object) return false;
        // C0 has three subject instances and a kill count; C1 has one and none.
        int subjects = withRestarts ? 3 : 1;
        string[] members = ["witness", .. Enumerable.Range(1, subjects).Select(index => $"subject_{index}")];
        if (!HasExactly(errors, members) || members.Any(member => !NonnegativeCount(errors.GetProperty(member)))) return false;
        if (!HasExactly(events, members)) return false;
        foreach (string member in members)
        {
            JsonElement counts = events.GetProperty(member);
            if (!HasExactly(counts, ["assigned", "revoked", "lost"]) || !NonnegativeCount(counts.GetProperty("assigned")) ||
                !NonnegativeCount(counts.GetProperty("revoked")) || !NonnegativeCount(counts.GetProperty("lost"))) return false;
        }
        if (!withRestarts) return true;
        JsonElement restarts = e.GetProperty("restart_rebalance");
        if (restarts.ValueKind != JsonValueKind.Array || restarts.GetArrayLength() != subjects - 1) return false;
        int expectedInstance = 2;
        foreach (JsonElement entry in restarts.EnumerateArray())
        {
            if (!HasExactly(entry, ["instance", "registered_to_assigned_microseconds", "witness_assigned", "witness_revoked", "witness_lost"])) return false;
            JsonElement instance = entry.GetProperty("instance"), microseconds = entry.GetProperty("registered_to_assigned_microseconds");
            if (instance.ValueKind != JsonValueKind.Number || !instance.TryGetInt32(out int number) || number != expectedInstance++) return false;
            if (microseconds.ValueKind != JsonValueKind.Null && !NonnegativeCount(microseconds)) return false;
            if (!NonnegativeCount(entry.GetProperty("witness_assigned")) || !NonnegativeCount(entry.GetProperty("witness_revoked")) ||
                !NonnegativeCount(entry.GetProperty("witness_lost"))) return false;
        }
        return true;
    }

    /// <summary>
    /// The two keys of C02. <c>steady_run</c> holds the subject's and the witness's four nonnegative counts. <c>witness_rejoin</c> is either unavailable (a reason and nulls) or holds the detection
    /// event and time, which are null together, the two commit-row counts, and the two ascending lists of distinct nonzero error codes.
    /// </summary>
    private static bool ValidHeartbeatKeys(JsonElement e)
    {
        JsonElement steady = e.GetProperty("steady_run");
        if (!HasExactly(steady, ["subject", "witness"])) return false;
        foreach (string member in new[] { "subject", "witness" })
        {
            JsonElement counts = steady.GetProperty(member);
            if (!HasExactly(counts, ["assigned", "revoked", "lost", "consumer_errors"]) || !NonnegativeCount(counts.GetProperty("assigned")) ||
                !NonnegativeCount(counts.GetProperty("revoked")) || !NonnegativeCount(counts.GetProperty("lost")) || !NonnegativeCount(counts.GetProperty("consumer_errors"))) return false;
        }
        JsonElement rejoin = e.GetProperty("witness_rejoin");
        string[] names = ["detection_microseconds", "detection_event", "commit_rows_to_detection", "commit_error_codes_to_detection", "commit_rows_after_detection", "commit_error_codes_after_detection", "unavailable_reason"];
        if (!HasExactly(rejoin, names)) return false;
        JsonElement reason = rejoin.GetProperty("unavailable_reason");
        if (reason.ValueKind != JsonValueKind.Null)
            return reason.ValueKind == JsonValueKind.String && reason.GetString() is "different_nodes" or "no_reassignment" &&
                names.Where(name => name != "unavailable_reason").All(name => rejoin.GetProperty(name).ValueKind == JsonValueKind.Null);
        JsonElement detectionEvent = rejoin.GetProperty("detection_event"), detectionTime = rejoin.GetProperty("detection_microseconds");
        if (detectionEvent.ValueKind == JsonValueKind.Null ? detectionTime.ValueKind != JsonValueKind.Null :
            detectionEvent.ValueKind != JsonValueKind.String || detectionEvent.GetString() is not ("revoked" or "lost") || !NonnegativeCount(detectionTime)) return false;
        return NonnegativeCount(rejoin.GetProperty("commit_rows_to_detection")) && NonnegativeCount(rejoin.GetProperty("commit_rows_after_detection")) &&
            ValidErrorCodes(rejoin.GetProperty("commit_error_codes_to_detection")) && ValidErrorCodes(rejoin.GetProperty("commit_error_codes_after_detection"));
    }

    /// <summary>
    /// The four keys of C07 (plan c07-run 3D.3). <c>witness_revoked.leave</c> is an object exactly when the takeover time is available, and so is a
    /// <c>witness_gap.leave_microseconds</c> that is not null; the join values do not depend on the takeover.
    /// </summary>
    private static bool ValidOverlapKeys(JsonElement e)
    {
        if (e.GetProperty("overlap_assigned_before_stop").ValueKind is not (JsonValueKind.True or JsonValueKind.False) || !NonnegativeCount(e.GetProperty("witness_held_at_start"))) return false;
        bool takeover = e.GetProperty("reassignment").GetProperty("microseconds").ValueKind != JsonValueKind.Null;
        JsonElement revoked = e.GetProperty("witness_revoked");
        if (!HasExactly(revoked, ["join", "leave"]) || !ValidRevokedCounts(revoked.GetProperty("join"))) return false;
        JsonElement leave = revoked.GetProperty("leave");
        if (takeover ? !ValidRevokedCounts(leave) : leave.ValueKind != JsonValueKind.Null) return false;
        JsonElement gap = e.GetProperty("witness_gap");
        if (!HasExactly(gap, ["join_microseconds", "leave_microseconds"])) return false;
        JsonElement join = gap.GetProperty("join_microseconds"), leaveGap = gap.GetProperty("leave_microseconds");
        return (join.ValueKind == JsonValueKind.Null || NonnegativeCount(join)) && (leaveGap.ValueKind == JsonValueKind.Null || takeover && NonnegativeCount(leaveGap));
    }

    /// <summary>
    /// The five keys of C14 (plan c14-run 3D.3). A block is C0 when <c>zombie</c> is an object, and then <c>fenced</c>, <c>fence_takeover</c> and <c>witness_revoked</c> are null and <c>member_errors</c> names the
    /// subject, the witness and the zombie; otherwise it is C1, <c>zombie</c> is null, those three keys are objects and <c>member_errors</c> names the subject, the witness and the overlap instance.
    /// </summary>
    private static bool ValidC14Keys(JsonElement e, string? configurationId)
    {
        // The five keys follow each other in the order of `C14Names`, whatever else the block holds between them (R4-5).
        if (!e.EnumerateObject().Select(property => property.Name).Where(C14Names.Contains).SequenceEqual(C14Names)) return false;
        JsonElement zombie = e.GetProperty("zombie"), errors = e.GetProperty("member_errors"), fenced = e.GetProperty("fenced"), takeover = e.GetProperty("fence_takeover"), revoked = e.GetProperty("witness_revoked");
        bool zombieBlock = zombie.ValueKind != JsonValueKind.Null;
        // A block has the shape of its run's configuration: the zombie shape in C0, the other in C1.
        if (configurationId is not null && zombieBlock != (configurationId == "C0")) return false;
        if (!HasExactly(errors, ["subject", "witness", zombieBlock ? "zombie" : "overlap"]) || !errors.EnumerateObject().All(member => ValidMemberErrors(member.Value))) return false;
        // Every member counts its partition events as C18, C06 and C07 blocks do (ADR-022 Amendment 1 "Rebalance count"; plan c14-run 3D.3, Q14 (A)).
        JsonElement events = e.GetProperty("partition_events");
        if (!HasExactly(events, errors.EnumerateObject().Select(member => member.Name).ToArray()) || !events.EnumerateObject().All(member => ValidPartitionEventCounts(member.Value))) return false;
        if (zombieBlock)
        {
            if (!HasExactly(zombie, ["held_at_start", "partitions", "consumed_rows", "consumed_messages"]) || !NonnegativeCount(zombie.GetProperty("held_at_start")) ||
                !TryReadPartitions(zombie.GetProperty("partitions"), out _) || !NonnegativeCount(zombie.GetProperty("consumed_rows")) || !NonnegativeCount(zombie.GetProperty("consumed_messages"))) return false;
            return fenced.ValueKind == JsonValueKind.Null && takeover.ValueKind == JsonValueKind.Null && revoked.ValueKind == JsonValueKind.Null;
        }
        if (!HasExactly(fenced, ["first", "overlap"]) || !ValidFencedInstance(fenced.GetProperty("first")) || !ValidFencedInstance(fenced.GetProperty("overlap"))) return false;
        if (!HasExactly(takeover, ["microseconds", "unavailable_reason"])) return false;
        JsonElement microseconds = takeover.GetProperty("microseconds"), reason = takeover.GetProperty("unavailable_reason");
        if ((microseconds.ValueKind != JsonValueKind.Null) == (reason.ValueKind != JsonValueKind.Null)) return false;
        if (microseconds.ValueKind != JsonValueKind.Null ? microseconds.ValueKind != JsonValueKind.Number || !microseconds.TryGetInt64(out _) :
            reason.ValueKind != JsonValueKind.String || reason.GetString() is not ("not_fenced" or "different_nodes" or "no_reassignment")) return false;
        // The time is unavailable as "not_fenced" exactly when the first instance has no fenced receipt.
        if ((fenced.GetProperty("first").ValueKind == JsonValueKind.Null) != (reason.ValueKind == JsonValueKind.String && reason.GetString() == "not_fenced")) return false;
        return ValidRevokedCounts(revoked);
    }

    /// <summary>
    /// The <c>k02</c> key (plan k02-run of issue 922, 3D.3): exactly <c>subject</c> and <c>witness</c>, each a member object that is closed at every level, with nonnegative integers
    /// and <c>codes</c> and <c>rebalance_reasons</c> sorted and unique.
    /// </summary>
    private static bool ValidK02Key(JsonElement e) =>
        HasExactly(e, ["subject", "witness"]) && ValidK02Member(e.GetProperty("subject")) && ValidK02Member(e.GetProperty("witness"));

    private static bool ValidK02Member(JsonElement e)
    {
        if (!HasExactly(e, ["cgroup_v2", "cpu_max", "memory_max", "processor_count", "thread_pool_min_worker_threads", "thread_pool_max_worker_threads", "throttling", "processing", "steady_events", "steady_errors", "statistics"])) return false;
        JsonElement cgroup = e.GetProperty("cgroup_v2");
        if (cgroup.ValueKind is not (JsonValueKind.True or JsonValueKind.False) || !NullOrString(e.GetProperty("cpu_max")) || !NullOrString(e.GetProperty("memory_max"))) return false;
        if (!NonnegativeCount(e.GetProperty("processor_count")) || !NonnegativeCount(e.GetProperty("thread_pool_min_worker_threads")) || !NonnegativeCount(e.GetProperty("thread_pool_max_worker_threads"))) return false;
        JsonElement throttling = e.GetProperty("throttling"), processing = e.GetProperty("processing"), events = e.GetProperty("steady_events"), errors = e.GetProperty("steady_errors"), statistics = e.GetProperty("statistics");
        if (!HasExactly(throttling, ["resource_rows", "usage_usec", "nr_periods", "nr_throttled", "throttled_usec"]) || !NonnegativeCount(throttling.GetProperty("resource_rows")) ||
            !NullOrNonnegativeCount(throttling.GetProperty("usage_usec")) || !NullOrNonnegativeCount(throttling.GetProperty("nr_periods")) ||
            !NullOrNonnegativeCount(throttling.GetProperty("nr_throttled")) || !NullOrNonnegativeCount(throttling.GetProperty("throttled_usec"))) return false;
        if (!HasExactly(processing, ["rows", "duration_microseconds_max"]) || !NonnegativeCount(processing.GetProperty("rows")) || !NullOrNonnegativeCount(processing.GetProperty("duration_microseconds_max"))) return false;
        if (!ValidPartitionEventCounts(events)) return false;
        if (!HasExactly(errors, ["rows", "fatal_rows", "codes"]) || !NonnegativeCount(errors.GetProperty("rows")) || !NonnegativeCount(errors.GetProperty("fatal_rows")) || !SortedUniqueIntegers(errors.GetProperty("codes"))) return false;
        return HasExactly(statistics, ["rows", "last_rebalance_cnt", "rebalance_reasons"]) && NonnegativeCount(statistics.GetProperty("rows")) &&
            NullOrNonnegativeCount(statistics.GetProperty("last_rebalance_cnt")) && SortedUniqueStrings(statistics.GetProperty("rebalance_reasons"));
    }

    /// <summary>
    /// The <c>k03</c> key (plan k03-run of issue 946, 3D.3): exactly <c>subject</c> and <c>witness</c>, each a member object that is closed at every level, with nonnegative counts,
    /// <c>outside_gc_bytes</c> any integer or null, <c>ending</c> one of two strings, and <c>codes</c> sorted and unique.
    /// </summary>
    private static bool ValidK03Key(JsonElement e) =>
        HasExactly(e, ["subject", "witness"]) && ValidK03Member(e.GetProperty("subject")) && ValidK03Member(e.GetProperty("witness"));

    private static bool ValidK03Member(JsonElement e)
    {
        if (!HasExactly(e, ["cgroup_v2", "cpu_max", "memory_max", "server_gc", "gc_total_available_memory_bytes", "ending", "processed_rows", "consumer_errors", "memory"])) return false;
        if (e.GetProperty("cgroup_v2").ValueKind is not (JsonValueKind.True or JsonValueKind.False) || e.GetProperty("server_gc").ValueKind is not (JsonValueKind.True or JsonValueKind.False)) return false;
        if (!NullOrString(e.GetProperty("cpu_max")) || !NullOrString(e.GetProperty("memory_max"))) return false;
        if (!NonnegativeCount(e.GetProperty("gc_total_available_memory_bytes")) || !NonnegativeCount(e.GetProperty("processed_rows"))) return false;
        JsonElement ending = e.GetProperty("ending");
        if (ending.ValueKind != JsonValueKind.String || ending.GetString() is not ("completion_receipt" or "oom_killed")) return false;
        JsonElement errors = e.GetProperty("consumer_errors"), memory = e.GetProperty("memory");
        if (!HasExactly(errors, ["rows", "fatal_rows", "codes"]) || !NonnegativeCount(errors.GetProperty("rows")) || !NonnegativeCount(errors.GetProperty("fatal_rows")) || !SortedUniqueIntegers(errors.GetProperty("codes"))) return false;
        if (!HasExactly(memory, ["resource_rows", "memory_current_max", "memory_peak_max", "gc_committed_bytes_max", "gc_heap_size_bytes_max", "gc_total_memory_bytes_max", "outside_gc_bytes", "events_last"]) ||
            !NonnegativeCount(memory.GetProperty("resource_rows")) || !NullOrNonnegativeCount(memory.GetProperty("memory_current_max")) || !NullOrNonnegativeCount(memory.GetProperty("memory_peak_max")) ||
            !NullOrNonnegativeCount(memory.GetProperty("gc_committed_bytes_max")) || !NullOrNonnegativeCount(memory.GetProperty("gc_heap_size_bytes_max")) || !NullOrNonnegativeCount(memory.GetProperty("gc_total_memory_bytes_max"))) return false;
        JsonElement outside = memory.GetProperty("outside_gc_bytes");
        if (outside.ValueKind != JsonValueKind.Null && (outside.ValueKind != JsonValueKind.Number || !outside.TryGetInt64(out _))) return false;
        JsonElement events = memory.GetProperty("events_last");
        return HasExactly(events, ["max", "oom", "oom_kill"]) && NullOrNonnegativeCount(events.GetProperty("max")) && NullOrNonnegativeCount(events.GetProperty("oom")) && NullOrNonnegativeCount(events.GetProperty("oom_kill"));
    }

    /// <summary>
    /// The <c>k04</c> key (plan k04-run of issue 1023, 3C.4): exactly <c>subject</c> and <c>witness</c>, each a member object that is closed at every level, with nonnegative counts, <c>codes</c> sorted and unique,
    /// DNS rows under the rules of the evidence document, and DNS totals that equal the sums of those rows.
    /// </summary>
    private static bool ValidK04Key(JsonElement e) =>
        HasExactly(e, ["subject", "witness"]) && ValidK04Member(e.GetProperty("subject")) && ValidK04Member(e.GetProperty("witness"));

    private static bool ValidK04Member(JsonElement e)
    {
        if (!HasExactly(e, ["resolv_ndots", "resolv_search_count", "resolv_nameserver_count", "pauses", "consumer_errors", "connections", "dns"])) return false;
        if (!NullOrNonnegativeCount(e.GetProperty("resolv_ndots")) || !NullOrNonnegativeCount(e.GetProperty("resolv_search_count")) || !NullOrNonnegativeCount(e.GetProperty("resolv_nameserver_count"))) return false;
        JsonElement pauses = e.GetProperty("pauses"), errors = e.GetProperty("consumer_errors"), connections = e.GetProperty("connections"), dns = e.GetProperty("dns");
        if (!HasExactly(pauses, ["started", "ended"]) || !NonnegativeCount(pauses.GetProperty("started")) || !NonnegativeCount(pauses.GetProperty("ended"))) return false;
        if (!HasExactly(errors, ["rows", "fatal_rows", "codes"]) || !NonnegativeCount(errors.GetProperty("rows")) || !NonnegativeCount(errors.GetProperty("fatal_rows")) || !SortedUniqueIntegers(errors.GetProperty("codes"))) return false;
        if (!HasExactly(connections, ["reports", "final_report", "handles", "connects", "reconnects"]) || !NonnegativeCount(connections.GetProperty("reports")) ||
            connections.GetProperty("final_report").ValueKind is not (JsonValueKind.True or JsonValueKind.False) || !NonnegativeCount(connections.GetProperty("handles")) ||
            !NullOrNonnegativeCount(connections.GetProperty("connects")) || !NullOrNonnegativeCount(connections.GetProperty("reconnects"))) return false;
        return ValidK04Dns(dns);
    }

    private static bool ValidK04Dns(JsonElement e)
    {
        string[] totals = ["resolutions", "event_hubs", "absolute_a", "absolute_aaaa", "search_a", "search_aaaa", "other"];
        if (!HasExactly(e, [.. totals, "unparsed", "distinct_search_names", "rows"]) || totals.Any(name => !NonnegativeCount(e.GetProperty(name))) ||
            !NonnegativeCount(e.GetProperty("unparsed")) || !NonnegativeCount(e.GetProperty("distinct_search_names"))) return false;
        if (!Common.Consumer.ConsumerDnsEvidence.TryReadRows(e.GetProperty("rows"), out Common.Consumer.ConsumerDnsRow[]? rows)) return false;
        long Sum(Func<Common.Consumer.ConsumerDnsRow, bool> match) => rows.Where(match).Sum(row => (long)row.Count);
        long Total(string name) => e.GetProperty(name).GetInt64();
        return Total("absolute_a") == Sum(row => row is { Class: "absolute", Type: "A" }) && Total("absolute_aaaa") == Sum(row => row is { Class: "absolute", Type: "AAAA" }) &&
            Total("search_a") == Sum(row => row is { Class: "search", Type: "A" }) && Total("search_aaaa") == Sum(row => row is { Class: "search", Type: "AAAA" }) &&
            Total("resolutions") == Total("absolute_a") && Total("event_hubs") == Sum(row => row.Class is "absolute" or "search") && Total("other") == Sum(row => row.Class == "other");
    }

    private static bool NullOrString(JsonElement e) => e.ValueKind is JsonValueKind.Null or JsonValueKind.String;

    private static bool NullOrNonnegativeCount(JsonElement e) => e.ValueKind == JsonValueKind.Null || NonnegativeCount(e);

    private static bool SortedUniqueIntegers(JsonElement e)
    {
        if (e.ValueKind != JsonValueKind.Array) return false;
        long? previous = null;
        foreach (JsonElement item in e.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.Number || !item.TryGetInt64(out long value) || previous.HasValue && value <= previous) return false;
            previous = value;
        }
        return true;
    }

    private static bool SortedUniqueStrings(JsonElement e)
    {
        if (e.ValueKind != JsonValueKind.Array) return false;
        string? previous = null;
        foreach (JsonElement item in e.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.String || previous is not null && string.CompareOrdinal(previous, item.GetString()) >= 0) return false;
            previous = item.GetString();
        }
        return true;
    }

    private static bool ValidPartitionEventCounts(JsonElement e) =>
        HasExactly(e, ["assigned", "revoked", "lost"]) && NonnegativeCount(e.GetProperty("assigned")) && NonnegativeCount(e.GetProperty("revoked")) && NonnegativeCount(e.GetProperty("lost"));

    private static bool ValidMemberErrors(JsonElement e)
    {
        if (!HasExactly(e, ["rows", "fatal_rows", "codes"]) || !NonnegativeCount(e.GetProperty("rows")) || !NonnegativeCount(e.GetProperty("fatal_rows"))) return false;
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
        e.ValueKind == JsonValueKind.Null || HasExactly(e, ["error_code", "fatal_utc"]) && e.GetProperty("error_code").ValueKind == JsonValueKind.Number &&
        e.GetProperty("error_code").TryGetInt64(out _) && e.GetProperty("fatal_utc").ValueKind == JsonValueKind.String && NullOrTimestamp(e.GetProperty("fatal_utc"));

    private static bool ValidRevokedCounts(JsonElement e) => HasExactly(e, RevokedCountNames) && RevokedCountNames.All(name => NonnegativeCount(e.GetProperty(name)));

    private static bool ValidErrorCodes(JsonElement e)
    {
        if (e.ValueKind != JsonValueKind.Array) return false;
        long? previous = null;
        foreach (JsonElement item in e.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.Number || !item.TryGetInt64(out long value) || value == 0 || previous.HasValue && value <= previous) return false;
            previous = value;
        }
        return true;
    }

    private static bool NonnegativeCount(JsonElement e) => e.ValueKind == JsonValueKind.Number && e.TryGetInt64(out long value) && value >= 0;

    private static bool ValidCommitCoverage(JsonElement e)
    {
        if (e.ValueKind != JsonValueKind.Object || !e.EnumerateObject().Select(property => property.Name).SequenceEqual(["qualifying_partitions", "uncovered_partitions"])) return false;
        if (!TryReadPartitions(e.GetProperty("qualifying_partitions"), out int[]? qualifying) ||
            !TryReadPartitions(e.GetProperty("uncovered_partitions"), out int[]? uncovered)) return false;
        return uncovered!.All(partition => qualifying!.Contains(partition));
    }

    private static bool TryReadPartitions(JsonElement element, out int[]? partitions)
    {
        partitions = null;
        if (element.ValueKind != JsonValueKind.Array) return false;
        var values = new List<int>();
        foreach (JsonElement item in element.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.Number || !item.TryGetInt32(out int value) || value < 0) return false;
            if (values.Count > 0 && value <= values[^1]) return false;
            values.Add(value);
        }
        partitions = values.ToArray();
        return true;
    }

    private static bool ValidOffsetRead(JsonElement e)
    {
        if (!HasExactly(e, ["outcome", "requested_partitions", "started_utc", "ended_utc", "error_code", "offsets"])) return false;
        JsonElement outcome = e.GetProperty("outcome");
        if (outcome.ValueKind != JsonValueKind.String ||
            outcome.GetString() is not ("success" or "kafka_exception" or "partition_exception" or "invalid_response" or "not_attempted")) return false;
        JsonElement partitions = e.GetProperty("requested_partitions");
        if (partitions.ValueKind != JsonValueKind.Array) return false;
        long previous = -1;
        foreach (JsonElement partition in partitions.EnumerateArray())
        {
            if (partition.ValueKind != JsonValueKind.Number || !partition.TryGetInt64(out long number) || number <= previous) return false;
            previous = number;
        }
        JsonElement started = e.GetProperty("started_utc"), ended = e.GetProperty("ended_utc"), error = e.GetProperty("error_code");
        if (!NullOrTimestamp(started) || !NullOrTimestamp(ended) ||
            error.ValueKind != JsonValueKind.Null && (error.ValueKind != JsonValueKind.Number || !error.TryGetInt64(out _))) return false;
        if (outcome.GetString() == "not_attempted" &&
            (started.ValueKind != JsonValueKind.Null || ended.ValueKind != JsonValueKind.Null || error.ValueKind != JsonValueKind.Null)) return false;
        JsonElement offsets = e.GetProperty("offsets");
        if (offsets.ValueKind != JsonValueKind.Array) return false;
        foreach (JsonElement offset in offsets.EnumerateArray())
        {
            if (!HasExactly(offset, ["partition", "offset", "error_code"])) return false;
            foreach (string name in new[] { "partition", "offset", "error_code" })
            {
                JsonElement value = offset.GetProperty(name);
                if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt64(out _)) return false;
            }
        }
        return true;
    }

    private static bool NullOrTimestamp(JsonElement e) =>
        e.ValueKind == JsonValueKind.Null || e.ValueKind == JsonValueKind.String && TimestampRegex().IsMatch(e.GetString()!);

    /// <summary>True when the object has exactly the named properties, once each.</summary>
    internal static bool HasExactly(JsonElement e, string[] names)
    {
        if (e.ValueKind != JsonValueKind.Object) return false;
        int count = 0;
        foreach (JsonProperty property in e.EnumerateObject())
        {
            if (!names.Contains(property.Name, StringComparer.Ordinal)) return false;
            count++;
        }
        return count == names.Length;
    }

    /// <summary>
    /// <paramref name="c14"/> projects the five <c>C14Names</c> keys in place of the four <c>OverlapNames</c> keys: <c>witness_revoked</c> is a name of both, with another value, and a block carries one set only.
    /// </summary>
    private static JsonElement Project(JsonElement source, bool c14)
    {
        var buffer = new ArrayBufferWriter<byte>();
        using (var writer = new Utf8JsonWriter(buffer))
        {
            writer.WriteStartObject();
            foreach (string name in ProjectedNames.Concat(RebalanceNames).Concat(HeartbeatNames).Concat(c14 ? C14Names : OverlapNames).Concat(K02Names).Concat(K03Names).Concat(K04Names).Concat(C09Names))
                if (source.TryGetProperty(name, out JsonElement value))
                {
                    writer.WritePropertyName(name);
                    value.WriteTo(writer);
                }
            writer.WriteEndObject();
        }
        using JsonDocument document = JsonDocument.Parse(buffer.WrittenMemory);
        return document.RootElement.Clone();
    }
}

/// <summary>Builds the phase consumer result of ADR-022 from the producer judgement and the five projections.</summary>
internal static class ConsumerPhaseJudge
{
    /// <summary>
    /// <paramref name="projections"/> holds one entry per repeat, in order, already set to
    /// <c>null</c> where the slot failed J2 to J6.
    /// </summary>
    internal static ConsumerPhaseResult Evaluate(PhaseJudgement judgement, IReadOnlyList<ConsumerProjection?> projections)
    {
        ArgumentNullException.ThrowIfNull(judgement);
        ArgumentNullException.ThrowIfNull(projections);
        bool invalid = projections.Any(p => p is { Status: "invalid" } && !(p.Reasons.Count == 1 && p.Reasons[0] == ConsumerEvidenceRules.ProducerSideReason));
        bool allComplete = judgement.Repeats.Count == 5 && projections.Count == 5 &&
            judgement.Repeats.All(r => r.Checks.J1 && r.Checks.J2 && r.Checks.J3 && r.Checks.J4 && r.Checks.J5 && r.Checks.J6) &&
            projections.All(p => p is { Status: "complete_valid", Counts: not null });
        ConsumerCounts? counts = null;
        if (!invalid && allComplete)
        {
            try
            {
                ConsumerCounts[] each = projections.Select(p => p!.Counts!).ToArray();
                counts = new(checked(each.Sum(c => c.ProcessedOnce)), checked(each.Sum(c => c.ProcessedAgain)),
                    checked(each.Sum(c => c.ProcessedAgainExtraRows)), checked(each.Sum(c => c.CommittedNeverProcessed)));
            }
            catch (OverflowException) { counts = null; }
        }
        string status = invalid ? "invalid" : counts is not null ? "complete_valid" : "incomplete";
        var reasons = projections.Where(p => p is not null).SelectMany(p => p!.Reasons).ToList();
        if (counts is null) reasons.Add(ConsumerEvidenceRules.CountsUnavailableReason);
        string[] sorted = reasons.Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).Take(100).ToArray();
        string root = judgement.Status == "invalid" || status == "invalid" ? "invalid"
            : judgement.Status == "complete_valid" && status == "complete_valid" ? "complete_valid" : "incomplete";
        string[] rootReasons = judgement.Reasons.Concat(sorted).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).Take(100).ToArray();
        return new(status, sorted, counts, root, rootReasons);
    }
}
