using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The C06 judgement: a subject instance stopped by a pod delete, its successor Job, and the witness (ADR-022 Amendment 1; plan c06-run 3C, requirements V2 to V10).
/// The first instance is "subject" and is the one the start snapshot names; the other subject is "successor".
/// </summary>
public sealed class ConsumerSuccessorJudgementTests
{
    private static readonly DateTimeOffset Stop = F.Time.AddSeconds(4);
    /// <summary>6.1 s after the stop, as exact ticks: a double-based AddSeconds(6.1) is one tick short.</summary>
    private static readonly DateTimeOffset SuccessorAssigned = Stop.AddTicks(61_000_000);
    private static readonly string[] CompleteKeys = ["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
        "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", "witness_rebalance", "successor_same_partitions"];

    private static Dictionary<string, string> Settings(string instanceId, string sessionTimeout) => new(StringComparer.Ordinal)
    {
        ["enable.auto.commit"] = "true", ["isolation.level"] = "read_uncommitted", ["max.poll.interval.ms"] = "300000", ["session.timeout.ms"] = sessionTimeout,
        ["debug"] = "cgrp", ["group.instance.id"] = instanceId
    };

    internal static ConsumerRow StopRow(DateTimeOffset? time = null) => new("stop_observed", "subject", 0, time ?? Stop);
    internal static ConsumerRow Part(string member, string kind, int[] partitions, DateTimeOffset time) => new("partition_event", member, 0, time, Event: kind, Partitions: partitions);

