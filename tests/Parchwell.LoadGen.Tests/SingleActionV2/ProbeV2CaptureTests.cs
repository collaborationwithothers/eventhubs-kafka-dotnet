using System.Text;
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.LoadGen.SingleActionV2;
using Xunit;

namespace Parchwell.LoadGen.Tests.SingleActionV2;

#pragma warning disable CA1707
public sealed class ProbeV2CaptureTests
{
    [Theory]
    [InlineData("record",119999,"success")][InlineData("record",120000,"success")][InlineData("record",120001,"no_outcome")]
    [InlineData("fatal",119999,"error")][InlineData("fatal",120000,"error")][InlineData("fatal",120001,"no_outcome")]
    [InlineData("nonfatal",119999,null)][InlineData("nonfatal",120000,null)][InlineData("nonfatal",120001,"no_outcome")]
    public void Given_FinalPollCrossesDeadline_When_CapturingSilence_Then_OnlyInWindowObservationsDisqualifyIt(string observation,long elapsed,string? outcome)
    {
        var clock = new TestClock { Milliseconds = elapsed };
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(),clock,0,120000);
        var request = new ProbeV2Requested("document-state","explicit",0,41,"aw==","dg==");
        if (observation == "record")
            capture.Read(new ConsumeResult<byte[],byte[]> { Topic = "document-state",Partition = 0,Offset = 41,Message = new() { Key = [107],Value = [118] } },request);
        else capture.Error(new Error(observation == "fatal" ? ErrorCode.Local_Fail : ErrorCode.Local_Transport,"synthetic",observation == "fatal"));
        clock.Milliseconds = Math.Max(elapsed,120000);
        capture.NoOutcome();
        var result = capture.Snapshot(1,"pod-r1",ProbeV2Stage.For("F06","C10","action"),new Dictionary<string,string>(),[],null,request);
        Assert.Equal(outcome,result.Result);
        Assert.Equal(outcome is not null,result.Terminal);
        if (observation == "record") Assert.Equal(elapsed,result.ReadObservation.Record!.ObservedElapsedMs);
        else Assert.Equal(elapsed,Assert.Single(result.ClientErrors).ObservedElapsedMs);
        Assert.False(capture.Limit);
    }

    [Theory]
    [InlineData("F06", 8, 8, false)]
    [InlineData("F06", 8, 9, true)]
    [InlineData("A05", 32, 32, false)]
    [InlineData("A05", 32, 33, true)]
    public void Given_ErrorsAtAndAboveTheLimit_When_Captured_Then_OnlyTheExcessIsRejected(string item, int allowed, int count, bool rejected)
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(item), new TestClock(), 0, 120000);
        for (int index = 0; index < count; index++) capture.Error(new Error(ErrorCode.Local_Transport, "synthetic"));
        var request = new ProbeV2Requested("document-state", "explicit", 0, 41, "aw==", "dg==");
        ProbeV2Repeat result = capture.Snapshot(1, "pod-r1", ProbeV2Stage.For("F06", "C10", "action"), new Dictionary<string, string>(), [], null, request);
        Assert.Equal(allowed, result.ClientErrors.Count);
        Assert.Equal(rejected, capture.Limit);
        string[] expected = rejected ? ["capture_limit", $"capture_rejected:MaxClientErrors:observed={count}:allowed={allowed}"] : [];
        Assert.Equal(expected, result.Diagnostics);
    }

    private const string Refused = "refused.";
    private const string Down = "1/1 brokers are down";

    private static ProbeV2Capture Counted(TestClock clock) =>
        new(ProbeV2Limits.Fixed("A06"), clock, 0, 330000, countErrors: true);
    private static void Raise(ProbeV2Capture capture, string reason = Refused, ErrorCode code = ErrorCode.TopicAuthorizationFailed, bool fatal = false) =>
        capture.Error(new Error(code, reason, fatal));
    private static void Deliver(ProbeV2Capture capture) => capture.Delivery(new DeliveryReport<byte[], byte[]>
    {
        Topic = "document-events", Partition = 0, Offset = Offset.Unset, Status = PersistenceStatus.NotPersisted,
        Error = new Error(ErrorCode.Local_MsgTimedOut, "timed out"), Message = new() { Key = [107], Value = [118] }
    });
    private static ProbeV2Repeat CountedSnapshot(ProbeV2Capture capture) => capture.Snapshot(1, "pod-r1", ProbeV2Stage.For("A06", "C1", "action"),
        new Dictionary<string, string>(), [], null, new ProbeV2Requested("document-events", "explicit", 0, null, "aw==", "dg=="));
    private static ProbeV2ErrorTotal Entry(int code, string origin, string text, int count, long first, long last, bool fatal = false) =>
        new(code, fatal, origin, text, count, first, last);

    [Fact]
    public void Given_ThousandsOfErrors_When_Counted_Then_TheRepeatReachesItsTerminalResult()
    {
        var clock = new TestClock { Milliseconds = 440 };
        ProbeV2Capture capture = Counted(clock);
        Raise(capture, "refused. (after 1ms in state AUTH_REQ)");
        Raise(capture, Down, ErrorCode.Local_AllBrokersDown);
        for (int index = 1; index <= 5798; index++)
        {
            clock.Milliseconds = 440 + 50 * index;
            Raise(capture, FormattableString.Invariant($"refused. (after {index % 3}ms in state AUTH_REQ)"));
        }
        clock.Milliseconds = 300100;
        Deliver(capture);
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.False(capture.Limit);
        Assert.Empty(result.Diagnostics);
        Assert.Equal(32, result.ClientErrors.Count);
        Assert.Equal([Entry(29, "broker", Refused, 5799, 440, 290340), Entry(-187, "local", Down, 1, 440, 440)], result.ClientErrorTotals);
        Assert.Equal("error", result.Result);
        Assert.Equal(-192, result.Error!.Code);
        Assert.Equal(300100, result.ElapsedMs);
    }

    [Theory]
    [InlineData(31, 31)]
    [InlineData(32, 32)]
    [InlineData(33, 32)]
    public void Given_ErrorsAroundTheLimit_When_Counted_Then_RowsStopAndTheSumGoesOn(int count, int rows)
    {
        ProbeV2Capture capture = Counted(new TestClock());
        for (int index = 0; index < count; index++) Raise(capture);
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal(rows, result.ClientErrors.Count);
        Assert.Equal(count, result.ClientErrorTotals!.Sum(total => total.Count));
        Assert.False(capture.Limit);
    }

    [Fact]
    public void Given_ErrorAfterTheTerminalResult_When_Counted_Then_TotalsIncludeIt()
    {
        ProbeV2Capture capture = Counted(new TestClock());
        for (int index = 0; index < 33; index++) Raise(capture);
        Deliver(capture);
        Raise(capture);
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal(34, Assert.Single(result.ClientErrorTotals!).Count);
        Assert.Equal(-192, result.Error!.Code);
    }

    [Fact]
    public void Given_FatalErrorAfterTheLimit_When_Counted_Then_ItEndsTheRepeat()
    {
        ProbeV2Capture capture = Counted(new TestClock());
        for (int index = 0; index < 32; index++) Raise(capture);
        Raise(capture, "fatal", ErrorCode.Local_Fatal, fatal: true);
        Deliver(capture);
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal("error", result.Result);
        Assert.Equal(-150, result.Error!.Code);
        Assert.DoesNotContain(result.ClientErrors, row => row.Code == -150);
        Assert.Equal(1, result.ClientErrorTotals!.Single(total => total.Code == -150).Count);
    }

    [Theory]
    [InlineData(15, false)]
    [InlineData(16, false)]
    [InlineData(17, true)]
    public void Given_DistinctTexts_When_Counted_Then_TheSeventeenthStops(int texts, bool rejected)
    {
        ProbeV2Capture capture = Counted(new TestClock());
        for (int index = 0; index < texts; index++) Raise(capture, index.ToString(System.Globalization.CultureInfo.InvariantCulture));
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal(rejected, capture.Limit);
        Assert.Equal(Math.Min(texts, 16), result.ClientErrorTotals!.Count);
        Assert.Equal(Math.Min(texts, 16), result.ClientErrors.Count);
        string[] expected = rejected ? ["capture_limit", "capture_rejected:MaxClientErrorTotals:observed=17:allowed=16"] : [];
        Assert.Equal(expected, result.Diagnostics);
    }

    [Fact]
    public void Given_OversizedReasonAfterTheLimit_When_Counted_Then_TheRepeatStops()
    {
        ProbeV2Capture capture = Counted(new TestClock());
        for (int index = 0; index < 32; index++) Raise(capture);
        Raise(capture, new string('x', 1025));
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal(["capture_limit", "capture_rejected:MaxErrorBytes:observed=1025:allowed=1024"], result.Diagnostics);
        Assert.Equal(32, Assert.Single(result.ClientErrorTotals!).Count);
    }

    [Theory]
    [InlineData("x (after 0ms in state AUTH_REQ)", "x")]
    [InlineData("x (after 30038ms in state CONNECT, 3 identical error(s) suppressed)", "x")]
    [InlineData("x (after 1ms in state AUTH_REQ) y", "x (after 1ms in state AUTH_REQ) y")]
    [InlineData("x (after ms in state A)", "x (after ms in state A)")]
    [InlineData("x (after 1ms in state AUTH_REQ)\n", "x (after 1ms in state AUTH_REQ)\n")]
    [InlineData("x", "x")]
    public void Given_ErrorText_When_Counted_Then_OnlyTheEndingIsRemoved(string reason, string text)
    {
        ProbeV2Capture capture = Counted(new TestClock());
        Raise(capture, reason);
        Assert.Equal(text, Assert.Single(CountedSnapshot(capture).ClientErrorTotals!).Text);
    }

    [Fact]
    public void Given_ClockThatMovesOnEachRead_When_Counted_Then_TotalsUseTheRowTimes()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed("A06"), new SteppingClock(), 0, 330000, countErrors: true);
        Raise(capture, "x");
        Raise(capture, "x");
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal([1L, 2L], result.ClientErrors.Select(row => row.ObservedElapsedMs));
        Assert.Equal([Entry(29, "broker", "x", 2, 1, 2)], result.ClientErrorTotals);
    }

    private sealed class SteppingClock : TimeProvider
    {
        private long reads;
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => ++reads;
    }

    [Fact]
    public void Given_OneTextWithTwoCodes_When_Counted_Then_EntriesStaySeparate()
    {
        var clock = new TestClock();
        ProbeV2Capture capture = Counted(clock);
        clock.Milliseconds = 10; Raise(capture, "x");
        clock.Milliseconds = 20; Raise(capture, "x", ErrorCode.Local_Transport);
        clock.Milliseconds = 30; Raise(capture, "x");
        clock.Milliseconds = 40; Raise(capture, "x", fatal: true);
        ProbeV2Repeat result = CountedSnapshot(capture);
        Assert.Equal([Entry(29, "broker", "x", 2, 10, 30), Entry(-195, "local", "x", 1, 20, 20), Entry(29, "broker", "x", 1, 40, 40, fatal: true)],
            result.ClientErrorTotals);
        Assert.Equal("error", result.Result);
        Assert.Equal(29, result.Error!.Code);
        Assert.Equal(40, result.ElapsedMs);
    }

    [Fact]
    public void Given_OneTextWithTwoCodesOfOneOrigin_When_Counted_Then_EntriesStaySeparate()
    {
        ProbeV2Capture capture = Counted(new TestClock());
        Raise(capture, "x", ErrorCode.Local_Transport);
        Raise(capture, "x", ErrorCode.Local_AllBrokersDown);
        Assert.Equal([Entry(-195, "local", "x", 1, 0, 0), Entry(-187, "local", "x", 1, 0, 0)], CountedSnapshot(capture).ClientErrorTotals);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("eA==")]
    public void Given_PresentRecordValue_When_CapturedAndSerialized_Then_NullEmptyAndBytesRemainDistinct(string? encoded)
    {
        var clock = new TestClock();
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), clock, 0, 120000);
        var request = new ProbeV2Requested("document-state", "explicit", 0, 41, "aw==", null);
        capture.Read(new ConsumeResult<byte[], byte[]>
        {
            Topic = "document-state", Partition = 0, Offset = 41,
            Message = new() { Key = Encoding.UTF8.GetBytes("k"), Value = encoded is null ? null! : Convert.FromBase64String(encoded) }
        }, request);
        ProbeV2Repeat result = capture.Snapshot(1, "pod-r1", ProbeV2Stage.For("E01", "C1", "read"), new Dictionary<string, string>(), [], null, request);
        Assert.Equal("success", result.Result);
        Assert.Equal(encoded, result.ReadObservation.Record!.ValueBase64);
        byte[] bytes = ProbeV2Wire.Encode(result, 524288);
        Assert.Equal(encoded, ProbeV2Wire.Read<ProbeV2Repeat>(bytes, 524288).ReadObservation.Record!.ValueBase64);
    }

    [Fact]
    public void Given_WrongOffsetThenExactOffsetWithWrongValue_When_Reading_Then_CapturesExactLocationWithoutJudgingValue()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 120000);
        var requested = new ProbeV2Requested("document-events", "explicit", 30, 9, "aw==", "dg==");
        var record = new ConsumeResult<byte[], byte[]> { Topic = "document-events", Partition = 30, Offset = 8, Message = new() { Key = [107], Value = [120] } };
        capture.Read(record, requested);
        Assert.False(capture.Terminal);
        record.Offset = 9;
        capture.Read(record, requested);
        ProbeV2Repeat result = capture.Snapshot(1, "pod-r1", ProbeV2Stage.For("B08", "C0", "read"), new Dictionary<string, string>(), [], null, requested);
        Assert.Equal(2, result.ReadObservation.RecordsSeen);
        Assert.Equal("eA==", result.ReadObservation.Record!.ValueBase64);
        Assert.Equal(9, result.ReadObservation.Record.Offset);
    }

    [Theory]
    [InlineData(119999, false)]
    [InlineData(120000, true)]
    [InlineData(120001, true)]
    public void Given_ReadWindowBoundary_When_ObservingSilence_Then_RequiresFullWindow(long elapsed, bool terminal)
    {
        var clock = new TestClock { Milliseconds = elapsed };
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), clock, 0, 120000);
        capture.NoOutcome();
        Assert.Equal(terminal, capture.Terminal);
    }

    [Fact]
    public void Given_NonfatalCallback_When_WindowExpires_Then_SilenceIsNotInvented()
    {
        var clock = new TestClock();
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), clock, 0, 120000);
        capture.Error(new Error(ErrorCode.Local_Transport));
        clock.Milliseconds = 120000;
        capture.NoOutcome();
        Assert.False(capture.Terminal);
        Assert.True(capture.HasErrors);
    }

    [Fact]
    public void Given_FirstPostTerminalStatistics_When_MoreReportsArrive_Then_RetainsOnlyFirstWithoutOverflow()
    {
        var clock = new TestClock();
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), clock, 0, 330000);
        capture.Statistics("before");
        capture.Delivery(new() { Topic = "document-events", Partition = 30, Offset = 9, Status = PersistenceStatus.Persisted, Error = new Error(ErrorCode.NoError) });
        capture.Statistics("first");
        capture.Statistics("second");
        var result = capture.Snapshot(1, "pod-r1", ProbeV2Stage.For("B08", "C0", "action"), new Dictionary<string, string>(), [], null,
            new("document-events", "automatic", null, null, "aw==", "dg=="));
        Assert.Equal("first", Encoding.UTF8.GetString(Convert.FromBase64String(Assert.Single(result.Statistics).RawBase64)));
        Assert.False(capture.Limit);
    }

    [Theory]
    [InlineData(ErrorCode.Local_Transport, -195, "local")]
    [InlineData(ErrorCode.Unknown, -1, "broker")]
    [InlineData(ErrorCode.TopicAuthorizationFailed, 29, "broker")]
    public void Given_DeliveryErrorCode_When_Captured_Then_OriginFollowsLocalErrorFlag(ErrorCode code, int expected, string origin)
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000);
        capture.Delivery(new() { Topic = "document-state", Partition = Partition.Any, Offset = Offset.Unset,
            Status = PersistenceStatus.NotPersisted, Error = new Error(code) });
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Equal("error", result.Result);
        Assert.Equal(expected, result.Error!.Code);
        Assert.Equal(origin, result.Error.Origin);
    }

    [Fact]
    public void Given_UnknownCodeDuringConstruction_When_Captured_Then_ConstructionOriginTakesPrecedence()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000);
        capture.Exception(new Error(ErrorCode.Unknown), true);
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Equal("error", result.Result);
        Assert.Equal(-1, result.Error!.Code);
        Assert.Equal("construction", result.Error.Origin);
    }

    [Fact]
    public void Given_ErrorDeliveryWithUnsetLocation_When_Captured_Then_ErrorRetainedAndNoLocationInvented()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000);
        capture.Delivery(new() { Topic = "document-state", Partition = Partition.Any, Offset = Offset.Unset,
            Status = PersistenceStatus.NotPersisted, Error = new Error(ErrorCode.TopicAuthorizationFailed) });
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Equal("error", result.Result);
        Assert.Equal((int)ErrorCode.TopicAuthorizationFailed, result.Error!.Code);
        Assert.Null(result.Delivery);
    }

    [Fact]
    public void Given_FatalCallbackThenAcknowledgedDelivery_When_Captured_Then_FirstTerminalWinsAndLocationSurvives()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000);
        capture.Error(new Error(ErrorCode.Local_Fail, "synthetic", true));
        capture.Delivery(new() { Topic = "document-state", Partition = 0, Offset = 4, Status = PersistenceStatus.Persisted, Error = new Error(ErrorCode.NoError) });
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Equal("error", result.Result);
        Assert.True(result.Error!.IsFatal);
        Assert.Equal(4, result.Delivery!.Offset);
        Assert.True(result.Error.Sequence < result.Delivery.Sequence);
    }

    [Theory]
    [InlineData(7, false)]
    [InlineData(8, false)]
    [InlineData(9, true)]
    public void Given_ErrorBudgetBoundary_When_CallbacksArrive_Then_OverflowIsIncomplete(int count, bool limited)
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000);
        for (int i = 0; i < count; i++) capture.Error(new Error(ErrorCode.Local_Transport));
        Assert.Equal(limited, capture.Limit);
        Assert.Equal(Math.Min(count, 8), Snapshot(capture).ClientErrors.Count);
    }

    [Fact]
    public void Given_DuplicateOrMissingOrUnknownWireKey_When_Reading_Then_Rejects()
    {
        byte[] bytes = ProbeV2Wire.Encode(ProbeV2Wire.Skipped(1, "assign_consume", "not_applicable_no_delivery"), 524288);
        string json = Encoding.UTF8.GetString(bytes);
        Assert.Throws<JsonException>(() => ProbeV2Wire.Read<ProbeV2Repeat>(Encoding.UTF8.GetBytes(json.Replace("\"repeat\":1", "\"repeat\":1,\"repeat\":1", StringComparison.Ordinal)), 524288));
        Assert.Throws<JsonException>(() => ProbeV2Wire.Read<ProbeV2Repeat>(Encoding.UTF8.GetBytes(json.Replace("\"repeat\":1,", "", StringComparison.Ordinal)), 524288));
        Assert.Throws<JsonException>(() => ProbeV2Wire.Read<ProbeV2Repeat>(Encoding.UTF8.GetBytes(json.Replace("\"repeat\":1", "\"repeat\":1,\"extra\":1", StringComparison.Ordinal)), 524288));
    }

    [Fact]
    public void Given_SharedDiagnosticBudget_When_LaterRepeatOverflows_Then_TotalRemainsBoundedAndGapRetained()
    {
        var budget = new ProbeV2DiagnosticBudget(100);
        var first = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000, budget);
        for (int index = 0; index < 100; index++) first.Diagnostic("synthetic-" + index);
        ProbeV2Repeat firstSnapshot = Snapshot(first);
        var second = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000, budget);
        second.Diagnostic("overflow");
        ProbeV2Repeat secondSnapshot = Snapshot(second);
        Assert.Equal(100, firstSnapshot.Diagnostics.Count + secondSnapshot.Diagnostics.Count);
        Assert.Contains("capture_limit", secondSnapshot.Diagnostics);
        Assert.True(second.Limit);
    }

    [Fact]
    public void Given_ClientLogsBeyondBudget_When_Sealed_Then_BytesStayBoundedAndScientificCaptureIsUnaffected()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 330000, logContext: "scenario_id=B08 run_id=run-1 repeat=1 ");
        for (int index = 0; index < 20; index++) capture.Log(new("native", SyslogLevel.Error, "synthetic", new string('x', 1024)));
        Assert.True(capture.Logs().Sum(line => Encoding.UTF8.GetByteCount(line) + 1) <= 16384);
        Assert.Contains(capture.Logs(), line => line.StartsWith("probe_v2_client_log_capped", StringComparison.Ordinal));
        Assert.False(capture.Limit);
        Assert.Empty(Snapshot(capture).Diagnostics);
    }

    [Fact]
    public void Given_Redactor_When_LoggingText_Then_LineCarriesRedactedMessage()
    {
        ProbeV2Options options = ProbeV2OptionsTests.NativeOptions("nativejwt", "jwt-bearer");
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 120000, redact: value => ProbeV2NativeAuthentication.Redact(value, options));
        capture.Log(new("native", SyslogLevel.Error, "synthetic", "x 11111111-1111-1111-1111-111111111111 eyJa.eyJb.c"));
        Assert.EndsWith("x [guid] [jwt]", Assert.Single(capture.Logs()), StringComparison.Ordinal);
    }

    [Fact]
    public void Given_Redactor_When_ClientErrorIsCaptured_Then_ReasonIsRedacted()
    {
        ProbeV2Options options = ProbeV2OptionsTests.NativeOptions("nativejwt", "jwt-bearer");
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 120000, redact: value => ProbeV2NativeAuthentication.Redact(value, options));
        capture.Error(new Error(ErrorCode.Local_Transport, "11111111-1111-1111-1111-111111111111", false));
        Assert.Equal("[guid]", Assert.Single(Snapshot(capture).ClientErrors).Reason);
    }

    [Fact]
    public void Given_Redactor_When_KafkaExceptionErrorIsCaptured_Then_ReasonIsRedactedAndOriginIsLocal()
    {
        ProbeV2Options options = ProbeV2OptionsTests.NativeOptions("nativejwt", "jwt-bearer");
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 120000, redact: value => ProbeV2NativeAuthentication.Redact(value, options));
        capture.Exception(new Error(ErrorCode.Local_Authentication, "eyJa.eyJb.c"), false);
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Equal("[jwt]", result.Error!.Reason);
        Assert.Equal("local", result.Error.Origin);
    }

    [Fact]
    public void Given_Redactor_When_ProduceFailureDeliveryIsCaptured_Then_ReasonIsRedactedAndLocationIsNotInvented()
    {
        ProbeV2Options options = ProbeV2OptionsTests.NativeOptions("nativejwt", "jwt-bearer");
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 120000, redact: value => ProbeV2NativeAuthentication.Redact(value, options));
        capture.Delivery(new() { Topic = "document-events", Partition = Partition.Any, Offset = Offset.Unset,
            Status = PersistenceStatus.NotPersisted, Error = new Error(ErrorCode.TopicAuthorizationFailed, "22222222-2222-2222-2222-222222222222") });
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Null(result.Delivery);
        Assert.Equal("error", result.Result);
        Assert.Equal(29, result.Error!.Code);
        Assert.Equal("broker", result.Error.Origin);
        Assert.Equal("[guid]", result.Error.Reason);
    }

    [Fact]
    public void Given_NoRedactor_When_CapturingNativeLookingText_Then_RawTextIsRecorded()
    {
        var capture = new ProbeV2Capture(ProbeV2Limits.Fixed(), new TestClock(), 0, 120000);
        capture.Log(new("native", SyslogLevel.Error, "synthetic", "x 11111111-1111-1111-1111-111111111111 eyJa.eyJb.c"));
        capture.Error(new Error(ErrorCode.Local_Transport, "11111111-1111-1111-1111-111111111111", false));
        capture.Exception(new Error(ErrorCode.Local_Authentication, "eyJa.eyJb.c"), false);
        Assert.EndsWith("x 11111111-1111-1111-1111-111111111111 eyJa.eyJb.c", Assert.Single(capture.Logs()), StringComparison.Ordinal);
        ProbeV2Repeat result = Snapshot(capture);
        Assert.Equal("11111111-1111-1111-1111-111111111111", Assert.Single(result.ClientErrors).Reason);
        Assert.Equal("eyJa.eyJb.c", result.Error!.Reason);
    }

    private static ProbeV2Repeat Snapshot(ProbeV2Capture capture) => capture.Snapshot(1, "pod-r1", ProbeV2Stage.For("F06", "C2", "action"),
        new Dictionary<string, string>(), [], null, new("document-state", "explicit", 0, null, "aw==", "dg=="));
}

