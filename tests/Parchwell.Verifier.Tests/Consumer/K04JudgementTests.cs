using System.Text.Json;
using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The K04 judgement: limits and pod identity, and the <c>k04</c> key (plan k04-run of issue 1023, 3C.3 and 3C.4, tests V3 and V4).</summary>
public sealed class K04JudgementTests
{
    internal const string SubjectUid = "11111111-1111-1111-1111-111111111111";
    internal const string WitnessUid = "22222222-2222-2222-2222-222222222222";
    private const string CpuMax = "150000 100000";
    private const string MemoryMax = "4294967296";

    /// <summary>The rows of the plan's V4 DNS case: 58 resolutions, 580 Event Hubs queries and 9 others.</summary>
    internal static IReadOnlyList<ConsumerDnsRow> DnsRows() =>
    [
        new("absolute", "A", "NOERROR", 58), new("absolute", "AAAA", "NOERROR", 58), new("other", "A", "NOERROR", 9),
        new("search", "A", "NXDOMAIN", 232), new("search", "AAAA", "NXDOMAIN", 232)
    ];

    private static ConsumerDnsEvidence Evidence(string subjectUid = SubjectUid, string witnessUid = WitnessUid) =>
        new(new(subjectUid, 0, 4, DnsRows()), new(witnessUid, 1, 2, []));

    private static ConsumerBrokerStats Report(long? connects, long? disconnects, string? state = "UP", string? source = "learned", long? node = 1) =>
        new(source, node, state, connects, disconnects, null, null);

    private static ConsumerRow Connections(params ConsumerBrokerStats[] brokers) => new("connections", "", 0, F.Time.AddSeconds(3), Brokers: brokers);
    private static ConsumerRow WindowEnded() => new("window_ended", "", 0, F.Time.AddSeconds(4));
    private static ConsumerRow Pause(string name, int number) => new("pause", "", 0, F.Time.AddSeconds(3), Event: name, PauseNumber: number);

    private static ConsumerMember K04(ConsumerMember member, string uid, IEnumerable<ConsumerRow> extra, string? cpuMax, string? memoryMax, bool cgroup)
    {
        ConsumerMember tagged = member with
        {
            Registration = member.Registration! with
            {
                ScenarioId = "K04", PodUid = uid, CgroupV2 = cgroup, CpuMax = cpuMax, MemoryMax = memoryMax, ResolvNdots = 5, ResolvSearchCount = 4, ResolvNameserverCount = 1
            }
        };
        return F.WithRows(tagged, [.. member.Rows, .. extra]);
    }

    private static ConsumerJudgementRequest Build(IEnumerable<ConsumerRow>? subjectRows = null, string subjectUid = SubjectUid, string witnessUid = WitnessUid,
        string? cpuMax = CpuMax, string? memoryMax = MemoryMax, bool cgroup = true, ConsumerDnsEvidence? evidence = null)
    {
        ConsumerJudgementRequest request = F.Create();
        ConsumerMember subject = K04(request.Artifacts.Members[0], subjectUid, subjectRows ?? [], cpuMax, memoryMax, cgroup);
        ConsumerMember witness = K04(request.Artifacts.Members[1], witnessUid, [], CpuMax, MemoryMax, true);
        return request with
        {
            ScenarioId = "K04",
            Plan = request.Plan with { WindowMs = 480000, DnsEvidence = evidence ?? Evidence() },
            Artifacts = request.Artifacts with { Members = [subject, witness] }
        };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request) => ConsumerJudgement.Evaluate(request, F.Read()).Consumer;
    private static JsonElement Member(JsonElement block, string role = "subject") => block.GetProperty("k04").GetProperty(role);
    private static JsonElement ConnectionsOf(params ConsumerRow[] rows) => Member(Judge(Build(rows))).GetProperty("connections");
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static string[] FieldDetails(JsonElement block) => block.GetProperty("diagnostics").EnumerateArray()
        .Where(d => d.GetProperty("reason").GetString() == "consumer_configuration_mismatch")
        .Select(d => d.GetProperty("detail").GetString()!).ToArray();

