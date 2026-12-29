using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Results;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The rows of a C09 member's record as the verifier reads them (plan c09-verifier-records of issue 1066, tests T2 to T10).</summary>
public sealed class C09ArtifactCodecTests
{
    // The bytes the worker writes, pinned on the worker's side by C09ExplicitCommitTests and C09CommitStatisticsRowTests (plan section 6, "Literal lines").
    internal const string L1 = """
        {"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"returned","error_code":0,"error_reason":null,"submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[{"topic":"document-events","partition":16,"offset":42,"error_code":0}],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}
        """;
    internal const string L2 = """
        {"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"partition_exception","error_code":0,"error_reason":null,"submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[{"topic":"document-events","partition":16,"offset":42,"error_code":25}],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}
        """;
    internal const string L3 = """
        {"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"request_exception","error_code":16,"error_reason":"synthetic","submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}
        """;
    internal const string L4 = """
        {"schema_version":1,"kind":"commit_statistics","instance_id":"subject","row_sequence":3,"report_time":1798459200,"offset_commit_requests":42,"throttle_max_ms":120,"throttle_count":2,"event_utc":"2026-12-28T12:00:00.7000000Z"}
        """;
    internal const string L5 = """
        {"schema_version":1,"kind":"commit_statistics","instance_id":"subject","row_sequence":3,"report_time":null,"offset_commit_requests":null,"throttle_max_ms":null,"throttle_count":null,"event_utc":"2026-12-28T12:00:00.7000000Z"}
        """;

    private static DateTimeOffset At(int millisecond) => new(2026, 12, 28, 12, 0, 0, millisecond, TimeSpan.Zero);

    private static JsonObject Line(string text) => JsonNode.Parse(text)!.AsObject();

    private static JsonObject Tag(JsonObject value, string scenario, string configuration)
    {
        value["scenario_id"] = scenario; value["configuration_id"] = configuration; value["phase"] = configuration;
        return value;
    }

    /// <summary>A record of one assignment and the given rows, each numbered by its place in the record.</summary>
    private static ConsumerWireFixture Fixture(string scenario, string configuration, params JsonObject[] rows)
    {
        var fixture = new ConsumerWireFixture();
        JsonObject[] all = [ConsumerWireFixture.Assignment("subject", [16]), .. rows];
        for (int index = 1; index < all.Length; index++) all[index]["row_sequence"] = index;
        fixture.Set("subject", "registration.json", Tag(ConsumerWireFixture.Registration("subject"), scenario, configuration));
        fixture.SetRows("subject", all);
        fixture.Set("subject", "completion.json", Tag(ConsumerWireFixture.Completion("subject", all.Length, 1, 0), scenario, configuration));
        return fixture;
    }

    private static async Task<ConsumerMember> Subject(ConsumerWireFixture fixture) =>
        Assert.Single((await fixture.Load()).Members, member => member.Prefix.EndsWith("/subject/", StringComparison.Ordinal));

    private static Task<ConsumerMember> C09Subject(params JsonObject[] rows) => Subject(Fixture("C09", "C1", rows));

    private static async Task<ConsumerRow> Read(JsonObject row)
    {
        ConsumerMember subject = await C09Subject(row);
        Assert.False(subject.RecordInvalid);
        return subject.Rows[1];
    }

    [Theory]
    [InlineData(L1, "returned", 0, null, 0)]
    [InlineData(L2, "partition_exception", 0, null, 25)]
    [InlineData(L3, "request_exception", 16, "synthetic", null)]
    public async Task Given_AnExplicitCommitRow_When_Loaded_Then_EveryValueReads(string line, string outcome, int error, string? reason, int? offsetError)
    {
        ConsumerRow row = await Read(Line(line));
        Assert.Equal(("commit", "explicit", outcome, error, reason), (row.Kind, row.Source, row.Outcome, row.ErrorCode, row.ErrorReason));
        Assert.Equal(new ConsumerCommitOffset("document-events", 16, 42), Assert.Single(row.Submitted!));
        ConsumerCommitOffset[] offsets = offsetError is int code ? [new("document-events", 16, 42, code)] : [];
        Assert.Equal(offsets, row.Offsets);
        Assert.Equal((At(0), At(700), At(700)), (row.CommitStartedUtc, row.CommitEndedUtc, row.Time));
    }

    [Fact]
    public async Task Given_ACallbackRowInAC09Record_When_Loaded_Then_ItReadsWithoutTimes()
    {
        ConsumerMember subject = await C09Subject(Line(L1), ConsumerWireFixture.Commit("subject"));
        Assert.False(subject.RecordInvalid);
        ConsumerRow row = subject.Rows[2];
        Assert.Equal(("callback", null, null, null), (row.Source, row.Submitted, row.CommitStartedUtc, row.CommitEndedUtc));
    }

