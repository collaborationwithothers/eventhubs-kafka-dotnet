using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Results;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The C07 judgement: the first subject instance stopped by a pod delete, a second subject instance that started 120 s before it while it ran, and the witness
/// (ADR-022 Amendment 2; plan c07-run 3D.2 to 3D.4, tests V4 to V10). The first instance is "subject" and is the one the start snapshot names; the overlap instance is "overlap".
/// The stop is at <see cref="T"/> and the overlap instance registered at <see cref="Js"/>, 120 s before it. Every member is on node n1 unless a case says otherwise.
/// </summary>
public sealed class ConsumerOverlapJudgementTests
{
    internal static readonly DateTimeOffset T = F.Time.AddSeconds(200);
    internal static readonly DateTimeOffset Js = T.AddSeconds(-120);
    private static readonly TimeSpan Tick = TimeSpan.FromTicks(1);
    private static readonly string[] CompleteKeys = ["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
        "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop",
        "overlap_assigned_before_stop", "witness_held_at_start", "witness_revoked", "witness_gap"];

    internal static Dictionary<string, string> Settings(bool cooperative) => new(StringComparer.Ordinal)
    {
        ["enable.auto.commit"] = "true", ["isolation.level"] = "read_uncommitted", ["max.poll.interval.ms"] = "300000", ["session.timeout.ms"] = "30000",
        ["partition.assignment.strategy"] = cooperative ? "cooperative-sticky" : "range,roundrobin"
    };

    internal static ConsumerRow Part(string member, string kind, int[] partitions, DateTimeOffset time) => new("partition_event", member, 0, time, Event: kind, Partitions: partitions);
    internal static ConsumerRow StopRow() => new("stop_observed", "subject", 0, T);
    /// <summary>A processed row of one offset that occupies [<paramref name="start"/>, <paramref name="end"/>].</summary>
    internal static ConsumerRow Work(string member, int offset, DateTimeOffset start, DateTimeOffset end) => F.Processed(member, offset) with { ProcessingStartedUtc = start, Time = end };

