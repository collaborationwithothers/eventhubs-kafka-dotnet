using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The records of a C14 repeat: the role <c>zombie</c>, the <c>zombie_consumed</c> row, <c>consumer_error</c> rows and the fenced receipt (plan c14-run 3D.2, tests V1 and R4-1).</summary>
public sealed class C14ArtifactCodecTests
{
    private const string Later = "2026-11-15T00:00:01.0000000Z";

    private static JsonObject ZombieRow(long sequence, string role = "zombie", int partition = 0, long offset = 100) => new()
    {
        ["schema_version"] = 1, ["kind"] = "zombie_consumed", ["instance_id"] = role, ["row_sequence"] = sequence, ["partition"] = partition, ["offset"] = offset, ["event_utc"] = ConsumerWireFixture.Stamp
    };

    private static JsonObject ErrorRow(long sequence, string role = "subject", bool fatal = true) => new()
    {
        ["schema_version"] = 1, ["kind"] = "consumer_error", ["instance_id"] = role, ["row_sequence"] = sequence, ["source"] = "consume",
        ["error_code"] = 82, ["is_fatal"] = fatal, ["reason"] = "fenced", ["event_utc"] = ConsumerWireFixture.Stamp
    };

    private static JsonObject Tag(JsonObject value, string scenario, string configuration)
    {
        value["scenario_id"] = scenario; value["configuration_id"] = configuration; value["phase"] = configuration;
        return value;
    }

    private static JsonObject Fenced(string role, long rows, int blobs, long processed, string scenario = "C14", string configuration = "C1")
    {
        JsonObject receipt = Tag(ConsumerWireFixture.Completion(role, rows, blobs, processed), scenario, configuration);
        receipt.Remove("closed_utc");
        receipt["kind"] = "consumer_fenced_receipt";
        receipt["error_code"] = 82; receipt["error_reason"] = "fenced"; receipt["fatal_utc"] = ConsumerWireFixture.Stamp; receipt["receipt_written_utc"] = Later;
        return receipt;
    }