    [Fact]
    public void Given_AValidRepeat_When_Judged_Then_TheMemberHasTheStatedKeysAndValues()
    {
        ConsumerRow error = new("consumer_error", "", 0, F.Time.AddSeconds(3), Source: "error_handler", ErrorCode: -195, ErrorReason: "synthetic");
        JsonElement block = Judge(Build([Pause("started", 1), Pause("ended", 1), Pause("started", 2), error]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal("k04", block.EnumerateObject().Last().Name);
        Assert.Equal(["subject", "witness"], block.GetProperty("k04").EnumerateObject().Select(p => p.Name));
        JsonElement subject = Member(block);
        Assert.Equal(["resolv_ndots", "resolv_search_count", "resolv_nameserver_count", "pauses", "consumer_errors", "connections", "dns"], subject.EnumerateObject().Select(p => p.Name));
        Assert.Equal((5, 4, 1), (subject.GetProperty("resolv_ndots").GetInt32(), subject.GetProperty("resolv_search_count").GetInt32(), subject.GetProperty("resolv_nameserver_count").GetInt32()));
        Assert.Equal("""{"started":2,"ended":1}""", subject.GetProperty("pauses").GetRawText());
        Assert.Equal("""{"rows":1,"fatal_rows":0,"codes":[-195]}""", subject.GetProperty("consumer_errors").GetRawText());
        Assert.Equal("""{"reports":0,"final_report":false,"handles":0,"connects":0,"reconnects":0}""", subject.GetProperty("connections").GetRawText());
    }

    [Fact]
    public void Given_TheV4DnsRows_When_Judged_Then_EveryTotalIsTheSumOfItsRows()
    {
        JsonElement dns = Member(Judge(Build())).GetProperty("dns");
        Assert.Equal(["resolutions", "event_hubs", "absolute_a", "absolute_aaaa", "search_a", "search_aaaa", "other", "unparsed", "distinct_search_names", "rows"], dns.EnumerateObject().Select(p => p.Name));
        Assert.Equal((58, 580, 58, 58, 232, 232, 9, 0, 4), (dns.GetProperty("resolutions").GetInt64(), dns.GetProperty("event_hubs").GetInt64(), dns.GetProperty("absolute_a").GetInt64(),
            dns.GetProperty("absolute_aaaa").GetInt64(), dns.GetProperty("search_a").GetInt64(), dns.GetProperty("search_aaaa").GetInt64(), dns.GetProperty("other").GetInt64(),
            dns.GetProperty("unparsed").GetInt32(), dns.GetProperty("distinct_search_names").GetInt32()));
        Assert.Equal("""{"class":"absolute","type":"A","rcode":"NOERROR","count":58}""", dns.GetProperty("rows")[0].GetRawText());
        Assert.Equal(5, dns.GetProperty("rows").GetArrayLength());
    }

    [Fact]
    public void Given_RowsOnTheSubjectAlone_When_Judged_Then_TheWitnessMemberHoldsItsOwnRecord()
    {
        JsonElement block = Judge(Build([Pause("started", 1)]));
        Assert.Equal((1, 0), (Member(block).GetProperty("pauses").GetProperty("started").GetInt64(), Member(block, "witness").GetProperty("pauses").GetProperty("started").GetInt64()));
    }

    [Fact]
    public void Given_TheWitnessEvidence_When_Judged_Then_ItsOwnCountsAreUsed()
    {
        JsonElement dns = Member(Judge(Build()), "witness").GetProperty("dns");
        Assert.Equal((0, 1, 2, 0), (dns.GetProperty("resolutions").GetInt64(), dns.GetProperty("unparsed").GetInt32(), dns.GetProperty("distinct_search_names").GetInt32(), dns.GetProperty("rows").GetArrayLength()));
    }

    // Plan k04-dns-smoke test S5: reports are (connects, disconnects, state) on one handle.
    [Theory]
    [InlineData("1,0,UP 1,1,INIT 2,1,UP", 1)]
    [InlineData("1,0,UP 2,1,UP", 1)]
    [InlineData("1,0,UP 1,1,INIT", 0)]
    [InlineData("1,0,UP 1,1,INIT 2,1,CONNECT", 0)]
    [InlineData("1,0,UP 4,1,UP", 1)]
    [InlineData("1,0,UP 1,1,INIT 2,1,CONNECT 3,1,UP", 1)]
    [InlineData("1,0,UP 3,2,INIT", 0)]
    [InlineData("1,0,UP 3,2,UP", 1)]
    [InlineData("1,0,UP 2,2,DOWN", 0)]
    [InlineData("1,1,DOWN 2,1,UP", 0)]
    [InlineData("2,0,UP", 0)]
    [InlineData("1,0,UP 1,1,UP", null)]
    public void Given_OneHandlesReports_When_Judged_Then_ReconnectsFollowTheRule(string reports, int? expected)
    {
        ConsumerRow[] rows = reports.Split(' ').Select(report => report.Split(','))
            .Select(part => Connections(Report(long.Parse(part[0], System.Globalization.CultureInfo.InvariantCulture), long.Parse(part[1], System.Globalization.CultureInfo.InvariantCulture), part[2])))
            .ToArray();
        JsonElement reconnects = ConnectionsOf(rows).GetProperty("reconnects");
        Assert.Equal((long?)expected, reconnects.ValueKind == JsonValueKind.Null ? null : reconnects.GetInt64());
    }

    private static ConsumerRow[] SmokeHandles(string? extraSource = null)
    {
        // Handles 1 to 8 reconnect 5 times; handles 9 to 17 connect once.
        return Enumerable.Range(1, 6).Select(report => Connections(
            [.. Enumerable.Range(1, 8).Select(node => Report(report, report - 1, node: node)),
             .. Enumerable.Range(9, 9).Select(node => Report(1, 0, node: node)),
             .. extraSource is null ? [] : new[] { Report(1, 1, "INIT", extraSource, -1) }])).ToArray();
    }

    [Theory]
    [InlineData(null)]
    [InlineData("configured")]
    public void Given_SeventeenHandles_When_Judged_Then_TheSumsAreThoseOfTheSmokeAndTheBootstrapHandleIsLeftOut(string? source)
    {
        JsonElement connections = ConnectionsOf(SmokeHandles(source));
        Assert.Equal((17, 57, 40, 6), (connections.GetProperty("handles").GetInt64(), connections.GetProperty("connects").GetInt64(),
            connections.GetProperty("reconnects").GetInt64(), connections.GetProperty("reports").GetInt64()));
    }

    [Fact]
    public void Given_AFurtherHandleOfAnotherSource_When_Judged_Then_ItIsCounted()
    {
        JsonElement connections = ConnectionsOf(SmokeHandles("learned"));
        Assert.Equal((18, 58), (connections.GetProperty("handles").GetInt64(), connections.GetProperty("connects").GetInt64()));
    }

    [Theory]
    [InlineData(2L, 1L, 1L, 1L)]
    [InlineData(1L, 2L, 2L, 1L)]
    [InlineData(null, 0L, 1L, 0L)]
    [InlineData(1L, null, 1L, 0L)]
    public void Given_AFallingOrMissingCounterOnOneHandle_When_Judged_Then_BothSumsAreNull(long? firstConnects, long? firstDisconnects, long? secondConnects, long? secondDisconnects)
    {
        JsonElement connections = ConnectionsOf(
            Connections(Report(firstConnects, firstDisconnects), Report(1, 0, node: 2)),
            Connections(Report(secondConnects, secondDisconnects), Report(1, 0, node: 2)));
        Assert.Equal(JsonValueKind.Null, connections.GetProperty("connects").ValueKind);
        Assert.Equal(JsonValueKind.Null, connections.GetProperty("reconnects").ValueKind);
    }

    [Fact]
    public void Given_AHandleThatNeverConnected_When_Judged_Then_ItIsNotAHandle()
    {
        JsonElement connections = ConnectionsOf(Connections(Report(0, 0, "INIT"), Report(1, 0, node: 2)));
        Assert.Equal((1, 1), (connections.GetProperty("handles").GetInt64(), connections.GetProperty("connects").GetInt64()));
    }

    [Fact]
    public void Given_TwoSourcesThatShareANodeId_When_Judged_Then_TheyAreTwoHandles()
    {
        JsonElement pair = ConnectionsOf(Connections(Report(3, 0), Report(1, 0, source: "logical")), Connections(Report(3, 0), Report(1, 0, source: "logical")));
        Assert.Equal((2, 4, 0), (pair.GetProperty("handles").GetInt64(), pair.GetProperty("connects").GetInt64(), pair.GetProperty("reconnects").GetInt64()));
    }

    [Fact]
    public void Given_AHandleWithNoUpReportAndNoConnect_When_Judged_Then_ReconnectsIsNull()
    {
        JsonElement never = ConnectionsOf(Connections(Report(0, 0, "INIT"), Report(1, 0, node: 2)));
        Assert.Equal(JsonValueKind.Null, never.GetProperty("reconnects").ValueKind);
    }

    [Fact]
    public void Given_AHandleWhoseConnectsIsNull_When_Judged_Then_ItIsNotCountedAsAHandle()
    {
        JsonElement missing = ConnectionsOf(Connections(Report(null, 0), Report(1, 0, node: 2)));
        Assert.Equal(1, missing.GetProperty("handles").GetInt64());
    }

    [Fact]
    public void Given_ANullMemoryMax_When_Judged_Then_TheFieldIsNamed() =>
        Assert.Equal(["Field:memory_max"], FieldDetails(Judge(Build(memoryMax: null))));

    [Theory]
    [InlineData("WR", true)]
    [InlineData("RW", false)]
    [InlineData("R", false)]
    [InlineData("WWR", false)]
    [InlineData("RWR", true)]
    [InlineData("W", false)]
    public void Given_TheWindowEndedRow_When_Judged_Then_FinalReportNeedsExactlyOneFollowedByAReport(string order, bool expected)
    {
        ConsumerRow[] rows = order.Select(c => c == 'W' ? WindowEnded() : Connections(Report(1, 0))).ToArray();
        Assert.Equal(expected, ConnectionsOf(rows).GetProperty("final_report").GetBoolean());
    }

    [Theory]
    [InlineData(CpuMax, MemoryMax, true, SubjectUid, null)]
    [InlineData("20000 100000", MemoryMax, true, SubjectUid, "Field:cpu_max")]
    [InlineData(null, MemoryMax, true, SubjectUid, "Field:cpu_max")]
    [InlineData(CpuMax, "4294967295", true, SubjectUid, "Field:memory_max")]
    [InlineData(CpuMax, MemoryMax, false, SubjectUid, "Field:cgroup_v2")]
    [InlineData(CpuMax, MemoryMax, true, WitnessUid, "Field:pod_uid")]
    public void Given_ASubjectsLimitsAndPodUid_When_Judged_Then_EachDifferenceIsNamed(string? cpuMax, string memoryMax, bool cgroup, string uid, string? detail)
    {
        JsonElement block = Judge(Build(subjectUid: uid, cpuMax: cpuMax, memoryMax: memoryMax, cgroup: cgroup));
        Assert.Equal(detail is null ? [] : new[] { detail }, FieldDetails(block));
        Assert.Equal(detail is null, !Reasons(block).Contains("consumer_configuration_mismatch"));
        Assert.Equal(detail is null, block.TryGetProperty("k04", out _));
    }

    [Fact]
    public void Given_SwappedPodUids_When_Judged_Then_BothMembersAreNamed()
    {
        Assert.Equal(["Field:pod_uid", "Field:pod_uid"], FieldDetails(Judge(Build(subjectUid: WitnessUid, witnessUid: SubjectUid))));
    }

    [Fact]
    public void Given_AnotherScenario_When_Judged_Then_NoK04KeyIsAdded()
    {
        Assert.False(ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer.TryGetProperty("k04", out _));
    }

    // V1: the evidence document.
    private static JsonObject Document() => JsonNode.Parse($$$"""
        {"schema_version":1,
         "subject":{"pod_uid":"{{{SubjectUid}}}","unparsed":0,"distinct_search_names":4,"rows":[
           {"class":"absolute","type":"A","rcode":"NOERROR","count":1},{"class":"search","type":"A","rcode":"-","count":2}]},
         "witness":{"pod_uid":"{{{WitnessUid}}}","unparsed":0,"distinct_search_names":0,"rows":[]}}
        """)!.AsObject();

    [Fact]
    public void Given_TheDocument_When_Parsed_Then_ItsValuesRead()
    {
        Assert.True(ConsumerDnsEvidence.TryParse(Document().ToJsonString(), out ConsumerDnsEvidence? evidence));
        Assert.Equal((SubjectUid, 0, 4), (evidence.Subject.PodUid, evidence.Subject.Unparsed, evidence.Subject.DistinctSearchNames));
        Assert.Equal(new ConsumerDnsRow("search", "A", "-", 2), evidence.Subject.Rows[1]);
        Assert.Empty(evidence.Witness.Rows);
    }

    [Theory]
    [InlineData(64, true)]
    [InlineData(65, false)]
    public void Given_RowsAroundTheLimit_When_Parsed_Then_AtMostSixtyFourAreAccepted(int count, bool valid)
    {
        JsonObject document = Document();
        document["subject"]!["rows"] = new JsonArray(Enumerable.Range(10, count)
            .Select(i => (JsonNode)new JsonObject { ["class"] = "other", ["type"] = "T" + i, ["rcode"] = "NOERROR", ["count"] = 1 }).ToArray());
        Assert.Equal(valid, ConsumerDnsEvidence.TryParse(document.ToJsonString(), out _));
    }

    [Fact]
    public void Given_ALoneSurrogateEscape_When_Parsed_Then_ItIsRefused()
    {
        string text = Document().ToJsonString().Replace("\"NOERROR\"", "\"\\ud800\"", StringComparison.Ordinal);
        Assert.False(ConsumerDnsEvidence.TryParse(text, out _));
    }

    [Theory]
    [InlineData("schema_version")]
    [InlineData("extra_key")]
    [InlineData("extra_member_key")]
    [InlineData("extra_row_key")]
    [InlineData("missing_witness")]
    [InlineData("count_zero")]
    [InlineData("unparsed_negative")]
    [InlineData("search_names_string")]
    [InlineData("class_name")]
    [InlineData("class_number")]
    [InlineData("type_lower")]
    [InlineData("type_long")]
    [InlineData("type_newline")]
    [InlineData("rcode_lower")]
    [InlineData("rows_out_of_order")]
    [InlineData("repeated_triple")]
    [InlineData("pod_uid")]
    [InlineData("rows_object")]
    [InlineData("rcode_out_of_order")]
    [InlineData("type_empty")]
    [InlineData("rcode_long")]
    [InlineData("rcode_empty")]
    [InlineData("search_names_negative")]
    [InlineData("unparsed_over_int32")]
    [InlineData("pod_uid_format_n")]
    public void Given_ADocumentOutsideTheShape_When_Parsed_Then_ItIsRefused(string fault)
    {
        JsonObject document = Document();
        JsonObject subject = document["subject"]!.AsObject();
        JsonObject first = subject["rows"]![0]!.AsObject();
        switch (fault)
        {
            case "schema_version": document["schema_version"] = 2; break;
            case "extra_key": document["extra"] = 1; break;
            case "extra_member_key": subject["extra"] = 1; break;
            case "extra_row_key": first["extra"] = 1; break;
            case "missing_witness": document.Remove("witness"); break;
            case "count_zero": first["count"] = 0; break;
            case "unparsed_negative": subject["unparsed"] = -1; break;
            case "search_names_string": subject["distinct_search_names"] = "4"; break;
            case "class_name": first["class"] = "name"; break;
            case "class_number": first["class"] = 1; break;
            case "type_lower": first["type"] = "a"; break;
            case "type_long": first["type"] = new string('A', 17); break;
            case "type_newline": first["type"] = "A\n"; break;
            case "rcode_lower": first["rcode"] = "noerror"; break;
            case "rows_out_of_order": first["class"] = "search"; first["type"] = "AAAA"; break;
            case "repeated_triple": subject["rows"]![1] = first.DeepClone(); break;
            case "pod_uid": subject["pod_uid"] = "uid-subject"; break;
            case "rcode_out_of_order": first["rcode"] = "NXDOMAIN"; subject["rows"]![1] = new JsonObject { ["class"] = "absolute", ["type"] = "A", ["rcode"] = "NOERROR", ["count"] = 1 }; break;
            case "type_empty": first["type"] = ""; break;
            case "rcode_long": first["rcode"] = new string('A', 17); break;
            case "rcode_empty": first["rcode"] = ""; break;
            case "search_names_negative": subject["distinct_search_names"] = -1; break;
            case "unparsed_over_int32": subject["unparsed"] = 2147483648L; break;
            case "pod_uid_format_n": subject["pod_uid"] = new string('1', 32); break;
            default: subject["rows"] = new JsonObject(); break;
        }
        Assert.False(ConsumerDnsEvidence.TryParse(document.ToJsonString(), out _));
    }

    // The accepted side of each boundary of the document.
    [Fact]
    public void Given_ValuesAtTheirLimits_When_Parsed_Then_TheyAreAccepted()
    {
        JsonObject document = Document();
        document["subject"]!["unparsed"] = int.MaxValue;
        document["subject"]!["distinct_search_names"] = 0;
        document["subject"]!["rows"] = new JsonArray(
            new JsonObject { ["class"] = "absolute", ["type"] = "A", ["rcode"] = "NOERROR", ["count"] = 1 },
            new JsonObject { ["class"] = "absolute", ["type"] = "A", ["rcode"] = "NXDOMAIN", ["count"] = int.MaxValue },
            new JsonObject { ["class"] = "other", ["type"] = "TYPE-65", ["rcode"] = new string('A', 16), ["count"] = 1 },
            new JsonObject { ["class"] = "search", ["type"] = new string('A', 16), ["rcode"] = "-", ["count"] = 1 });
        Assert.True(ConsumerDnsEvidence.TryParse(document.ToJsonString(), out ConsumerDnsEvidence? evidence));
        Assert.Equal(4, evidence.Subject.Rows.Count);
    }

    [Theory]
    [InlineData(63, 63)]
    [InlineData(64, 64)]
    [InlineData(65, 64)]
    public void Given_DistinctErrorCodesAroundTheCap_When_Judged_Then_OnlyTheSixtyFourSmallestAreListedAscending(int distinct, int listed)
    {
        ConsumerRow[] rows = Enumerable.Range(1, distinct).Reverse().Append(1)
            .Select(code => new ConsumerRow("consumer_error", "", 0, F.Time.AddSeconds(3), Source: "error_handler", ErrorCode: code, ErrorReason: "synthetic", IsFatal: code == 2))
            .ToArray();
        JsonElement errors = Member(Judge(Build(rows))).GetProperty("consumer_errors");
        Assert.Equal((distinct + 1, 1), (errors.GetProperty("rows").GetInt64(), errors.GetProperty("fatal_rows").GetInt64()));
        Assert.Equal(Enumerable.Range(1, listed).Select(c => (long)c), errors.GetProperty("codes").EnumerateArray().Select(c => c.GetInt64()));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("{")]
    [InlineData("[]")]
    public void Given_TextThatIsNotTheDocument_When_Parsed_Then_ItIsRefused(string? text) => Assert.False(ConsumerDnsEvidence.TryParse(text, out _));

    [Fact]
    public void Given_ADuplicatedKey_When_Parsed_Then_ItIsRefused()
    {
        string text = Document().ToJsonString().Replace("\"schema_version\":1", "\"schema_version\":1,\"schema_version\":1", StringComparison.Ordinal);
        Assert.False(ConsumerDnsEvidence.TryParse(text, out _));
    }
}
#pragma warning restore CA1707
