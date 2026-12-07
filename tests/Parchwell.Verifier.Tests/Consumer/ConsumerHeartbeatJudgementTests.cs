using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;
using S = Parchwell.Verifier.Tests.Consumer.ConsumerStopJudgementTests;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The C02 judgement: a stop item that also carries <c>steady_run</c> and <c>witness_rejoin</c> (docs/operations/verifier-contract.md, ADR-022 Amendment 2).
/// Every case is a synthetic record on one node with the subject's stop_observed row at T (<see cref="ConsumerStopJudgementTests.Stop"/>).
/// </summary>
public sealed class ConsumerHeartbeatJudgementTests
{
    private static readonly DateTimeOffset T = S.Stop;
    private static readonly TimeSpan Tick = TimeSpan.FromTicks(1);

    /// <summary>Relabels a stopped-subject request, which the C18 builder makes, as C02: the request, every registration and the completion and stop receipt carry C02.</summary>
    private static ConsumerJudgementRequest ForC02(ConsumerJudgementRequest request) => request with
    {
        ScenarioId = "C02",
        Artifacts = request.Artifacts with
        {
            Members = request.Artifacts.Members.Select(member => member with
            {
                Registration = member.Registration! with { ScenarioId = "C02" },
                Completion = member.Completion is null ? null : member.Completion with { ScenarioId = "C02" },
                StopReceipt = member.StopReceipt is null ? null : member.StopReceipt with { ScenarioId = "C02" }
            }).ToArray()
        }
    };