    /// <summary>
    /// The first instance holds partitions 0 to 10, gives 6 to 10 to the overlap instance 30 s before the stop and holds 0 to 5 until it stops. The witness holds nothing, and takes 0 to 5
    /// 2 s after the stop. The overlap instance holds 6 to 10 from 30 s before the stop to its completion receipt. Offsets 100 and 101 are the first instance's, 102 to 104 the witness's and 105 to 109 the overlap instance's.
    /// </summary>
    internal static ConsumerJudgementRequest Build(bool cooperative = true, IEnumerable<ConsumerRow>? first = null, IEnumerable<ConsumerRow>? overlap = null, IEnumerable<ConsumerRow>? witness = null,
        bool? confirmed = true, string overlapNode = "n1", bool overlapCompletion = true)
    {
        ConsumerJudgementRequest request = F.Create();
        Dictionary<string, string> settings = Settings(cooperative);
        ConsumerMember firstMember = Label(F.Member("subject", settings, [0], []), "close");
        ConsumerMember witnessMember = Label(F.Member("witness", settings, [], []), null);
        ConsumerMember overlapMember = Label(F.Member("subject", settings, [0], []), "close");
        overlapMember = overlapMember with
        {
            Registration = overlapMember.Registration! with
            {
                InstanceId = "overlap", PodName = "overlap", PodUid = "overlap-uid", JobName = "overlap-job", NodeName = overlapNode, RegisteredUtc = Js,
                EffectiveSettings = new SortedDictionary<string, string>(overlapMember.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["client.id"] = "overlap" }
            }
        };
        ConsumerRow[] firstRows = (first ?? [F.Assigned("subject", 0, [.. Enumerable.Range(0, 11)]), F.Processed("subject", 100), F.Processed("subject", 101),
            Part("subject", "revoked", [.. Enumerable.Range(6, 5)], T.AddSeconds(-30)), StopRow(), F.Commit("subject", 110)]).ToArray();
        ConsumerRow[] witnessRows = (witness ?? [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]).ToArray();
        ConsumerRow[] overlapRows = (overlap ?? [F.Assigned("overlap", 0, [.. Enumerable.Range(6, 5)], T.AddSeconds(-30)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))]).ToArray();
        firstMember = WithStop(F.WithRows(firstMember, firstRows, false));
        witnessMember = F.WithRows(witnessMember, witnessRows);
        overlapMember = F.WithRows(overlapMember, overlapRows, overlapCompletion);
        return request with
        {
            ScenarioId = "C07",
            Plan = request.Plan with
            {
                ShutdownMode = "close", SubjectInstances = 2, MemberWindowMs = 900000, SubjectSettings = settings, WitnessSettings = settings,
                OverlapConfirmed = confirmed, OverlapStartedUtc = confirmed is null ? null : Js.AddSeconds(5)
            },
            Artifacts = request.Artifacts with { Members = [firstMember, overlapMember, witnessMember], RegistrationCount = 3 },
            SubjectPodUid = "subject-uid"
        };
    }

    private static ConsumerMember Label(ConsumerMember member, string? mode) => member with { Registration = member.Registration! with { ScenarioId = "C07", ShutdownMode = mode } };

    private static ConsumerMember WithStop(ConsumerMember member)
    {
        ConsumerRegistration r = member.Registration!;
        return member with
        {
            StopReceipt = new(r.RunId, r.ScenarioId, r.ConfigurationId, r.Phase, r.RepeatNumber, r.Role, r.InstanceId, r.JobName, r.PodUid, r.SourceCommit,
                member.Rows.Count, 1, member.Rows.LongCount(x => x.Kind == "processed"), T, "close", T.AddSeconds(0.1), T.AddSeconds(0.75), "ok", T.AddSeconds(0.75))
        };
    }

    internal static JsonElement Judge(ConsumerJudgementRequest request) => ConsumerJudgement.Evaluate(request, F.Read()).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static long? Number(JsonElement e) => e.ValueKind == JsonValueKind.Null ? null : e.GetInt64();
    private static JsonElement Revoked(JsonElement block, string window) => block.GetProperty("witness_revoked").GetProperty(window);
    private static long?[] Gap(JsonElement block) => [Number(block.GetProperty("witness_gap").GetProperty("join_microseconds")), Number(block.GetProperty("witness_gap").GetProperty("leave_microseconds"))];
    /// <summary>The witness's rows with the given extra rows after its start row, in place of its default processed rows and takeover.</summary>
    private static ConsumerRow[] WitnessWith(IEnumerable<ConsumerRow> later) => [F.Assigned("witness", 0, []), .. later];

    [Fact]
    public void Given_ValidOverlapRepeat_When_Judged_Then_CompleteWithTheStopKeysAndTheFourOverlapKeys()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(["microseconds", "unavailable_reason"], block.GetProperty("reassignment").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "successor", "witness"], block.GetProperty("consumer_errors").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "successor", "witness"], block.GetProperty("partition_events").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "subject", "witness"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("role").GetString()));
        Assert.Equal(["stop_receipt", "completion_receipt", "completion_receipt"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("ending").GetString()));
        Assert.Equal(["join", "leave"], block.GetProperty("witness_revoked").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["revoked_rows", "revoked_partitions", "lost_rows", "lost_partitions"], Revoked(block, "join").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["join_microseconds", "leave_microseconds"], block.GetProperty("witness_gap").EnumerateObject().Select(p => p.Name));
    }

    // V4
    [Theory]
    [InlineData(false, 3)]
    [InlineData(false, 2)]
    [InlineData(null, 3)]
    public void Given_OverlapNotConfirmed_When_Judged_Then_InvalidWithExactlyTheOverlapReasonWhateverTheRegistrations(bool? confirmed, int registrations)
    {
        ConsumerJudgementRequest request = Build(confirmed: confirmed ?? false);
        if (confirmed is null) request = request with { Plan = request.Plan with { OverlapConfirmed = null, OverlapStartedUtc = null } };
        if (registrations == 2) request = request with { Artifacts = request.Artifacts with { Members = request.Artifacts.Members.Where(m => m.Registration!.InstanceId != "overlap").ToArray(), RegistrationCount = 2 } };
        ConsumerJudgementResult result = ConsumerJudgement.Evaluate(request, F.Read());
        Assert.Equal(VerifierResultStatus.Invalid, result.Status);
        Assert.Equal(["consumer_overlap_unconfirmed"], Reasons(result.Consumer));
        Assert.False(result.ShouldRead);
        Assert.False(result.Consumer.TryGetProperty("counts", out _));
        Assert.False(result.Consumer.TryGetProperty("witness_gap", out _));
    }

    [Fact]
    public void Given_OverlapNotConfirmedAndProducerSideNotCompleteValid_When_Judged_Then_OnlyTheProducerReason()
    {
        ConsumerJudgementRequest request = Build(confirmed: false) with { RootStatus = VerifierResultStatus.Invalid };
        Assert.Equal(["producer_side_not_complete_valid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_OverlapNotConfirmedAndRecordsUnavailable_When_Judged_Then_IncompleteWithTheRecordReason()
    {
        ConsumerJudgementRequest request = Build(confirmed: false);
        request = request with { Artifacts = request.Artifacts with { Unavailable = true } };
        JsonElement block = Judge(request);
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_record_unavailable"], Reasons(block));
    }

    [Fact]
    public void Given_OverlapConfirmedOnAnotherScenarioPlan_When_Judged_Then_TheC06PathAndKeysAreUnchanged()
    {
        ConsumerJudgementRequest request = ConsumerSuccessorJudgementTests.Build();
        JsonElement block = Judge(request);
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.False(block.TryGetProperty("witness_gap", out _));
        Assert.True(block.TryGetProperty("witness_rebalance", out _));
    }

    [Theory]
    [InlineData("no_completion")]
    [InlineData("stop_observed")]
    [InlineData("kill_intent")]
    public void Given_OverlapEnding_When_Judged_Then_Invalid(string shape)
    {
        ConsumerRow[] rows = shape switch
        {
            "stop_observed" => [F.Assigned("overlap", 0, [6], T.AddSeconds(-30)), F.Processed("overlap", 105), new("stop_observed", "overlap", 0, T)],
            "kill_intent" => [F.Assigned("overlap", 0, [6], T.AddSeconds(-30)), F.Processed("overlap", 105), F.Kill("overlap")],
            _ => [F.Assigned("overlap", 0, [6], T.AddSeconds(-30)), F.Processed("overlap", 105)]
        };
        JsonElement block = Judge(Build(overlap: rows, overlapCompletion: shape != "no_completion"));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_successor_invalid", Reasons(block));
    }

    [Theory]
    [InlineData(2, false)]
    [InlineData(3, true)]
    [InlineData(4, false)]
    public void Given_RegistrationCount_When_Judged_Then_ExactlyThree(int count, bool valid)
    {
        ConsumerJudgementRequest request = Build();
        if (count == 2) request = request with { Artifacts = request.Artifacts with { Members = request.Artifacts.Members.Where(m => m.Registration!.InstanceId != "overlap").ToArray(), RegistrationCount = 2 } };
        if (count == 4) request = request with { Artifacts = request.Artifacts with { Members = [.. request.Artifacts.Members, request.Artifacts.Members[1]], RegistrationCount = 4 } };
        JsonElement block = Judge(request);
        Assert.Equal(valid, block.GetProperty("status").GetString() == "complete_valid");
        Assert.Equal(valid, !Reasons(block).Contains("consumer_registration_invalid"));
    }

    // V2
    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    [InlineData("overlap")]
    public void Given_AMemberThatRegisteredTheBaselineAssignorInC1_When_Judged_Then_ConfigurationMismatch(string instance)
    {
        ConsumerJudgementRequest request = Build(cooperative: true);
        request = request with
        {
            Artifacts = request.Artifacts with
            {
                Members = request.Artifacts.Members.Select(m => m.Registration!.InstanceId != instance ? m : m with
                {
                    Registration = m.Registration with { EffectiveSettings = new SortedDictionary<string, string>(m.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["partition.assignment.strategy"] = "range,roundrobin" } }
                }).ToArray()
            }
        };
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_configuration_mismatch", Reasons(block));
    }

    [Fact]
    public void Given_EveryMemberOnTheConfigurationsAssignor_When_Judged_Then_NoConfigurationMismatch() =>
        Assert.DoesNotContain("consumer_configuration_mismatch", Reasons(Judge(Build(cooperative: true))));

    // dotnet.md "Testing": each new time comparison at, below and above its boundary
    [Theory]
    [InlineData(-1, 1, 0)]
    [InlineData(0, 0, 1)]
    public void Given_WitnessRevokedRowAroundTheStop_When_Judged_Then_TheRowBeforeItIsJoinAndTheRowAtItIsLeave(int ticksFromStop, long join, long leave)
    {
        ConsumerRow[] witness = WitnessWith([.. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "revoked", [5], T.AddTicks(ticksFromStop)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        JsonElement block = Judge(Build(witness: witness));
        Assert.Equal(join, Revoked(block, "join").GetProperty("revoked_rows").GetInt64());
        Assert.Equal(leave, Revoked(block, "leave").GetProperty("revoked_rows").GetInt64());
    }

    [Fact]
    public void Given_AnotherMembersRowAMillisecondAfterTheWitnessRow_When_Judged_Then_TheUnionAtTheWitnessRowIsNotCompletedByIt()
    {
        ConsumerRow[] first = [F.Assigned("subject", 0, [.. Enumerable.Range(0, 11)]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] overlap = [F.Assigned("overlap", 0, [], Js.AddSeconds(1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), Part("overlap", "assigned", [.. Enumerable.Range(6, 5)], T.AddSeconds(2).AddMilliseconds(1))];
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))];
        Assert.Equal(2001000, Judge(Build(first: first, overlap: overlap, witness: witness)).GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    [Fact]
    public void Given_TheOverlapInstanceRegisteredAfterTheStop_When_Judged_Then_TheJoinWindowIsEmpty()
    {
        ConsumerJudgementRequest request = Build(witness: WitnessWith([Part("witness", "revoked", [5], T.AddSeconds(1)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]));
        request = request with { Artifacts = request.Artifacts with { Members = request.Artifacts.Members.Select(m => m.Registration!.InstanceId == "overlap" ? m with { Registration = m.Registration with { RegisteredUtc = T.AddSeconds(5) } } : m).ToArray() } };
        JsonElement block = Judge(request);
        Assert.Equal(0, Gap(block)[0]);
        Assert.Equal(0, Revoked(block, "join").GetProperty("revoked_rows").GetInt64());
    }

    [Fact]
    public void Given_OverlapRowOneTickBeforeTheStop_When_Judged_Then_TheInstanceHeldAPartitionBeforeIt()
    {
        ConsumerRow[] overlap = [Part("overlap", "assigned", [20], T.AddTicks(-1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        Assert.True(Judge(Build(overlap: overlap)).GetProperty("overlap_assigned_before_stop").GetBoolean());
    }

    // V5
    [Fact]
    public void Given_DefaultOverlapRepeat_When_Judged_Then_TheWitnessTakesTheFirstInstancesRemainingPartitionsTwoSecondsAfterTheStop()
    {
        JsonElement reassignment = Judge(Build()).GetProperty("reassignment");
        Assert.Equal(2000000, reassignment.GetProperty("microseconds").GetInt64());
        Assert.Equal(JsonValueKind.Null, reassignment.GetProperty("unavailable_reason").ValueKind);
    }

    [Fact]
    public void Given_TakeoverSplitAcrossTheWitnessAndTheOverlapInstance_When_Judged_Then_TheTimeIsTheRowAtWhichTheyTogetherHoldEveryPartition()
    {
        // The first instance holds 0 to 10 at its stop. The witness takes 0 to 5 at T + 2 s, the overlap instance 6 to 10 at T + 3 s.
        ConsumerRow[] first = [F.Assigned("subject", 0, [.. Enumerable.Range(0, 11)]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] overlap = [F.Assigned("overlap", 0, [], Js.AddSeconds(1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), Part("overlap", "assigned", [.. Enumerable.Range(6, 5)], T.AddSeconds(3))];
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))];
        JsonElement block = Judge(Build(first: first, overlap: overlap, witness: witness));
        Assert.Equal(3000000, block.GetProperty("reassignment").GetProperty("microseconds").GetInt64());
        Assert.False(block.GetProperty("overlap_assigned_before_stop").GetBoolean());
    }

    [Fact]
    public void Given_OnlyTheWitnessRowAndTheOverlapInstanceHoldingNothing_When_Judged_Then_NoReassignment()
    {
        ConsumerRow[] first = [F.Assigned("subject", 0, [.. Enumerable.Range(0, 11)]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] overlap = [F.Assigned("overlap", 0, [], Js.AddSeconds(1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))];
        JsonElement reassignment = Judge(Build(first: first, overlap: overlap, witness: witness)).GetProperty("reassignment");
        Assert.Equal(JsonValueKind.Null, reassignment.GetProperty("microseconds").ValueKind);
        Assert.Equal("no_reassignment", reassignment.GetProperty("unavailable_reason").GetString());
    }

    [Fact]
    public void Given_EagerRowsWhereTheOverlapInstanceAlreadyHeldItsShare_When_Judged_Then_TheTimeIsTheWitnessRowAlone()
    {
        // Under eager assignment the witness's row replaces its holding, and the union with the overlap instance's holding covers the first instance's.
        JsonElement reassignment = Judge(Build(cooperative: false)).GetProperty("reassignment");
        Assert.Equal(2000000, reassignment.GetProperty("microseconds").GetInt64());
    }

    [Fact]
    public void Given_AssignedRowsBeforeTheStop_When_Judged_Then_OnlyRowsAtOrAfterTheStopCanBeTheTakeover()
    {
        ConsumerRow[] first = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] witnessBefore = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], T - Tick)];
        JsonElement none = Judge(Build(first: first, witness: witnessBefore, overlap: [F.Assigned("overlap", 0, [], Js.AddSeconds(1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))])).GetProperty("reassignment");
        Assert.Equal("no_reassignment", none.GetProperty("unavailable_reason").GetString());
        ConsumerRow[] witnessAt = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], T)];
        JsonElement at = Judge(Build(first: first, witness: witnessAt, overlap: [F.Assigned("overlap", 0, [], Js.AddSeconds(1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))])).GetProperty("reassignment");
        Assert.Equal(0, at.GetProperty("microseconds").GetInt64());
    }

    [Fact]
    public void Given_TheOverlapInstanceOnAnotherNode_When_Judged_Then_DifferentNodesAndNoLeaveValues()
    {
        JsonElement block = Judge(Build(overlapNode: "n2"));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        JsonElement reassignment = block.GetProperty("reassignment");
        Assert.Equal(JsonValueKind.Null, reassignment.GetProperty("microseconds").ValueKind);
        Assert.Equal("different_nodes", reassignment.GetProperty("unavailable_reason").GetString());
        Assert.Equal(JsonValueKind.Null, block.GetProperty("witness_revoked").GetProperty("leave").ValueKind);
        Assert.Null(Gap(block)[1]);
    }

    // V6
    [Theory]
    [InlineData(-1, true, true)]
    [InlineData(0, false, false)]
    [InlineData(1, false, false)]
    public void Given_OverlapAssignedRowNearTheStop_When_Judged_Then_TrueOnlyWhenItIsEarlierThanTheStop(int ticksFromStop, bool expected, bool _)
    {
        ConsumerRow[] overlap = [F.Assigned("overlap", 0, [], Js.AddSeconds(1)), Part("overlap", "assigned", [20, 21], T.AddTicks(ticksFromStop)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        Assert.Equal(expected, Judge(Build(overlap: overlap)).GetProperty("overlap_assigned_before_stop").GetBoolean());
    }

    [Fact]
    public void Given_OverlapInstanceHoldingNothingBeforeTheStop_When_Judged_Then_False()
    {
        ConsumerRow[] overlap = [F.Assigned("overlap", 0, [], T.AddSeconds(-60)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        Assert.False(Judge(Build(overlap: overlap)).GetProperty("overlap_assigned_before_stop").GetBoolean());
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Given_OverlapInstanceThatHeldAPartitionAndGaveItBackBeforeTheStop_When_Judged_Then_TrueBecauseItHeldOne(bool cooperative)
    {
        ConsumerRow[] overlap = [Part("overlap", "assigned", [20], T.AddSeconds(-50)), Part("overlap", "revoked", [20], T.AddSeconds(-40)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        Assert.True(Judge(Build(cooperative: cooperative, overlap: overlap)).GetProperty("overlap_assigned_before_stop").GetBoolean());
    }

    [Fact]
    public void Given_EagerOverlapRowsWhereALaterRowReplacesTheHolding_When_Judged_Then_ItStillCountsThatTheEarlierRowHeldOne()
    {
        ConsumerRow[] overlap = [Part("overlap", "assigned", [20], T.AddSeconds(-50)), Part("overlap", "assigned", [], T.AddSeconds(-40)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        Assert.True(Judge(Build(cooperative: false, overlap: overlap)).GetProperty("overlap_assigned_before_stop").GetBoolean());
        ConsumerRow[] cooperativeRows = [Part("overlap", "assigned", [20], T.AddSeconds(-50)), Part("overlap", "assigned", [], T.AddSeconds(-40)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o))];
        Assert.True(Judge(Build(cooperative: true, overlap: cooperativeRows)).GetProperty("overlap_assigned_before_stop").GetBoolean());
    }

    // V7
    [Theory]
    [InlineData(true, 16)]
    [InlineData(false, 8)]
    public void Given_WitnessAssignedInTwoRowsBeforeTheSnapshot_When_Judged_Then_TheHoldingAddsUnderCooperativeAndReplacesUnderEager(bool cooperative, int expected)
    {
        ConsumerRow[] witness = [Part("witness", "assigned", [.. Enumerable.Range(16, 8)], F.Time), Part("witness", "assigned", [.. Enumerable.Range(24, 8)], F.Time.AddSeconds(1)),
            .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))];
        ConsumerJudgementRequest request = Build(cooperative: cooperative, witness: witness);
        request = request with
        {
            Snapshot = request.Snapshot! with { Members = request.Snapshot.Members.Select(m => m.Role == "witness" ? m with { FirstReadLastRowSequence = 1, SecondReadLastRowSequence = 1 } : m).ToArray() }
        };
        JsonElement block = Judge(request);
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(expected, block.GetProperty("witness_held_at_start").GetInt64());
    }

    [Fact]
    public void Given_WitnessThatHeldNothingAtTheStartLine_When_Judged_Then_Zero() =>
        Assert.Equal(0, Judge(Build()).GetProperty("witness_held_at_start").GetInt64());

    // V8
    [Fact]
    public void Given_WitnessRevokedAndLostRowsInTheJoinWindow_When_Judged_Then_RowsAndPartitionsAreCountedByKind()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, [.. Enumerable.Range(16, 16)]), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)),
            Part("witness", "revoked", [.. Enumerable.Range(26, 6)], Js.AddSeconds(30)), Part("witness", "lost", [25], Js.AddSeconds(31)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))];
        JsonElement join = Revoked(Judge(Build(witness: witness)), "join");
        Assert.Equal(1, join.GetProperty("revoked_rows").GetInt64());
        Assert.Equal(6, join.GetProperty("revoked_partitions").GetInt64());
        Assert.Equal(1, join.GetProperty("lost_rows").GetInt64());
        Assert.Equal(1, join.GetProperty("lost_partitions").GetInt64());
    }

    [Theory]
    [InlineData(0, 1)]
    [InlineData(-1, 0)]
    public void Given_RevokedRowAtOrJustBeforeTheOverlapInstancesRegistration_When_Judged_Then_OnlyTheOneAtItCounts(int ticksFromJs, long expectedRows)
    {
        ConsumerRow[] witness = WitnessWith([.. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "revoked", [5], Js.AddTicks(ticksFromJs)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        Assert.Equal(expectedRows, Revoked(Judge(Build(witness: witness)), "join").GetProperty("revoked_rows").GetInt64());
    }

    [Fact]
    public void Given_RevokedRowAtExactlyTheStop_When_Judged_Then_ItCountsInTheLeaveWindowNotTheJoinWindow()
    {
        ConsumerRow[] witness = WitnessWith([.. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "revoked", [5], T), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        JsonElement block = Judge(Build(witness: witness));
        Assert.Equal(0, Revoked(block, "join").GetProperty("revoked_rows").GetInt64());
        Assert.Equal(1, Revoked(block, "leave").GetProperty("revoked_rows").GetInt64());
        Assert.Equal(1, Revoked(block, "leave").GetProperty("revoked_partitions").GetInt64());
    }

    [Fact]
    public void Given_RowsAroundTheTakeover_When_Judged_Then_TheLeaveWindowEndsAtTheTakeoverInclusive()
    {
        ConsumerRow[] witness = WitnessWith([.. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "lost", [1, 2], T.AddSeconds(1)),
            Part("witness", "revoked", [3], T.AddSeconds(2)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2)), Part("witness", "revoked", [4], T.AddSeconds(2).AddTicks(1))]);
        JsonElement leave = Revoked(Judge(Build(witness: witness)), "leave");
        Assert.Equal(1, leave.GetProperty("revoked_rows").GetInt64());
        Assert.Equal(1, leave.GetProperty("revoked_partitions").GetInt64());
        Assert.Equal(1, leave.GetProperty("lost_rows").GetInt64());
        Assert.Equal(2, leave.GetProperty("lost_partitions").GetInt64());
    }

    [Fact]
    public void Given_NoTakeover_When_Judged_Then_LeaveIsNullAndTheJoinCountsStay()
    {
        ConsumerRow[] witness = WitnessWith([.. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "revoked", [5], Js.AddSeconds(10))]);
        JsonElement block = Judge(Build(witness: witness));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("witness_revoked").GetProperty("leave").ValueKind);
        Assert.Equal(1, Revoked(block, "join").GetProperty("revoked_rows").GetInt64());
        Assert.Equal("no_reassignment", block.GetProperty("reassignment").GetProperty("unavailable_reason").GetString());
    }

    // V9
    [Fact]
    public void Given_WitnessProcessingWithOneLongIdleStretchInTheJoinWindow_When_Judged_Then_TheJoinGapIsTheLongestIdleTime()
    {
        ConsumerRow[] witness = WitnessWith([Work("witness", 102, Js, Js.AddSeconds(0.1)), Work("witness", 103, Js.AddSeconds(0.2), Js.AddSeconds(0.3)), Work("witness", 104, T.AddSeconds(-0.1), T),
            Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        Assert.Equal(119600000, Gap(Judge(Build(witness: witness)))[0]);
    }

    [Fact]
    public void Given_NoProcessedRowInTheJoinWindow_When_Judged_Then_TheJoinGapIsTheWholeWindow() =>
        Assert.Equal(120000000, Gap(Judge(Build()))[0]);

    [Fact]
    public void Given_OverlappingProcessedRows_When_Judged_Then_NoIdleTimeBetweenThem()
    {
        DateTimeOffset a = Js.AddSeconds(10);
        ConsumerRow[] witness = WitnessWith([Work("witness", 102, Js, a.AddSeconds(0.2)), Work("witness", 103, a.AddSeconds(0.1), a.AddSeconds(0.3)), Work("witness", 104, a.AddSeconds(0.3), T),
            Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        Assert.Equal(0, Gap(Judge(Build(witness: witness)))[0]);
    }

    [Fact]
    public void Given_IdleTimeOfFifteenTicks_When_Judged_Then_TheGapIsFlooredToOneMicrosecond()
    {
        ConsumerRow[] witness = WitnessWith([Work("witness", 102, Js.AddTicks(15), T), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        Assert.Equal(1, Gap(Judge(Build(witness: witness)))[0]);
    }

    [Fact]
    public void Given_ProcessedRowThatStartsBeforeTheWindowAndEndsInsideIt_When_Judged_Then_OnlyTheTimeAfterItsEndIsIdle()
    {
        ConsumerRow[] witness = WitnessWith([Work("witness", 102, Js.AddSeconds(-5), Js.AddSeconds(5)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(2))]);
        Assert.Equal(115000000, Gap(Judge(Build(witness: witness)))[0]);
    }

    // V10
    [Fact]
    public void Given_FirstWitnessMessageAfterTheTakeover_When_Judged_Then_TheLeaveGapRunsFromTheStopToItsStart()
    {
        ConsumerRow[] witness = WitnessWith([Work("witness", 102, T.AddSeconds(0.4), T.AddSeconds(0.5)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(3)),
            Work("witness", 103, T.AddSeconds(4), T.AddSeconds(4.1))]);
        Assert.Equal(3500000, Gap(Judge(Build(witness: witness)))[1]);
    }

    [Fact]
    public void Given_NoWitnessMessageAfterTheTakeover_When_Judged_Then_TheLeaveGapIsNull() =>
        Assert.Null(Gap(Judge(Build()))[1]);

    [Fact]
    public void Given_WitnessMessageThatStartsAtExactlyTheTakeover_When_Judged_Then_ItIsNotAfterTheTakeover()
    {
        ConsumerRow[] witness = WitnessWith([Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(3)), Work("witness", 102, T.AddSeconds(3), T.AddSeconds(3.1))]);
        Assert.Null(Gap(Judge(Build(witness: witness)))[1]);
    }

    [Fact]
    public void Given_WitnessMessageStraddlingTheStop_When_Judged_Then_TheLeaveGapStartsAtItsEnd()
    {
        ConsumerRow[] witness = WitnessWith([Work("witness", 102, T.AddSeconds(-1), T.AddSeconds(1)), Part("witness", "assigned", [.. Enumerable.Range(0, 6)], T.AddSeconds(3)),
            Work("witness", 103, T.AddSeconds(4), T.AddSeconds(4.1))]);
        Assert.Equal(3000000, Gap(Judge(Build(witness: witness)))[1]);
    }

    [Fact]
    public void Given_OverlapRepeatWithTheStartAssignmentIncremental_When_Judged_Then_TheStartCheckReadsTheReplayedHoldings()
    {
        // Under C07 C1 the first instance's start holding is two incremental rows; the witness holds nothing.
        ConsumerRow[] first = [F.Assigned("subject", 0, [0, 1]), F.Assigned("subject", 1, [2]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        ConsumerJudgementRequest request = Build(first: first, cooperative: true);
        request = request with
        {
            Snapshot = request.Snapshot! with { Members = request.Snapshot.Members.Select(m => m.Role == "subject" ? m with { FirstReadLastRowSequence = 1, SecondReadLastRowSequence = 1 } : m).ToArray() },
            Window = request.Window with { Partitions = [new(0, 100, 110)] }
        };
        Assert.Equal("complete_valid", Judge(request).GetProperty("status").GetString());
    }
}
