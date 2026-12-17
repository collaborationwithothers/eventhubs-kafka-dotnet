using System.Text.Json;
using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Judge;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The K02 judgement: limits fidelity and the <c>k02</c> key (plan k02-run of issue 922, 3D.2 and 3D.3, tests V4 to V6). "Valid C1" is a subject at 200 millicores and a witness at 1500, both registered at
/// <see cref="F.Time"/> with a window of 480 s, so boundary B is <c>Time + 480 s</c>.
/// </summary>
public sealed class K02JudgementTests
{
    private static readonly DateTimeOffset B = F.Time.AddSeconds(480);
    private static readonly int[] Zero = [0];

    private static ConsumerRow Resource(string member, long usage, long periods, long throttled, long throttledUsec, DateTimeOffset? time = null) =>
        new("resource", member, 0, time ?? F.Time.AddSeconds(10), UsageUsec: usage, NrPeriods: periods, NrThrottled: throttled, ThrottledUsec: throttledUsec);

    private static ConsumerRow Stats(string member, long? count, string? reason, DateTimeOffset time) =>
        new("statistics", member, 0, time, RebalanceCount: count, RebalanceReason: reason);

    private static ConsumerRow Part(string member, string kind, DateTimeOffset time) =>
        new("partition_event", member, 0, time, Event: kind, Partitions: Zero);

    private static ConsumerRow Error(string member, int code, DateTimeOffset time, bool fatal = false) =>
        new("consumer_error", member, 0, time, Source: "error_handler", ErrorCode: code, ErrorReason: "synthetic", IsFatal: fatal);

    /// <summary>A processed row of the given duration in microseconds; offsets 100 to 109 are in the window and the ledger.</summary>
    private static ConsumerRow Done(string member, int offset, long microseconds) =>
        F.Processed(member, offset) with { ProcessingStartedUtc = F.Time.AddSeconds(20), Time = F.Time.AddSeconds(20).AddTicks(microseconds * 10) };

    private static ConsumerMember K02(ConsumerMember member, string cpuMax, bool cgroup = true, string? memory = "4294967296", IEnumerable<ConsumerRow>? rows = null, bool receipt = true)
    {
        ConsumerMember tagged = member with
        {
            Registration = member.Registration! with
            {
                ScenarioId = "K02", ConfigurationId = "C1", Phase = "C1", CgroupV2 = cgroup, CpuMax = cpuMax, MemoryMax = memory,
                ProcessorCount = 1, ThreadPoolMinWorkerThreads = 1, ThreadPoolMaxWorkerThreads = 32767
            }
        };
        return rows is null ? tagged : F.WithRows(tagged, rows, receipt);
    }

    /// <summary>
    /// The subject of plan test V5 (snapshot second read at sequence 2): resource rows 1000 then 61001000 microseconds with 0 then 3423 periods, 0 then 2956 throttled and 0 then 107200000 throttled microseconds;
    /// processed rows of 200000, 1075018 and 946414 microseconds; an assigned row inside the snapshot; in the span one revoked, one assigned, one error (-185) and three statistics rows (1, null, 3; reasons "group is rebalancing", "", "group is rebalancing");
    /// and one revoked row after B.
    /// </summary>
    internal static List<ConsumerRow> SubjectRows() =>
    [
        Resource("subject", 1000, 0, 0, 0),
        Done("subject", 100, 200000),
        F.Assigned("subject", 0, Zero),
        Done("subject", 101, 1075018),
        Done("subject", 102, 946414),
        Part("subject", "revoked", F.Time.AddSeconds(100)),
        F.Assigned("subject", 0, Zero, F.Time.AddSeconds(101)),
        Error("subject", -185, F.Time.AddSeconds(102)),
        Stats("subject", 1, "group is rebalancing", F.Time.AddSeconds(103)),
        Stats("subject", null, "", F.Time.AddSeconds(104)),
        Stats("subject", 3, "group is rebalancing", F.Time.AddSeconds(105)),
        Resource("subject", 61001000, 3423, 2956, 107200000, F.Time.AddSeconds(200)),
        Part("subject", "revoked", B.AddSeconds(1)),
        F.Commit("subject", 110)
    ];

