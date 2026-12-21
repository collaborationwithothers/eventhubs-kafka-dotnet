using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Window;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Parchwell.Verifier.VerifyRun.Window;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The K03 judgement: the OOM ending, limits fidelity and the <c>k03</c> key (plan k03-run of issue 946, 3D.2 and 3D.3, tests V4 and V5). "Valid C1" is a subject registered at 192 MiB that an out-of-memory kill ended after
/// 1083 processed rows, and a witness at 4096 MiB that processed the other 7 and completed. C1 is 192 MiB by approval 7895222114, amendment 1.
/// </summary>
public sealed class K03JudgementTests
{
    private const string SubjectMemoryMax = "201326592";
    private const string WitnessMemoryMax = "4294967296";
    private const string CpuMax = "150000 100000";
    private static readonly int[] Zero = [0];
    private const int SubjectRowCount = 1083;
    private const int WindowEnd = 100 + SubjectRowCount + 7;

    private static ConsumerRow Memory(string member, long? current, long? peak, long? max, long? oom, long? oomKill, long gcTotal, long gcHeap, long gcCommitted, int second = 10) =>
        new("resource", member, 0, F.Time.AddSeconds(second), MemoryCurrent: current, MemoryPeak: peak, MemoryEventsMax: max, MemoryEventsOom: oom, MemoryEventsOomKill: oomKill,
            GcTotalMemoryBytes: gcTotal, GcHeapSizeBytes: gcHeap, GcCommittedBytes: gcCommitted);

    private static ConsumerRow Error(string member, int code, bool fatal = false) =>
        new("consumer_error", member, 0, F.Time.AddSeconds(30), Source: "error_handler", ErrorCode: code, ErrorReason: "synthetic", IsFatal: fatal);

    private static ConsumerMember K03(ConsumerMember member, string memoryMax, string cpuMax = CpuMax, bool cgroup = true, IEnumerable<ConsumerRow>? rows = null, bool receipt = true)
    {
        ConsumerMember tagged = member with
        {
            Registration = member.Registration! with
            {
                ScenarioId = "K03", ConfigurationId = "C1", Phase = "C1", CgroupV2 = cgroup, CpuMax = cpuMax, MemoryMax = memoryMax,
                ServerGc = false, GcTotalAvailableMemoryBytes = 150994944
            }
        };
        return rows is null ? tagged : F.WithRows(tagged, rows, receipt);
    }

    /// <summary>The subject of plan test V5: three resource rows of 52461568, 253202432 and 253202432 bytes with 37744640, 133222400 and 133000000 committed by the collector, no peak, and the last row's events max 2, oom 1, oom_kill 0.</summary>
    internal static List<ConsumerRow> SubjectRows() =>
    [
        F.Assigned("subject", 0, Zero),
        Memory("subject", 52461568, null, 0, 0, 0, 40000000, 30000000, 37744640, 5),
        .. Enumerable.Range(100, SubjectRowCount).Select(offset => F.Processed("subject", offset)),
        Memory("subject", 253202432, null, 0, 0, 0, 133375720, 108617608, 133222400, 20),
        Memory("subject", 253202432, null, 2, 1, 0, 133000000, 108000000, 133000000, 30)
    ];

    internal static List<ConsumerRow> WitnessRows() =>
    [
        F.Assigned("witness", 0, []),
        .. Enumerable.Range(100 + SubjectRowCount, 7).Select(offset => F.Processed("witness", offset)),
        F.Commit("witness", WindowEnd)
    ];