    [Theory]
    [InlineData("no_start")]
    [InlineData("no_end")]
    [InlineData("extra_key")]
    [InlineData("submitted_array")]
    [InlineData("submitted_null")]
    [InlineData("submitted_without_partition")]
    [InlineData("submitted_extra_key")]
    [InlineData("submitted_negative_partition")]
    [InlineData("start_null")]
    [InlineData("end_without_fraction")]
    [InlineData("submitted_other_offset")]
    [InlineData("callback_with_times")]
    [InlineData("renamed_to_callback")]
    [InlineData("request_exception_without_code")]
    public async Task Given_ACommitRowOutsideTheC09Shape_When_Loaded_Then_TheRecordIsInvalid(string fault)
    {
        JsonObject row = fault switch
        {
            "callback_with_times" => ConsumerWireFixture.Commit("subject"),
            "request_exception_without_code" => Line(L3),
            _ => Line(L1)
        };
        switch (fault)
        {
            case "no_start": row.Remove("commit_started_utc"); break;
            case "no_end": row.Remove("commit_ended_utc"); break;
            case "extra_key": row["extra"] = 1; break;
            case "submitted_array": row["submitted"] = new JsonArray(row["submitted"]!.DeepClone()); break;
            case "submitted_null": row["submitted"] = null; break;
            case "submitted_without_partition": row["submitted"]!.AsObject().Remove("partition"); break;
            case "submitted_extra_key": row["submitted"]!["extra"] = 1; break;
            case "submitted_negative_partition": row["submitted"]!["partition"] = -1; break;
            case "start_null": row["commit_started_utc"] = null; break;
            case "end_without_fraction": row["commit_ended_utc"] = "2026-12-28T12:00:00Z"; break;
            case "submitted_other_offset": row["submitted"]!["offset"] = 43; break;
            case "callback_with_times":
                row["commit_started_utc"] = "2026-12-28T12:00:00.0000000Z"; row["commit_ended_utc"] = "2026-12-28T12:00:00.7000000Z"; break;
            case "renamed_to_callback": row["source"] = "callback"; break;
            default: row["error_code"] = 0; break;
        }
        Assert.True((await C09Subject(row)).RecordInvalid);
    }

    [Theory]
    [InlineData("C1", "2026-12-28T11:59:59.9999999Z")]
    [InlineData("C1", "2026-12-28T12:00:00.0000000Z")]
    [InlineData("C0", "2026-12-28T12:00:00.7000000Z")]
    public async Task Given_ARowTheJudgementMustName_When_Loaded_Then_TheRecordStaysValid(string configuration, string end)
    {
        JsonObject row = Line(L1);
        row["commit_ended_utc"] = end;
        ConsumerMember subject = await Subject(Fixture("C09", configuration, row));
        Assert.False(subject.RecordInvalid);
        Assert.Equal("explicit", subject.Rows[1].Source);
    }

    private static (long?, long?, long?, long?) Values(ConsumerRow row) => (row.ReportTime, row.OffsetCommitRequests, row.ThrottleMaxMs, row.ThrottleCount);

    [Fact]
    public async Task Given_TheWorkersStatisticsRows_When_Loaded_Then_TheirValuesRead()
    {
        ConsumerRow row = await Read(Line(L4));
        Assert.Equal("commit_statistics", row.Kind);
        Assert.Equal((1798459200L, 42L, 120L, 2L), Values(row));
        Assert.Equal((null, null, null, null), Values(await Read(Line(L5))));
    }

    [Theory]
    [InlineData("report_time")]
    [InlineData("offset_commit_requests")]
    [InlineData("throttle_max_ms")]
    [InlineData("throttle_count")]
    public async Task Given_OneNullStatisticsValue_When_Loaded_Then_OnlyThatValueIsNull(string key)
    {
        JsonObject line = Line(L4);
        line[key] = null;
        (long?, long?, long?, long?) expected = (key == "report_time" ? null : 1798459200L, key == "offset_commit_requests" ? null : 42L,
            key == "throttle_max_ms" ? null : 120L, key == "throttle_count" ? null : 2L);
        Assert.Equal(expected, Values(await Read(line)));
    }

    [Fact]
    public async Task Given_ZeroAndTheLargestStatisticsValues_When_Loaded_Then_TheyRead()
    {
        JsonObject zero = Line(L4);
        foreach (string key in new[] { "report_time", "offset_commit_requests", "throttle_max_ms", "throttle_count" }) zero[key] = 0;
        Assert.Equal((0L, 0L, 0L, 0L), Values(await Read(zero)));

        JsonObject largest = Line(L4);
        largest["throttle_max_ms"] = long.MaxValue;
        Assert.Equal(long.MaxValue, (await Read(largest)).ThrottleMaxMs);
    }

    public static TheoryData<string, string> StatisticsFaults()
    {
        var faults = new TheoryData<string, string>();
        foreach (string key in new[] { "report_time", "offset_commit_requests", "throttle_max_ms", "throttle_count" })
            foreach (string fault in new[] { "missing", "-1", "\"1\"", "1.5" })
                faults.Add(key, fault);
        faults.Add("broker", "1");
        faults.Add("throttle_max_ms", "9223372036854775808");
        return faults;
    }

