using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Parchwell.Verifier.VerifyRun.Consumer.Offsets;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The C18 judgement: a subject stopped by a pod delete, judged from its stop_observed row and stop receipt (ADR-022 Amendment 1).</summary>
public sealed class ConsumerStopJudgementTests
{
    internal static readonly DateTimeOffset Stop = F.Time.AddSeconds(4);
    private static readonly string[] MemberRoles = ["subject", "witness"];

    internal static ConsumerRow StopRow(DateTimeOffset? time = null) => new("stop_observed", "subject", 0, time ?? Stop);
    internal static ConsumerRow Part(string member, string kind, int[] partitions, DateTimeOffset time) => new("partition_event", member, 0, time, Event: kind, Partitions: partitions);
    internal static ConsumerRow Error(string member) => new("consumer_error", member, 0, F.Time.AddSeconds(3), Source: "consume", ErrorCode: -1, ErrorReason: "synthetic");

    /// <summary>Builds a stopped-subject request. The subject processes offsets 100 and 101 and stops; the witness processes the rest and takes over later.</summary>
    internal static ConsumerJudgementRequest Build(IEnumerable<ConsumerRow>? subjectRows = null, IEnumerable<ConsumerRow>? witnessRows = null,
        bool receipt = true, string subjectMode = "close", string? witnessMode = null, DateTimeOffset? processEnd = null, string? podUid = "subject-uid",
        DateTimeOffset? written = null, string outcome = "ok", string? configurationMode = null)
    {
        ConsumerJudgementRequest request = F.Create();
        request = request with
        {
            ScenarioId = "C18", Plan = request.Plan with { ShutdownMode = configurationMode ?? "close" }, SubjectProcessEndUtc = processEnd, SubjectPodUid = podUid
        };
        ConsumerRow[] subject = (subjectRows ?? [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), F.Commit("subject", 110)]).ToArray();
        ConsumerRow[] witness = (witnessRows ?? [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], F.Time.AddSeconds(8.5))]).ToArray();
        request = F.SetMember(request, "subject", member => With(member, subject, receipt, subjectMode, written ?? Stop.AddSeconds(0.75), outcome));
        return F.SetMember(request, "witness", member => With(member with { Registration = member.Registration! with { ScenarioId = "C18", ShutdownMode = witnessMode } }, witness, false, witnessMode, null, outcome) with
        {
            Completion = F.WithRows(member, witness).Completion! with { ScenarioId = "C18" }
        });
    }

    private static ConsumerMember With(ConsumerMember member, ConsumerRow[] rows, bool receipt, string? mode, DateTimeOffset? written, string outcome)
    {
        ConsumerMember relabeled = member with { Registration = member.Registration! with { ScenarioId = "C18", ShutdownMode = member.Registration.Role == "subject" ? mode : member.Registration.ShutdownMode } };
        ConsumerMember result = F.WithRows(relabeled, rows, false);
        if (!receipt) return result;
        ConsumerRegistration r = result.Registration!;
        ConsumerRow[] stops = result.Rows.Where(x => x.Kind == "stop_observed").ToArray();
        return result with
        {
            StopReceipt = new(r.RunId, r.ScenarioId, r.ConfigurationId, r.Phase, r.RepeatNumber, r.Role, r.InstanceId, r.JobName, r.PodUid, r.SourceCommit,
                result.Rows.Count, 1, result.Rows.LongCount(x => x.Kind == "processed"), stops.Length == 0 ? Stop : stops[0].Time, mode ?? "close",
                Stop.AddSeconds(0.1), written!.Value, outcome, written.Value)
        };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request, long committed = 110) => ConsumerJudgement.Evaluate(request, F.Read(committed)).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();

    [Fact]
    public void Given_StoppedSubject_When_Judged_Then_CompleteValidWithEveryStopKeyInOrder()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
            "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop"],
            block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("kill_count").ValueKind);
    }

    [Fact]
    public void Given_ConfigurationsOtherThanStop_When_Judged_Then_NoStopKeyIsEmitted()
    {
        JsonElement block = ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer;
        Assert.False(block.TryGetProperty("shutdown_margin", out _));
        Assert.False(block.TryGetProperty("consumer_errors", out _));
    }

    [Theory]
    [InlineData("kill_intent")]
    [InlineData("completion")]
    [InlineData("no_stop_observed")]
    [InlineData("two_stop_observed")]
    [InlineData("processed_after_stop")]
    public void Given_InvalidSubjectEnding_When_Judged_Then_StopInvalid(string shape)
    {
        ConsumerRow[] rows = shape switch
        {
            "kill_intent" => [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Kill(), StopRow(), F.Commit("subject", 110)],
            "no_stop_observed" => [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Commit("subject", 110)],
            "two_stop_observed" => [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), StopRow(Stop.AddSeconds(1)), F.Commit("subject", 110)],
            "processed_after_stop" => [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), F.Processed("subject", 101), F.Commit("subject", 110)],
            _ => [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), F.Commit("subject", 110)]
        };
        ConsumerJudgementRequest request = Build(rows, receipt: shape != "no_stop_observed" && shape != "two_stop_observed");
        if (shape == "completion") request = F.SetMember(request, "subject", member => member with { Completion = F.WithRows(member, member.Rows).Completion });
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_stop_invalid", Reasons(block));
    }

    [Fact]
    public void Given_WitnessWithoutCompletion_When_Judged_Then_StopInvalid()
    {
        ConsumerJudgementRequest request = F.SetMember(Build(), "witness", member => member with { Completion = null });
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_StopObservedWithoutReceipt_When_Judged_Then_IncompleteReceiptMissing()
    {
        JsonElement block = Judge(Build(receipt: false));
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_stop_receipt_missing"], Reasons(block));
    }

    [Fact]
    public void Given_NoReceiptAndShortFrontier_When_Judged_Then_TheSingleReasonIsFrontierShort()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), F.Commit("subject", 105)];
        JsonElement block = Judge(Build(subject, receipt: false), 105);
        Assert.Equal(["consumer_commit_frontier_short"], Reasons(block));
    }

    [Fact]
    public void Given_NoReceiptAndReadNotAttempted_When_Judged_Then_TheSingleReasonIsCompletionDeadline()
    {
        JsonElement block = ConsumerJudgement.Evaluate(Build(receipt: false), F.NotAttempted()).Consumer;
        Assert.Equal(["consumer_completion_deadline"], Reasons(block));
    }

    [Fact]
    public void Given_NoReceiptAndFailedOffsetRead_When_Judged_Then_TheSingleReasonIsEvidenceUnavailable()
    {
        ConsumerOffsetRead read = F.Read() with { Outcome = "kafka_exception", Offsets = [], ErrorCode = -185 };
        JsonElement block = ConsumerJudgement.Evaluate(Build(receipt: false), read).Consumer;
        Assert.Equal(["consumer_commit_evidence_unavailable"], Reasons(block));
    }

    [Fact]
    public void Given_SubjectInvalidAndNoReceipt_When_Judged_Then_InvalidWins()
    {
        ConsumerJudgementRequest request = Build([F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), F.Processed("subject", 101), F.Commit("subject", 110)], receipt: false);
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_SubjectHeldPartitionsAndWitnessTakesThemOnSameNode_When_Judged_Then_ReassignmentIsTimedFromStopObserved()
    {
        JsonElement reassignment = Judge(Build()).GetProperty("reassignment");
        Assert.Equal(4500000, reassignment.GetProperty("microseconds").GetInt64());
        Assert.Equal(JsonValueKind.Null, reassignment.GetProperty("unavailable_reason").ValueKind);
    }

    [Fact]
    public void Given_MembersOnDifferentNodes_When_Judged_Then_ReassignmentIsDifferentNodes()
    {
        ConsumerJudgementRequest request = F.SetMember(Build(), "witness", member => member with { Registration = member.Registration! with { NodeName = "n2" } });
        JsonElement reassignment = Judge(request).GetProperty("reassignment");
        Assert.Equal(JsonValueKind.Null, reassignment.GetProperty("microseconds").ValueKind);
        Assert.Equal("different_nodes", reassignment.GetProperty("unavailable_reason").GetString());
    }

    [Fact]
    public void Given_NoWitnessAssignmentAfterStop_When_Judged_Then_ReassignmentIsNoReassignment()
    {
        ConsumerJudgementRequest request = Build(witnessRows: [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o))]);
        JsonElement reassignment = Judge(request).GetProperty("reassignment");
        Assert.Equal(JsonValueKind.Null, reassignment.GetProperty("microseconds").ValueKind);
        Assert.Equal("no_reassignment", reassignment.GetProperty("unavailable_reason").GetString());
    }

    [Fact]
    public void Given_WitnessAssignedBeforeStop_When_Judged_Then_ItDoesNotCountAsReassignment()
    {
        ConsumerJudgementRequest request = Build(witnessRows: [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], Stop.AddTicks(-1))]);
        Assert.Equal("no_reassignment", Judge(request).GetProperty("reassignment").GetProperty("unavailable_reason").GetString());
    }

    [Fact]
    public void Given_WitnessAssignedAtStopInstant_When_Judged_Then_ItCountsWithZeroMicroseconds()
    {
        ConsumerJudgementRequest request = Build(witnessRows: [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], Stop)]);
        Assert.Equal(0, Judge(request).GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    private static ConsumerRow[] Witness(params ConsumerRow[] later) => [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o)), .. later];
    private static ConsumerRow[] Holding16() => [F.Assigned("subject", 0, Enumerable.Range(0, 16).ToArray()), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(), Part("subject", "revoked", Enumerable.Range(0, 16).ToArray(), Stop.AddSeconds(1)), F.Commit("subject", 110)];

    [Fact]
    public void Given_SubjectHolding16Partitions_When_WitnessAssignsFewerThenAllThenAllAgain_Then_TheEarliestRowHoldingEveryPartitionCounts()
    {
        ConsumerRow[] witness = Witness(Part("witness", "assigned", Enumerable.Range(0, 15).ToArray(), F.Time.AddSeconds(6)),
            Part("witness", "assigned", Enumerable.Range(0, 32).ToArray(), F.Time.AddSeconds(8.5)), Part("witness", "assigned", Enumerable.Range(0, 32).ToArray(), F.Time.AddSeconds(9)));
        // The revoked row after stop_observed is not part of what the subject held at that row, so Held is taken at stop_observed.
        Assert.Equal(4500000, Judge(Build(Holding16(), witness)).GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    [Fact]
    public void Given_SubjectHolding16Partitions_When_WitnessAssignsOnly15_Then_NoReassignment()
    {
        ConsumerRow[] witness = Witness(Part("witness", "assigned", Enumerable.Range(0, 15).ToArray(), F.Time.AddSeconds(6)));
        Assert.Equal("no_reassignment", Judge(Build(Holding16(), witness)).GetProperty("reassignment").GetProperty("unavailable_reason").GetString());
    }

    [Fact]
    public void Given_SubjectHoldingNothingAtStop_When_WitnessAssignsAfterStop_Then_TheFirstSuchRowCountsBecauseNothingIsMissing()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, []), F.Processed("subject", 100), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] witness = [F.Assigned("witness", 0, [0]), .. Enumerable.Range(101, 9).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [1], F.Time.AddSeconds(7))];
        Assert.Equal(3000000, Judge(Build(subject, witness)).GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    [Fact]
    public void Given_WitnessWithCompletionAndKillIntent_When_Judged_Then_StopInvalid()
    {
        ConsumerRow[] witness = Witness(F.Kill("witness"));
        JsonElement block = Judge(Build(witnessRows: witness));
        Assert.Equal(["consumer_stop_invalid"], Reasons(block));
    }

    [Fact]
    public void Given_CommitsOnlyBeforeStop_When_Judged_Then_NoEntryAfterStopIsCounted()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Commit("subject", 110), StopRow()];
        Assert.Equal(0, Judge(Build(subject, Witness())).GetProperty("subject_commit_entries_after_stop").GetInt32());
    }

    [Fact]
    public void Given_CommitBeforeAndAfterStop_When_Judged_Then_OnlyTheLaterOneCounts()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Commit("subject", 110), StopRow(), F.Commit("subject", 110)];
        Assert.Equal(1, Judge(Build(subject, Witness())).GetProperty("subject_commit_entries_after_stop").GetInt32());
    }

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 0)]
    [InlineData(9, 0)]
    [InlineData(10, 1)]
    [InlineData(19, 1)]
    [InlineData(-1, -1)]
    [InlineData(-9, -1)]
    [InlineData(-10, -1)]
    [InlineData(-11, -2)]
    public void Given_ProcessEndTicksFromStop_When_Judged_Then_MicrosecondsRoundDown(long ticks, long microseconds)
    {
        JsonElement margin = Judge(Build(processEnd: Stop.AddTicks(ticks))).GetProperty("shutdown_margin");
        Assert.Equal(microseconds, margin.GetProperty("process_end_microseconds").GetInt64());
    }

    [Fact]
    public void Given_ReceiptWrittenAtStopInstant_When_Judged_Then_ReceiptMicrosecondsIsZero() =>
        Assert.Equal(0, Judge(Build(written: Stop)).GetProperty("shutdown_margin").GetProperty("receipt_microseconds").GetInt64());

    [Fact]
    public void Given_ReceiptAndMatchingProcessEnd_When_Judged_Then_MarginsAreFlooredMicroseconds()
    {
        DateTimeOffset stop = F.Time.AddSeconds(4.25);
        JsonElement margin = Judge(Build([F.Assigned("subject", 0, [0]), F.Processed("subject", 100), F.Processed("subject", 101), StopRow(stop), F.Commit("subject", 110)],
            processEnd: F.Time.AddSeconds(5), written: F.Time.AddSeconds(5))).GetProperty("shutdown_margin");
        Assert.Equal(["shutdown_outcome", "receipt_microseconds", "process_end_microseconds"], margin.EnumerateObject().Select(p => p.Name));
        Assert.Equal("ok", margin.GetProperty("shutdown_outcome").GetString());
        Assert.Equal(750000, margin.GetProperty("receipt_microseconds").GetInt64());
        Assert.Equal(750000, margin.GetProperty("process_end_microseconds").GetInt64());
    }

    [Fact]
    public void Given_ProcessEndBeforeStopWithinOneSecond_When_Judged_Then_TheNegativeValueIsFlooredNotTruncated()
    {
        // The end has one-second precision, so it can precede stop_observed. 1 tick below zero floors to -1 microsecond.
        JsonElement margin = Judge(Build(processEnd: Stop.AddTicks(-1))).GetProperty("shutdown_margin");
        Assert.Equal(-1, margin.GetProperty("process_end_microseconds").GetInt64());
    }

    [Theory]
    [InlineData("other-uid")]
    [InlineData(null)]
    public void Given_ProcessEndOfAnotherPod_When_Judged_Then_ProcessEndIsNullAndTheRestIsUnchanged(string? uid)
    {
        JsonElement block = Judge(Build(processEnd: F.Time.AddSeconds(5), podUid: uid));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        JsonElement margin = block.GetProperty("shutdown_margin");
        Assert.Equal(JsonValueKind.Null, margin.GetProperty("process_end_microseconds").ValueKind);
        Assert.Equal(750000, margin.GetProperty("receipt_microseconds").GetInt64());
    }

    [Theory]
    [InlineData("failed")]
    [InlineData("timed_out")]
    public void Given_NonOkShutdownOutcome_When_Judged_Then_TheRepeatStillCountsAndTheOutcomeIsRecorded(string outcome)
    {
        JsonElement block = Judge(Build(outcome: outcome));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(outcome, block.GetProperty("shutdown_margin").GetProperty("shutdown_outcome").GetString());
    }

    [Fact]
    public void Given_ErrorsEventsAndCommitsAfterStop_When_Judged_Then_TheyAreCountedPerMember()
    {
        ConsumerRow[] subject =
        [
            F.Assigned("subject", 0, [0]), Part("subject", "assigned", [0], F.Time.AddSeconds(2)), Part("subject", "revoked", [0], F.Time.AddSeconds(3)),
            F.Processed("subject", 100), Error("subject"), Error("subject"), StopRow(),
            F.Commit("subject", 110), F.Commit("subject", 110, 0, 0, 1), F.Commit("subject", 110), F.Commit("subject", 110, 0, 1, 0),
            new("commit", "subject", 0, F.Time.AddSeconds(5), Source: "callback", Outcome: "callback", Offsets: [new ConsumerCommitOffset("other-topic", 0, 110), new ConsumerCommitOffset("document-events", 0, -1001)])
        ];
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(101, 9).Select(o => F.Processed("witness", o)), Part("witness", "assigned", [0], F.Time.AddSeconds(8.5))];
        JsonElement block = Judge(Build(subject, witness));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal("""{"subject":2,"witness":0}""", block.GetProperty("consumer_errors").GetRawText());
        Assert.Equal("""{"subject":{"assigned":1,"revoked":1,"lost":0},"witness":{"assigned":1,"revoked":0,"lost":0}}""", block.GetProperty("partition_events").GetRawText());
        Assert.Equal(2, block.GetProperty("subject_commit_entries_after_stop").GetInt32());
    }

    [Fact]
    public void Given_LostEventsAfterTheFirstAssignment_When_Judged_Then_TheyAreCountedAsLost()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), Part("subject", "lost", [0], F.Time.AddSeconds(2)), Part("subject", "lost", [0], F.Time.AddSeconds(3)),
            F.Processed("subject", 100), StopRow(), F.Commit("subject", 110)];
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), .. Enumerable.Range(101, 9).Select(o => F.Processed("witness", o)), Part("witness", "lost", [0], F.Time.AddSeconds(8)), Part("witness", "assigned", [0], F.Time.AddSeconds(8.5))];
        Assert.Equal("""{"subject":{"assigned":0,"revoked":0,"lost":2},"witness":{"assigned":1,"revoked":0,"lost":1}}""", Judge(Build(subject, witness)).GetProperty("partition_events").GetRawText());
    }

    [Theory]
    [InlineData(0, 1)]
    [InlineData(-1, 0)]
    [InlineData(-1001, 0)]
    public void Given_CommitEntryAtOffsetBoundary_When_Judged_Then_OnlyOffsetsOfAtLeastZeroCount(long offset, int counted)
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), F.Commit("subject", 110), F.Commit("subject", offset)];
        Assert.Equal(1 + counted, Judge(Build(subject, Witness())).GetProperty("subject_commit_entries_after_stop").GetInt32());
    }

    [Fact]
    public void Given_NoProcessedRowBeforeStop_When_Judged_Then_IncompleteStopBeforeProcessing()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), StopRow(), F.Commit("subject", 110)];
        JsonElement block = Judge(Build(subject, [F.Assigned("witness", 0, []), .. Enumerable.Range(100, 10).Select(o => F.Processed("witness", o))]));
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_stop_before_processing"], Reasons(block));
    }

    [Fact]
    public void Given_NoProcessedRowBeforeStopAndShortFrontier_When_Judged_Then_StopBeforeProcessingStillWins()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), StopRow(), F.Commit("subject", 105)];
        JsonElement block = Judge(Build(subject, [F.Assigned("witness", 0, []), .. Enumerable.Range(100, 10).Select(o => F.Processed("witness", o))]), 105);
        Assert.Equal(["consumer_stop_before_processing"], Reasons(block));
    }

    [Fact]
    public void Given_OneProcessedRowBeforeStop_When_Judged_Then_StopBeforeProcessingIsNotGiven()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), F.Processed("subject", 100), StopRow(), F.Commit("subject", 110)];
        JsonElement block = Judge(Build(subject, [F.Assigned("witness", 0, []), .. Enumerable.Range(101, 9).Select(o => F.Processed("witness", o))]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Empty(Reasons(block));
    }

    [Fact]
    public void Given_StopBeforeProcessingAndNoReceipt_When_Judged_Then_StopBeforeProcessingWins()
    {
        ConsumerRow[] subject = [F.Assigned("subject", 0, [0]), StopRow(), F.Commit("subject", 110)];
        Assert.Equal(["consumer_stop_before_processing"], Reasons(Judge(Build(subject, [F.Assigned("witness", 0, []), .. Enumerable.Range(100, 10).Select(o => F.Processed("witness", o))], receipt: false))));
    }

    [Theory]
    [InlineData(true, "stop_receipt")]
    [InlineData(false, "none")]
    public void Given_SubjectWithOrWithoutReceipt_When_Judged_Then_EndingIsStopReceiptOrNone(bool receipt, string ending)
    {
        JsonElement[] members = Judge(Build(receipt: receipt)).GetProperty("members").EnumerateArray().ToArray();
        Assert.Equal(MemberRoles, members.Select(m => m.GetProperty("role").GetString()));
        Assert.Equal(ending, members[0].GetProperty("ending").GetString());
        Assert.Equal("completion_receipt", members[1].GetProperty("ending").GetString());
    }

    [Fact]
    public void Given_OtherScenarios_When_Judged_Then_EndingIsAsBefore()
    {
        JsonElement[] members = ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer.GetProperty("members").EnumerateArray().ToArray();
        Assert.All(members, m => Assert.Equal("completion_receipt", m.GetProperty("ending").GetString()));
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("wrong_value")]
    [InlineData("witness_has_mode")]
    public void Given_WrongShutdownMode_When_Judged_Then_ConfigurationMismatch(string shape)
    {
        ConsumerJudgementRequest request = shape switch
        {
            "missing" => F.SetMember(Build(), "subject", member => member with { Registration = member.Registration! with { ShutdownMode = null } }),
            "wrong_value" => Build(subjectMode: "dispose"),
            _ => Build(witnessMode: "close")
        };
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_configuration_mismatch", Reasons(block));
    }

    [Fact]
    public void Given_StopRecordsOfAnotherScenario_When_Judged_Then_TheStopItemIsNotApplied()
    {
        ConsumerJudgementRequest request = F.Create();
        JsonElement block = ConsumerJudgement.Evaluate(request with { Plan = request.Plan with { ShutdownMode = null } }, F.Read()).Consumer;
        Assert.False(block.TryGetProperty("reassignment", out _));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
    }
}
