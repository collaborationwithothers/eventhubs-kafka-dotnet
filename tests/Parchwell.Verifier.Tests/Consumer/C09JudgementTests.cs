using System.Globalization;
using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Results;
using Parchwell.Verifier.Common.Window;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Parchwell.Verifier.VerifyRun.Consumer.Offsets;
using Parchwell.Verifier.VerifyRun.Input;
using Parchwell.Verifier.VerifyRun.Window;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The C09 judgement (ADR-022 Amendment 4; plan c09-run of issue 1066, tests V2 to V6). Times are microseconds after a whole second T.</summary>
public sealed class C09JudgementTests
{
    private const string Subject = "subject", Witness = "witness";

    /// <summary>One message that a member processed and, in C1, committed with a call that started at <c>Start</c>.</summary>
    private sealed record Message(string Member, long Start, long Duration = 10_000, int Partition = 0, string Outcome = "returned", int Code = 0);

    private static DateTimeOffset At(long microseconds) => F.Time.AddTicks(microseconds * 10);

    private static Message[] Every(int count, long step, long duration = 10_000, string member = Subject, int partition = 0, long from = 0) =>
        Enumerable.Range(0, count).Select(i => new Message(member, from + i * step, duration, partition)).ToArray();

    /// <summary>
    /// A stopped C09 repeat. The subject holds partitions 0 to 15 and the witness 16. Each message takes the next offset of its partition from 100. The witness's last callback reports the end of each
    /// partition's window, which is what the group offset read returns.
    /// </summary>
    private static (ConsumerJudgementRequest Request, ConsumerOffsetRead Read) Repeat(IEnumerable<Message> messages, string configuration = "C1", long stop = 1_000_000_000,
        long? windowEnd = null, long[]? closeCommits = null, ConsumerRow[]? subjectExtra = null, ConsumerRow[]? witnessExtra = null)
    {
        Message[] all = messages.ToArray();
        ConsumerJudgementRequest request = F.Create();
        var next = new Dictionary<int, long> { [0] = 100 };
        var rows = new Dictionary<string, List<ConsumerRow>>
        {
            [Subject] = [F.Assigned(Subject, 0, Enumerable.Range(0, 16).ToArray())],
            [Witness] = [F.Assigned(Witness, 0, [16])]
        };
        var ledger = new List<LedgerRow>();
        var consumed = new List<ConsumedRecord>();
        foreach (Message message in all)
        {
            long offset = next.GetValueOrDefault(message.Partition, 100);
            next[message.Partition] = offset + 1;
            int number = message.Partition * 1000 + (int)offset;
            rows[message.Member].Add(F.Processed(message.Member, number) with { Partition = message.Partition, Offset = offset, Time = At(message.Start), ProcessingStartedUtc = At(message.Start) });
            ledger.Add(F.Ledger(number));
            consumed.Add(F.Consumed(number) with { Partition = message.Partition, Offset = offset });
            if (configuration == "C1") rows[message.Member].Add(Explicit(message, offset + 1));
        }
        rows[Subject].AddRange(subjectExtra ?? []);
        rows[Witness].AddRange(witnessExtra ?? []);
        rows[Subject].Add(ConsumerStopJudgementTests.StopRow(At(stop)));
        rows[Subject].AddRange((closeCommits ?? []).Select(offset => F.Commit(Subject, offset)));
        int[] partitions = [.. next.Keys.Order()];
        var window = partitions.Select(p => new PartitionWindow(p, 100, p == 0 && windowEnd is long end ? end : next[p])).ToArray();
        rows[Witness].Add(ConsumerStopJudgementTests.Part(Witness, "assigned", [.. Enumerable.Range(0, 17)], At(stop + 8_000_000)));
        rows[Witness].AddRange(window.Where(w => w.End > w.Start).Select(w => F.Commit(Witness, w.End, w.Partition)));
        request = request with
        {
            ScenarioId = "C09", ConfigurationId = configuration, Phase = configuration, SubjectPodUid = "subject-uid",
            Plan = request.Plan with { ShutdownMode = "close" },
            Window = new RunWindow(window.Select(w => new PartitionHigh(w.Partition, w.Start)).ToArray(), window.ToDictionary(w => w.Partition, w => w.End), window, [], true),
            LedgerRows = ledger, ConsumedRecords = consumed
        };
        foreach (string role in new[] { Subject, Witness })
            request = F.SetMember(request, role, member => F.WithRows(member with
            {
                Registration = member.Registration! with { ScenarioId = "C09", ConfigurationId = configuration, Phase = configuration, ShutdownMode = role == Subject ? "close" : null }
            }, rows[role], role == Witness));
        request = F.SetMember(request, Subject, member =>
        {
            ConsumerRegistration r = member.Registration!;
            return member with
            {
                StopReceipt = new(r.RunId, r.ScenarioId, r.ConfigurationId, r.Phase, r.RepeatNumber, r.Role, r.InstanceId, r.JobName, r.PodUid, r.SourceCommit,
                    member.Rows.Count, 1, member.Rows.LongCount(x => x.Kind == "processed"), At(stop), "close", At(stop), At(stop), "ok", At(stop))
            };
        });
        var read = new ConsumerOffsetRead("success", partitions, At(stop + 9_000_000), At(stop + 9_000_001), 0,
            window.Select(w => new ConsumerObservedOffset(w.Partition, w.End > w.Start ? w.End : -1001, 0)).ToArray());
        return (request with { DeadlineInstant = At(stop + 100_000_000) }, read);
    }