    internal static List<ConsumerRow> WitnessRows() =>
    [
        F.Assigned("witness", 0, []),
        .. Enumerable.Range(103, 7).Select(offset => F.Processed("witness", offset)),
        F.Commit("witness", 110)
    ];

    internal static ConsumerJudgementRequest Build(List<ConsumerRow>? subjectRows = null, string subjectCpu = "20000 100000", string witnessCpu = "150000 100000", int limit = 200,
        string configuration = "C1", Func<ConsumerMember, ConsumerMember>? subject = null, Func<ConsumerMember, ConsumerMember>? witness = null)
    {
        ConsumerJudgementRequest request = F.Create();
        IReadOnlyDictionary<string, string> settings = request.Plan.SubjectSettings;
        // The snapshot's second read is at sequence 2 for the subject, so rows 0 to 2 are inside it (plan V5).
        ConsumerMember subjectMember = K02(F.Member("subject", settings, [], []), subjectCpu, rows: subjectRows ?? SubjectRows());
        ConsumerMember witnessMember = K02(F.Member("witness", settings, [], []), witnessCpu, rows: WitnessRows());
        subjectMember = (subject ?? (m => m))(subjectMember with { Registration = subjectMember.Registration! with { ConfigurationId = configuration, Phase = configuration } });
        witnessMember = (witness ?? (m => m))(witnessMember with { Registration = witnessMember.Registration! with { ConfigurationId = configuration, Phase = configuration } });
        return request with
        {
            ScenarioId = "K02", ConfigurationId = configuration, Phase = configuration,
            Plan = request.Plan with { WindowMs = 480000, SubjectCpuLimitMillicores = limit },
            Artifacts = request.Artifacts with { Members = [subjectMember, witnessMember] },
            Snapshot = request.Snapshot! with { Members = [new("subject", "subject", 2, 2), new("witness", "witness", 0, 0)] }
        };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request) => ConsumerJudgement.Evaluate(request, F.Read()).Consumer;
    private static JsonElement Subject(JsonElement block) => block.GetProperty("k02").GetProperty("subject");
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static string[] FieldDetails(JsonElement block) => block.GetProperty("diagnostics").EnumerateArray()
        .Where(d => d.GetProperty("reason").GetString() == "consumer_configuration_mismatch" && d.GetProperty("detail").GetString()!.StartsWith("Field:", StringComparison.Ordinal))
        .Select(d => d.GetProperty("detail").GetString()!).ToArray();