    private static ConsumerRow[] Witness(params ConsumerRow[] later) =>
        [F.Assigned("witness", 0, []), .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o)), .. later];
    private static ConsumerRow Event(string kind, int[] partitions, DateTimeOffset time) => S.Part("witness", kind, partitions, time);
    private static ConsumerRow CommitAt(DateTimeOffset time, int rowError = 0, int entryError = 0) => F.Commit("witness", 110, 0, rowError, entryError) with { Time = time };
    private static ConsumerRow ErrorAt(string member, DateTimeOffset time) => new("consumer_error", member, 0, time, Source: "consume", ErrorCode: -1, ErrorReason: "synthetic");

    private static JsonElement Judge(ConsumerJudgementRequest request) => ConsumerJudgement.Evaluate(request, F.Read()).Consumer;
    private static ConsumerJudgementRequest Request(ConsumerRow[]? witness = null, ConsumerRow[]? subject = null) => ForC02(S.Build(subject, witness));
    private static JsonElement Steady(JsonElement block, string member) => block.GetProperty("steady_run").GetProperty(member);
    private static long[] Codes(JsonElement e) => e.EnumerateArray().Select(x => x.GetInt64()).ToArray();

    [Fact]
    public void Given_C02StoppedSubject_When_Judged_Then_CompleteValidWithTheTwoKeysAfterTheStopKeys()
    {
        JsonElement block = Judge(Request());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics", "counts", "reassignment",
            "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", "steady_run", "witness_rejoin"], block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(["assigned", "revoked", "lost", "consumer_errors"], Steady(block, "subject").EnumerateObject().Select(p => p.Name));
        Assert.Equal(["detection_microseconds", "detection_event", "commit_rows_to_detection", "commit_error_codes_to_detection", "commit_rows_after_detection",
            "commit_error_codes_after_detection", "unavailable_reason"], block.GetProperty("witness_rejoin").EnumerateObject().Select(p => p.Name));
    }

    [Fact]
    public void Given_C18StoppedSubject_When_Judged_Then_NeitherKeyIsEmitted()
    {
        JsonElement block = Judge(S.Build());
        Assert.False(block.TryGetProperty("steady_run", out _));
        Assert.False(block.TryGetProperty("witness_rejoin", out _));
    }

    [Fact]
    public void Given_NoPartitionEventOrErrorBetweenSnapshotAndStop_When_Judged_Then_SteadyRunIsAllZero()
    {
        JsonElement block = Judge(Request());
        foreach (string member in new[] { "subject", "witness" })
            foreach (JsonProperty count in Steady(block, member).EnumerateObject()) Assert.Equal(0, count.Value.GetInt64());
    }

    [Fact]
    public void Given_WitnessEventsBeforeAndAtTheStop_When_Judged_Then_OnlyTheOnesStrictlyBeforeItCount()
    {
        ConsumerRow[] witness = Witness(Event("revoked", [], T - Tick), Event("assigned", [], T - Tick), Event("revoked", [], T), Event("assigned", [], T), Event("assigned", [0], T.AddSeconds(4.5)));
        JsonElement block = Judge(Request(witness));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        JsonElement counts = Steady(block, "witness");
        Assert.Equal(1, counts.GetProperty("revoked").GetInt64());
        Assert.Equal(1, counts.GetProperty("assigned").GetInt64());
        Assert.Equal(0, counts.GetProperty("lost").GetInt64());
    }

    [Fact]
    public void Given_PartitionEventsAtAndAfterTheSnapshotSequence_When_Judged_Then_OnlyTheOnesAfterItCount()
    {
        // The witness's snapshot closes at row 1 (the revoked row), so the revoked row at 1 is not counted and the assigned row at 2 is.
        ConsumerRow[] witness = [F.Assigned("witness", 0, []), Event("revoked", [], T.AddSeconds(-2)), Event("assigned", [], T.AddSeconds(-1)),
            .. Enumerable.Range(102, 8).Select(o => F.Processed("witness", o)), Event("assigned", [0], T.AddSeconds(4.5))];
        ConsumerJudgementRequest request = Request(witness);
        request = request with
        {
            Snapshot = request.Snapshot! with
            {
                Members = request.Snapshot.Members.Select(m => m.Role == "witness" ? m with { FirstReadLastRowSequence = 1, SecondReadLastRowSequence = 1 } : m).ToArray()
            }
        };
        JsonElement block = Judge(request);
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        JsonElement counts = Steady(block, "witness");
        Assert.Equal(0, counts.GetProperty("revoked").GetInt64());
        Assert.Equal(1, counts.GetProperty("assigned").GetInt64());
    }

    [Fact]
    public void Given_ConsumerErrorsBeforeAndAtTheStop_When_Judged_Then_OnlyTheOneBeforeItCounts()
    {
        ConsumerRow[] witness = Witness(ErrorAt("witness", T - Tick), ErrorAt("witness", T), Event("assigned", [0], T.AddSeconds(4.5)));
        JsonElement block = Judge(Request(witness));
        Assert.Equal(1, Steady(block, "witness").GetProperty("consumer_errors").GetInt64());
        Assert.Equal(0, Steady(block, "subject").GetProperty("consumer_errors").GetInt64());
    }

    [Fact]
    public void Given_WitnessRevokedAfterTheStopAndAssignedLater_When_Judged_Then_DetectionIsTimedFromTheStop()
    {
        ConsumerRow[] witness = Witness(Event("revoked", [], T.AddSeconds(2.5)), Event("assigned", [0], T.AddSeconds(3)));
        JsonElement block = Judge(Request(witness));
        JsonElement rejoin = block.GetProperty("witness_rejoin");
        Assert.Equal(2500000, rejoin.GetProperty("detection_microseconds").GetInt64());
        Assert.Equal("revoked", rejoin.GetProperty("detection_event").GetString());
        Assert.Equal(3000000, block.GetProperty("reassignment").GetProperty("microseconds").GetInt64());
    }

    [Fact]
    public void Given_WitnessRevokedOnlyBeforeTheStop_When_Judged_Then_NoDetectionAndEveryCommitUpToTheTakeoverCountsInTheFirstWindow()
    {
        ConsumerRow[] witness = Witness(Event("revoked", [], T - Tick), CommitAt(T.AddSeconds(1)), CommitAt(T.AddSeconds(4.5), 25), Event("assigned", [0], T.AddSeconds(4.5)));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal(JsonValueKind.Null, rejoin.GetProperty("detection_microseconds").ValueKind);
        Assert.Equal(JsonValueKind.Null, rejoin.GetProperty("detection_event").ValueKind);
        Assert.Equal(JsonValueKind.Null, rejoin.GetProperty("unavailable_reason").ValueKind);
        Assert.Equal(2, rejoin.GetProperty("commit_rows_to_detection").GetInt64());
        Assert.Equal([25], Codes(rejoin.GetProperty("commit_error_codes_to_detection")));
        Assert.Equal(0, rejoin.GetProperty("commit_rows_after_detection").GetInt64());
        Assert.Empty(Codes(rejoin.GetProperty("commit_error_codes_after_detection")));
    }

    [Theory]
    [InlineData(2.0, 2.0, "lost", 2000000)]
    [InlineData(2.0, 1.0, "revoked", 1000000)]
    public void Given_LostAndRevokedRows_When_Judged_Then_TheEarliestWinsAndASameInstantTieGoesToTheLowerRowSequence(double lostAt, double revokedAt, string expected, long microseconds)
    {
        ConsumerRow[] witness = Witness(Event("lost", [], T.AddSeconds(lostAt)), Event("revoked", [], T.AddSeconds(revokedAt)), Event("assigned", [0], T.AddSeconds(3)));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal(expected, rejoin.GetProperty("detection_event").GetString());
        Assert.Equal(microseconds, rejoin.GetProperty("detection_microseconds").GetInt64());
    }

    [Fact]
    public void Given_LostRowAfterTheTakeover_When_Judged_Then_ItIsNotADetection()
    {
        ConsumerRow[] witness = Witness(Event("assigned", [0], T.AddSeconds(3)), Event("lost", [], T.AddSeconds(3) + Tick));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal(JsonValueKind.Null, rejoin.GetProperty("detection_event").ValueKind);
        Assert.Equal(JsonValueKind.Null, rejoin.GetProperty("detection_microseconds").ValueKind);
    }

    [Fact]
    public void Given_CommitsAroundDetectionAndTakeover_When_Judged_Then_TheWindowsAndCodesFollowThePlan()
    {
        ConsumerRow[] witness = Witness(Event("lost", [], T.AddSeconds(1)), CommitAt(T - Tick, 27), CommitAt(T, 0, 22), CommitAt(T.AddSeconds(1), 25),
            CommitAt(T.AddSeconds(2), 27), Event("assigned", [0], T.AddSeconds(3)), CommitAt(T.AddSeconds(3) + Tick, 0, 22));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal("lost", rejoin.GetProperty("detection_event").GetString());
        Assert.Equal(2, rejoin.GetProperty("commit_rows_to_detection").GetInt64());
        Assert.Equal([22, 25], Codes(rejoin.GetProperty("commit_error_codes_to_detection")));
        Assert.Equal(1, rejoin.GetProperty("commit_rows_after_detection").GetInt64());
        Assert.Equal([27], Codes(rejoin.GetProperty("commit_error_codes_after_detection")));
    }

    [Fact]
    public void Given_RevokedRowExactlyAtTheStop_When_Judged_Then_ItIsTheDetectionWithZeroMicroseconds()
    {
        ConsumerRow[] witness = Witness(Event("revoked", [], T), Event("assigned", [0], T.AddSeconds(3)));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal("revoked", rejoin.GetProperty("detection_event").GetString());
        Assert.Equal(0, rejoin.GetProperty("detection_microseconds").GetInt64());
    }

    [Fact]
    public void Given_RevokedRowExactlyAtTheTakeover_When_Judged_Then_ItIsTheDetection()
    {
        ConsumerRow[] witness = Witness(Event("revoked", [], T.AddSeconds(3)), Event("assigned", [0], T.AddSeconds(3)));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal("revoked", rejoin.GetProperty("detection_event").GetString());
        Assert.Equal(3000000, rejoin.GetProperty("detection_microseconds").GetInt64());
    }

    [Fact]
    public void Given_CommitsExactlyAtAndJustAfterTheTakeover_When_Judged_Then_OnlyTheOneAtItCountsInTheSecondWindow()
    {
        ConsumerRow[] witness = Witness(Event("lost", [], T.AddSeconds(1)), Event("assigned", [0], T.AddSeconds(3)),
            CommitAt(T.AddSeconds(3), 25), CommitAt(T.AddSeconds(3) + Tick, 27));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal(1, rejoin.GetProperty("commit_rows_after_detection").GetInt64());
        Assert.Equal([25], Codes(rejoin.GetProperty("commit_error_codes_after_detection")));
    }

    [Fact]
    public void Given_NoDetectionAndCommitsAtAndJustAfterTheTakeover_When_Judged_Then_OnlyTheOneAtItCountsInTheFirstWindow()
    {
        ConsumerRow[] witness = Witness(Event("assigned", [0], T.AddSeconds(3)), CommitAt(T.AddSeconds(3), 25), CommitAt(T.AddSeconds(3) + Tick, 27));
        JsonElement rejoin = Judge(Request(witness)).GetProperty("witness_rejoin");
        Assert.Equal(1, rejoin.GetProperty("commit_rows_to_detection").GetInt64());
        Assert.Equal([25], Codes(rejoin.GetProperty("commit_error_codes_to_detection")));
    }

    [Fact]
    public void Given_MembersOnDifferentNodes_When_Judged_Then_RejoinIsUnavailableAsDifferentNodes()
    {
        ConsumerJudgementRequest request = F.SetMember(Request(), "witness", member => member with { Registration = member.Registration! with { NodeName = "n2" } });
        JsonElement rejoin = Judge(request).GetProperty("witness_rejoin");
        Assert.Equal("different_nodes", rejoin.GetProperty("unavailable_reason").GetString());
        foreach (string name in new[] { "detection_microseconds", "detection_event", "commit_rows_to_detection", "commit_error_codes_to_detection", "commit_rows_after_detection", "commit_error_codes_after_detection" })
            Assert.Equal(JsonValueKind.Null, rejoin.GetProperty(name).ValueKind);
    }

    [Fact]
    public void Given_NoQualifyingAssignedRow_When_Judged_Then_RejoinIsUnavailableAsNoReassignment()
    {
        JsonElement rejoin = Judge(Request(Witness())).GetProperty("witness_rejoin");
        Assert.Equal("no_reassignment", rejoin.GetProperty("unavailable_reason").GetString());
        Assert.Equal(JsonValueKind.Null, rejoin.GetProperty("commit_rows_to_detection").ValueKind);
    }

    [Fact]
    public void Given_NegativeAndPositiveCommitErrorCodes_When_Judged_Then_TheListIsAscendingWithTheNegativeCodeFirst()
    {
        ConsumerRow[] witness = Witness(CommitAt(T.AddSeconds(2), 25), CommitAt(T.AddSeconds(1), -185), Event("assigned", [0], T.AddSeconds(4.5)));
        Assert.Equal([-185, 25], Codes(Judge(Request(witness)).GetProperty("witness_rejoin").GetProperty("commit_error_codes_to_detection")));
    }
    /// <summary>A C02 C1 request whose plan expects <c>heartbeat.interval.ms</c> 10000 of both members; each member registered the given value.</summary>
    private static ConsumerJudgementRequest WithHeartbeats(string subject, string witness)
    {
        ConsumerJudgementRequest request = Request();
        Dictionary<string, string> expected = new(request.Plan.SubjectSettings, StringComparer.Ordinal) { ["heartbeat.interval.ms"] = "10000" };
        request = request with { Plan = request.Plan with { SubjectSettings = expected, WitnessSettings = new Dictionary<string, string>(expected, StringComparer.Ordinal) } };
        foreach ((string role, string value) in new[] { ("subject", subject), ("witness", witness) })
            request = F.SetMember(request, role, member => member with
            {
                Registration = member.Registration! with
                {
                    EffectiveSettings = new SortedDictionary<string, string>(member.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal)
                        .Append(new("heartbeat.interval.ms", value)).ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal)
                }
            });
        return request;
    }

    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();

    // V2
    [Fact]
    public void Given_BothMembersRegisteredTheChangedHeartbeat_When_Judged_Then_Valid() =>
        Assert.Equal("complete_valid", Judge(WithHeartbeats("10000", "10000")).GetProperty("status").GetString());

    [Fact]
    public void Given_BaselineHeartbeatExpectedOfBothMembers_When_BothRegisteredIt_Then_Valid()
    {
        ConsumerJudgementRequest request = Request();
        foreach (ConsumerMember member in request.Artifacts.Members)
            Assert.DoesNotContain("heartbeat.interval.ms", member.Registration!.EffectiveSettings.Keys);
        Assert.Equal("complete_valid", Judge(request).GetProperty("status").GetString());
    }

    [Fact]
    public void Given_C0WitnessThatRegisteredTheBaselineWhileTheSubjectExpectedItToo_When_Judged_Then_Valid()
    {
        ConsumerJudgementRequest request = Request();
        Dictionary<string, string> baseline = new(request.Plan.SubjectSettings, StringComparer.Ordinal) { ["heartbeat.interval.ms"] = "3000" };
        request = request with { Plan = request.Plan with { SubjectSettings = baseline, WitnessSettings = new Dictionary<string, string>(baseline, StringComparer.Ordinal) } };
        foreach (string role in new[] { "subject", "witness" })
            request = F.SetMember(request, role, member => member with
            {
                Registration = member.Registration! with
                {
                    EffectiveSettings = new SortedDictionary<string, string>(member.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["heartbeat.interval.ms"] = "3000" }
                }
            });
        Assert.Equal("complete_valid", Judge(request).GetProperty("status").GetString());
    }

    [Theory]
    [InlineData("10000", "3000")]
    [InlineData("3000", "10000")]
    [InlineData("3000", "3000")]
    public void Given_AMemberThatRegisteredTheWrongHeartbeat_When_Judged_Then_ConfigurationMismatch(string subject, string witness)
    {
        JsonElement block = Judge(WithHeartbeats(subject, witness));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Contains("consumer_configuration_mismatch", Reasons(block));
    }
}