    private static ConsumerRow Explicit(Message message, long offset)
    {
        var entry = new ConsumerCommitOffset("document-events", message.Partition, offset);
        bool request = message.Outcome == "request_exception", partition = message.Outcome == "partition_exception";
        ConsumerCommitOffset[] offsets = request ? [] : [entry with { ErrorCode = partition ? message.Code : 0 }];
        return new("commit", message.Member, 0, At(message.Start + message.Duration), Source: "explicit", Outcome: message.Outcome, ErrorCode: request ? message.Code : 0,
            ErrorReason: request ? "synthetic" : null, Submitted: [entry], Offsets: offsets, CommitStartedUtc: At(message.Start), CommitEndedUtc: At(message.Start + message.Duration));
    }

    private static ConsumerRow Statistics(string member, long? reportSecond, long? throttle = 0, long? requests = 1, long? count = 0) =>
        new("commit_statistics", member, 0, F.Time, ReportTime: reportSecond is long second ? F.Time.ToUnixTimeSeconds() + second : null,
            OffsetCommitRequests: requests, ThrottleMaxMs: throttle, ThrottleCount: count);

    private static ConsumerJudgementRequest Rows(ConsumerJudgementRequest request, string role, Action<List<ConsumerRow>> change) =>
        F.SetMember(request, role, member =>
        {
            var rows = member.Rows.ToList();
            change(rows);
            return member with { Rows = rows.Select((row, index) => row with { RowSequence = index, InstanceId = role }).ToArray() };
        });

    private static ConsumerJudgementResult Judge((ConsumerJudgementRequest Request, ConsumerOffsetRead Read) repeat) => ConsumerJudgement.Evaluate(repeat.Request, repeat.Read);
    private static JsonElement Block((ConsumerJudgementRequest Request, ConsumerOffsetRead Read) repeat) => Judge(repeat).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static string Json(JsonElement block, params string[] path) => path.Aggregate(block, (element, name) => element.GetProperty(name)).GetRawText();

    private static string State(params Message[] messages) => Block(Repeat(messages)).GetProperty("c09").GetProperty("rate").GetProperty("state").GetString()!;

    // Three calls of the subject and one of the witness; rows of the subject are assigned 0, processed 1, commit 2, processed 3, commit 4, processed 5, commit 6, stop 7.
    private static (ConsumerJudgementRequest Request, ConsumerOffsetRead Read) Small(string configuration = "C1") =>
        Repeat([.. Every(3, 1_000_000), new Message(Witness, 500_000, Partition: 16)], configuration, closeCommits: configuration == "C0" ? [103] : null);