    /// <summary>A C14 repeat: C0 has a zombie that consumed one message; C1 has two members and a fenced subject.</summary>
    private static ConsumerWireFixture Fixture(string configuration, Action<ConsumerWireFixture>? change = null)
    {
        var fixture = new ConsumerWireFixture();
        string[] roles = configuration == "C0" ? ["subject", "witness", "zombie"] : ["subject", "witness"];
        foreach (string role in roles)
        {
            fixture.Set(role, "registration.json", Tag(ConsumerWireFixture.Registration(role), "C14", configuration));
            fixture.Set(role, "completion.json", Tag(ConsumerWireFixture.Completion(role, 1, 1, 0), "C14", configuration));
            fixture.SetRows(role, [ConsumerWireFixture.Assignment(role, role == "subject" ? [0] : [])]);
        }
        if (configuration == "C0") fixture.SetRows("zombie", [ConsumerWireFixture.Assignment("zombie", []), ZombieRow(1)]);
        else
        {
            fixture.Blobs.Remove(ConsumerWireFixture.Name("subject", "completion.json"));
            fixture.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1)]);
            fixture.Set("subject", "fenced-receipt.json", Fenced("subject", 2, 1, 0));
        }
        if (configuration == "C0") fixture.Set("zombie", "completion.json", Tag(ConsumerWireFixture.Completion("zombie", 2, 1, 0), "C14", "C0"));
        change?.Invoke(fixture);
        return fixture;
    }

    private static async Task<ConsumerMember> Member(ConsumerWireFixture fixture, string role) =>
        Assert.Single((await fixture.Load()).Members, member => member.Prefix.EndsWith("/" + role + "/", StringComparison.Ordinal));

    // V1
    [Fact]
    public async Task Given_C14C0RecordsWithAZombie_When_Loaded_Then_TheZombieRegistrationRowAndReceiptRead()
    {
        ConsumerMember zombie = await Member(Fixture("C0"), "zombie");
        Assert.False(zombie.RegistrationInvalid);
        Assert.False(zombie.RecordInvalid);
        Assert.Equal("zombie", zombie.Registration!.Role);
        Assert.Equal(["partition_event", "zombie_consumed"], zombie.Rows.Select(r => r.Kind));
        Assert.Equal((0, 100L), (zombie.Rows[1].Partition, zombie.Rows[1].Offset));
        Assert.Equal("zombie", zombie.Completion!.Role);
        Assert.Null(zombie.FencedReceipt);
    }

    [Fact]
    public async Task Given_ZombieConsumedRowInAC07Record_When_Loaded_Then_TheRecordIsInvalid()
    {
        var fixture = new ConsumerWireFixture();
        foreach (string role in new[] { "subject", "witness" }) fixture.Set(role, "registration.json", Tag(ConsumerWireFixture.Registration(role), "C07", "C0"));
        fixture.Set("subject", "completion.json", Tag(ConsumerWireFixture.Completion("subject", 2, 1, 0), "C07", "C0"));
        fixture.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ZombieRow(1, "subject")]);
        Assert.True((await Member(fixture, "subject")).RecordInvalid);
    }

    [Theory]
    [InlineData("C03", "C0")]
    [InlineData("C14", "C1")]
    public async Task Given_ZombieRegistrationOutsideC14C0_When_Loaded_Then_TheRegistrationIsInvalid(string scenario, string configuration)
    {
        var fixture = new ConsumerWireFixture();
        fixture.Set("witness", "registration.json", Tag(ConsumerWireFixture.Registration("zombie"), scenario, configuration));
        ConsumerMember member = Assert.Single((await fixture.Load()).Members, m => m.Prefix.EndsWith("/witness/", StringComparison.Ordinal));
        Assert.True(member.RegistrationInvalid);
        Assert.Null(member.Registration);
    }

    [Fact]
    public async Task Given_ZombieCompletionOutsideC14C0_When_Loaded_Then_TheRecordIsInvalid()
    {
        var fixture = new ConsumerWireFixture();
        fixture.Set("witness", "completion.json", ConsumerWireFixture.Completion("zombie", 1, 1, 0));
        Assert.True((await Member(fixture, "witness")).RecordInvalid);
    }

    [Theory]
    [InlineData("extra")]
    [InlineData("negative_partition")]
    [InlineData("negative_offset")]
    [InlineData("text_offset")]
    [InlineData("bad_time")]
    public async Task Given_MalformedZombieConsumedRow_When_Loaded_Then_TheRecordIsInvalid(string defect)
    {
        JsonObject row = ZombieRow(1);
        switch (defect)
        {
            case "extra": row["topic"] = "document-events"; break;
            case "negative_partition": row["partition"] = -1; break;
            case "negative_offset": row["offset"] = -1; break;
            case "text_offset": row["offset"] = "100"; break;
            default: row["event_utc"] = "2026-11-15T00:00:00Z"; break;
        }
        ConsumerWireFixture fixture = Fixture("C0", f => f.SetRows("zombie", [ConsumerWireFixture.Assignment("zombie", []), row]));
        Assert.True((await Member(fixture, "zombie")).RecordInvalid);
    }

    [Fact]
    public async Task Given_ZombieConsumedRowOfAnotherInstance_When_Loaded_Then_TheRecordIsInvalid() =>
        Assert.True((await Member(Fixture("C0", f => f.SetRows("zombie", [ConsumerWireFixture.Assignment("zombie", []), ZombieRow(1, "witness")])), "zombie")).RecordInvalid);

    // V9 (a) to (c) (R4-10; 3D.8 B3): C14 names no stop, so a shutdown mode, a stop receipt and a stop-observed row are each a wrong record. Each case changes one thing of a valid fixture.
    [Fact]
    public async Task Given_C14C1SubjectRegistrationWithAShutdownMode_When_Loaded_Then_TheRegistrationIsInvalid()
    {
        ConsumerWireFixture fixture = Fixture("C1", f =>
        {
            JsonObject registration = Tag(ConsumerWireFixture.Registration("subject"), "C14", "C1");
            registration["shutdown_mode"] = "close";
            f.Set("subject", "registration.json", registration);
        });
        ConsumerMember subject = await Member(fixture, "subject");
        Assert.True(subject.RegistrationInvalid);
        Assert.Null(subject.Registration);
    }

    [Fact]
    public async Task Given_C14C0WitnessWithAStopReceiptBesideItsCompletionReceipt_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerWireFixture fixture = Fixture("C0", f =>
        {
            JsonObject receipt = Tag(ConsumerWireFixture.Completion("witness", 1, 1, 0), "C14", "C0");
            receipt.Remove("closed_utc");
            receipt["kind"] = "consumer_stop_receipt";
            receipt["stop_observed_utc"] = ConsumerWireFixture.Stamp; receipt["shutdown_mode"] = "close";
            receipt["shutdown_started_utc"] = ConsumerWireFixture.Stamp; receipt["shutdown_ended_utc"] = Later;
            receipt["shutdown_outcome"] = "ok"; receipt["receipt_written_utc"] = Later;
            f.Set("witness", "stop-receipt.json", receipt);
        });
        Assert.True((await Member(fixture, "witness")).RecordInvalid);
    }

    [Fact]
    public async Task Given_C14C1SubjectRecordWithAStopObservedRow_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject stop = new() { ["schema_version"] = 1, ["kind"] = "stop_observed", ["instance_id"] = "subject", ["row_sequence"] = 2, ["event_utc"] = ConsumerWireFixture.Stamp };
        ConsumerWireFixture fixture = Fixture("C1", f =>
        {
            f.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1), stop]);
            f.Set("subject", "fenced-receipt.json", Fenced("subject", 3, 1, 0));
        });
        Assert.True((await Member(fixture, "subject")).RecordInvalid);
    }

    [Fact]
    public async Task Given_ConsumerErrorRowInAC14Record_When_Loaded_Then_ItIsRead()
    {
        ConsumerMember subject = await Member(Fixture("C1"), "subject");
        Assert.False(subject.RecordInvalid);
        ConsumerRow error = subject.Rows[1];
        Assert.Equal(("consumer_error", 82, true, "consume"), (error.Kind, error.ErrorCode, error.IsFatal, error.Source));
    }

    [Fact]
    public async Task Given_ConsumerErrorRowInAC03Record_When_Loaded_Then_TheRecordIsInvalid()
    {
        var fixture = new ConsumerWireFixture();
        fixture.SetRows("subject", [ConsumerWireFixture.Assignment("subject", [0]), ErrorRow(1)]);
        fixture.Set("subject", "completion.json", ConsumerWireFixture.Completion("subject", 2, 1, 0));
        Assert.True((await Member(fixture, "subject")).RecordInvalid);
    }

    // The fenced receipt (3A.4 F5).
    [Fact]
    public async Task Given_FencedReceiptOfAC14C1Subject_When_Loaded_Then_ItIsReadWithItsErrorAndTimes()
    {
        ConsumerMember subject = await Member(Fixture("C1"), "subject");
        Assert.False(subject.RecordInvalid);
        Assert.Null(subject.Completion);
        ConsumerFencedReceipt receipt = subject.FencedReceipt!;
        Assert.Equal(("subject", 82, "fenced", 2L, 1, 0L), (receipt.Role, receipt.ErrorCode, receipt.ErrorReason, receipt.Rows, receipt.RecordBlobs, receipt.MessagesProcessed));
        Assert.Equal(DateTimeOffset.Parse("2026-11-15T00:00:00.0000000Z", System.Globalization.CultureInfo.InvariantCulture), receipt.FatalUtc);
        Assert.Equal(DateTimeOffset.Parse(Later, System.Globalization.CultureInfo.InvariantCulture), receipt.ReceiptWrittenUtc);
    }

    [Fact]
    public async Task Given_C14C1RecordsWithoutAFencedReceipt_When_Loaded_Then_TheMemberHasNone() =>
        Assert.Null((await Member(Fixture("C1"), "witness")).FencedReceipt);

    [Fact]
    public async Task Given_FencedReceiptBlobOfAnotherScenario_When_Loaded_Then_ItIsNotRead()
    {
        var fixture = new ConsumerWireFixture();
        fixture.Set("subject", "fenced-receipt.json", Fenced("subject", 1, 1, 0, "C03", "C0"));
        ConsumerMember subject = await Member(fixture, "subject");
        Assert.Null(subject.FencedReceipt);
        Assert.False(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("rows")]
    [InlineData("blobs")]
    [InlineData("processed")]
    [InlineData("run")]
    [InlineData("scenario")]
    [InlineData("configuration")]
    [InlineData("phase")]
    [InlineData("repeat")]
    [InlineData("role")]
    [InlineData("instance")]
    [InlineData("job")]
    [InlineData("uid")]
    [InlineData("commit")]
    public async Task Given_FencedReceiptThatDisagreesWithItsRecord_When_Loaded_Then_TheRecordIsInvalid(string defect)
    {
        JsonObject receipt = Fenced("subject", 2, 1, 0);
        switch (defect)
        {
            case "rows": receipt["rows"] = 3; break;
            case "blobs": receipt["record_blobs"] = 2; break;
            case "processed": receipt["messages_processed"] = 1; break;
            case "run": receipt["run_id"] = "other"; break;
            case "scenario": receipt["scenario_id"] = "C07"; break;
            case "configuration": receipt["configuration_id"] = "C0"; break;
            case "phase": receipt["phase"] = "C0"; break;
            case "repeat": receipt["repeat_number"] = 2; break;
            case "role": receipt["role"] = "witness"; break;
            case "instance": receipt["instance_id"] = "other"; break;
            case "job": receipt["job_name"] = "other"; break;
            case "uid": receipt["pod_uid"] = "other"; break;
            default: receipt["source_commit"] = new string('b', 40); break;
        }
        ConsumerWireFixture fixture = Fixture("C1", f => f.Set("subject", "fenced-receipt.json", receipt));
        Assert.True((await Member(fixture, "subject")).RecordInvalid);
    }

    [Theory]
    [InlineData("kind")]
    [InlineData("version")]
    [InlineData("extra")]
    [InlineData("closed_utc")]
    [InlineData("missing_reason")]
    [InlineData("long_reason")]
    [InlineData("text_code")]
    [InlineData("bad_fatal_time")]
    [InlineData("bad_written_time")]
    public async Task Given_MalformedFencedReceipt_When_Loaded_Then_TheRecordIsInvalid(string defect)
    {
        JsonObject receipt = Fenced("subject", 2, 1, 0);
        switch (defect)
        {
            case "kind": receipt["kind"] = "consumer_completion"; break;
            case "version": receipt["schema_version"] = 2; break;
            case "extra": receipt["extra"] = 1; break;
            case "closed_utc": receipt["closed_utc"] = ConsumerWireFixture.Stamp; break;
            case "missing_reason": receipt.Remove("error_reason"); break;
            case "long_reason": receipt["error_reason"] = new string('x', 1025); break;
            case "text_code": receipt["error_code"] = "82"; break;
            case "bad_fatal_time": receipt["fatal_utc"] = "2026-11-15T00:00:00Z"; break;
            default: receipt["receipt_written_utc"] = "2026-11-15"; break;
        }
        ConsumerWireFixture fixture = Fixture("C1", f => f.Set("subject", "fenced-receipt.json", receipt));
        Assert.True((await Member(fixture, "subject")).RecordInvalid);
    }

    [Fact]
    public async Task Given_FencedReceiptWithAReasonOfExactlyTheLimit_When_Loaded_Then_ItIsRead()
    {
        JsonObject receipt = Fenced("subject", 2, 1, 0);
        receipt["error_reason"] = new string('x', 1024);
        ConsumerMember subject = await Member(Fixture("C1", f => f.Set("subject", "fenced-receipt.json", receipt)), "subject");
        Assert.False(subject.RecordInvalid);
        Assert.Equal(1024, subject.FencedReceipt!.ErrorReason.Length);
    }

    [Fact]
    public async Task Given_FencedReceiptAndACompletionReceipt_When_Loaded_Then_BothAreKeptForTheJudgement()
    {
        ConsumerWireFixture fixture = Fixture("C1", f => f.Set("subject", "completion.json", Tag(ConsumerWireFixture.Completion("subject", 2, 1, 0), "C14", "C1")));
        ConsumerMember subject = await Member(fixture, "subject");
        Assert.NotNull(subject.Completion);
        Assert.NotNull(subject.FencedReceipt);
        Assert.False(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_FencedReceiptAndCompletionsNotRequested_When_Loaded_Then_TheFencedReceiptIsNotRead()
    {
        ConsumerWireFixture fixture = Fixture("C1");
        ConsumerArtifacts artifacts = await fixture.Load(completions: false);
        Assert.All(artifacts.Members, member => Assert.Null(member.FencedReceipt));
        Assert.DoesNotContain(fixture.Reads, name => name.EndsWith("fenced-receipt.json", StringComparison.Ordinal));
    }

    [Fact]
    public async Task Given_StartSnapshotNamingAZombie_When_Read_Then_TheRoleIsKept()
    {
        var snapshot = new ConsumerStartSnapshot(ConsumerWireFixture.Group, DateTimeOffset.UnixEpoch, DateTimeOffset.UnixEpoch, [new("subject", "subject", 0, 0), new("zombie", "zombie", 3, 4)]);
        ConsumerStartSnapshot read = ConsumerArtifactCodec.ReadSnapshot(ConsumerArtifactCodec.WriteSnapshot(snapshot));
        Assert.Equal(["subject", "zombie"], read.Members.Select(m => m.Role));
        await Task.CompletedTask;
    }
}
