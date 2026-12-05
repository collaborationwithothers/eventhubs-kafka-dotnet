using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The C04 judgement: a witness and one to three subject instances, each ending at its own kill intent in C0, and the three evidence keys it adds
/// (ADR-022 Amendment 1; plan c04-run 3D.3 and 3D.5, requirements V1 to V10).
/// The kill count is 4 here, so an instance ends after 3 processed rows; the window holds 10 offsets, which three instances and the witness cover.
/// </summary>
public sealed class ConsumerInstanceJudgementTests
{
    /// <summary>The scenario's window, 360000 ms, as ticks.</summary>
    private const long WindowTicks = 360000L * TimeSpan.TicksPerMillisecond;
    private static readonly DateTimeOffset R = F.Time;
    private static readonly string[] CompleteKeys = ["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
        "counts", "member_consumer_errors", "rebalance_events", "restart_rebalance"];

    private static Dictionary<string, string> Settings() => new(StringComparer.Ordinal)
    {
        ["enable.auto.commit"] = "true", ["isolation.level"] = "read_uncommitted", ["max.poll.interval.ms"] = "300000", ["debug"] = "cgrp"
    };

    private static ConsumerRow ErrorRow(string member) => new("consumer_error", member, 0, R.AddSeconds(3), Source: "consume", ErrorCode: -195, ErrorReason: "synthetic");
    private static ConsumerRow Event(string member, string kind, int[] partitions, DateTimeOffset time) => new("partition_event", member, 0, time, Event: kind, Partitions: partitions);

    /// <summary>One subject instance of C0: assigned at its registration plus 5 s, three processed rows, then its kill intent.</summary>
    private static ConsumerMember Instance(string id, DateTimeOffset registered, IEnumerable<ConsumerRow>? rows = null, bool receipt = false, string phase = "C0", int firstOffset = 100)
    {
        ConsumerMember member = F.Member("subject", Settings(), [0], []);
        member = member with
        {
            Registration = member.Registration! with
            {
                ScenarioId = "C04", ConfigurationId = phase, Phase = phase, InstanceId = id, PodName = id, PodUid = id + "-uid", RegisteredUtc = registered,
                EffectiveSettings = new SortedDictionary<string, string>(member.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["client.id"] = id }
            }
        };
        ConsumerRow[] body = (rows ?? [F.Assigned(id, 0, [0], registered.AddSeconds(5)), .. Enumerable.Range(firstOffset, 3).Select(o => F.Processed(id, o)), F.Kill(id)]).ToArray();
        return F.WithRows(member, body, receipt);
    }

    private static ConsumerMember Witness(IEnumerable<ConsumerRow>? rows = null, string phase = "C0")
    {
        ConsumerMember member = F.Member("witness", Settings(), [], [109]);
        member = member with { Registration = member.Registration! with { ScenarioId = "C04", ConfigurationId = phase, Phase = phase } };
        return rows is null ? member : F.WithRows(member, rows);
    }

    /// <summary>A complete C0 request: the witness and subject instances 1 to 3, registered 20 s apart, with ids "subject", "subject2" and "subject3".</summary>
    internal static ConsumerJudgementRequest Build(IEnumerable<ConsumerMember>? subjects = null, ConsumerMember? witness = null)
    {
        ConsumerJudgementRequest request = F.Create();
        ConsumerMember[] members = [.. subjects ?? [Instance("subject", R), Instance("subject2", R.AddSeconds(20), firstOffset: 103), Instance("subject3", R.AddSeconds(40), firstOffset: 106)], witness ?? Witness()];
        Dictionary<string, string> settings = Settings();
        return request with
        {
            ScenarioId = "C04", ConfigurationId = "C0", Phase = "C0",
            Plan = request.Plan with { KillCount = 4, SubjectInstances = 3, DebugContexts = "cgrp", RebalanceWindowMs = 360000, SubjectSettings = settings, WitnessSettings = settings },
            Artifacts = request.Artifacts with { Members = members, RegistrationCount = members.Length }
        };
    }