internal sealed class TestClock : TimeProvider
{
    internal List<TimerStub> Timers { get; } = [];
    internal long Milliseconds;
    internal Action? OnDelay;
    public override long TimestampFrequency => 1000;
    public override long GetTimestamp() => Milliseconds;
    public override DateTimeOffset GetUtcNow() => DateTimeOffset.FromUnixTimeMilliseconds(Milliseconds);
    public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
    {
        if (dueTime > TimeSpan.Zero && dueTime <= TimeSpan.FromMilliseconds(100))
        {
            Milliseconds += (long)dueTime.TotalMilliseconds;
            Action? action = OnDelay; OnDelay = null; action?.Invoke();
            callback(state);
        }
        var timer = new TimerStub(dueTime);
        Timers.Add(timer);
        return timer;
    }
    internal sealed class TimerStub(TimeSpan initialDueTime) : ITimer
    {
        internal TimeSpan InitialDueTime { get; } = initialDueTime;
        internal List<TimeSpan> ChangedDueTimes { get; } = [];
        internal bool IsDisposed { get; private set; }
        public bool Change(TimeSpan dueTime, TimeSpan period) { ChangedDueTimes.Add(dueTime); return true; }
        public void Dispose() => IsDisposed = true;
        public ValueTask DisposeAsync() => ValueTask.CompletedTask;
    }
}