    internal static ConsumerJudgementRequest Build(List<ConsumerRow>? subjectRows = null, List<ConsumerRow>? witnessRows = null, string subjectMemory = SubjectMemoryMax, string witnessMemory = WitnessMemoryMax,
        string subjectCpu = CpuMax, string witnessCpu = CpuMax, int limit = 192, string configuration = "C1", bool? subjectOom = true, bool? witnessOom = false, bool subjectReceipt = false, bool witnessReceipt = true,
        Func<ConsumerMember, ConsumerMember>? subject = null, Func<ConsumerMember, ConsumerMember>? witness = null)
    {
        ConsumerJudgementRequest request = F.Create();
        IReadOnlyDictionary<string, string> settings = request.Plan.SubjectSettings;
        ConsumerMember subjectMember = K03(F.Member("subject", settings, [], []), subjectMemory, subjectCpu, rows: subjectRows ?? SubjectRows(), receipt: subjectReceipt);
        ConsumerMember witnessMember = K03(F.Member("witness", settings, [], []), witnessMemory, witnessCpu, rows: witnessRows ?? WitnessRows(), receipt: witnessReceipt);
        subjectMember = (subject ?? (m => m))(subjectMember with { Registration = subjectMember.Registration! with { ConfigurationId = configuration, Phase = configuration } });
        witnessMember = (witness ?? (m => m))(witnessMember with { Registration = witnessMember.Registration! with { ConfigurationId = configuration, Phase = configuration } });
        return request with
        {
            ScenarioId = "K03", ConfigurationId = configuration, Phase = configuration,
            Plan = request.Plan with { WindowMs = 480000, SubjectMemoryLimitMib = limit, SubjectOomKilled = subjectOom, WitnessOomKilled = witnessOom },
            Artifacts = request.Artifacts with { Members = [subjectMember, witnessMember] },
            Snapshot = request.Snapshot! with { Members = [new("subject", "subject", 0, 0), new("witness", "witness", 0, 0)] },
            Window = new RunWindow([new PartitionHigh(0, 100)], new Dictionary<int, long> { [0] = WindowEnd }, [new PartitionWindow(0, 100, WindowEnd)], [], true),
            LedgerRows = Enumerable.Range(100, WindowEnd - 100).Select(F.Ledger).ToArray(),
            ConsumedRecords = Enumerable.Range(100, WindowEnd - 100).Select(F.Consumed).ToArray()
        };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request) => ConsumerJudgement.Evaluate(request, F.Read(WindowEnd)).Consumer;
    private static JsonElement Member(JsonElement block, string role) => block.GetProperty("k03").GetProperty(role);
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
        Assert.Equal("k03", block.EnumerateObject().Last().Name);
        Assert.Equal(["subject", "witness"], block.GetProperty("k03").EnumerateObject().Select(p => p.Name));
        JsonElement subject = Member(block, "subject");
        Assert.Equal(
            ["cgroup_v2", "cpu_max", "memory_max", "server_gc", "gc_total_available_memory_bytes", "ending", "processed_rows", "consumer_errors", "memory"],
            subject.EnumerateObject().Select(p => p.Name));
        Assert.Equal("oom_killed", subject.GetProperty("ending").GetString());
        Assert.Equal(1083, subject.GetProperty("processed_rows").GetInt64());
        Assert.Equal("""{"rows":0,"fatal_rows":0,"codes":[]}""", subject.GetProperty("consumer_errors").GetRawText());
        Assert.Equal(
            """{"resource_rows":3,"memory_current_max":253202432,"memory_peak_max":null,"gc_committed_bytes_max":133222400,"gc_heap_size_bytes_max":108617608,"gc_total_memory_bytes_max":133375720,"outside_gc_bytes":119980032,"events_last":{"max":2,"oom":1,"oom_kill":0}}""",
            subject.GetProperty("memory").GetRawText());
        Assert.Equal((true, CpuMax, SubjectMemoryMax, false, 150994944L), (subject.GetProperty("cgroup_v2").GetBoolean(), subject.GetProperty("cpu_max").GetString(), subject.GetProperty("memory_max").GetString(),
            subject.GetProperty("server_gc").GetBoolean(), subject.GetProperty("gc_total_available_memory_bytes").GetInt64()));
    }

    [Fact]
    public void Given_TheWitnessOfTheV5Repeat_When_Judged_Then_ItEndedWithItsCompletionReceipt()
    {
        JsonElement witness = Member(Judge(Build()), "witness");
        Assert.Equal("completion_receipt", witness.GetProperty("ending").GetString());
        Assert.Equal(7, witness.GetProperty("processed_rows").GetInt64());
        Assert.Equal("""{"resource_rows":0,"memory_current_max":null,"memory_peak_max":null,"gc_committed_bytes_max":null,"gc_heap_size_bytes_max":null,"gc_total_memory_bytes_max":null,"outside_gc_bytes":null,"events_last":{"max":null,"oom":null,"oom_kill":null}}""",
            witness.GetProperty("memory").GetRawText());
        Assert.Equal(WitnessMemoryMax, witness.GetProperty("memory_max").GetString());
    }

    [Fact]
    public void Given_ACompletedSubject_When_Judged_Then_ItsEndingIsTheCompletionReceipt()
    {
        JsonElement block = Judge(Build(subjectOom: false, subjectReceipt: true));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal("completion_receipt", Member(block, "subject").GetProperty("ending").GetString());
    }

    [Fact]
    public void Given_ErrorRowsOfTheWitness_When_Judged_Then_TheyAreCountedOverTheWholeRecordWithDistinctAscendingCodes()
    {
        List<ConsumerRow> rows = WitnessRows();
        rows.Insert(1, Error("witness", -185));
        rows.Insert(2, Error("witness", -185));
        rows.Insert(3, Error("witness", 25, fatal: true));
        JsonElement errors = Member(Judge(Build(witnessRows: rows)), "witness").GetProperty("consumer_errors");
        Assert.Equal("""{"rows":3,"fatal_rows":1,"codes":[-185,25]}""", errors.GetRawText());
    }

    [Theory]
    [InlineData(63, 63)]
    [InlineData(64, 64)]
    [InlineData(65, 64)]
    [InlineData(70, 64)]
    public void Given_DistinctErrorCodesAroundTheCap_When_Judged_Then_OnlyTheSixtyFourSmallestAreListedAndEveryRowIsCounted(int distinct, int listed)
    {
        List<ConsumerRow> rows = WitnessRows();
        rows.InsertRange(1, Enumerable.Range(1, distinct).Select(code => Error("witness", code)));
        JsonElement errors = Member(Judge(Build(witnessRows: rows)), "witness").GetProperty("consumer_errors");
        Assert.Equal(distinct, errors.GetProperty("rows").GetInt64());
        Assert.Equal(Enumerable.Range(1, listed).Select(c => (long)c), errors.GetProperty("codes").EnumerateArray().Select(c => c.GetInt64()));
    }

    [Fact]
    public void Given_AResourceRowWhoseCurrentIsBelowItsCommittedBytes_When_Judged_Then_TheMemoryOutsideTheCollectorIsNegative()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows[1] = Memory("subject", 100, 120, 0, 0, 0, 1, 1, 101, 5);
        rows.RemoveRange(rows.Count - 2, 2);
        Assert.Equal(-1, Member(Judge(Build(rows)), "subject").GetProperty("memory").GetProperty("outside_gc_bytes").GetInt64());
    }

    [Fact]
    public void Given_PeaksAndEventsInSeveralRows_When_Judged_Then_EachMaximumIsOverTheNonNullValuesAndTheEventsAreTheLastRows()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows[1] = rows[1] with { MemoryPeak = 300 };
        rows[^2] = rows[^2] with { MemoryPeak = 900 };
        rows[^1] = rows[^1] with { MemoryPeak = null, MemoryEventsMax = null, MemoryEventsOom = 0, MemoryEventsOomKill = 4 };
        JsonElement memory = Member(Judge(Build(rows)), "subject").GetProperty("memory");
        Assert.Equal(900, memory.GetProperty("memory_peak_max").GetInt64());
        Assert.Equal("""{"max":null,"oom":0,"oom_kill":4}""", memory.GetProperty("events_last").GetRawText());
    }

    [Fact]
    public void Given_AMemoryCurrentThatIsNullInEveryRow_When_Judged_Then_TheMaximumAndTheOutsideBytesAreNull()
    {
        List<ConsumerRow> rows = SubjectRows().Select(r => r.Kind == "resource" ? r with { MemoryCurrent = null } : r).ToList();
        JsonElement memory = Member(Judge(Build(rows)), "subject").GetProperty("memory");
        Assert.Equal(JsonValueKind.Null, memory.GetProperty("memory_current_max").ValueKind);
        Assert.Equal(JsonValueKind.Null, memory.GetProperty("outside_gc_bytes").ValueKind);
        Assert.Equal(3, memory.GetProperty("resource_rows").GetInt64());
    }

    // V4, endings
    [Fact]
    public void Given_AnOomKilledSubjectWithoutAReceipt_When_Judged_Then_ThereIsNoInvalidEnding()
    {
        JsonElement block = Judge(Build());
        Assert.DoesNotContain("consumer_stop_invalid", Reasons(block));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
    }

    [Fact]
    public void Given_ASubjectWithoutAReceiptWhoseOomValueIsFalse_When_Judged_Then_TheEndingIsInvalid()
    {
        JsonElement block = Judge(Build(subjectOom: false, subjectReceipt: false));
        Assert.Contains("consumer_stop_invalid", Reasons(block));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.False(block.TryGetProperty("k03", out _));
    }

    [Fact]
    public void Given_ASubjectWithAReceiptWhoseOomValueIsTrue_When_Judged_Then_TheEndingIsInvalid()
    {
        Assert.Contains("consumer_stop_invalid", Reasons(Judge(Build(subjectOom: true, subjectReceipt: true))));
    }

    [Fact]
    public void Given_ASubjectWithAReceiptAndOomFalse_When_Judged_Then_TheEndingIsValid()
    {
        Assert.DoesNotContain("consumer_stop_invalid", Reasons(Judge(Build(subjectOom: false, subjectReceipt: true))));
    }

    [Fact]
    public void Given_ASubjectWithAKillIntentRow_When_Judged_Then_TheEndingIsInvalid()
    {
        List<ConsumerRow> rows = SubjectRows();
        rows.Insert(rows.Count - 2, F.Kill());
        Assert.Contains("consumer_stop_invalid", Reasons(Judge(Build(rows))));
    }

    [Fact]
    public void Given_AWitnessWhoseOomValueIsTrue_When_Judged_Then_TheEndingIsInvalid()
    {
        Assert.Contains("consumer_stop_invalid", Reasons(Judge(Build(witnessOom: true))));
    }

    [Fact]
    public void Given_AWitnessWithoutAReceipt_When_Judged_Then_TheEndingIsInvalid()
    {
        Assert.Contains("consumer_stop_invalid", Reasons(Judge(Build(witnessReceipt: false))));
    }

    // V4, fidelity
    [Fact]
    public void Given_TheExpectedLimits_When_Judged_Then_NoFieldDiffers()
    {
        Assert.Empty(FieldDetails(Judge(Build())));
    }

    [Theory]
    [InlineData("201326591")]
    [InlineData("201326593")]
    [InlineData("268435456")]
    [InlineData("4294967296")]
    [InlineData("max")]
    public void Given_ASubjectMemoryMaxOtherThanTheLimit_When_Judged_Then_ItIsAMemoryMaxMismatch(string memoryMax)
    {
        JsonElement block = Judge(Build(subjectMemory: memoryMax));
        Assert.Equal(["Field:memory_max"], FieldDetails(block));
        Assert.Contains("consumer_configuration_mismatch", Reasons(block));
    }

    [Fact]
    public void Given_ANullMemoryMax_When_Judged_Then_ItIsAMemoryMaxMismatch()
    {
        Assert.Equal(["Field:memory_max"], FieldDetails(Judge(Build(subject: m => m with { Registration = m.Registration! with { MemoryMax = null } }))));
    }

    [Fact]
    public void Given_TheSubjectLimitInTheBaselineConfiguration_When_Judged_Then_ItIsAMismatch()
    {
        Assert.Equal(["Field:memory_max"], FieldDetails(Judge(Build(limit: 4096, subjectMemory: SubjectMemoryMax, configuration: "C0"))));
    }

    [Fact]
    public void Given_TheBaselineLimitInTheLoweredConfiguration_When_Judged_Then_TheSubjectIsAMismatch()
    {
        Assert.Equal(["Field:memory_max"], FieldDetails(Judge(Build(subjectMemory: WitnessMemoryMax))));
    }

    [Fact]
    public void Given_TheWitnessAtTheSubjectLimit_When_Judged_Then_ItIsAMismatch()
    {
        Assert.Equal(["Field:memory_max"], FieldDetails(Judge(Build(witnessMemory: SubjectMemoryMax))));
    }

    [Fact]
    public void Given_TheRolesSwapped_When_Judged_Then_BothMembersAreMismatches()
    {
        Assert.Equal(["Field:memory_max", "Field:memory_max"], FieldDetails(Judge(Build(subjectMemory: WitnessMemoryMax, witnessMemory: SubjectMemoryMax))));
    }

    [Fact]
    public void Given_ACpuMaxOfTwoHundredMillicores_When_Judged_Then_ItIsACpuMaxMismatch()
    {
        Assert.Equal(["Field:cpu_max"], FieldDetails(Judge(Build(subjectCpu: "20000 100000"))));
    }

    [Fact]
    public void Given_NoCgroupV2_When_Judged_Then_ItIsACgroupV2Mismatch()
    {
        Assert.Equal(["Field:cgroup_v2"], FieldDetails(Judge(Build(subject: m => m with { Registration = m.Registration! with { CgroupV2 = false } }))));
    }

    [Fact]
    public void Given_AnotherScenario_When_Judged_Then_NoK03KeyIsAdded()
    {
        JsonElement block = ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer;
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.False(block.TryGetProperty("k03", out _));
    }

    [Fact]
    public void Given_AValidC0Repeat_When_Judged_Then_NoConfigurationMismatchIsReported()
    {
        JsonElement block = Judge(Build(limit: 4096, subjectMemory: WitnessMemoryMax, configuration: "C0", subjectOom: false, subjectReceipt: true));
        Assert.Empty(FieldDetails(block));
        Assert.DoesNotContain("consumer_configuration_mismatch", Reasons(block));
    }
}