    // V5
    [Fact]
    public void Given_TheV5Repeat_When_Judged_Then_TheSubjectMemberHasTheStatedValues()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal("k02", block.EnumerateObject().Last().Name);
        Assert.Equal(["subject", "witness"], block.GetProperty("k02").EnumerateObject().Select(p => p.Name));
        JsonElement subject = Subject(block);
        Assert.Equal(
            ["cgroup_v2", "cpu_max", "memory_max", "processor_count", "thread_pool_min_worker_threads", "thread_pool_max_worker_threads", "throttling", "processing", "steady_events", "steady_errors", "statistics"],
            subject.EnumerateObject().Select(p => p.Name));
        Assert.Equal("""{"resource_rows":2,"usage_usec":61000000,"nr_periods":3423,"nr_throttled":2956,"throttled_usec":107200000}""", subject.GetProperty("throttling").GetRawText());
        Assert.Equal("""{"rows":3,"duration_microseconds_max":1075018}""", subject.GetProperty("processing").GetRawText());
        Assert.Equal("""{"assigned":1,"revoked":1,"lost":0}""", subject.GetProperty("steady_events").GetRawText());
        Assert.Equal("""{"rows":1,"fatal_rows":0,"codes":[-185]}""", subject.GetProperty("steady_errors").GetRawText());
        Assert.Equal("""{"rows":3,"last_rebalance_cnt":3,"rebalance_reasons":["group is rebalancing"]}""", subject.GetProperty("statistics").GetRawText());
        Assert.Equal((true, "20000 100000", "4294967296", 1, 1, 32767), (subject.GetProperty("cgroup_v2").GetBoolean(), subject.GetProperty("cpu_max").GetString(),
            subject.GetProperty("memory_max").GetString(), subject.GetProperty("processor_count").GetInt32(), subject.GetProperty("thread_pool_min_worker_threads").GetInt32(), subject.GetProperty("thread_pool_max_worker_threads").GetInt32()));
    }

    [Fact]
    public void Given_AWitnessWithNoResourceOrStatisticsRows_When_Judged_Then_ItsCountersAreNullAndItsCountsZero()
    {
        JsonElement witness = Judge(Build()).GetProperty("k02").GetProperty("witness");
        Assert.Equal("""{"resource_rows":0,"usage_usec":null,"nr_periods":null,"nr_throttled":null,"throttled_usec":null}""", witness.GetProperty("throttling").GetRawText());
        Assert.Equal("""{"rows":0,"last_rebalance_cnt":null,"rebalance_reasons":[]}""", witness.GetProperty("statistics").GetRawText());
        Assert.Equal("""{"rows":7,"duration_microseconds_max":1000000}""", witness.GetProperty("processing").GetRawText());
        Assert.Equal("150000 100000", witness.GetProperty("cpu_max").GetString());
    }

    [Fact]
    public void Given_OneResourceRow_When_Judged_Then_TheFourCountersAreNull()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows.RemoveAt(rows.FindIndex(r => r.Kind == "resource" && r.UsageUsec == 61001000));
        JsonElement throttling = Subject(Judge(Build(rows))).GetProperty("throttling");
        Assert.Equal("""{"resource_rows":1,"usage_usec":null,"nr_periods":null,"nr_throttled":null,"throttled_usec":null}""", throttling.GetRawText());
    }

    [Fact]
    public void Given_ADecreasingCounter_When_Judged_Then_OnlyThatCounterIsNull()
    {
        List<ConsumerRow> rows = SubjectRows();
        int last = rows.FindIndex(r => r.Kind == "resource" && r.UsageUsec == 61001000);
        rows[0] = rows[0] with { NrPeriods = 5 };
        rows[last] = rows[last] with { NrPeriods = 4 };
        Assert.Equal("""{"resource_rows":2,"usage_usec":61000000,"nr_periods":null,"nr_throttled":2956,"throttled_usec":107200000}""", Subject(Judge(Build(rows))).GetProperty("throttling").GetRawText());
    }

    [Fact]
    public void Given_ANullCounterInOneResourceRow_When_Judged_Then_ThatCounterIsNull()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows[0] = rows[0] with { ThrottledUsec = null };
        Assert.Equal("""{"resource_rows":2,"usage_usec":61000000,"nr_periods":3423,"nr_throttled":2956,"throttled_usec":null}""", Subject(Judge(Build(rows))).GetProperty("throttling").GetRawText());
    }

    [Fact]
    public void Given_ACounterThatDoesNotChange_When_Judged_Then_ItsDifferenceIsZero()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows[0] = rows[0] with { NrThrottled = 2956 };
        Assert.Equal(0, Subject(Judge(Build(rows))).GetProperty("throttling").GetProperty("nr_throttled").GetInt64());
    }

    [Fact]
    public void Given_NoProcessedRow_When_Judged_Then_TheLongestDurationIsNull()
    {
        // A commit row stands in for each processed row, so that the assigned row stays at the snapshot's sequence.
        List<ConsumerRow> rows = SubjectRows().Select(r => r.Kind == "processed" ? F.EmptyCommit("subject") : r).ToList();
        Assert.Equal("""{"rows":0,"duration_microseconds_max":null}""", Subject(Judge(Build(rows))).GetProperty("processing").GetRawText());
    }

    [Fact]
    public void Given_ADurationWithAFractionOfAMicrosecond_When_Judged_Then_ItIsFloored()
    {
        List<ConsumerRow> rows = SubjectRows().Select(r => r.Kind == "processed" && r.Offset != 101 ? F.EmptyCommit("subject") : r).ToList();
        int index = rows.FindIndex(r => r.Kind == "processed" && r.Offset == 101);
        rows[index] = rows[index] with { Time = rows[index].ProcessingStartedUtc!.Value.AddTicks(10_759) };
        Assert.Equal(1075, Subject(Judge(Build(rows))).GetProperty("processing").GetProperty("duration_microseconds_max").GetInt64());
    }

    [Fact]
    public void Given_ARowAtBoundaryBAndOneATickBefore_When_Judged_Then_OnlyTheEarlierIsInTheSpan()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows.Add(Part("subject", "lost", B));
        rows.Add(Error("subject", 7, B.AddTicks(-1), fatal: true));
        rows.Add(Error("subject", 8, B));
        JsonElement subject = Subject(Judge(Build(rows)));
        Assert.Equal("""{"assigned":1,"revoked":1,"lost":0}""", subject.GetProperty("steady_events").GetRawText());
        Assert.Equal("""{"rows":2,"fatal_rows":1,"codes":[-185,7]}""", subject.GetProperty("steady_errors").GetRawText());
    }

    [Fact]
    public void Given_RowsInsideTheStartSnapshot_When_Judged_Then_TheyAreNotInTheSpan()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows.Insert(1, Error("subject", 99, F.Time.AddSeconds(1)));
        // The inserted row is at sequence 1, inside the snapshot (second read at 2), so it moves the assignment to sequence 3 and the snapshot test needs the start row to stay at 2.
        JsonElement block = Judge(Build(rows) with { Snapshot = Build().Snapshot! with { Members = [new("subject", "subject", 3, 3), new("witness", "witness", 0, 0)] } });
        Assert.Equal("""{"rows":1,"fatal_rows":0,"codes":[-185]}""", Subject(block).GetProperty("steady_errors").GetRawText());
    }

    [Fact]
    public void Given_ManyDistinctCodesAndReasons_When_Judged_Then_ThePlanLimitsApply()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows.AddRange(Enumerable.Range(1, 70).Select(code => Error("subject", code, F.Time.AddSeconds(110))));
        rows.AddRange(Enumerable.Range(0, 20).Select(index => Stats("subject", index, "reason-" + index.ToString("D2", System.Globalization.CultureInfo.InvariantCulture), F.Time.AddSeconds(120))));
        JsonElement subject = Subject(Judge(Build(rows)));
        Assert.Equal(64, subject.GetProperty("steady_errors").GetProperty("codes").GetArrayLength());
        Assert.Equal(-185, subject.GetProperty("steady_errors").GetProperty("codes")[0].GetInt64());
        Assert.Equal(16, subject.GetProperty("statistics").GetProperty("rebalance_reasons").GetArrayLength());
        Assert.Equal("group is rebalancing", subject.GetProperty("statistics").GetProperty("rebalance_reasons")[0].GetString());
    }

    [Theory]
    [InlineData(63, 64)]
    [InlineData(64, 64)]
    [InlineData(65, 64)]
    public void Given_DistinctErrorCodesAroundTheLimit_When_Judged_Then_AtMost64AreReported(int distinct, int reported)
    {
        List<ConsumerRow> rows = SubjectRows().Where(r => r.Kind != "consumer_error").ToList();
        rows.AddRange(Enumerable.Range(1, distinct).Select(code => Error("subject", code, F.Time.AddSeconds(110))));
        Assert.Equal(Math.Min(distinct, reported), Subject(Judge(Build(rows))).GetProperty("steady_errors").GetProperty("codes").GetArrayLength());
    }

    [Theory]
    [InlineData(15, 15)]
    [InlineData(16, 16)]
    [InlineData(17, 16)]
    public void Given_DistinctReasonsAroundTheLimit_When_Judged_Then_AtMost16AreReported(int distinct, int reported)
    {
        List<ConsumerRow> rows = SubjectRows().Where(r => r.Kind != "statistics").ToList();
        rows.AddRange(Enumerable.Range(0, distinct).Select(index => Stats("subject", index, "reason-" + index.ToString("D2", System.Globalization.CultureInfo.InvariantCulture), F.Time.AddSeconds(120))));
        Assert.Equal(reported, Subject(Judge(Build(rows))).GetProperty("statistics").GetProperty("rebalance_reasons").GetArrayLength());
    }

    [Fact]
    public void Given_ADurationBelowZeroWithAFraction_When_Judged_Then_ItFloorsTowardNegativeInfinity()
    {
        // 15 ticks before the start is -1.5 microseconds, which floors to -2. J3 rejects a negative duration, so such a block fails at judge (fails closed); the codec does not forbid an end before a start (pre-existing).
        List<ConsumerRow> rows = SubjectRows().Select(r => r.Kind == "processed" && r.Offset != 101 ? F.EmptyCommit("subject") : r).ToList();
        int index = rows.FindIndex(r => r.Kind == "processed" && r.Offset == 101);
        rows[index] = rows[index] with { Time = rows[index].ProcessingStartedUtc!.Value.AddTicks(-15) };
        Assert.Equal(-2, Subject(Judge(Build(rows))).GetProperty("processing").GetProperty("duration_microseconds_max").GetInt64());
    }

    [Fact]
    public void Given_ALastStatisticsRowWithANullCount_When_Judged_Then_TheLastNonNullCountIsReported()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows.Insert(rows.FindIndex(r => r.Kind == "resource" && r.UsageUsec == 61001000), Stats("subject", null, null, F.Time.AddSeconds(150)));
        Assert.Equal(3, Subject(Judge(Build(rows))).GetProperty("statistics").GetProperty("last_rebalance_cnt").GetInt64());
    }

    // V4
    [Fact]
    public void Given_TheExpectedLimitsInC1_When_Judged_Then_NoMismatch()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Empty(FieldDetails(block));
    }

    [Fact]
    public void Given_TheExpectedLimitsInC0_When_Judged_Then_BothMembersExpect150000()
    {
        JsonElement block = Judge(Build(subjectCpu: "150000 100000", limit: 1500, configuration: "C0"));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Empty(FieldDetails(block));
    }

    [Fact]
    public void Given_TheBaselineLimitForTheSubjectInC1_When_Judged_Then_CpuMaxMismatches()
    {
        JsonElement block = Judge(Build(subjectCpu: "150000 100000"));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(block));
        Assert.Equal(["Field:cpu_max"], FieldDetails(block));
        Assert.False(block.TryGetProperty("k02", out _));
    }

    [Fact]
    public void Given_TheLowerLimitForTheSubjectInC0_When_Judged_Then_CpuMaxMismatches()
    {
        Assert.Equal(["Field:cpu_max"], FieldDetails(Judge(Build(subjectCpu: "20000 100000", limit: 1500, configuration: "C0"))));
    }

    [Fact]
    public void Given_TheLowerLimitForTheWitness_When_Judged_Then_CpuMaxMismatches()
    {
        Assert.Equal(["Field:cpu_max"], FieldDetails(Judge(Build(witnessCpu: "20000 100000"))));
    }

    [Fact]
    public void Given_AMemoryLimitOfMax_When_Judged_Then_MemoryMaxMismatches()
    {
        JsonElement block = Judge(Build(subject: m => m with { Registration = m.Registration! with { MemoryMax = "max" } }));
        Assert.Equal(["Field:memory_max"], FieldDetails(block));
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(block));
    }

    [Fact]
    public void Given_ANullCpuMax_When_Judged_Then_CpuMaxMismatches()
    {
        Assert.Equal(["Field:cpu_max"], FieldDetails(Judge(Build(subject: m => m with { Registration = m.Registration! with { CpuMax = null } }))));
    }

    [Fact]
    public void Given_ANullMemoryMax_When_Judged_Then_MemoryMaxMismatches()
    {
        Assert.Equal(["Field:memory_max"], FieldDetails(Judge(Build(witness: m => m with { Registration = m.Registration! with { MemoryMax = null } }))));
    }

    [Fact]
    public void Given_ARegistrationWithoutCgroupV2_When_Judged_Then_CgroupV2Mismatches()
    {
        Assert.Equal(["Field:cgroup_v2"], FieldDetails(Judge(Build(subject: m => m with { Registration = m.Registration! with { CgroupV2 = false } }))));
    }

    [Fact]
    public void Given_TheLimitsHeldByTheOtherRoleInC1_When_Judged_Then_BothMembersMismatch()
    {
        JsonElement block = Judge(Build(subjectCpu: "150000 100000", witnessCpu: "20000 100000"));
        Assert.Equal(["Field:cpu_max", "Field:cpu_max"], FieldDetails(block));
    }

    [Fact]
    public void Given_SeveralFaultsInOneMember_When_Judged_Then_EachFieldHasADiagnostic()
    {
        JsonElement block = Judge(Build(subject: m => m with { Registration = m.Registration! with { CgroupV2 = false, CpuMax = "x", MemoryMax = "y" } }));
        Assert.Equal(["Field:cgroup_v2", "Field:cpu_max", "Field:memory_max"], FieldDetails(block));
    }

    // V6
    [Fact]
    public void Given_AC03Repeat_When_Judged_Then_ItsBlockHasNoK02Key()
    {
        JsonElement block = ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer;
        Assert.False(block.TryGetProperty("k02", out _));
    }

    [Fact]
    public void Given_AnIncompleteRepeat_When_Judged_Then_ItsBlockHasNoK02Key()
    {
        ConsumerJudgementRequest request = Build();
        JsonElement block = ConsumerJudgement.Evaluate(request with { Artifacts = request.Artifacts with { Unavailable = true } }, F.Read()).Consumer;
        Assert.Equal("incomplete", block.GetProperty("status").GetString());
        Assert.False(block.TryGetProperty("k02", out _));
    }

    // J3 (R4-5, R4-6)
    private static JsonNode Parsed() => JsonNode.Parse(Judge(Build()).GetRawText())!;
    private static ConsumerProjection? Read(JsonNode block) =>
        ConsumerEvidenceRules.ReadBlock(JsonSerializer.SerializeToElement(block), F.Group, "K02", "C1");

    [Fact]
    public void Given_TheV5Block_When_ReadByJ3_Then_ItPassesAndTheProjectionListsK02Last()
    {
        ConsumerProjection? projection = Read(Parsed());
        Assert.NotNull(projection);
        Assert.Equal("k02", projection!.Json.EnumerateObject().Last().Name);
    }

    [Fact]
    public void Given_AK02BlockWithoutTheK02Key_When_ReadByJ3_Then_ItFails()
    {
        JsonNode block = Parsed();
        block.AsObject().Remove("k02");
        Assert.Null(Read(block));
    }

    // A scenario whose complete block has no extra key: the same block passes without k02 and fails with it, so nothing else rejects it.
    [Fact]
    public void Given_AnotherScenariosBlockWithAK02Key_When_ReadByJ3_Then_OnlyTheKeyMakesItFail()
    {
        JsonNode block = Parsed();
        JsonNode without = JsonNode.Parse(block.ToJsonString())!;
        without.AsObject().Remove("k02");
        Assert.NotNull(ConsumerEvidenceRules.ReadBlock(JsonSerializer.SerializeToElement(without), F.Group, "C10", "C1"));
        Assert.Null(ConsumerEvidenceRules.ReadBlock(JsonSerializer.SerializeToElement(block), F.Group, "C10", "C1"));
    }

    [Theory]
    [InlineData("subject", "statistics")]
    [InlineData("witness", "throttling")]
    [InlineData("subject", "cgroup_v2")]
    [InlineData("subject", "thread_pool_max_worker_threads")]
    public void Given_AMemberMissingAKey_When_ReadByJ3_Then_ItFails(string member, string key)
    {
        JsonNode block = Parsed();
        block["k02"]![member]!.AsObject().Remove(key);
        Assert.Null(Read(block));
    }

    [Fact]
    public void Given_AnExtraKeyAtEachLevel_When_ReadByJ3_Then_ItFails()
    {
        foreach (string[] path in new[] { new[] { "k02" }, ["k02", "subject"], ["k02", "subject", "throttling"], ["k02", "subject", "processing"], ["k02", "subject", "steady_events"], ["k02", "subject", "steady_errors"], ["k02", "subject", "statistics"] })
        {
            JsonNode block = Parsed();
            JsonNode node = block;
            foreach (string step in path) node = node[step]!;
            node.AsObject()["extra"] = 1;
            Assert.Null(Read(block));
        }
    }

    [Fact]
    public void Given_AThirdMember_When_ReadByJ3_Then_ItFails()
    {
        JsonNode block = Parsed();
        block["k02"]!.AsObject()["overlap"] = block["k02"]!["witness"]!.DeepClone();
        Assert.Null(Read(block));
    }

    [Theory]
    [InlineData("steady_events", "lost", -1)]
    [InlineData("steady_errors", "rows", -1)]
    [InlineData("throttling", "resource_rows", -1)]
    [InlineData("throttling", "nr_periods", -1)]
    [InlineData("processing", "rows", -1)]
    [InlineData("statistics", "rows", -1)]
    [InlineData("statistics", "last_rebalance_cnt", -1)]
    public void Given_ANegativeInteger_When_ReadByJ3_Then_ItFails(string section, string key, int value)
    {
        JsonNode block = Parsed();
        block["k02"]!["subject"]![section]![key] = value;
        Assert.Null(Read(block));
    }

    [Fact]
    public void Given_UnsortedOrRepeatedCodes_When_ReadByJ3_Then_ItFails()
    {
        foreach (long[] codes in new[] { new long[] { 25, -185 }, [-185, -185] })
        {
            JsonNode block = Parsed();
            block["k02"]!["subject"]!["steady_errors"]!["codes"] = new JsonArray(codes.Select(code => JsonValue.Create(code)).ToArray<JsonNode?>());
            Assert.Null(Read(block));
        }
    }

    [Fact]
    public void Given_UnsortedOrRepeatedReasons_When_ReadByJ3_Then_ItFails()
    {
        foreach (string[] reasons in new[] { new[] { "b", "a" }, ["a", "a"] })
        {
            JsonNode block = Parsed();
            block["k02"]!["subject"]!["statistics"]!["rebalance_reasons"] = new JsonArray(reasons.Select(reason => JsonValue.Create(reason)).ToArray<JsonNode?>());
            Assert.Null(Read(block));
        }
    }

    [Fact]
    public void Given_AMistypedValue_When_ReadByJ3_Then_ItFails()
    {
        foreach ((string section, string key, JsonNode value) in new (string, string, JsonNode)[]
        {
            ("", "cgroup_v2", "true"), ("", "cpu_max", 5), ("", "memory_max", true), ("", "processor_count", "1"), ("throttling", "usage_usec", "5"), ("processing", "duration_microseconds_max", "5"), ("statistics", "last_rebalance_cnt", "3")
        })
        {
            JsonNode block = Parsed();
            JsonNode target = section.Length == 0 ? block["k02"]!["subject"]! : block["k02"]!["subject"]![section]!;
            target[key] = value;
            Assert.Null(Read(block));
        }
    }

    [Fact]
    public void Given_NullableValues_When_ReadByJ3_Then_ItPasses()
    {
        JsonNode block = Parsed();
        JsonNode subject = block["k02"]!["subject"]!;
        subject["cpu_max"] = null;
        subject["memory_max"] = null;
        subject["throttling"]!["usage_usec"] = null;
        subject["processing"]!["duration_microseconds_max"] = null;
        subject["statistics"]!["last_rebalance_cnt"] = null;
        Assert.NotNull(Read(block));
    }

    [Fact]
    public void Given_AnInvalidBlockWithAK02Key_When_ReadByJ3_Then_ItFails()
    {
        JsonNode block = JsonNode.Parse(Judge(Build(subjectCpu: "150000 100000")).GetRawText())!;
        block["k02"] = Parsed()["k02"]!.DeepClone();
        Assert.Null(Read(block));
    }
}