    /// <summary>
    /// A complete C06 C1 request. The first instance processes offsets 100 and 101, observes its stop and holds partition 0 until then. The witness
    /// processes 102 to 104 and never takes the partition. The successor is assigned partition 0 6.1 s after the stop and processes 105 to 109 to its completion receipt.
    /// </summary>
    internal static ConsumerJudgementRequest Build(IEnumerable<ConsumerRow>? first = null, IEnumerable<ConsumerRow>? successor = null, IEnumerable<ConsumerRow>? witness = null,
        bool stopReceipt = true, bool successorCompletion = true)
    {
        ConsumerJudgementRequest request = F.Create();
        Dictionary<string, string> subjectSettings = Settings("c06-subject", "120000"), witnessSettings = Settings("c06-witness", "30000");
        ConsumerMember firstMember = F.Member("subject", subjectSettings, [0], []);
        ConsumerMember witnessMember = F.Member("witness", witnessSettings, [], []);
        ConsumerMember successorMember = F.Member("subject", subjectSettings, [0], []);
        successorMember = successorMember with
        {
            Registration = successorMember.Registration! with
            {
                InstanceId = "successor", PodName = "successor", PodUid = "successor-uid", NodeName = "n1",
                EffectiveSettings = new SortedDictionary<string, string>(successorMember.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["client.id"] = "successor" }
            }
        };
        firstMember = Relabel(firstMember, "close");
        successorMember = Relabel(successorMember, "close");
        witnessMember = Relabel(witnessMember, null);
        ConsumerRow[] firstRows = (first ?? [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)]).ToArray();
        ConsumerRow[] witnessRows = (witness ?? [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o))]).ToArray();
        ConsumerRow[] successorRows = (successor ?? [F.Assigned("successor", 0, [0], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))]).ToArray();
        firstMember = WithStop(F.WithRows(firstMember, firstRows, false), stopReceipt);
        witnessMember = F.WithRows(witnessMember, witnessRows);
        successorMember = F.WithRows(successorMember, successorRows, successorCompletion);
        return request with
        {
            ScenarioId = "C06",
            Plan = request.Plan with
            {
                ShutdownMode = "close", SubjectInstances = 2, SubjectInstanceId = "c06-subject", WitnessInstanceId = "c06-witness", DebugContexts = "cgrp", MemberWindowMs = 360000,
                SubjectSettings = subjectSettings, WitnessSettings = witnessSettings
            },
            Artifacts = request.Artifacts with { Members = [firstMember, successorMember, witnessMember], RegistrationCount = 3 },
            SubjectPodUid = "subject-uid"
        };
    }

    private static ConsumerMember Relabel(ConsumerMember member, string? mode) =>
        member with { Registration = member.Registration! with { ScenarioId = "C06", ShutdownMode = mode } };

    private static ConsumerMember WithStop(ConsumerMember member, bool receipt)
    {
        if (!receipt) return member;
        ConsumerRegistration r = member.Registration!;
        ConsumerRow stop = member.Rows.Single(x => x.Kind == "stop_observed");
        return member with
        {
            StopReceipt = new(r.RunId, r.ScenarioId, r.ConfigurationId, r.Phase, r.RepeatNumber, r.Role, r.InstanceId, r.JobName, r.PodUid, r.SourceCommit,
                member.Rows.Count, 1, member.Rows.LongCount(x => x.Kind == "processed"), stop.Time, "close", Stop.AddSeconds(0.1), Stop.AddSeconds(0.75), "ok", Stop.AddSeconds(0.75))
        };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request, long committed = 110) => ConsumerJudgement.Evaluate(request, F.Read(committed)).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static ConsumerJudgementRequest Set(ConsumerJudgementRequest request, string instance, Func<ConsumerMember, ConsumerMember> update) => request with
    {
        Artifacts = request.Artifacts with { Members = request.Artifacts.Members.Select(m => m.Registration!.InstanceId == instance ? update(m) : m).ToArray() }
    };

    // V2
    [Fact]
    public void Given_ValidSuccessorRepeat_When_Judged_Then_CompleteWithC06Keys()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "successor", "witness"], block.GetProperty("consumer_errors").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "successor", "witness"], block.GetProperty("partition_events").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "subject", "witness"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("role").GetString()));
        Assert.Equal(["stop_receipt", "completion_receipt", "completion_receipt"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("ending").GetString()));
    }

    // V3
    [Theory]
    [InlineData(2, false)]
    [InlineData(3, true)]
    [InlineData(4, false)]
    public void Given_RegistrationCount_When_Judged_Then_ExactlyThree(int count, bool valid)
    {
        ConsumerJudgementRequest request = Build();
        if (count == 2) request = request with { Artifacts = request.Artifacts with { Members = request.Artifacts.Members.Where(m => m.Registration!.InstanceId != "successor").ToArray(), RegistrationCount = 2 } };
        if (count == 4) request = request with { Artifacts = request.Artifacts with { Members = [.. request.Artifacts.Members, request.Artifacts.Members[1]], RegistrationCount = 4 } };
        JsonElement block = Judge(request);
        Assert.Equal(valid, block.GetProperty("status").GetString() == "complete_valid");
        Assert.Equal(valid, !Reasons(block).Contains("consumer_registration_invalid"));
    }

    // V4
    [Theory]
    [InlineData("no_completion")]
    [InlineData("stop_observed")]
    [InlineData("kill_intent")]
    public void Given_SuccessorEnding_When_Judged_Then_Invalid(string shape)
    {
        ConsumerRow[] rows = shape switch
        {
            "stop_observed" => [F.Assigned("successor", 0, [0], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o)), StopRow()],
            "kill_intent" => [F.Assigned("successor", 0, [0], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o)), F.Kill("successor")],
            _ => [F.Assigned("successor", 0, [0], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))]
        };
        JsonElement block = Judge(Build(successor: rows, successorCompletion: shape != "no_completion"));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_successor_invalid", Reasons(block));
    }

    // V4, the successor with a completion receipt and a stop row
    [Fact]
    public void Given_SuccessorWithCompletionAndStopRow_When_Judged_Then_Invalid()
    {
        ConsumerRow[] rows = [F.Assigned("successor", 0, [0], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o)), StopRow()];
        Assert.Equal(["consumer_successor_invalid"], Reasons(Judge(Build(successor: rows))));
    }

    // V5
    [Fact]
    public void Given_FirstInstanceWithoutStopReceipt_When_Judged_Then_IncompleteReceiptMissing()
    {
        JsonElement block = Judge(Build(stopReceipt: false));
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_stop_receipt_missing"], Reasons(block));
    }

    [Fact]
    public void Given_FirstInstanceThatEndsInvalidly_When_Judged_Then_StopInvalid()
    {
        ConsumerRow[] rows = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Processed("subject", 101), F.Commit("subject", 110)];
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(Build(first: rows, stopReceipt: false))));
    }

    [Fact]
    public void Given_WitnessWithoutCompletion_When_Judged_Then_StopInvalid()
    {
        ConsumerJudgementRequest request = Set(Build(), "witness", m => m with { Completion = null });
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(request)));
    }

    // V6
    [Fact]
    public void Given_WitnessHoldingTheSubjectInstanceId_When_Judged_Then_Mismatch()
    {
        ConsumerJudgementRequest request = Set(Build(), "witness", m => m with
        {
            Registration = m.Registration! with { EffectiveSettings = new SortedDictionary<string, string>(m.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["group.instance.id"] = "c06-subject" } }
        });
        JsonElement block = Judge(request);
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(block));
        Assert.Equal(["group.instance.id"], block.GetProperty("diagnostics").EnumerateArray().Select(d => d.GetProperty("field").GetString()));
    }

    [Fact]
    public void Given_SuccessorWithoutDebug_When_Judged_Then_Mismatch()
    {
        ConsumerJudgementRequest request = Set(Build(), "successor", m => m with
        {
            Registration = m.Registration! with { EffectiveSettings = new SortedDictionary<string, string>(m.Registration.EffectiveSettings.Where(p => p.Key != "debug").ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) }
        });
        JsonElement block = Judge(request);
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(block));
        Assert.Equal(["debug"], block.GetProperty("diagnostics").EnumerateArray().Select(d => d.GetProperty("field").GetString()));
    }

    [Fact]
    public void Given_SuccessorRegisteringNoShutdownMode_When_Judged_Then_Mismatch()
    {
        ConsumerJudgementRequest request = Set(Build(), "successor", m => m with { Registration = m.Registration! with { ShutdownMode = null } });
        Assert.Contains("consumer_configuration_mismatch", Reasons(Judge(request)));
    }

    // V7
    [Fact]
    public void Given_SuccessorTakesOver_When_Judged_Then_Member()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("""{"microseconds":6100000,"unavailable_reason":null,"member":"successor"}""", block.GetProperty("reassignment").GetRawText());
        Assert.True(block.GetProperty("successor_same_partitions").GetBoolean());
    }

    // V8
    [Fact]
    public void Given_WitnessTakesOver_When_Judged_Then_Member()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], Stop.AddSeconds(2))];
        ConsumerRow[] successor = [F.Assigned("successor", 0, [0], Stop.AddSeconds(9)), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))];
        JsonElement block = Judge(Build(successor: successor, witness: witness));
        Assert.Equal("""{"microseconds":2000000,"unavailable_reason":null,"member":"witness"}""", block.GetProperty("reassignment").GetRawText());
    }

    [Fact]
    public void Given_WitnessAndSuccessorAssignedAtTheSameTime_When_Judged_Then_TheWitnessIsTheMember()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], Stop.AddSeconds(3))];
        ConsumerRow[] successor = [F.Assigned("successor", 0, [0], Stop.AddSeconds(3)), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))];
        JsonElement block = Judge(Build(successor: successor, witness: witness));
        Assert.Equal("witness", block.GetProperty("reassignment").GetProperty("member").GetString());
    }

    [Fact]
    public void Given_NobodyTakesTheFirstInstancesPartitions_When_Judged_Then_NoReassignmentAndNoMember()
    {
        ConsumerRow[] successor = [F.Assigned("successor", 0, [1], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))];
        JsonElement block = Judge(Build(successor: successor));
        Assert.Equal("""{"microseconds":null,"unavailable_reason":"no_reassignment","member":null}""", block.GetProperty("reassignment").GetRawText());
        Assert.False(block.GetProperty("successor_same_partitions").GetBoolean());
    }

    // The taker must hold every partition the first instance held, so a partial taker is no takeover.
    [Fact]
    public void Given_SuccessorHoldingOnlyPartOfTheFirstInstancesPartitions_When_Judged_Then_NoReassignment()
    {
        ConsumerRow[] first = [F.Assigned("subject", 0, [0, 1]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        JsonElement block = Judge(Build(first: first));
        Assert.Equal("no_reassignment", block.GetProperty("reassignment").GetProperty("unavailable_reason").GetString());
        Assert.False(block.GetProperty("successor_same_partitions").GetBoolean());
    }

    // A first instance that held nothing at its stop is taken over by the first assigned row at or after it.
    [Fact]
    public void Given_FirstInstanceHoldingNothingAtTheStop_When_Judged_Then_TheNextAssignedRowIsTheReassignment()
    {
        ConsumerRow[] first = [F.Assigned("subject", 0, []), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] witness = [F.Assigned("witness", 0, [0]), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [1], Stop.AddSeconds(3))];
        JsonElement block = Judge(Build(first: first, witness: witness));
        Assert.Equal(3000000, block.GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    // "Exactly the same partitions": a successor that also holds another partition is not the same set.
    [Fact]
    public void Given_SuccessorHoldingMoreThanTheFirstInstance_When_Judged_Then_NotTheSamePartitions()
    {
        ConsumerRow[] successor = [F.Assigned("successor", 0, [0, 1], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))];
        JsonElement block = Judge(Build(successor: successor));
        Assert.Equal(6100000, block.GetProperty("reassignment").GetProperty("microseconds").GetInt64());
        Assert.False(block.GetProperty("successor_same_partitions").GetBoolean());
    }

    // The first instance's stop-before-processing check applies to C06 as it does to C18.
    [Fact]
    public void Given_FirstInstanceWithNoProcessedRowBeforeItsStop_When_Judged_Then_IncompleteStopBeforeProcessing()
    {
        ConsumerRow[] first = [F.Assigned("subject", 0, [0]), StopRow(), F.Commit("subject", 110)];
        JsonElement block = Judge(Build(first: first));
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_stop_before_processing"], Reasons(block));
    }

    // The revoked count inside the witness interval is counted.
    [Fact]
    public void Given_WitnessRevokedRowInsideTheInterval_When_Judged_Then_RevokedIsCounted()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "revoked", [], Stop.AddSeconds(1))];
        JsonElement rebalance = Judge(Build(witness: witness)).GetProperty("witness_rebalance");
        Assert.Equal((1, 0), (rebalance.GetProperty("revoked").GetInt32(), rebalance.GetProperty("assigned").GetInt32()));
    }

    [Fact]
    public void Given_TakerOnAnotherNode_When_Judged_Then_DifferentNodes()
    {
        ConsumerJudgementRequest request = Set(Build(), "successor", m => m with { Registration = m.Registration! with { NodeName = "n2" } });
        JsonElement block = Judge(request);
        Assert.Equal("""{"microseconds":null,"unavailable_reason":"different_nodes","member":null}""", block.GetProperty("reassignment").GetRawText());
    }

    [Fact]
    public void Given_SuccessorWithoutAnAssignedRow_When_Judged_Then_SamePartitionsIsNull()
    {
        ConsumerRow[] successor = [.. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))];
        JsonElement block = Judge(Build(successor: successor));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("successor_same_partitions").ValueKind);
    }

    // V9: the interval is half-open at session.timeout.ms (120000) less the 3000 ms heartbeat interval
    [Fact]
    public void Given_WitnessRowsAroundTheSessionBound_When_Judged_Then_HalfOpen()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)),
            Part("witness", "assigned", [1], Stop.AddTicks(1169999990)), Part("witness", "revoked", [1], Stop.AddSeconds(117))];
        JsonElement rebalance = Judge(Build(witness: witness)).GetProperty("witness_rebalance");
        Assert.Equal("""{"assigned":1,"revoked":0,"lost":0,"observed_microseconds":117000000}""", rebalance.GetRawText());
    }

    // V10: the witness window ends the interval earlier
    [Fact]
    public void Given_WitnessWindowEndingBeforeTheSessionBound_When_Judged_Then_Truncated()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)),
            Part("witness", "lost", [1], Stop.AddTicks(499999990)), Part("witness", "revoked", [1], Stop.AddSeconds(50))];
        ConsumerJudgementRequest request = Set(Build(witness: witness), "witness", m => m with { Registration = m.Registration! with { RegisteredUtc = Stop.AddSeconds(50 - 360) } });
        JsonElement rebalance = Judge(request).GetProperty("witness_rebalance");
        Assert.Equal("""{"assigned":0,"revoked":0,"lost":1,"observed_microseconds":50000000}""", rebalance.GetRawText());
    }

    [Fact]
    public void Given_WitnessWindowEndedBeforeTheStop_When_Judged_Then_NothingObserved()
    {
        ConsumerJudgementRequest request = Set(Build(), "witness", m => m with { Registration = m.Registration! with { RegisteredUtc = Stop.AddSeconds(-361) } });
        Assert.Equal("""{"assigned":0,"revoked":0,"lost":0,"observed_microseconds":0}""", Judge(request).GetProperty("witness_rebalance").GetRawText());
    }

    [Fact]
    public void Given_WitnessRowBeforeTheStop_When_Judged_Then_NotCounted()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [1], Stop.AddTicks(-1))];
        Assert.Equal(0, Judge(Build(witness: witness)).GetProperty("witness_rebalance").GetProperty("assigned").GetInt32());
    }

    [Fact]
    public void Given_WitnessRowExactlyAtTheStop_When_Judged_Then_Counted()
    {
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 3).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [1], Stop)];
        Assert.Equal(1, Judge(Build(witness: witness)).GetProperty("witness_rebalance").GetProperty("assigned").GetInt32());
    }

    // The takeover is the earliest assigned row at or after the stop that covers the held partitions.
    [Theory]
    [InlineData(-1, 6100000)]
    [InlineData(0, 0)]
    [InlineData(1, 0)]
    public void Given_SuccessorAssignedRowAroundTheStop_When_Judged_Then_OnlyAtOrAfterCounts(int ticksFromStop, long microseconds)
    {
        ConsumerRow[] successor = [F.Assigned("successor", 0, [0], Stop.AddTicks(ticksFromStop)), F.Assigned("successor", 0, [0], SuccessorAssigned), .. Enumerable.Range(105, 5).Select(o => F.Processed("successor", o))];
        Assert.Equal(microseconds, Judge(Build(successor: successor)).GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    // The start snapshot names the first instance and the witness; it decides which subject is which.
    [Theory]
    [InlineData("both_subjects")]
    [InlineData("no_snapshot")]
    public void Given_SnapshotNotNamingExactlyOneSubject_When_Judged_Then_StartInvalid(string shape)
    {
        ConsumerJudgementRequest request = Build();
        request = shape switch
        {
            "both_subjects" => request with { Snapshot = request.Snapshot! with { Members = [.. request.Snapshot.Members, new ConsumerSnapshotMember("successor", "subject", 0, 0)] } },
            _ => request with { Snapshot = null }
        };
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_start_assignment_invalid", Reasons(block));
    }

    [Fact]
    public void Given_SnapshotNamingTheSuccessorAsFirst_When_Judged_Then_TheRolesFollowTheSnapshot()
    {
        // The roles are the snapshot's: naming the other subject makes it the first instance, which then fails its stop checks.
        ConsumerJudgementRequest request = Build();
        request = request with { Snapshot = request.Snapshot! with { Members = request.Snapshot.Members.Select(m => m.InstanceId == "subject" ? m with { InstanceId = "successor" } : m).ToArray() } };
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_stop_invalid", "consumer_successor_invalid"], Reasons(block));
    }

    [Fact]
    public void Given_ProducerSideNotComplete_When_Judged_Then_TheSingleReasonIsProducerSide()
    {
        ConsumerJudgementRequest request = Build() with { RootStatus = Parchwell.Verifier.Common.Results.VerifierResultStatus.Incomplete };
        Assert.Equal(["producer_side_not_complete_valid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_C18Request_When_Judged_Then_NoC06KeyIsEmitted()
    {
        JsonElement block = Judge(ConsumerStopJudgementTests.Build());
        Assert.False(block.TryGetProperty("witness_rebalance", out _));
        Assert.False(block.TryGetProperty("successor_same_partitions", out _));
        Assert.False(block.GetProperty("reassignment").TryGetProperty("member", out _));
        Assert.Equal(["subject", "witness"], block.GetProperty("consumer_errors").EnumerateObject().Select(p => p.Name));
    }
}
