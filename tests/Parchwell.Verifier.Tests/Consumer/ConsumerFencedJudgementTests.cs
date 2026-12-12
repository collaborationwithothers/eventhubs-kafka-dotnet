using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The C14 C1 judgement: two subject instances with the same <c>group.instance.id</c>, the first and an overlap instance that starts while it runs, and the witness; the instance that a fatal error ends writes a
/// fenced receipt (ADR-022 Amendment 2, "Overlap" and "Fenced ending"; plan c14-run 3D.2 to 3D.4, tests V3 to V5). "Valid C1" is the first instance "subject" fenced (error 82) at <see cref="T"/>, the overlap instance
/// "overlap" registered 3 s before it and assigned the first instance's partitions 0 to 15 at <c>T - 2.058 s</c>, and the witness, all on node n1.
/// </summary>
public sealed class ConsumerFencedJudgementTests
{
    internal static readonly DateTimeOffset T = F.Time.AddSeconds(64);
    internal static readonly DateTimeOffset Overlap = T.AddSeconds(-3);
    /// <summary>An exact offset in milliseconds, in ticks: <c>AddSeconds</c> of a fraction rounds in binary floating point.</summary>
    private static DateTimeOffset At(double milliseconds) => T.AddTicks((long)(milliseconds * TimeSpan.TicksPerMillisecond));
    private static readonly int[] All = [.. Enumerable.Range(0, 16)];
    private static readonly string[] CompleteKeys = ["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
        "counts", "partition_events", "zombie", "member_errors", "fenced", "fence_takeover", "witness_revoked"];

    internal static Dictionary<string, string> Settings() => new(ConsumerZombieJudgementTests.Baseline(), StringComparer.Ordinal) { ["group.instance.id"] = "c14-subject" };
    internal static ConsumerRow Part(string member, string kind, int[] partitions, DateTimeOffset time) => new("partition_event", member, 0, time, Event: kind, Partitions: partitions);
    internal static ConsumerRow Fatal(string member, int code = 82, DateTimeOffset? time = null, string source = "consume") =>
        new("consumer_error", member, 0, time ?? T, Source: source, ErrorCode: code, ErrorReason: "fenced", IsFatal: true);

    internal static ConsumerFencedReceipt Receipt(ConsumerMember member, int code = 82, DateTimeOffset? fatal = null)
    {
        ConsumerRegistration r = member.Registration!;
        return new(r.RunId, r.ScenarioId, r.ConfigurationId, r.Phase, r.RepeatNumber, r.Role, r.InstanceId, r.JobName, r.PodUid, r.SourceCommit,
            member.Rows.Count, 1, member.Rows.LongCount(x => x.Kind == "processed"), code, "fenced", fatal ?? T, At(100));
    }

