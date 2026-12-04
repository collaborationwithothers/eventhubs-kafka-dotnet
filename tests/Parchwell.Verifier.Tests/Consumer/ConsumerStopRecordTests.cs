using System.Globalization;
using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The records of a C18 repeat: registration with shutdown_mode, stop_observed and consumer_error rows, and the stop receipt (plan 5.2).</summary>
public sealed class ConsumerStopRecordTests
{
    private const string Later = "2026-11-15T00:00:01.0000000Z";

    private static JsonObject StopRow(long sequence, string role = "subject", string time = ConsumerWireFixture.Stamp) => new()
    {
        ["schema_version"] = 1, ["kind"] = "stop_observed", ["instance_id"] = role, ["row_sequence"] = sequence, ["event_utc"] = time
    };

    private static JsonObject ErrorRow(long sequence, string source = "consume", string? reason = null, string role = "subject") => new()
    {
        ["schema_version"] = 1, ["kind"] = "consumer_error", ["instance_id"] = role, ["row_sequence"] = sequence, ["source"] = source,
        ["error_code"] = -195, ["is_fatal"] = false, ["reason"] = reason ?? "synthetic", ["event_utc"] = ConsumerWireFixture.Stamp
    };

    private static JsonObject Receipt(long rows, int blobs = 1, long processed = 0, string stop = ConsumerWireFixture.Stamp, string mode = "close", string outcome = "ok", string scenario = "C18")
    {
        JsonObject receipt = ConsumerWireFixture.Completion("subject", rows, blobs, processed);
        receipt.Remove("closed_utc");
        receipt["scenario_id"] = scenario;
        receipt["kind"] = "consumer_stop_receipt";
        receipt["stop_observed_utc"] = stop; receipt["shutdown_mode"] = mode;
        receipt["shutdown_started_utc"] = stop; receipt["shutdown_ended_utc"] = Later;
        receipt["shutdown_outcome"] = outcome; receipt["receipt_written_utc"] = Later;
        return receipt;
    }