    [Theory]
    [MemberData(nameof(StatisticsFaults))]
    public async Task Given_AStatisticsRowOutsideItsShape_When_Loaded_Then_TheRecordIsInvalid(string key, string fault)
    {
        JsonObject row = Line(L4);
        if (fault == "missing") row.Remove(key); else row[key] = JsonNode.Parse(fault);
        Assert.True((await C09Subject(row)).RecordInvalid);
    }

    [Fact]
    public async Task Given_AConsumerErrorRow_When_Loaded_Then_ItReads()
    {
        var error = new JsonObject
        {
            ["schema_version"] = 1, ["kind"] = "consumer_error", ["instance_id"] = "subject", ["row_sequence"] = 1, ["source"] = "error_handler",
            ["error_code"] = -195, ["is_fatal"] = false, ["reason"] = "synthetic", ["event_utc"] = ConsumerWireFixture.Stamp
        };
        ConsumerRow row = await Read(error);
        Assert.Equal(("consumer_error", "error_handler", -195, false, "synthetic"), (row.Kind, row.Source, row.ErrorCode, row.IsFatal, row.ErrorReason));
    }

    [Fact]
    public async Task Given_AStopRowAndItsReceiptInAC09Record_When_Loaded_Then_TheyRead()
    {
        var stop = new JsonObject { ["schema_version"] = 1, ["kind"] = "stop_observed", ["instance_id"] = "subject", ["row_sequence"] = 1, ["event_utc"] = ConsumerWireFixture.Stamp };
        ConsumerWireFixture fixture = Fixture("C09", "C1", stop);
        JsonObject registration = Tag(ConsumerWireFixture.Registration("subject"), "C09", "C1");
        registration["shutdown_mode"] = "close";
        fixture.Set("subject", "registration.json", registration);
        fixture.Blobs.Remove(ConsumerWireFixture.Name("subject", "completion.json"));
        JsonObject receipt = Tag(ConsumerWireFixture.Completion("subject", 2, 1, 0), "C09", "C1");
        receipt.Remove("closed_utc");
        receipt["kind"] = "consumer_stop_receipt"; receipt["shutdown_mode"] = "close"; receipt["shutdown_outcome"] = "ok";
        foreach (string key in new[] { "stop_observed_utc", "shutdown_started_utc", "shutdown_ended_utc", "receipt_written_utc" }) receipt[key] = ConsumerWireFixture.Stamp;
        fixture.Set("subject", "stop-receipt.json", receipt);

        ConsumerMember subject = await Subject(fixture);
        Assert.False(subject.RegistrationInvalid);
        Assert.False(subject.RecordInvalid);
        Assert.Equal(("close", "ok", "stop_observed"), (subject.Registration!.ShutdownMode, subject.StopReceipt!.ShutdownOutcome, subject.Rows[1].Kind));
    }

    [Theory]
    [InlineData("C03", L1)]
    [InlineData("C18", L1)]
    [InlineData("K04", L1)]
    [InlineData("C03", L4)]
    [InlineData("C18", L4)]
    [InlineData("K04", L4)]
    public async Task Given_AC09RowInAnotherScenariosRecord_When_Loaded_Then_TheRecordIsInvalid(string scenario, string line)
    {
        // The registration must read, or the record would be invalid for the instance ID alone.
        ConsumerWireFixture fixture = Fixture(scenario, "C1", Line(line));
        if (scenario == "K04")
        {
            JsonObject registration = Tag(ConsumerWireFixture.Registration("subject"), "K04", "C1");
            registration["cgroup_v2"] = true; registration["cpu_max"] = null; registration["memory_max"] = null;
            registration["resolv_ndots"] = null; registration["resolv_search_count"] = null; registration["resolv_nameserver_count"] = null;
            fixture.Set("subject", "registration.json", registration);
        }
        ConsumerMember subject = await Subject(fixture);
        Assert.False(subject.RegistrationInvalid);
        Assert.True(subject.RecordInvalid);
        Assert.Single(subject.Rows);
    }

    [Fact]
    public async Task Given_TodaysExplicitRowInAC03Record_When_Loaded_Then_ItStillReads()
    {
        ConsumerMember subject = await Subject(Fixture("C03", "C1", ConsumerWireFixture.Commit("subject", source: "explicit", outcome: "returned")));
        Assert.False(subject.RecordInvalid);
        Assert.Equal(("explicit", null, null), (subject.Rows[1].Source, subject.Rows[1].CommitStartedUtc, subject.Rows[1].CommitEndedUtc));
    }

    [Fact]
    public void Given_AC09RegistrationInAC03Repeat_When_Judged_Then_TheRegistrationIsInvalid()
    {
        ConsumerJudgementRequest request = ConsumerJudgementFixture.SetMember(ConsumerJudgementFixture.Create(), "subject",
            member => member with { Registration = member.Registration! with { ScenarioId = "C09" } });
        ConsumerJudgementResult result = ConsumerJudgement.Evaluate(request, ConsumerJudgementFixture.Read());
        Assert.Equal(VerifierResultStatus.Invalid, result.Status);
        Assert.Equal(["consumer_registration_invalid"], result.Consumer.GetProperty("reasons").EnumerateArray().Select(reason => reason.GetString()));
    }
}
#pragma warning restore CA1707