    [Theory]
    [InlineData("processed_after_processed", 1)]
    [InlineData("commit_of_offset_plus_2", 1)]
    [InlineData("commit_of_offset_plus_2", 2)]
    [InlineData("commit_of_another_partition", 1)]
    [InlineData("commit_of_another_topic", 1)]
    [InlineData("two_commits_after_one_message", 3)]
    [InlineData("commit_first", 1)]
    [InlineData("end_before_start", 2)]
    [InlineData("processed_before_stop", 5)]
    [InlineData("stop_between_message_and_commit", 5)]
    public void Given_ExplicitRowsOutOfOrder_When_Judged_Then_TheRepeatIsInvalid(string fault, long rowSequence)
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Subject, rows =>
        {
            ConsumerRow commit = rows[2];
            ConsumerCommitOffset submitted = commit.Submitted![0];
            switch (fault)
            {
                case "processed_after_processed": rows.RemoveAt(2); break;
                case "commit_of_offset_plus_2": rows[2] = commit with { Submitted = [submitted with { Offset = submitted.Offset + 1 }] }; break;
                case "commit_of_another_partition": rows[2] = commit with { Submitted = [submitted with { Partition = 1 }] }; break;
                case "commit_of_another_topic": rows[2] = commit with { Submitted = [submitted with { Topic = "other" }] }; break;
                case "two_commits_after_one_message": rows.Insert(3, commit); break;
                case "commit_first": rows.Insert(1, commit); break;
                case "stop_between_message_and_commit": (rows[6], rows[7]) = (rows[7], rows[6]); break;
                case "end_before_start": rows[2] = commit with { CommitEndedUtc = commit.CommitStartedUtc!.Value.AddTicks(-1) }; break;
                default: rows.RemoveAt(6); break;
            }
        });
        JsonElement block = ConsumerJudgement.Evaluate(request, read).Consumer;
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_explicit_commit_record_invalid", Reasons(block));
        JsonElement[] found = block.GetProperty("diagnostics").EnumerateArray().Where(d => d.GetProperty("reason").GetString() == "consumer_explicit_commit_record_invalid").ToArray();
        Assert.Contains(found, d => d.GetProperty("row_sequence").GetInt64() == rowSequence);
        Assert.False(block.TryGetProperty("c09", out _));
    }

    [Fact]
    public void Given_TheWitnesssLastMessageWithoutACommit_When_Judged_Then_TheRepeatIsInvalid()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Witness, rows => rows.RemoveAll(r => r.Source == "explicit"));
        Assert.Contains("consumer_explicit_commit_record_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    [Fact]
    public void Given_AnExplicitRowInC0_When_Judged_Then_TheRepeatIsInvalid()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small("C0");
        request = Rows(request, Subject, rows => rows.Insert(2, Explicit(new Message(Subject, 0), 101)));
        Assert.Equal(["consumer_explicit_commit_record_invalid"], Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    [Theory]
    [InlineData("end_equals_start")]
    [InlineData("statistics_between")]
    [InlineData("callback_between")]
    public void Given_RowsThatKeepTheOrder_When_Judged_Then_TheRepeatIsValid(string shape)
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Subject, rows =>
        {
            if (shape == "end_equals_start") rows[2] = rows[2] with { CommitEndedUtc = rows[2].CommitStartedUtc };
            else rows.Insert(2, shape == "statistics_between" ? Statistics(Subject, 0) : F.Commit(Subject, 101));
        });
        // Three calls do not reach the rate, so this is the only reason: no invalid condition applies.
        Assert.Equal(["consumer_commit_rate_not_reached"], Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    /// <summary>The subject's last row is a processed row of offset 103, and it wrote nothing after it.</summary>
    private static (ConsumerJudgementRequest Request, ConsumerOffsetRead Read) Unfinished(string configuration = "C1", bool witnessReachesEnd = true)
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Repeat([.. Every(4, 1_000_000), new Message(Witness, 500_000, Partition: 16)], configuration);
        request = Rows(request, Subject, rows =>
        {
            rows.RemoveAll(r => r.Kind == "stop_observed");
            if (configuration == "C1") rows.RemoveAt(rows.Count - 1);
        });
        request = F.SetMember(request, Subject, member => member with { StopReceipt = null });
        if (!witnessReachesEnd)
        {
            request = Rows(request, Witness, rows => rows.RemoveAll(r => r.Source == "callback" && r.Offsets![0].Partition == 0));
            read = read with { Offsets = read.Offsets.Select(o => o.Partition == 0 ? o with { Offset = 103 } : o).ToArray() };
        }
        return (request, read);
    }

    [Fact]
    public void Given_AnUnfinishedCommit_When_Judged_Then_TheRepeatIsIncompleteForIt()
    {
        JsonElement block = Block(Unfinished());
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_commit_unresolved_at_stop"], Reasons(block));
        Assert.False(block.TryGetProperty("c09", out _));
    }

    [Theory]
    [InlineData("another_pod_uid")]
    [InlineData("no_pod_uid")]
    [InlineData("kill_intent")]
    [InlineData("completion")]
    [InlineData("stop_receipt")]
    [InlineData("row_after_processed")]
    [InlineData("stop_row_before_processed")]
    public void Given_AnEndingThatIsNotAnUnfinishedCommit_When_Judged_Then_TheStopIsInvalid(string fault)
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Unfinished();
        ConsumerStopReceipt receipt = Small().Request.Artifacts.Members.Single(m => m.Registration!.Role == Subject).StopReceipt!;
        request = fault switch
        {
            "another_pod_uid" => request with { SubjectPodUid = "other-uid" },
            "no_pod_uid" => request with { SubjectPodUid = null },
            "kill_intent" => Rows(request, Subject, rows => rows.Insert(1, F.Kill())),
            "completion" => F.SetMember(request, Subject, member => member with { Completion = F.WithRows(member, member.Rows).Completion }),
            "stop_receipt" => F.SetMember(request, Subject, member => member with { StopReceipt = receipt }),
            "stop_row_before_processed" => Rows(request, Subject, rows => rows.Insert(1, ConsumerStopJudgementTests.StopRow(At(0)))),
            _ => Rows(request, Subject, rows => rows.Add(Statistics(Subject, 0)))
        };
        Assert.Contains("consumer_stop_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    [Fact]
    public void Given_TheSameRecordInC0_When_Judged_Then_TheStopIsInvalid() =>
        Assert.Equal(["consumer_stop_invalid"], Reasons(Block(Unfinished("C0"))));

    [Fact]
    public void Given_AnUnfinishedCommitThatTheGroupOffsetDisagreesWith_When_Judged_Then_TheDisagreementWins()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Unfinished(witnessReachesEnd: false);
        read = read with { Offsets = read.Offsets.Select(o => o.Partition == 0 ? o with { Offset = 104 } : o).ToArray() };
        JsonElement block = ConsumerJudgement.Evaluate(request, read).Consumer;
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_commit_record_disagreement"], Reasons(block));
    }

    [Fact]
    public void Given_AnUnfinishedCommitAndAShortFrontier_When_Judged_Then_TheUnfinishedCommitWins() =>
        Assert.Equal(["consumer_commit_unresolved_at_stop"], Reasons(Block(Unfinished(witnessReachesEnd: false))));

    [Theory]
    [InlineData(9_990_000, "above_limit")]
    [InlineData(9_990_001, "demand_above_limit")]
    public void Given_21CallsAtTheIntervalsEdge_When_Judged_Then_TheStateTurnsOnOneMicrosecond(long lastStart, string state) =>
        Assert.Equal(state, State([.. Every(20, 499_500), new Message(Subject, lastStart)]));

    // 20 steps of 510 ms less the 10 ms of each of the first 20 calls are exactly 10 s outside commit calls.
    [Theory]
    [InlineData(10_200_000, "demand_above_limit")]
    [InlineData(10_200_001, "not_reached")]
    public void Given_21CallsAtTheDemandEdge_When_Judged_Then_TheStateTurnsOnOneMicrosecond(long lastStart, string state) =>
        Assert.Equal(state, State([.. Every(20, 510_000), new Message(Subject, lastStart)]));

    [Theory]
    [InlineData(9_990_000, 21)]
    [InlineData(9_990_001, 20)]
    public void Given_21CallsAtTheIntervalsEdge_When_Judged_Then_TheMaximumCountsBothEnds(long lastStart, int maximum) =>
        Assert.Equal(maximum, Block(Repeat([.. Every(20, 499_500), new Message(Subject, lastStart)])).GetProperty("c09").GetProperty("rate").GetProperty("max_successful_in_10_s").GetInt32());

    // The set's last call ends at T + 12.5 s and its first at T + 0.5 s: a report must reach the last one.
    [Theory]
    [InlineData(12, Unavailable)]
    [InlineData(13, NoneRecorded)]
    public void Given_ADemandSet_When_Judged_Then_TheReportMustReachItsLastCall(long reportSecond, string throttle) =>
        Assert.Equal(throttle, Throttle(Every(21, 600_000, 500_000), [Statistics(Subject, reportSecond)]));

    [Theory]
    [InlineData(new[] { 0, 25 }, 25)]
    [InlineData(new[] { 0, 0 }, 0)]
    public void Given_APartitionExceptionsEntries_When_Judged_Then_TheFirstNonzeroCodeCounts(int[] codes, int code)
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Subject, rows => rows[2] = rows[2] with
        {
            Outcome = "partition_exception", Offsets = codes.Select(c => rows[2].Submitted![0] with { ErrorCode = c }).ToArray()
        });
        JsonElement block = ConsumerJudgement.Evaluate(request, read).Consumer;
        Assert.Equal($$"""[{"error_code":{{code}},"count":1}]""", Json(block, "c09", "client", "failed"));
    }

    [Fact]
    public void Given_ASubjectWithoutRows_When_Judged_Then_TheRepeatIsInvalid()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = F.SetMember(request, Subject, member => member with { Rows = [], StopReceipt = null, RecordInvalid = true });
        Assert.Contains("consumer_record_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    // A witness commits on its own partition 16 first, and on the subject's partition 0 after the takeover.
    [Fact]
    public void Given_AMemberThatCommitsAHigherPartitionFirst_When_Judged_Then_ItsPartitionsAreAscending()
    {
        JsonElement block = Block(Repeat([.. Every(3, 1_000_000), new Message(Witness, 500_000, Partition: 16), new Message(Witness, 5_000_000)]));
        JsonElement[] partitions = block.GetProperty("c09").GetProperty("members").GetProperty("witness").GetProperty("partitions").EnumerateArray().ToArray();
        Assert.Equal([0, 16], partitions.Select(p => p.GetProperty("partition").GetInt32()).ToArray());
        Assert.Equal([1, 1], partitions.Select(p => p.GetProperty("calls").GetInt32()).ToArray());
        Assert.Equal([1, 1], partitions.Select(p => p.GetProperty("successful").GetInt32()).ToArray());
        Assert.Equal([1, 1], partitions.Select(p => p.GetProperty("max_successful_in_10_s").GetInt32()).ToArray());
        Assert.Equal([10_000, 10_000], partitions.Select(p => p.GetProperty("span_microseconds").GetInt32()).ToArray());
    }

    // A call longer than the interval does not both start and end inside the same interval of 10 s.
    [Theory]
    [InlineData(10_000_000, 1)]
    [InlineData(10_000_001, 0)]
    public void Given_OneSlowCall_When_Judged_Then_ItCountsOnlyWithinTheInterval(long duration, int maximum) =>
        Assert.Equal(maximum, Block(Repeat([new Message(Subject, 0, duration)])).GetProperty("c09").GetProperty("rate").GetProperty("max_successful_in_10_s").GetInt32());

    // A stop row has partition 0 and offset 0, so a commit of offset 1 matches its numbers without being a commit after a message.
    [Fact]
    public void Given_ACommitAfterTheStopRow_When_Judged_Then_ItIsAFault()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Subject, rows => rows.Add(Explicit(new Message(Subject, 0), 1)));
        Assert.Contains("consumer_explicit_commit_record_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    [Fact]
    public void Given_AnUnfinishedCommitAfterAnEarlierMessageWithoutACommit_When_Judged_Then_TheRepeatIsInvalid()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Unfinished();
        request = Rows(request, Subject, rows => rows.RemoveAt(2));
        Assert.Contains("consumer_explicit_commit_record_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    // The role is a condition of its own: a witness whose pod uid were the one the workflow gave still has no unfinished commit.
    [Fact]
    public void Given_AWitnessThatEndsInAProcessedRow_When_Judged_Then_ItIsNotAnUnfinishedCommit()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Witness, rows => rows.RemoveRange(rows.FindIndex(r => r.Source == "explicit"), rows.Count - rows.FindIndex(r => r.Source == "explicit")));
        request = request with { SubjectPodUid = request.Artifacts.Members.Single(m => m.Registration!.Role == Witness).Registration!.PodUid };
        request = F.SetMember(request, Witness, member => member with { Completion = null });
        Assert.Contains("consumer_explicit_commit_record_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    [Fact]
    public void Given_TheSameEndingInAnotherStopScenario_When_Judged_Then_ThereIsNoUnfinishedCommit()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Unfinished();
        request = request with { ScenarioId = "C18" };
        foreach (string role in new[] { Subject, Witness })
            request = F.SetMember(request, role, member => member with { Registration = member.Registration! with { ScenarioId = "C18" } });
        Assert.DoesNotContain("consumer_commit_unresolved_at_stop", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    [Fact]
    public void Given_AnUnfinishedCommitBeforeTheFinalJudgement_When_Judged_Then_NoReasonIsGivenYet()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Unfinished();
        Assert.DoesNotContain("consumer_commit_unresolved_at_stop", Reasons(ConsumerJudgement.Evaluate(request, read, final: false).Consumer));
    }

    [Fact]
    public void Given_ARateNotReachedBeforeTheFinalJudgement_When_Judged_Then_NoReasonIsGivenYet()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        Assert.DoesNotContain("consumer_commit_rate_not_reached", Reasons(ConsumerJudgement.Evaluate(request, read, final: false).Consumer));
    }

    // An invalid record without a stop row: C09's own reasons read that row, so they must not run.
    [Fact]
    public void Given_AStopReceiptWithoutAStopRow_When_Judged_Then_TheRepeatIsInvalid()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small("C0");
        request = Rows(request, Subject, rows => rows.RemoveAll(r => r.Kind == "stop_observed"));
        Assert.Contains("consumer_stop_invalid", Reasons(ConsumerJudgement.Evaluate(request, read).Consumer));
    }

    // The verifier's own block: an invalid repeat has no c09 key, also when the read was not attempted.
    [Fact]
    public void Given_AnInvalidRecordAndNoOffsetRead_When_Judged_Then_TheBlockHasNoC09()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        request = Rows(request, Subject, rows => rows.RemoveAt(2));
        JsonElement block = ConsumerJudgement.Evaluate(request, read with { Outcome = "not_attempted" }).Consumer;
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.False(block.TryGetProperty("c09", out _));
    }

    [Fact]
    public void Given_ADemandSetOfTheWitnessAlone_When_Judged_Then_TheStateIsDemandAboveLimit() =>
        Assert.Equal("demand_above_limit", State([.. Every(2, 1_000_000), .. Every(21, 600_000, 500_000, Witness, 16)]));

    [Fact]
    public void Given_FailuresWithTheHigherCodeFirst_When_Judged_Then_TheCodesAreAscending() =>
        Assert.Equal("""[{"error_code":16,"count":1},{"error_code":25,"count":1}]""", Json(Block(Repeat([
            new Message(Subject, 0, Outcome: "request_exception", Code: 25), new Message(Subject, 1_000_000, Outcome: "request_exception", Code: 16)])), "c09", "client", "failed"));

    [Fact]
    public void Given_TheLongestCallFirst_When_Judged_Then_TheDurationsAreOrdered()
    {
        JsonElement block = Block(Repeat([new Message(Subject, 0, 100_000), new Message(Subject, 1_000_000, 7_000),
            new Message(Subject, 2_000_000, 5_000), new Message(Subject, 3_000_000, 6_000)]));
        Assert.Equal("6500", Json(block, "c09", "client", "duration_microseconds_median"));
        Assert.Equal("100000", Json(block, "c09", "client", "duration_microseconds_max"));
    }

    [Fact]
    public void Given_TheHigherPartitionFirst_When_Judged_Then_EachLastCommitEntryIsItsOwnAndAscending()
    {
        JsonElement[] entries = Block(Repeat([new Message(Subject, 0, Partition: 1), new Message(Subject, 1_000_000, 20_000)], stop: 5_000_000))
            .GetProperty("c09").GetProperty("last_commit").EnumerateArray().ToArray();
        Assert.Equal([0, 1], entries.Select(e => e.GetProperty("partition").GetInt32()).ToArray());
        Assert.Equal([20_000, 10_000], entries.Select(e => e.GetProperty("last_commit_microseconds").GetInt32()).ToArray());
        Assert.Equal([1, 1], entries.Select(e => e.GetProperty("successful_in_last_10_s").GetInt32()).ToArray());
    }

    [Theory]
    [InlineData(63, 63)]
    [InlineData(64, 64)]
    [InlineData(65, 64)]
    public void Given_ManyErrorCodes_When_Judged_Then_TheBlockHoldsAtMost64(int codes, int listed)
    {
        ConsumerRow[] errors = Enumerable.Range(1, codes).Select(code => ConsumerStopJudgementTests.Error(Witness) with { ErrorCode = code }).ToArray();
        JsonElement block = Block(Repeat(Every(21, 100_000), witnessExtra: errors));
        Assert.Equal(listed, block.GetProperty("c09").GetProperty("members").GetProperty("witness").GetProperty("consumer_error_codes").GetArrayLength());
    }

    [Theory]
    [InlineData("entry_error")]
    [InlineData("row_error")]
    [InlineData("another_topic")]
    [InlineData("negative_offset")]
    public void Given_ACommitEntryThatDidNotCommit_When_Judged_Then_ItIsNotTheHighestCommitted(string fault)
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Repeat(Every(5, 1_000_000), "C0");
        ConsumerRow commit = fault switch
        {
            "entry_error" => F.Commit(Subject, 105, entryError: 25),
            "row_error" => F.Commit(Subject, 105, rowError: 16),
            "another_topic" => F.Commit(Subject, 105) with { Offsets = [new ConsumerCommitOffset("other", 0, 105)] },
            _ => F.Commit(Subject, -1001)
        };
        request = Rows(request, Subject, rows => rows.Add(commit));
        JsonElement entry = ConsumerJudgement.Evaluate(request, read).Consumer.GetProperty("c09").GetProperty("last_commit")[0];
        Assert.Equal(("null", "5"), (Json(entry, "highest_committed_offset"), Json(entry, "processed_not_committed")));
    }

    [Fact]
    public void Given_TwoPartitions_When_Judged_Then_EachEntryHoldsItsOwnCommittedOffset()
    {
        JsonElement block = Block(Repeat([.. Every(21, 100_000), .. Every(30, 100_000, partition: 1, from: 5_000_000)]));
        Assert.Equal([121L, 130L], block.GetProperty("c09").GetProperty("last_commit").EnumerateArray().Select(e => e.GetProperty("highest_committed_offset").GetInt64()));
    }

    [Fact]
    public void Given_AMessageProcessedTwice_When_Judged_Then_ItCountsOnce()
    {
        ConsumerRow again = F.Processed(Subject, 104) with { Offset = 104 };
        JsonElement entry = Block(Repeat(Every(5, 1_000_000), "C0", subjectExtra: [again], closeCommits: [104])).GetProperty("c09").GetProperty("last_commit")[0];
        Assert.Equal("1", Json(entry, "processed_not_committed"));
    }

    [Fact]
    public void Given_21SlowStepsAndCallsForAnotherPartition_When_Judged_Then_TheirTimeIsLeftOut()
    {
        Message[] zero = Every(21, 610_000);
        Assert.Equal("not_reached", State(zero));
        var mixed = new List<Message>(zero);
        foreach (int gap in new[] { 16, 12, 8, 4, 0 }) mixed.Insert(gap + 1, new Message(Subject, gap * 610_000 + 10_000, 500_000, 16));
        Assert.Equal("demand_above_limit", State([.. mixed]));
    }

    [Fact]
    public void Given_FewOrSpreadCalls_When_Judged_Then_TheStateFollowsTheRule()
    {
        Assert.Equal("not_reached", State(Every(20, 50_000)));
        Assert.Equal("above_limit", State(Every(21, 50_000)));
        Message[] failed = Every(21, 50_000);
        failed[7] = failed[7] with { Outcome = "request_exception", Code = 16 };
        Assert.Equal("demand_above_limit", State(failed));
        Assert.Equal("not_reached", State([.. Every(10, 50_000), .. Every(11, 50_000, member: Witness, from: 500_000)]));
        Assert.Equal("not_reached", State([.. Every(10, 50_000), .. Every(11, 50_000, partition: 16, from: 500_000)]));
        Assert.Equal("demand_above_limit", State(Every(21, 600_000, 500_000)));
    }

    // The maximum is one partition's, not one member's: a member that commits on two partitions does not add them up.
    [Fact]
    public void Given_OneMemberOnTwoPartitions_When_Judged_Then_TheMaximumIsThatOfOnePartition() =>
        Assert.Equal("11", Json(Block(Repeat([.. Every(10, 50_000), .. Every(11, 50_000, partition: 16, from: 500_000)])), "c09", "rate", "max_successful_in_10_s"));

    [Fact]
    public void Given_30Calls500msApart_When_Judged_Then_TheMaximumIs20AcrossBothMembers()
    {
        JsonElement block = Block(Repeat([.. Every(30, 500_000), .. Every(5, 500_000, member: Witness, partition: 16)]));
        Assert.Equal("""{"state":"demand_above_limit","max_successful_in_10_s":20}""", Json(block, "c09", "rate"));
        JsonElement witness = Block(Repeat([.. Every(5, 500_000), .. Every(30, 500_000, member: Witness, partition: 16)]));
        Assert.Equal(20, witness.GetProperty("c09").GetProperty("rate").GetProperty("max_successful_in_10_s").GetInt32());
    }

    // 21 calls of which the last ends <paramref name="shift"/> microseconds after T + 2 s.
    private static Message[] Set(long shift = 0, string member = Subject, int partition = 0) =>
        [.. Every(20, 99_500, member: member, partition: partition), new Message(member, 1_990_000 + shift, Partition: partition)];

    private static string Throttle(IEnumerable<Message> messages, ConsumerRow[]? subject = null, ConsumerRow[]? witness = null) =>
        Json(Block(Repeat(messages, subjectExtra: subject, witnessExtra: witness)), "c09", "client", "throttle_time");

    private const string NoneRecorded = """{"state":"none_recorded","max_ms":null}""";
    private const string Unavailable = """{"state":"unavailable","max_ms":null}""";

    [Fact]
    public void Given_AReportAtTheEndOfTheSet_When_Judged_Then_NoneIsRecorded()
    {
        Assert.Equal(NoneRecorded, Throttle(Set(), [Statistics(Subject, 2)]));
        Assert.Equal(Unavailable, Throttle(Set(1), [Statistics(Subject, 2)]));
        Assert.Equal(Unavailable, Throttle(Set()));
    }

    [Fact]
    public void Given_ManySets_When_Judged_Then_OneCoveredSetIsEnough() =>
        Assert.Equal(NoneRecorded, Throttle(Every(200, 100_000), [Statistics(Subject, 3)]));

    // Above the limit, only the sets above it need a covering report: the witness has a demand set alone.
    [Fact]
    public void Given_AnAboveSetAndADemandSet_When_OnlyTheAboveSetIsCovered_Then_NoneIsRecorded() =>
        Assert.Equal(NoneRecorded, Throttle([.. Every(21, 100_000), .. Every(21, 600_000, 500_000, Witness, 16)], [Statistics(Subject, 3)]));

    [Fact]
    public void Given_TwoMembersWithSets_When_OnlyOneIsCovered_Then_TheStateIsUnavailable()
    {
        Message[] both = [.. Set(), .. Set(member: Witness, partition: 16)];
        Assert.Equal(Unavailable, Throttle(both, [Statistics(Subject, 2)]));
        Assert.Equal(Unavailable, Throttle(both, witness: [Statistics(Witness, 2)]));
        Assert.Equal(NoneRecorded, Throttle(both, [Statistics(Subject, 2)], [Statistics(Witness, 2)]));
        Assert.Equal(NoneRecorded, Throttle([.. Set(), .. Every(3, 100_000, member: Witness, partition: 16)], [Statistics(Subject, 2)]));
    }

    [Theory]
    [InlineData("report_time")]
    [InlineData("throttle")]
    [InlineData("requests")]
    [InlineData("count")]
    public void Given_ACoveringRowWithANull_When_Judged_Then_TheStateIsUnavailable(string key)
    {
        ConsumerRow row = Statistics(Subject, key == "report_time" ? null : 2, key == "throttle" ? null : 0, key == "requests" ? null : 1, key == "count" ? null : 0);
        Assert.Equal(Unavailable, Throttle(Set(), [row]));
    }

    [Fact]
    public void Given_AThrottleTimeAboveZeroInAnyRow_When_Judged_Then_ItIsRecorded()
    {
        Message[] messages = [.. Set(), .. Every(3, 100_000, member: Witness, partition: 16)];
        Assert.Equal("""{"state":"recorded","max_ms":120}""", Throttle(messages, witness: [Statistics(Witness, -9, 120)]));
        Assert.Equal("""{"state":"recorded","max_ms":120}""", Throttle(messages, [Statistics(Subject, -9, 7)], [Statistics(Witness, -9, 120)]));
        Assert.Equal("""{"state":"recorded","max_ms":1}""", Throttle(Every(1, 1), [Statistics(Subject, null, 1)]));
    }

    [Fact]
    public void Given_FailedCalls_When_Judged_Then_TheyCountByCode()
    {
        Message[] messages =
        [
            new(Subject, 0, 5_000, Outcome: "request_exception", Code: 16), new(Subject, 1_000_000, 6_000, Outcome: "partition_exception", Code: 25),
            new(Witness, 0, 7_000, 16, "request_exception", 16), new(Witness, 1_000_000, 100_000, 16)
        ];
        JsonElement client = Block(Repeat(messages)).GetProperty("c09").GetProperty("client");
        Assert.Equal("""[{"error_code":16,"count":2},{"error_code":25,"count":1}]""", Json(client, "failed"));
        Assert.Equal(("6500", "100000"), (Json(client, "duration_microseconds_median"), Json(client, "duration_microseconds_max")));
        JsonElement odd = Block(Repeat(messages.Take(3))).GetProperty("c09").GetProperty("client");
        Assert.Equal(("6000", "7000"), (Json(odd, "duration_microseconds_median"), Json(odd, "duration_microseconds_max")));
    }

    [Fact]
    public void Given_ACompleteC1Repeat_When_Judged_Then_C09HoldsEveryValueAfterEveryOtherKey()
    {
        Message[] messages = [.. Every(21, 100_000), new(Witness, 0, Partition: 16), new(Witness, 3_000_000, Partition: 16, Outcome: "request_exception", Code: 16), new(Witness, 4_000_000, 20_000, 16)];
        ConsumerRow Error(int code) => ConsumerStopJudgementTests.Error(Witness) with { ErrorCode = code };
        JsonElement block = Block(Repeat(messages, stop: 5_000_000, subjectExtra: [Statistics(Subject, 1, requests: 4), Statistics(Subject, 3, requests: 3)],
            witnessExtra: [Error(5), Error(-1), Error(5), F.Commit(Witness, 101, 16)]));
        Assert.Equal([], Reasons(block));
        Assert.Equal(["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
            "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", "c09"], block.EnumerateObject().Select(p => p.Name));
        string last = (F.Time.ToUnixTimeSeconds() + 3).ToString(CultureInfo.InvariantCulture);
        Assert.Equal("{\"rate\":{\"state\":\"above_limit\",\"max_successful_in_10_s\":21}," +
            "\"client\":{\"failed\":[{\"error_code\":16,\"count\":1}],\"duration_microseconds_median\":10000,\"duration_microseconds_max\":20000,\"throttle_time\":{\"state\":\"none_recorded\",\"max_ms\":null}}," +
            "\"members\":{\"subject\":{\"explicit_rows\":21,\"callback_rows\":0,\"consumer_error_codes\":[],\"partitions\":[{\"partition\":0,\"calls\":21,\"successful\":21,\"max_successful_in_10_s\":21,\"span_microseconds\":2010000}]," +
            "\"statistics\":{\"rows\":2,\"last_report_time\":" + last + ",\"offset_commit_requests_max\":4}}," +
            "\"witness\":{\"explicit_rows\":3,\"callback_rows\":3,\"consumer_error_codes\":[-1,5],\"partitions\":[{\"partition\":16,\"calls\":3,\"successful\":2,\"max_successful_in_10_s\":2,\"span_microseconds\":4020000}]," +
            "\"statistics\":{\"rows\":0,\"last_report_time\":null,\"offset_commit_requests_max\":null}}}," +
            "\"last_commit\":[{\"partition\":0,\"highest_processed_offset\":120,\"highest_committed_offset\":121,\"processed_not_committed\":0,\"not_processed_by_subject\":0,\"last_commit_microseconds\":10000,\"successful_in_last_10_s\":21}]}",
            Json(block, "c09"));
    }

    [Fact]
    public void Given_ACompleteC0Repeat_When_Judged_Then_RateAndClientAreNullAndTheCloseCommitCounts()
    {
        JsonElement block = Block(Repeat(Every(5, 1_000_000), "C0", closeCommits: [105]));
        Assert.Equal([], Reasons(block));
        Assert.Equal(("null", "null"), (Json(block, "c09", "rate"), Json(block, "c09", "client")));
        Assert.Equal("""[{"partition":0,"highest_processed_offset":104,"highest_committed_offset":105,"processed_not_committed":0,"not_processed_by_subject":0,"last_commit_microseconds":null,"successful_in_last_10_s":null}]""",
            Json(block, "c09", "last_commit"));
        Assert.Equal("[]", Json(block, "c09", "members", "subject", "partitions"));
    }

    private static (long, long?, long) LastCommit(int successful)
    {
        Message[] messages = [.. Every(5, 1_000_000).Select((m, i) => i < successful ? m : m with { Outcome = "request_exception", Code = 16 })];
        JsonElement entry = Block(Repeat([.. messages, .. Every(21, 100_000, partition: 16, member: Witness)])).GetProperty("c09").GetProperty("last_commit")[0];
        JsonElement committed = entry.GetProperty("highest_committed_offset");
        return (entry.GetProperty("highest_processed_offset").GetInt64(), committed.ValueKind == JsonValueKind.Null ? null : committed.GetInt64(), entry.GetProperty("processed_not_committed").GetInt64());
    }

    [Fact]
    public void Given_CommitsThatStopShort_When_Judged_Then_TheMessagesNotCommittedAreCounted()
    {
        Assert.Equal((104, 105, 0), LastCommit(5));
        Assert.Equal((104, 103, 2), LastCommit(3));
        Assert.Equal((104, null, 5), LastCommit(0));
    }

    [Theory]
    [InlineData(150, 45)]
    [InlineData(105, 0)]
    public void Given_ARunWindow_When_Judged_Then_TheMessagesTheSubjectNeverReachedAreCounted(long end, long left)
    {
        JsonElement block = Block(Repeat(Every(5, 100_000), windowEnd: end));
        // The rate is not reached, so the block is the C1 diagnostic one and still holds the last commit.
        Assert.Equal(left, block.GetProperty("c09").GetProperty("last_commit")[0].GetProperty("not_processed_by_subject").GetInt64());
    }

    [Fact]
    public void Given_APartitionRevokedBeforeTheStop_When_Judged_Then_ItHasNoEntry()
    {
        ConsumerRow revoked = ConsumerStopJudgementTests.Part(Subject, "revoked", [0], F.Time);
        JsonElement block = Block(Repeat([.. Every(21, 100_000), .. Every(2, 100_000, partition: 1, from: 5_000_000)], subjectExtra: [revoked]));
        Assert.Equal([1], block.GetProperty("c09").GetProperty("last_commit").EnumerateArray().Select(e => e.GetProperty("partition").GetInt32()));
        JsonElement none = Block(Repeat(Every(21, 100_000), subjectExtra: [revoked]));
        Assert.Equal(["consumer_last_commit_unavailable"], Reasons(none));
        Assert.False(none.TryGetProperty("c09", out _));
    }

    [Fact]
    public void Given_CallsAroundTheLastTenSeconds_When_Judged_Then_OnlyThoseInsideCount()
    {
        Message[] messages = [new(Subject, 9_999_999, 1), new(Subject, 10_000_000), new(Subject, 19_990_000), new(Subject, 20_000_000, 700_000)];
        JsonElement entry = Block(Repeat(messages, stop: 20_000_000)).GetProperty("c09").GetProperty("last_commit")[0];
        Assert.Equal((700000, 2), (entry.GetProperty("last_commit_microseconds").GetInt64(), entry.GetProperty("successful_in_last_10_s").GetInt32()));
        messages[2] = messages[2] with { Outcome = "request_exception", Code = 16 };
        entry = Block(Repeat(messages, stop: 20_000_000)).GetProperty("c09").GetProperty("last_commit")[0];
        Assert.Equal(1, entry.GetProperty("successful_in_last_10_s").GetInt32());
    }

    [Fact]
    public void Given_RateNotReached_When_OtherReasonsAlsoApply_Then_TheOrderDecides()
    {
        JsonElement alone = Block(Repeat(Every(3, 1_000_000)));
        Assert.Equal(["consumer_commit_rate_not_reached"], Reasons(alone));
        Assert.Equal("not_reached", alone.GetProperty("c09").GetProperty("rate").GetProperty("state").GetString());
        Assert.Equal(Unavailable, Json(alone, "c09", "client", "throttle_time"));

        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Repeat(Every(3, 1_000_000), windowEnd: 110);
        request = Rows(request, Witness, rows => rows.RemoveAll(x => x.Source == "callback"));
        JsonElement shortFrontier = Block((request, read with { Offsets = [new ConsumerObservedOffset(0, 103, 0)] }));
        Assert.Equal(["consumer_commit_frontier_short"], Reasons(shortFrontier));
        Assert.Equal("not_reached", shortFrontier.GetProperty("c09").GetProperty("rate").GetProperty("state").GetString());

        ConsumerRow revoked = ConsumerStopJudgementTests.Part(Subject, "revoked", [0], F.Time);
        Assert.Equal(["consumer_commit_rate_not_reached"], Reasons(Block(Repeat(Every(3, 1_000_000), subjectExtra: [revoked]))));
        Assert.Equal(["consumer_stop_before_processing"], Reasons(Block(Repeat(Every(3, 1_000_000, member: Witness)))));
    }

    [Fact]
    public void Given_TheCompletionDeadline_When_Judged_Then_OnlyC1CarriesC09()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        JsonElement c1 = ConsumerJudgement.Evaluate(request, read with { Outcome = "not_attempted", Offsets = [] }).Consumer;
        Assert.Equal(["consumer_completion_deadline"], Reasons(c1));
        Assert.True(c1.TryGetProperty("c09", out _));
        (request, read) = Small("C0");
        JsonElement c0 = ConsumerJudgement.Evaluate(request, read with { Outcome = "not_attempted", Offsets = [] }).Consumer;
        Assert.Equal(["consumer_completion_deadline"], Reasons(c0));
        Assert.False(c0.TryGetProperty("c09", out _));
    }

    [Fact]
    public void Given_EvidenceThatCannotBeRead_When_Judged_Then_NoC09KeyIsWritten()
    {
        (ConsumerJudgementRequest request, ConsumerOffsetRead read) = Small();
        JsonElement block = ConsumerJudgement.Evaluate(request, read with { Outcome = "kafka_exception", Offsets = [] }).Consumer;
        Assert.Equal(["consumer_commit_evidence_unavailable"], Reasons(block));
        Assert.False(block.TryGetProperty("c09", out _));
        Assert.False(ConsumerJudgement.Evaluate(request, read, final: false).Consumer.TryGetProperty("c09", out _));
    }

    [Fact]
    public void Given_AnotherScenario_When_Judged_Then_NoC09RuleApplies()
    {
        JsonElement block = ConsumerJudgement.Evaluate(ConsumerStopJudgementTests.Build(), F.Read()).Consumer;
        Assert.Equal([], Reasons(block));
        Assert.False(block.TryGetProperty("c09", out _));
    }
}
#pragma warning restore CA1707