    /// <summary>A C18 repeat: the subject's record holds one assignment, one error row and the stop row; the witness completes normally.</summary>
    private static ConsumerWireFixture Fixture(Action<ConsumerWireFixture>? change = null, bool receipt = true, string scenario = "C18")
    {
        var fixture = new ConsumerWireFixture();
        foreach (string role in new[] { "subject", "witness" })
        {
            JsonObject registration = ConsumerWireFixture.Registration(role);
            registration["scenario_id"] = scenario;
            if (role == "subject") registration["shutdown_mode"] = "close";
            fixture.Set(role, "registration.json", registration);
        }
        JsonObject completion = ConsumerWireFixture.Completion("witness", 1, 1, 0);
        completion["scenario_id"] = scenario;
        fixture.Set("witness", "completion.json", completion);
        fixture.Blobs.Remove(ConsumerWireFixture.Name("subject", "completion.json"));
        fixture.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1), StopRow(2)]);
        if (receipt) fixture.Set("subject", "stop-receipt.json", Receipt(3, scenario: scenario));
        change?.Invoke(fixture);
        return fixture;
    }

    private static async Task<ConsumerMember> Subject(ConsumerWireFixture fixture) =>
        Assert.Single((await fixture.Load()).Members, member => member.Registration?.Role == "subject" || member.Prefix.EndsWith("/subject/", StringComparison.Ordinal));

    [Fact]
    public async Task Given_C18Records_When_Loaded_Then_RowsReceiptAndModeParse()
    {
        ConsumerMember subject = await Subject(Fixture());
        Assert.False(subject.RegistrationInvalid);
        Assert.False(subject.RecordInvalid);
        Assert.Equal("close", subject.Registration!.ShutdownMode);
        Assert.Equal(["partition_event", "consumer_error", "stop_observed"], subject.Rows.Select(r => r.Kind));
        ConsumerRow error = subject.Rows[1];
        Assert.Equal(("consume", -195, "synthetic", false), (error.Source, error.ErrorCode, error.ErrorReason, error.IsFatal));
        Assert.Equal("ok", subject.StopReceipt!.ShutdownOutcome);
        Assert.Equal(3, subject.StopReceipt.Rows);
    }

    // C06 records its first instance like C18's subject: the registration mode, the error and stop rows, and the stop receipt.
    [Fact]
    public async Task Given_C06Records_When_Loaded_Then_RowsReceiptAndModeParse()
    {
        ConsumerMember subject = await Subject(Fixture(scenario: "C06"));
        Assert.False(subject.RegistrationInvalid);
        Assert.False(subject.RecordInvalid);
        Assert.Equal("close", subject.Registration!.ShutdownMode);
        Assert.Equal(["partition_event", "consumer_error", "stop_observed"], subject.Rows.Select(r => r.Kind));
        Assert.Equal("ok", subject.StopReceipt!.ShutdownOutcome);
    }

    [Theory]
    [InlineData("C01"), InlineData("C03"), InlineData("C10")]
    public async Task Given_ScenarioWithoutAStop_When_ItsRegistrationCarriesAShutdownMode_Then_RegistrationInvalid(string scenario)
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            JsonObject registration = ConsumerWireFixture.Registration("subject");
            registration["scenario_id"] = scenario;
            registration["shutdown_mode"] = "close";
            f.Set("subject", "registration.json", registration);
        }, scenario: "C18"));
        Assert.True(subject.RegistrationInvalid);
    }

    // C04 records its subject instances' consumer_error rows, and nothing else of a stop: no stop_observed row, no shutdown mode, no stop receipt.
    private static ConsumerWireFixture C04Fixture(IEnumerable<JsonObject> rows, bool shutdownMode = false, bool stopReceipt = false) => Fixture(f =>
    {
        JsonObject registration = ConsumerWireFixture.Registration("subject");
        registration["scenario_id"] = "C04";
        if (shutdownMode) registration["shutdown_mode"] = "close";
        f.Set("subject", "registration.json", registration);
        f.SetRows("subject", rows);
        if (stopReceipt) f.Set("subject", "stop-receipt.json", Receipt(2, scenario: "C04"));
    }, receipt: false, scenario: "C04");

    [Fact]
    public async Task Given_C04Records_When_ItsSubjectHoldsAnErrorRow_Then_TheRowIsReadAndCounted()
    {
        ConsumerMember subject = await Subject(C04Fixture([ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1)]));
        Assert.False(subject.RegistrationInvalid);
        Assert.False(subject.RecordInvalid);
        Assert.Equal(["partition_event", "consumer_error"], subject.Rows.Select(r => r.Kind));
        Assert.Equal(1, subject.Rows.Count(r => r.Kind == "consumer_error"));
    }

    [Fact]
    public async Task Given_C04Records_When_ItsSubjectHoldsAStopObservedRow_Then_RecordInvalid()
    {
        ConsumerMember subject = await Subject(C04Fixture([ConsumerWireFixture.Assignment("subject", [0]), StopRow(1)]));
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_C04Records_When_ItsRegistrationCarriesAShutdownMode_Then_RecordInvalid()
    {
        ConsumerMember subject = await Subject(C04Fixture([ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1)], shutdownMode: true));
        Assert.False(subject.RegistrationInvalid);
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_C04Records_When_ItHoldsAStopReceipt_Then_RecordInvalid()
    {
        ConsumerMember subject = await Subject(C04Fixture([ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1)], stopReceipt: true));
        Assert.False(subject.RegistrationInvalid);
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_C06WithoutReceipt_When_Loaded_Then_NoReceiptAndNoInvalidity()
    {
        ConsumerMember subject = await Subject(Fixture(receipt: false, scenario: "C06"));
        Assert.Null(subject.StopReceipt);
        Assert.False(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_C18WithoutReceipt_When_Loaded_Then_NoReceiptAndNoInvalidity()
    {
        ConsumerMember subject = await Subject(Fixture(receipt: false));
        Assert.Null(subject.StopReceipt);
        Assert.False(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("stop_extra"), InlineData("stop_missing"), InlineData("error_extra"), InlineData("error_missing"), InlineData("receipt_extra"), InlineData("receipt_missing")]
    public async Task Given_ExtraOrMissingKey_When_Loaded_Then_RecordInvalid(string mutation)
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            JsonObject stop = StopRow(2), error = ErrorRow(1), receipt = Receipt(3);
            switch (mutation)
            {
                case "stop_extra": stop["extra"] = 1; break;
                case "stop_missing": stop.Remove("event_utc"); break;
                case "error_extra": error["extra"] = 1; break;
                case "error_missing": error.Remove("is_fatal"); break;
                case "receipt_extra": receipt["extra"] = 1; break;
                default: receipt.Remove("shutdown_ended_utc"); break;
            }
            f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), error, stop]);
            f.Set("subject", "stop-receipt.json", receipt);
        }));
        Assert.True(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("extra_key"), InlineData("non_string")]
    public async Task Given_MalformedShutdownMode_When_Loaded_Then_RegistrationInvalid(string mutation)
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            JsonObject registration = ConsumerWireFixture.Registration("subject");
            registration["scenario_id"] = "C18";
            registration["shutdown_mode"] = mutation == "non_string" ? 1 : "close";
            if (mutation == "extra_key") registration["extra"] = 1;
            f.Set("subject", "registration.json", registration);
        }));
        Assert.True(subject.RegistrationInvalid);
    }

    [Fact]
    public async Task Given_C18RegistrationWithoutMode_When_Loaded_Then_ItParsesWithNullModeSoTheJudgementCanNameTheMismatch()
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            JsonObject registration = ConsumerWireFixture.Registration("subject");
            registration["scenario_id"] = "C18";
            f.Set("subject", "registration.json", registration);
        }));
        Assert.False(subject.RegistrationInvalid);
        Assert.Null(subject.Registration!.ShutdownMode);
    }

    [Theory]
    [InlineData("error_source_poll"), InlineData("receipt_outcome_cancelled"), InlineData("stop_seen_kind"), InlineData("reason_over_1024")]
    public async Task Given_ValueOutsideItsSet_When_Loaded_Then_RecordInvalid(string mutation)
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            JsonObject error = ErrorRow(1), stop = StopRow(2), receipt = Receipt(3);
            switch (mutation)
            {
                case "error_source_poll": error["source"] = "poll"; break;
                case "receipt_outcome_cancelled": receipt["shutdown_outcome"] = "cancelled"; break;
                case "stop_seen_kind": stop["kind"] = "stop_seen"; break;
                default: error["reason"] = new string('x', 1025); break;
            }
            f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), error, stop]);
            f.Set("subject", "stop-receipt.json", receipt);
        }));
        Assert.True(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("ok"), InlineData("failed"), InlineData("timed_out")]
    public async Task Given_EachShutdownOutcome_When_Loaded_Then_TheReceiptParses(string outcome)
    {
        ConsumerMember subject = await Subject(Fixture(f => f.Set("subject", "stop-receipt.json", Receipt(3, outcome: outcome))));
        Assert.False(subject.RecordInvalid);
        Assert.Equal(outcome, subject.StopReceipt!.ShutdownOutcome);
    }

    [Theory]
    [InlineData("consume"), InlineData("error_handler")]
    public async Task Given_EachErrorSource_When_Loaded_Then_TheRowParses(string source)
    {
        ConsumerMember subject = await Subject(Fixture(f => f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1, source), StopRow(2)])));
        Assert.False(subject.RecordInvalid);
        Assert.Equal(source, subject.Rows[1].Source);
    }

    [Theory]
    [InlineData("consumer_completion"), InlineData("consumer_stop_receipts")]
    public async Task Given_ReceiptOfAnotherKind_When_Loaded_Then_RecordInvalid(string kind)
    {
        JsonObject receipt = Receipt(3);
        receipt["kind"] = kind;
        ConsumerMember subject = await Subject(Fixture(f => f.Set("subject", "stop-receipt.json", receipt)));
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_ReasonOfExactlyTheLimit_When_Loaded_Then_Valid()
    {
        ConsumerMember subject = await Subject(Fixture(f => f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1, reason: new string('x', 1024)), StopRow(2)])));
        Assert.False(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("rows_one_less"), InlineData("stop_time_one_tick_off"), InlineData("blobs_one_more"), InlineData("processed_one_less"), InlineData("mode_differs"), InlineData("pod_uid_differs")]
    public async Task Given_ReceiptThatDisagreesWithTheRecord_When_Loaded_Then_RecordInvalid(string mutation)
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            JsonObject receipt = Receipt(3);
            switch (mutation)
            {
                case "rows_one_less": receipt["rows"] = 2; break;
                case "stop_time_one_tick_off": receipt["stop_observed_utc"] = "2026-11-15T00:00:00.0000001Z"; break;
                case "blobs_one_more": receipt["record_blobs"] = 2; break;
                case "processed_one_less":
                    f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ConsumerWireFixture.Processed("subject", 100, 1), StopRow(2)]);
                    break;
                case "mode_differs": receipt["shutdown_mode"] = "dispose"; break;
                default: receipt["pod_uid"] = "other"; break;
            }
            f.Set("subject", "stop-receipt.json", receipt);
        }));
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_TwoStopRows_When_Loaded_Then_ReceiptTimeIsNotComparedSoTheJudgementReportsStopInvalid()
    {
        ConsumerMember subject = await Subject(Fixture(f =>
        {
            f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), StopRow(1), StopRow(2, time: Later)]);
            f.Set("subject", "stop-receipt.json", Receipt(3, stop: "2026-11-15T00:00:00.5000000Z"));
        }));
        Assert.False(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("shutdown_mode_in_registration"), InlineData("stop_row"), InlineData("error_row")]
    public async Task Given_StopShapesOnAnotherScenario_When_Loaded_Then_TheClosedShapesStillReject(string shape)
    {
        var fixture = new ConsumerWireFixture();
        if (shape == "shutdown_mode_in_registration")
        {
            JsonObject registration = ConsumerWireFixture.Registration("subject");
            registration["shutdown_mode"] = "close";
            fixture.Set("subject", "registration.json", registration);
        }
        else fixture.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), shape == "stop_row" ? StopRow(1) : ErrorRow(1)]);
        ConsumerMember subject = await Subject(fixture);
        Assert.Equal(shape == "shutdown_mode_in_registration", subject.RegistrationInvalid);
        if (shape != "shutdown_mode_in_registration") Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_OtherScenarioWithAStopReceiptBlob_When_Loaded_Then_ItIsNotRead()
    {
        var fixture = new ConsumerWireFixture();
        fixture.Set("subject", "stop-receipt.json", Receipt(1));
        ConsumerMember subject = await Subject(fixture);
        Assert.Null(subject.StopReceipt);
        Assert.DoesNotContain(ConsumerWireFixture.Name("subject", "stop-receipt.json"), fixture.Reads);
    }

    [Fact]
    public async Task Given_StartLineRead_When_C18RecordsAreLoadedWithoutCompletions_Then_NoReceiptIsRead()
    {
        ConsumerWireFixture fixture = Fixture();
        await fixture.Load(completions: false);
        Assert.DoesNotContain(ConsumerWireFixture.Name("subject", "stop-receipt.json"), fixture.Reads);
    }

    [Fact]
    public void Given_Timestamp_When_ReceiptWritten_Then_TheFixtureStampsAreTheCodecFormat()
    {
        Assert.Equal(28, Later.Length);
        Assert.True(DateTimeOffset.TryParseExact(Later, "yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'", CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out _));
    }
}