    /// <summary>
    /// The first instance holds 0 to 15 until its fatal row; the witness holds nothing; the overlap instance holds 0 to 15 from <paramref name="takeover"/> (<c>T - 2.058 s</c> by default) to its completion receipt.
    /// Offsets 100 to 104 are the first instance's, 105 to 109 the overlap instance's.
    /// </summary>
    internal static ConsumerJudgementRequest Build(IEnumerable<ConsumerRow>? first = null, IEnumerable<ConsumerRow>? overlap = null, IEnumerable<ConsumerRow>? witness = null,
        bool firstFenced = true, bool overlapFenced = false, DateTimeOffset? overlapRegistered = null, string overlapNode = "n1", string witnessNode = "n1", string firstNode = "n1",
        bool? confirmed = true, bool firstCompletion = false, bool overlapCompletion = true)
    {
        ConsumerJudgementRequest request = F.Create();
        Dictionary<string, string> settings = Settings();
        Dictionary<string, string> witnessSettings = new(ConsumerZombieJudgementTests.Baseline(), StringComparer.Ordinal) { ["group.instance.id"] = "c14-witness" };
        ConsumerMember firstMember = ConsumerZombieJudgementTests.Tag(F.Member("subject", settings, [], []), "C1");
        ConsumerMember witnessMember = ConsumerZombieJudgementTests.Tag(F.Member("witness", witnessSettings, [], []), "C1");
        ConsumerMember overlapMember = ConsumerZombieJudgementTests.Tag(F.Member("subject", settings, [], []), "C1");
        overlapMember = overlapMember with
        {
            Registration = overlapMember.Registration! with
            {
                InstanceId = "overlap", PodName = "overlap", PodUid = "overlap-uid", JobName = "overlap-job", NodeName = overlapNode, RegisteredUtc = overlapRegistered ?? Overlap,
                EffectiveSettings = new SortedDictionary<string, string>(overlapMember.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["client.id"] = "overlap" }
            }
        };
        firstMember = firstMember with { Registration = firstMember.Registration! with { NodeName = firstNode } };
        witnessMember = witnessMember with { Registration = witnessMember.Registration! with { NodeName = witnessNode } };
        firstMember = F.WithRows(firstMember, first ?? [F.Assigned("subject", 0, All), .. Enumerable.Range(100, 5).Select(o => F.Processed("subject", o)), F.Commit("subject", 110), Fatal("subject")], firstCompletion);
        witnessMember = F.WithRows(witnessMember, witness ?? [F.Assigned("witness", 0, []), F.Commit("witness", 110)]);
        overlapMember = F.WithRows(overlapMember, overlap ?? [F.Assigned("overlap", 0, All, At(-2058)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), F.Commit("overlap", 110)], overlapCompletion);
        if (firstFenced) firstMember = firstMember with { FencedReceipt = Receipt(firstMember) };
        if (overlapFenced) overlapMember = overlapMember with { FencedReceipt = Receipt(overlapMember) };
        return request with
        {
            ScenarioId = "C14", ConfigurationId = "C1", Phase = "C1",
            Plan = request.Plan with
            {
                SubjectInstances = 2, MemberWindowMs = 360000, FencedEnding = true, SubjectSettings = settings, WitnessSettings = witnessSettings,
                OverlapConfirmed = confirmed, OverlapStartedUtc = confirmed is null ? null : Overlap
            },
            Artifacts = request.Artifacts with { Members = [firstMember, overlapMember, witnessMember], RegistrationCount = 3 },
            Snapshot = request.Snapshot! with { Members = [new("subject", "subject", 0, 0), new("witness", "witness", 0, 0)] }
        };
    }

    internal static JsonElement Judge(ConsumerJudgementRequest request) => ConsumerJudgement.Evaluate(request, F.Read()).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static JsonElement Takeover(JsonElement block) => block.GetProperty("fence_takeover");
    private static long? Microseconds(JsonElement block) => Takeover(block).GetProperty("microseconds").ValueKind == JsonValueKind.Null ? null : Takeover(block).GetProperty("microseconds").GetInt64();
    private static string? Why(JsonElement block) => Takeover(block).GetProperty("unavailable_reason").GetString();
    private static (long, long, long, long) Revoked(JsonElement block) => (block.GetProperty("witness_revoked").GetProperty("revoked_rows").GetInt64(), block.GetProperty("witness_revoked").GetProperty("revoked_partitions").GetInt64(),
        block.GetProperty("witness_revoked").GetProperty("lost_rows").GetInt64(), block.GetProperty("witness_revoked").GetProperty("lost_partitions").GetInt64());