    /// <summary>A complete C1 request: one subject with its completion receipt and no kill, and the witness.</summary>
    internal static ConsumerJudgementRequest BuildC1(IEnumerable<ConsumerRow>? subjectRows = null, IEnumerable<ConsumerRow>? witnessRows = null, DateTimeOffset? subjectRegistered = null)
    {
        ConsumerMember subject = Instance("subject", subjectRegistered ?? R, subjectRows ?? [F.Assigned("subject", 0, [0]), .. Enumerable.Range(100, 9).Select(o => F.Processed("subject", o))], receipt: true, phase: "C1");
        ConsumerJudgementRequest request = Build([subject], Witness(witnessRows, "C1"));
        return request with { ConfigurationId = "C1", Phase = "C1", Plan = request.Plan with { KillCount = null, SubjectInstances = 1 } };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request, long committed = 110) => ConsumerJudgement.Evaluate(request, F.Read(committed)).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static string Status(JsonElement block) => block.GetProperty("status").GetString()!;
    private static ConsumerJudgementRequest SetMembers(ConsumerJudgementRequest request, Func<ConsumerMember, ConsumerMember> update) =>
        request with { Artifacts = request.Artifacts with { Members = request.Artifacts.Members.Select(update).ToArray() } };

    // V1
    [Fact]
    public void Given_ThreeInstancesEndingAtTheirKillIntents_When_Judged_Then_CompleteValid()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", Status(block));
        Assert.Empty(Reasons(block));
    }

    // V2
    [Theory]
    [InlineData(2)]
    [InlineData(4)]
    public void Given_TwoOrFourSubjectRegistrations_When_Judged_Then_RegistrationInvalid(int subjects)
    {
        ConsumerMember[] instances = [.. Enumerable.Range(1, subjects).Select(i => Instance(i == 1 ? "subject" : "subject" + i, R.AddSeconds(20 * (i - 1)), firstOffset: 100 + 3 * (i - 1)))];
        JsonElement block = Judge(Build(instances));
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_registration_invalid", Reasons(block));
    }

    // V3
    [Theory]
    [InlineData("receipt")]
    [InlineData("short")]
    [InlineData("row_after_kill")]
    public void Given_AnInvalidInstanceEnding_When_Judged_Then_StopInvalid(string shape)
    {
        ConsumerMember second = Instance("subject2", R.AddSeconds(20), firstOffset: 103, receipt: shape == "receipt");
        ConsumerMember third = Instance("subject3", R.AddSeconds(40), shape == "short" ? [F.Assigned("subject3", 0, [0], R.AddSeconds(45)), F.Processed("subject3", 106), F.Processed("subject3", 107), F.Kill("subject3")] : null, firstOffset: 106);
        ConsumerMember first = shape == "row_after_kill"
            ? Instance("subject", R, [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Processed("subject", 101), F.Processed("subject", 102), F.Kill("subject"), F.Processed("subject", 108)])
            : Instance("subject", R);
        JsonElement block = Judge(Build([first, second, third]));
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_stop_invalid", Reasons(block));
    }

    // V4
    [Theory]
    [InlineData("equal_registration")]
    [InlineData("no_subject_in_snapshot")]
    public void Given_AnInstanceOrderThatCannotBeFixed_When_Judged_Then_StartAssignmentInvalid(string shape)
    {
        ConsumerJudgementRequest request = shape == "equal_registration"
            ? Build([Instance("subject", R), Instance("subject2", R.AddSeconds(20), firstOffset: 103), Instance("subject3", R.AddSeconds(20), firstOffset: 106)])
            : Build();
        if (shape != "equal_registration")
            request = request with { Snapshot = request.Snapshot! with { Members = request.Snapshot.Members.Where(m => m.Role == "witness").ToArray() } };
        JsonElement block = Judge(request);
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_start_assignment_invalid", Reasons(block));
    }

    // V6
    [Fact]
    public void Given_AC1RepeatWithOneSubject_When_Judged_Then_CompleteValidWithOneSubjectKey()
    {
        JsonElement block = Judge(BuildC1());
        Assert.Equal("complete_valid", Status(block));
        Assert.Equal(["witness", "subject_1"], block.GetProperty("member_consumer_errors").EnumerateObject().Select(p => p.Name));
        Assert.False(block.TryGetProperty("restart_rebalance", out _));
        Assert.False(block.TryGetProperty("reassignment", out _));
    }

    // V6
    [Fact]
    public void Given_AC1SubjectWithAKillIntent_When_Judged_Then_StopInvalid()
    {
        JsonElement block = Judge(BuildC1([F.Assigned("subject", 0, [0]), .. Enumerable.Range(100, 3).Select(o => F.Processed("subject", o)), F.Kill("subject")]));
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_stop_invalid", Reasons(block));
    }

    // V7
    [Fact]
    public void Given_AValidC0Repeat_When_Judged_Then_TheThreeKeysCarryTheMembers()
    {
        ConsumerMember witness = Witness([F.Assigned("witness", 0, []), ErrorRow("witness"), ErrorRow("witness"), F.Processed("witness", 109), F.Commit("witness", 110)]);
        ConsumerMember second = Instance("subject2", R.AddSeconds(20), [F.Assigned("subject2", 0, [0], R.AddSeconds(25)), ErrorRow("subject2"), .. Enumerable.Range(103, 3).Select(o => F.Processed("subject2", o)), F.Kill("subject2")]);
        JsonElement block = Judge(Build([Instance("subject", R), second, Instance("subject3", R.AddSeconds(40), firstOffset: 106)], witness));
        Assert.Equal("complete_valid", Status(block));
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(4, block.GetProperty("kill_count").GetInt32());
        JsonElement errors = block.GetProperty("member_consumer_errors");
        Assert.Equal(["witness", "subject_1", "subject_2", "subject_3"], errors.EnumerateObject().Select(p => p.Name));
        Assert.Equal([2L, 0L, 1L, 0L], errors.EnumerateObject().Select(p => p.Value.GetInt64()));
        Assert.Equal(["witness", "subject_1", "subject_2", "subject_3"], block.GetProperty("rebalance_events").EnumerateObject().Select(p => p.Name));
        JsonElement[] restarts = block.GetProperty("restart_rebalance").EnumerateArray().ToArray();
        Assert.Equal([2, 3], restarts.Select(r => r.GetProperty("instance").GetInt32()));
        Assert.Equal(["instance", "registered_to_assigned_microseconds", "witness_assigned", "witness_revoked", "witness_lost"], restarts[0].EnumerateObject().Select(p => p.Name));
        Assert.False(block.TryGetProperty("reassignment", out _));
    }

    private static (long Assigned, long Revoked, long Lost) Events(JsonElement block, string member)
    {
        JsonElement counts = block.GetProperty("rebalance_events").GetProperty(member);
        return (counts.GetProperty("assigned").GetInt64(), counts.GetProperty("revoked").GetInt64(), counts.GetProperty("lost").GetInt64());
    }

    // V8: boundary B is the earliest registration plus the window; the member's first assigned row is the start assignment and is not counted.
    [Fact]
    public void Given_WitnessEventsAroundBoundaryB_When_Judged_Then_OnlyTheOneBeforeItIsCounted()
    {
        DateTimeOffset boundary = R.AddTicks(WindowTicks);
        ConsumerMember witness = Witness([F.Assigned("witness", 0, [], R.AddSeconds(1)), Event("witness", "revoked", [], boundary.AddTicks(-1)), Event("witness", "revoked", [], boundary),
            F.Processed("witness", 109), F.Commit("witness", 110)], "C1");
        JsonElement block = Judge(BuildC1(witnessRows: witness.Rows));
        Assert.Equal("complete_valid", Status(block));
        Assert.Equal((0L, 1L, 0L), Events(block, "witness"));
    }

    // V8: a member that registered later is bounded at the same time, not at its own registration plus the window.
    [Fact]
    public void Given_ALaterRegisteringSubject_When_Judged_Then_ItIsBoundedAtTheEarliestRegistrationPlusWindow()
    {
        DateTimeOffset boundary = R.AddTicks(WindowTicks);
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0], R.AddSeconds(11)), Event("subject", "revoked", [0], boundary.AddTicks(-1)), Event("subject", "revoked", [0], boundary),
            Event("subject", "assigned", [0], boundary.AddSeconds(5)), .. Enumerable.Range(100, 9).Select(o => F.Processed("subject", o))];
        JsonElement block = Judge(BuildC1(subject, subjectRegistered: R.AddSeconds(10)));
        Assert.Equal("complete_valid", Status(block));
        Assert.Equal((0L, 1L, 0L), Events(block, "subject_1"));
    }

    // V9: the witness's events from instance k's registration to its first non-empty assigned row, both ends included.
    [Fact]
    public void Given_WitnessEventsAroundARestart_When_Judged_Then_BothEndsOfTheWindowCount()
    {
        DateTimeOffset t = R.AddSeconds(20), a = t.AddSeconds(5);
        ConsumerMember witness = Witness([F.Assigned("witness", 0, []), Event("witness", "revoked", [], t.AddTicks(-1)), Event("witness", "revoked", [], t), Event("witness", "assigned", [], a),
            Event("witness", "assigned", [], a.AddTicks(1)), F.Processed("witness", 109), F.Commit("witness", 110)]);
        ConsumerMember second = Instance("subject2", t, [Event("subject2", "assigned", [], t.AddSeconds(1)), Event("subject2", "assigned", [3, 4], a), .. Enumerable.Range(103, 3).Select(o => F.Processed("subject2", o)), F.Kill("subject2")]);
        JsonElement block = Judge(Build([Instance("subject", R), second, Instance("subject3", R.AddSeconds(40), firstOffset: 106)], witness));
        Assert.Equal("complete_valid", Status(block));
        JsonElement entry = block.GetProperty("restart_rebalance")[0];
        Assert.Equal(2, entry.GetProperty("instance").GetInt32());
        Assert.Equal(5_000_000L, entry.GetProperty("registered_to_assigned_microseconds").GetInt64());
        Assert.Equal((1L, 1L, 0L), (entry.GetProperty("witness_assigned").GetInt64(), entry.GetProperty("witness_revoked").GetInt64(), entry.GetProperty("witness_lost").GetInt64()));
    }

    // V10: an instance with no non-empty assigned row has no time, and the witness's rows run to the instance's last row.
    [Fact]
    public void Given_AnInstanceWithNoNonEmptyAssignment_When_Judged_Then_TheTimeIsNullAndTheWitnessRunsToItsLastRow()
    {
        DateTimeOffset t = R.AddSeconds(40);
        ConsumerMember third = Instance("subject3", t, [Event("subject3", "assigned", [], t.AddSeconds(1)), .. Enumerable.Range(106, 3).Select(o => F.Processed("subject3", o)), F.Kill("subject3", t.AddSeconds(10))]);
        ConsumerMember witness = Witness([F.Assigned("witness", 0, []), Event("witness", "lost", [], t.AddSeconds(2)), Event("witness", "revoked", [], t.AddSeconds(10)),
            Event("witness", "revoked", [], t.AddSeconds(10).AddTicks(1)), F.Processed("witness", 109), F.Commit("witness", 110)]);
        JsonElement block = Judge(Build([Instance("subject", R), Instance("subject2", R.AddSeconds(20), firstOffset: 103), third], witness));
        Assert.Equal("complete_valid", Status(block));
        JsonElement entry = block.GetProperty("restart_rebalance")[1];
        Assert.Equal(3, entry.GetProperty("instance").GetInt32());
        Assert.Equal(JsonValueKind.Null, entry.GetProperty("registered_to_assigned_microseconds").ValueKind);
        Assert.Equal((0L, 1L, 1L), (entry.GetProperty("witness_assigned").GetInt64(), entry.GetProperty("witness_revoked").GetInt64(), entry.GetProperty("witness_lost").GetInt64()));
    }

    // A member with no assigned row has no start assignment, so none of its partition events is counted (3D.5).
    [Fact]
    public void Given_AMemberWithoutAnAssignedRow_When_Judged_Then_NothingIsCounted()
    {
        ConsumerMember third = Instance("subject3", R.AddSeconds(40), [Event("subject3", "revoked", [0], R.AddSeconds(45)), .. Enumerable.Range(106, 3).Select(o => F.Processed("subject3", o)), F.Kill("subject3")]);
        JsonElement block = Judge(Build([Instance("subject", R), Instance("subject2", R.AddSeconds(20), firstOffset: 103), third]));
        Assert.Equal("complete_valid", Status(block));
        Assert.Equal((0L, 0L, 0L), Events(block, "subject_3"));
    }

    // The witness's own registration and a later registration do not change which subject is instance 1: the snapshot names it.
    [Fact]
    public void Given_SubjectsInAnyArtifactOrder_When_Judged_Then_InstanceOneIsTheOneTheSnapshotNames()
    {
        ConsumerJudgementRequest request = Build([Instance("subject3", R.AddSeconds(40), firstOffset: 106), Instance("subject", R), Instance("subject2", R.AddSeconds(20), firstOffset: 103)]);
        JsonElement block = Judge(request);
        Assert.Equal("complete_valid", Status(block));
        Assert.Equal(["witness", "subject_1", "subject_2", "subject_3"], block.GetProperty("member_consumer_errors").EnumerateObject().Select(p => p.Name));
    }

    [Fact]
    public void Given_MalformedConfiguration_When_Judged_Then_ConfigurationMismatchStillApplies()
    {
        ConsumerJudgementRequest request = SetMembers(Build(), m => m.Registration!.InstanceId == "subject2"
            ? m with { Registration = m.Registration with { EffectiveSettings = m.Registration.EffectiveSettings.Where(p => p.Key != "debug").ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal) } }
            : m);
        JsonElement block = Judge(request);
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_configuration_mismatch", Reasons(block));
    }
}