    [Fact]
    public void Given_ValidC1_When_Judged_Then_CompleteWithTheFiveKeysAndZombieNull()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("zombie").ValueKind);
        Assert.Equal(["subject", "witness", "overlap"], block.GetProperty("member_errors").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "subject", "witness"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("role").GetString()));
        Assert.Equal(["none", "completion_receipt", "completion_receipt"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("ending").GetString()));
        Assert.Equal(["revoked_rows", "revoked_partitions", "lost_rows", "lost_partitions"], block.GetProperty("witness_revoked").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["microseconds", "unavailable_reason"], Takeover(block).EnumerateObject().Select(p => p.Name));
    }

    // V8 (R4-9, Q14 (A)): the valid C1 of V4 (i), with the overlap instance's second assigned row (0 to 14) and the witness's close-time revoked row.
    [Fact]
    public void Given_ValidC1WithLaterPartitionEvents_When_Judged_Then_PartitionEventsCountsThemPerMember()
    {
        JsonElement block = Judge(Build(
            overlap: [F.Assigned("overlap", 0, All, At(-2058)), F.Assigned("overlap", 0, [.. Enumerable.Range(0, 15)], At(-2000)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), F.Commit("overlap", 110)],
            witness: [F.Assigned("witness", 0, []), Part("witness", "revoked", All, B.AddSeconds(0.5)), F.Commit("witness", 110)]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        // The close-time row is after the end bound B, so witness_revoked leaves it out while partition_events counts it.
        Assert.Equal((0L, 0L, 0L, 0L), Revoked(block));
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal("""{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":1,"lost":0},"overlap":{"assigned":1,"revoked":0,"lost":0}}""", block.GetProperty("partition_events").GetRawText());
    }

    // V9 (e), 3D.8 U2: the overlap instance of a fenced configuration with a fatal row and only its completion receipt is invalid, as the first instance is.
    [Fact]
    public void Given_ValidC1WhoseOverlapInstanceHasAFatalRowAndOnlyItsCompletionReceipt_When_Judged_Then_TheFencedReceiptIsInvalid()
    {
        JsonElement block = Judge(Build(overlap: [F.Assigned("overlap", 0, All, At(-2058)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), F.Commit("overlap", 110), Fatal("overlap")]));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(block));
    }

    // V4 (i) to (ix)
    [Fact]
    public void Given_SmokeShape_When_Judged_Then_TheFirstInstanceIsFencedAndTheTakeoverIsNegative()
    {
        JsonElement block = Judge(Build());
        JsonElement fenced = block.GetProperty("fenced");
        Assert.Equal(["first", "overlap"], fenced.EnumerateObject().Select(p => p.Name));
        Assert.Equal(["error_code", "fatal_utc"], fenced.GetProperty("first").EnumerateObject().Select(p => p.Name));
        Assert.Equal(82, fenced.GetProperty("first").GetProperty("error_code").GetInt32());
        Assert.Equal("2026-11-15T12:01:04.0000000Z", fenced.GetProperty("first").GetProperty("fatal_utc").GetString());
        Assert.Equal(JsonValueKind.Null, fenced.GetProperty("overlap").ValueKind);
        Assert.Equal(-2058000, Microseconds(block));
        Assert.Null(Why(block));
    }

    [Fact]
    public void Given_OverlapAssignedAfterTheFatalRow_When_Judged_Then_TheTakeoverIsPositive() =>
        Assert.Equal(2500000, Microseconds(Judge(Build(overlap: [F.Assigned("overlap", 0, All, At(2500)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), F.Commit("overlap", 110)]))));

    [Fact]
    public void Given_EagerAssignmentInTwoSteps_When_Judged_Then_TheEarliestRowWhoseUnionHoldsEveryPartitionCounts() =>
        Assert.Equal(3000000, Microseconds(Judge(Build(overlap: [F.Assigned("overlap", 0, [.. Enumerable.Range(0, 15)], T.AddSeconds(2)), Part("overlap", "assigned", All, T.AddSeconds(3)),
            .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), F.Commit("overlap", 110)]))));

    [Fact]
    public void Given_WitnessAndOverlapTogetherHoldTheFirstInstancesPartitions_When_Judged_Then_TheRowThatCompletesTheUnionCounts() =>
        Assert.Equal(1000000, Microseconds(Judge(Build(
            overlap: [F.Assigned("overlap", 0, [.. Enumerable.Range(0, 8)], T.AddSeconds(-1)), .. Enumerable.Range(105, 5).Select(o => F.Processed("overlap", o)), F.Commit("overlap", 110)],
            witness: [F.Assigned("witness", 0, []), Part("witness", "assigned", [.. Enumerable.Range(8, 8)], T.AddSeconds(1)), F.Commit("witness", 110)]))));

    [Fact]
    public void Given_AnAssignedRowBeforeTheOverlapRegistration_When_Judged_Then_ItIsNotConsidered()
    {
        DateTimeOffset registered = T.AddSeconds(-10);
        Assert.Equal(-1000000, Microseconds(Judge(Build(overlapRegistered: registered, overlap: [F.Assigned("overlap", 0, All, registered.AddSeconds(-1)), Part("overlap", "assigned", All, T.AddSeconds(-1)), F.Commit("overlap", 110)]))));
    }

    [Fact]
    public void Given_AnAssignedRowAtTheOverlapRegistration_When_Judged_Then_ItIsConsidered() =>
        Assert.Equal(-3000000, Microseconds(Judge(Build(overlap: [F.Assigned("overlap", 0, All, Overlap), F.Commit("overlap", 110)]))));

    [Fact]
    public void Given_FirstInstanceNotFenced_When_Judged_Then_TheTimeIsUnavailableAsNotFenced()
    {
        JsonElement block = Judge(Build(firstFenced: false, firstCompletion: true, first: [F.Assigned("subject", 0, All), F.Commit("subject", 110)]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Null(Microseconds(block));
        Assert.Equal("not_fenced", Why(block));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("fenced").GetProperty("first").ValueKind);
    }

    [Fact]
    public void Given_FirstInstanceNotFencedAndAMemberOnAnotherNode_When_Judged_Then_NotFencedTakesPrecedence()
    {
        JsonElement block = Judge(Build(firstFenced: false, firstCompletion: true, first: [F.Assigned("subject", 0, All), F.Commit("subject", 110)], overlapNode: "n2", witnessNode: "n2"));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Null(Microseconds(block));
        Assert.Equal("not_fenced", Why(block));
    }

    [Theory]
    [InlineData("first")]
    [InlineData("overlap")]
    [InlineData("witness")]
    public void Given_AMemberOnAnotherNode_When_Judged_Then_TheTimeIsUnavailableAsDifferentNodes(string member)
    {
        JsonElement block = Judge(Build(firstNode: member == "first" ? "n2" : "n1", overlapNode: member == "overlap" ? "n2" : "n1", witnessNode: member == "witness" ? "n2" : "n1"));
        Assert.Equal("different_nodes", Why(block));
        Assert.Null(Microseconds(block));
    }

    [Fact]
    public void Given_NobodyHoldsTheFirstInstancesPartitions_When_Judged_Then_TheTimeIsUnavailableAsNoReassignment()
    {
        JsonElement block = Judge(Build(overlap: [F.Assigned("overlap", 0, [0, 1], T.AddSeconds(-2)), F.Commit("overlap", 110)]));
        Assert.Equal("no_reassignment", Why(block));
        Assert.Null(Microseconds(block));
    }

    [Fact]
    public void Given_BothInstancesFenced_When_Judged_Then_BothFencedObjectsAreSet()
    {
        JsonElement block = Judge(Build(overlapFenced: true, overlapCompletion: false, overlap: [F.Assigned("overlap", 0, All, At(-2058)), F.Commit("overlap", 110), Fatal("overlap", 82, T)]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(82, block.GetProperty("fenced").GetProperty("first").GetProperty("error_code").GetInt32());
        Assert.Equal(82, block.GetProperty("fenced").GetProperty("overlap").GetProperty("error_code").GetInt32());
        Assert.Equal(["none", "none", "completion_receipt"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("ending").GetString()));
    }

    [Fact]
    public void Given_BothInstancesFencedAndTheWitnessReceivesTheRestAfterTheOverlapsReceipt_When_Judged_Then_TheOverlapsHoldingIsNotCounted()
    {
        JsonElement block = Judge(Build(overlapFenced: true, overlapCompletion: false,
            overlap: [F.Assigned("overlap", 0, [.. Enumerable.Range(0, 8)], At(-2058)), F.Commit("overlap", 110), Fatal("overlap", 82, T)],
            witness: [F.Assigned("witness", 0, []), Part("witness", "assigned", [.. Enumerable.Range(8, 8)], T.AddSeconds(5)), F.Commit("witness", 110)]));
        Assert.Null(Microseconds(block));
        Assert.Equal("no_reassignment", Why(block));
    }

    [Fact]
    public void Given_BothInstancesFencedAndTheWitnessReceivesTheRestBeforeTheOverlapsReceipt_When_Judged_Then_TheOverlapsHoldingIsCounted() =>
        Assert.Equal(50000, Microseconds(Judge(Build(overlapFenced: true, overlapCompletion: false,
            overlap: [F.Assigned("overlap", 0, [.. Enumerable.Range(0, 8)], At(-2058)), F.Commit("overlap", 110), Fatal("overlap", 82, T)],
            witness: [F.Assigned("witness", 0, []), Part("witness", "assigned", [.. Enumerable.Range(8, 8)], At(50)), F.Commit("witness", 110)]))));

    // The overlap instance's receipt is written at At(100); its holding is empty from that time (ADR-022 Amendment 2, "Fenced ending"), so a witness row exactly at it is not completed by the overlap's holding.
    [Fact]
    public void Given_WitnessReceivesTheRestAtTheOverlapsReceiptTime_When_Judged_Then_TheOverlapsHoldingIsNotCounted()
    {
        JsonElement block = Judge(Build(overlapFenced: true, overlapCompletion: false,
            overlap: [F.Assigned("overlap", 0, [.. Enumerable.Range(0, 8)], At(-2058)), F.Commit("overlap", 110), Fatal("overlap", 82, T)],
            witness: [F.Assigned("witness", 0, []), Part("witness", "assigned", [.. Enumerable.Range(8, 8)], At(100)), F.Commit("witness", 110)]));
        Assert.Null(Microseconds(block));
        Assert.Equal("no_reassignment", Why(block));
    }

    [Fact]
    public void Given_WitnessReceivesTheRestOneTickBeforeTheOverlapsReceiptTime_When_Judged_Then_TheOverlapsHoldingIsCounted() =>
        Assert.Equal(99999, Microseconds(Judge(Build(overlapFenced: true, overlapCompletion: false,
            overlap: [F.Assigned("overlap", 0, [.. Enumerable.Range(0, 8)], At(-2058)), F.Commit("overlap", 110), Fatal("overlap", 82, T)],
            witness: [F.Assigned("witness", 0, []), Part("witness", "assigned", [.. Enumerable.Range(8, 8)], At(100) - TimeSpan.FromTicks(1)), F.Commit("witness", 110)]))));

    [Fact]
    public void Given_NeitherInstanceFenced_When_Judged_Then_TheBlockIsCompleteAndBothFencedObjectsAreNull()
    {
        JsonElement block = Judge(Build(firstFenced: false, firstCompletion: true, first: [F.Assigned("subject", 0, All), F.Commit("subject", 110)]));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("fenced").GetProperty("overlap").ValueKind);
        Assert.Equal(JsonValueKind.Null, block.GetProperty("fenced").GetProperty("first").ValueKind);
    }

    [Fact]
    public void Given_EventHandlerFatalRow_When_Judged_Then_ItAnchorsTheTakeoverLikeAConsumeFatalRow() =>
        Assert.Equal(-2058000, Microseconds(Judge(Build(first: [F.Assigned("subject", 0, All), F.Commit("subject", 110), Fatal("subject", 82, T, "error_handler")]))));

    [Fact]
    public void Given_TakeoverTimeWithAHundredNanosecondDigit_When_Judged_Then_ItTruncatesTowardZero() =>
        Assert.Equal(-2058000, Microseconds(Judge(Build(overlapRegistered: T.AddSeconds(-6), overlap: [F.Assigned("overlap", 0, All, At(-2058).AddTicks(-5)), F.Commit("overlap", 110)]))));

    [Fact]
    public void Given_PositiveTakeoverWithAHundredNanosecondDigit_When_Judged_Then_ItTruncatesTowardZero() =>
        Assert.Equal(2058000, Microseconds(Judge(Build(overlap: [F.Assigned("overlap", 0, All, At(2058).AddTicks(5)), F.Commit("overlap", 110)]))));

    // V4 witness_revoked: R_O is the overlap registration; B is the earliest registration of the three plus 360000 ms.
    private static JsonElement WithWitnessRows(params ConsumerRow[] rows) =>
        Judge(Build(witness: [F.Assigned("witness", 0, []), .. rows, F.Commit("witness", 110)]));
    private static readonly DateTimeOffset B = F.Time.AddMilliseconds(360000);

    [Fact]
    public void Given_RevokedRowAtTheOverlapRegistration_When_Judged_Then_ItIsCounted() => Assert.Equal((1L, 1L, 0L, 0L), Revoked(WithWitnessRows(Part("witness", "revoked", [3], Overlap))));

    [Fact]
    public void Given_RevokedRowJustBeforeTheOverlapRegistration_When_Judged_Then_ItIsNotCounted() => Assert.Equal((0L, 0L, 0L, 0L), Revoked(WithWitnessRows(Part("witness", "revoked", [3], Overlap - TimeSpan.FromTicks(10)))));

    [Fact]
    public void Given_RevokedRowJustBeforeTheEndBound_When_Judged_Then_ItIsCounted() => Assert.Equal((1L, 1L, 0L, 0L), Revoked(WithWitnessRows(Part("witness", "revoked", [3], B - TimeSpan.FromTicks(10)))));

    [Fact]
    public void Given_RevokedRowAtTheEndBound_When_Judged_Then_ItIsNotCounted() => Assert.Equal((0L, 0L, 0L, 0L), Revoked(WithWitnessRows(Part("witness", "revoked", [3], B))));

    [Fact]
    public void Given_WitnessCloseRevocationAfterTheEndBound_When_Judged_Then_ItIsNotCounted() =>
        Assert.Equal((0L, 0L, 0L, 0L), Revoked(WithWitnessRows(Part("witness", "revoked", All, B.AddSeconds(0.5)))));

    [Fact]
    public void Given_LostRowJustBeforeTheEndBound_When_Judged_Then_ItIsCountedAsLost() =>
        Assert.Equal((0L, 0L, 1L, 1L), Revoked(WithWitnessRows(Part("witness", "lost", [4], B - TimeSpan.FromTicks(10)))));

    [Fact]
    public void Given_SeveralRevokedRows_When_Judged_Then_RowsAndPartitionsAreSummed() =>
        Assert.Equal((2L, 5L, 1L, 2L), Revoked(WithWitnessRows(Part("witness", "revoked", [1, 2, 3], Overlap.AddSeconds(1)), Part("witness", "revoked", [4, 5], Overlap.AddSeconds(2)), Part("witness", "lost", [6, 7], Overlap.AddSeconds(3)))));

    [Fact]
    public void Given_FirstInstanceRegisteredBeforeTheWitness_When_Judged_Then_TheEndBoundUsesTheEarliestRegistration()
    {
        // The earliest registration is the first instance's or the witness's, whichever is earlier; here every member but the overlap registered at the fixture time, so B is that plus 360 s.
        Assert.Equal((1L, 1L, 0L, 0L), Revoked(WithWitnessRows(Part("witness", "revoked", [3], F.Time.AddSeconds(359.9)))));
    }

    [Fact]
    public void Given_WitnessRegisteredLater_When_Judged_Then_TheEndBoundIsStillTheEarliestRegistrationPlusTheWindow()
    {
        ConsumerJudgementRequest request = Build(witness: [F.Assigned("witness", 0, []), Part("witness", "revoked", [3], F.Time.AddSeconds(360).AddTicks(-10)), Part("witness", "revoked", [4], F.Time.AddSeconds(361)), F.Commit("witness", 110)]);
        request = F.SetMember(request, "witness", member => member with { Registration = member.Registration! with { RegisteredUtc = F.Time.AddSeconds(30) } });
        Assert.Equal((1L, 1L, 0L, 0L), Revoked(Judge(request)));
    }

    // V3
    [Fact]
    public void Given_FenceReceiptWithAnotherCodeThanTheFatalRow_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly()
    {
        ConsumerJudgementRequest request = Build();
        request = F.SetMember(request, "subject", member => member.Registration!.InstanceId == "subject" ? member with { FencedReceipt = Receipt(member, 25) } : member);
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(block));
    }

    [Fact]
    public void Given_FenceReceiptWithAnotherTimeThanTheFatalRow_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly()
    {
        ConsumerJudgementRequest request = Build();
        request = F.SetMember(request, "subject", member => member.Registration!.InstanceId == "subject" ? member with { FencedReceipt = Receipt(member, 82, T.AddTicks(1)) } : member);
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_FenceReceiptWithoutAFatalRow_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly() =>
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(Judge(Build(first: [F.Assigned("subject", 0, All), F.Commit("subject", 110)]))));

    [Fact]
    public void Given_FenceReceiptBesideANonFatalErrorRowOnly_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly() =>
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(Judge(Build(first: [F.Assigned("subject", 0, All), new ConsumerRow("consumer_error", "subject", 0, T, Source: "consume", ErrorCode: 82, ErrorReason: "x", IsFatal: false)]))));

    [Fact]
    public void Given_FenceReceiptBesideTheSecondFatalRowsCode_When_Judged_Then_TheFirstFatalRowDecides()
    {
        // The receipt carries the first fatal row's error; a later fatal row with another code does not change that.
        Assert.Equal("complete_valid", Judge(Build(first: [F.Assigned("subject", 0, All), F.Commit("subject", 110), Fatal("subject", 82), Fatal("subject", 25, T.AddSeconds(1))])).GetProperty("status").GetString());
    }

    [Fact]
    public void Given_FatalRowAndOnlyACompletionReceipt_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly() =>
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(Judge(Build(firstFenced: false, firstCompletion: true))));

    [Fact]
    public void Given_FatalRowAndNoReceiptAtAll_When_Judged_Then_InvalidWithTheFencedReceiptAndTheStopReasons() =>
        Assert.Equal(["consumer_fenced_receipt_invalid", "consumer_stop_invalid"], Reasons(Judge(Build(firstFenced: false))));

    [Fact]
    public void Given_WitnessWithAFatalRowAndItsCompletionReceipt_When_Judged_Then_TheBlockIsCompleteValid() =>
        Assert.Equal("complete_valid", Judge(Build(witness: [F.Assigned("witness", 0, []), Fatal("witness"), F.Commit("witness", 110)])).GetProperty("status").GetString());

    [Fact]
    public void Given_ProcessedRowAfterTheFatalRow_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly() =>
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(Judge(Build(first: [F.Assigned("subject", 0, All), Fatal("subject"), F.Processed("subject", 100), F.Commit("subject", 110)]))));

    [Fact]
    public void Given_ProcessedRowBeforeTheFatalRow_When_Judged_Then_TheFencedReceiptIsValid() =>
        Assert.Equal("complete_valid", Judge(Build(first: [F.Assigned("subject", 0, All), F.Processed("subject", 100), Fatal("subject"), F.Commit("subject", 110)])).GetProperty("status").GetString());

    [Fact]
    public void Given_WitnessWithAFencedReceipt_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly()
    {
        ConsumerJudgementRequest request = F.SetMember(Build(), "witness", member => member with { FencedReceipt = Receipt(member) });
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_SubjectInstanceWithBothReceipts_When_Judged_Then_InvalidWithTheStopReasonOnly() =>
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(Build(firstCompletion: true))));

    [Fact]
    public void Given_SubjectInstanceWithNeitherReceipt_When_Judged_Then_InvalidWithTheStopReasonOnly() =>
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(Build(first: [F.Assigned("subject", 0, All), F.Commit("subject", 110)], firstFenced: false))));

    [Fact]
    public void Given_WitnessWithoutACompletionReceipt_When_Judged_Then_InvalidWithTheStopReasonOnly() =>
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(F.SetMember(Build(), "witness", member => member with { Completion = null }))));

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_AMemberWithAKillIntent_When_Judged_Then_InvalidWithTheStopReasonOnly(string role)
    {
        ConsumerRow[] rows = [F.Assigned(role, 0, role == "subject" ? All : []), F.Kill(role), .. role == "subject" ? [Fatal("subject")] : Array.Empty<ConsumerRow>(), F.Commit(role, 110)];
        ConsumerJudgementRequest request = role == "subject" ? Build(first: rows) : Build(witness: rows);
        Assert.Equal(["consumer_stop_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_OverlapNotConfirmed_When_Judged_Then_InvalidWithTheOverlapReasonOnly()
    {
        JsonElement block = Judge(Build(confirmed: false));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_overlap_unconfirmed"], Reasons(block));
    }

    [Fact]
    public void Given_RoleZombieInC1_When_Judged_Then_InvalidWithTheRegistrationReason()
    {
        ConsumerJudgementRequest request = F.SetMember(Build(), "witness", member => member with { Registration = member.Registration! with { Role = "zombie" } });
        Assert.Equal(["consumer_registration_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_ZombieConsumedRowInC1_When_Judged_Then_InvalidWithTheZombieReasonOnly() =>
        Assert.Equal(["consumer_zombie_invalid"], Reasons(Judge(Build(witness: [F.Assigned("witness", 0, []), ConsumerZombieJudgementTests.Consumed("witness", 100), F.Commit("witness", 110)]))));

    [Fact]
    public void Given_SubjectInstanceWithTheWrongGroupInstanceId_When_Judged_Then_InvalidWithTheConfigurationReason()
    {
        ConsumerJudgementRequest request = Build();
        request = F.SetMember(request, "subject", member => member.Registration!.InstanceId == "overlap" ? member with
        {
            Registration = member.Registration with { EffectiveSettings = new SortedDictionary<string, string>(member.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["group.instance.id"] = "other" } }
        } : member);
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_StartSnapshotWithTheOverlapInstance_When_Judged_Then_InvalidWithTheStartReason()
    {
        ConsumerJudgementRequest request = Build();
        request = request with { Snapshot = request.Snapshot! with { Members = [new("subject", "subject", 0, 0), new("witness", "witness", 0, 0), new("overlap", "subject", 0, 0)] } };
        Assert.Equal(["consumer_start_assignment_invalid"], Reasons(Judge(request)));
    }

    // Review finding: the first instance held nothing at its first fatal row, so every row of the witness or the overlap instance at or after the registration holds that empty set.
    [Fact]
    public void Given_FirstInstanceHoldingNothingAtItsFatalRow_When_Judged_Then_TheEarliestAssignedRowAfterTheRegistrationGivesTheTime() =>
        Assert.Equal(-2058000, Microseconds(Judge(Build(first: [F.Assigned("subject", 0, All), Part("subject", "revoked", All, At(-5000)), F.Commit("subject", 110), Fatal("subject")]))));

    [Fact]
    public void Given_ZombieConsumedRowAfterTheFatalRow_When_Judged_Then_BothC14ReasonsAreReported() =>
        Assert.Equal(["consumer_fenced_receipt_invalid", "consumer_zombie_invalid"],
            Reasons(Judge(Build(first: [F.Assigned("subject", 0, All), F.Commit("subject", 110), Fatal("subject"), ConsumerZombieJudgementTests.Consumed("subject", 100)]))));

    // Review finding: what the judgement writes is what J3 reads.
    [Fact]
    public void Given_JudgedC1Block_When_ReadByJ3_Then_ItPasses() =>
        Assert.NotNull(Parchwell.Verifier.Judge.ConsumerEvidenceRules.ReadBlock(Judge(Build()), F.Group, "C14", "C1"));

    [Fact]
    public void Given_JudgedC0Block_When_ReadByJ3_Then_ItPasses() =>
        Assert.NotNull(Parchwell.Verifier.Judge.ConsumerEvidenceRules.ReadBlock(ConsumerZombieJudgementTests.Judge(ConsumerZombieJudgementTests.Build()), F.Group, "C14", "C0"));

    // Plan c14-run 3D.3 and V5: a whole block of one shape in the other configuration's slot passes no other check, so only the shape check rejects it.
    [Fact]
    public void Given_CompleteC0ShapedBlock_When_ReadAsC1_Then_ItFails() =>
        Assert.Null(Parchwell.Verifier.Judge.ConsumerEvidenceRules.ReadBlock(ConsumerZombieJudgementTests.Judge(ConsumerZombieJudgementTests.Build()), F.Group, "C14", "C1"));

    [Fact]
    public void Given_CompleteC1ShapedBlock_When_ReadAsC0_Then_ItFails() =>
        Assert.Null(Parchwell.Verifier.Judge.ConsumerEvidenceRules.ReadBlock(Judge(Build()), F.Group, "C14", "C0"));

    [Fact]
    public void Given_JudgedC1BlockWithTheFiveKeysOutOfOrder_When_ReadByJ3_Then_ItFails()
    {
        System.Text.Json.Nodes.JsonObject block = System.Text.Json.Nodes.JsonNode.Parse(Judge(Build()).GetRawText())!.AsObject();
        System.Text.Json.Nodes.JsonNode? zombie = block["zombie"]; block.Remove("zombie"); block["zombie"] = zombie;
        Assert.Null(Parchwell.Verifier.Judge.ConsumerEvidenceRules.ReadBlock(System.Text.Json.JsonDocument.Parse(block.ToJsonString()).RootElement, F.Group, "C14"));
    }
}
