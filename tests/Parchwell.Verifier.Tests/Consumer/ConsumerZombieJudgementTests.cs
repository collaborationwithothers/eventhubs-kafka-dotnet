using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Parchwell.Verifier.VerifyRun.Consumer.Offsets;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The C14 C0 judgement: a zombie member that consumes and processes nothing beside the subject and the witness (ADR-022 Amendment 2, "Zombie" and "Zombie class"; plan c14-run 3D.2 to 3D.4, tests V1 to V3 and V5).
/// "Valid C0" is three registrations with baseline settings, the zombie holding partition 0 and consuming offsets 100 to 109, completion receipts, and a start snapshot of three members.
/// </summary>
public sealed class ConsumerZombieJudgementTests
{
    private static readonly string[] CompleteKeys = ["schema_version", "status", "reasons", "group_id", "kill_count", "members", "offset_read", "partitions", "diagnostics",
        "counts", "partition_events", "zombie", "member_errors", "fenced", "fence_takeover", "witness_revoked"];

    internal static Dictionary<string, string> Baseline() => new(StringComparer.Ordinal)
    {
        ["enable.auto.commit"] = "true", ["isolation.level"] = "read_uncommitted", ["max.poll.interval.ms"] = "300000", ["session.timeout.ms"] = "30000"
    };

    internal static ConsumerRow Consumed(string member, int offset, int partition = 0, double seconds = 1) =>
        new("zombie_consumed", member, 0, F.Time.AddSeconds(seconds), partition, offset);

    internal static ConsumerMember Tag(ConsumerMember member, string configuration) =>
        member with { Registration = member.Registration! with { ScenarioId = "C14", ConfigurationId = configuration, Phase = configuration } };

    /// <summary>The members of a valid C0: the zombie holds partition 0 and consumes every message; the subject and the witness hold nothing and process nothing.</summary>
    internal static ConsumerJudgementRequest Build(IEnumerable<ConsumerRow>? zombie = null, IEnumerable<ConsumerRow>? subject = null, IEnumerable<ConsumerRow>? witness = null,
        Func<ConsumerMember, ConsumerMember>? zombieUpdate = null, int registrations = 3)
    {
        ConsumerJudgementRequest request = F.Create();
        Dictionary<string, string> settings = Baseline();
        ConsumerMember zombieMember = Tag(F.Member("zombie", settings, [0], []), "C0");
        ConsumerMember subjectMember = Tag(F.Member("subject", settings, [], []), "C0");
        ConsumerMember witnessMember = Tag(F.Member("witness", settings, [], []), "C0");
        zombieMember = F.WithRows(zombieMember, zombie ?? [F.Assigned("zombie", 0, [0]), .. Enumerable.Range(100, 10).Select(o => Consumed("zombie", o)), F.Commit("zombie", 110)]);
        subjectMember = F.WithRows(subjectMember, subject ?? [F.Assigned("subject", 0, []), F.Commit("subject", 110)]);
        witnessMember = F.WithRows(witnessMember, witness ?? [F.Assigned("witness", 0, []), F.Commit("witness", 110)]);
        if (zombieUpdate is not null) zombieMember = zombieUpdate(zombieMember);
        return request with
        {
            ScenarioId = "C14", ConfigurationId = "C0", Phase = "C0",
            Plan = request.Plan with { SubjectSettings = settings, WitnessSettings = settings, ZombieSettings = settings },
            Artifacts = request.Artifacts with { Members = [subjectMember, witnessMember, zombieMember], RegistrationCount = registrations },
            Snapshot = request.Snapshot! with
            {
                Members = [new("subject", "subject", 0, 0), new("witness", "witness", 0, 0), new("zombie", "zombie", 0, 0)]
            }
        };
    }

    internal static JsonElement Judge(ConsumerJudgementRequest request, long observed = 110) => ConsumerJudgement.Evaluate(request, F.Read(observed)).Consumer;
    internal static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static long Never(JsonElement block) => block.GetProperty("counts").GetProperty("committed_never_processed").GetInt64();

    [Fact]
    public void Given_ValidC0_When_Judged_Then_CompleteWithTheFiveKeysAndTheThreeC1KeysNull()
    {
        JsonElement block = Judge(Build());
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal(["subject", "witness", "zombie"], block.GetProperty("members").EnumerateArray().Select(m => m.GetProperty("role").GetString()));
        Assert.Equal(["subject", "witness", "zombie"], block.GetProperty("member_errors").EnumerateObject().Select(p => p.Name));
        Assert.Equal(JsonValueKind.Null, block.GetProperty("fenced").ValueKind);
        Assert.Equal(JsonValueKind.Null, block.GetProperty("fence_takeover").ValueKind);
        Assert.Equal(JsonValueKind.Null, block.GetProperty("witness_revoked").ValueKind);
    }

    // V8 (R4-9, Q14 (A)): each member's partition events after its first assigned row, in the keys of member_errors.
    [Fact]
    public void Given_ValidC0WithLaterPartitionEvents_When_Judged_Then_PartitionEventsCountsThemPerMemberAfterCounts()
    {
        DateTimeOffset at = F.Time.AddSeconds(2);
        JsonElement block = Judge(Build(
            subject: [F.Assigned("subject", 0, [1]), ConsumerFencedJudgementTests.Part("subject", "revoked", [1], at), F.Assigned("subject", 0, [1], at.AddSeconds(1)), F.Commit("subject", 110)],
            witness: [F.Assigned("witness", 0, [2]), ConsumerFencedJudgementTests.Part("witness", "lost", [2], at), F.Commit("witness", 110)]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Equal(CompleteKeys, block.EnumerateObject().Select(p => p.Name));
        Assert.Equal("""{"subject":{"assigned":1,"revoked":1,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":1},"zombie":{"assigned":0,"revoked":0,"lost":0}}""", block.GetProperty("partition_events").GetRawText());
    }

    // 3D.8 U3 (V9 (d)): "Everywhere else a fatal error keeps its present effect", with the explicit C0 case: a fatal consumer-error row and a completion receipt do not invalidate a C0 member.
    [Fact]
    public void Given_ValidC0WhoseSubjectHasAFatalErrorRowAndItsCompletionReceipt_When_Judged_Then_CompleteValidAndTheFatalRowIsCounted()
    {
        JsonElement block = Judge(Build(subject: [F.Assigned("subject", 0, []), ConsumerFencedJudgementTests.Fatal("subject", -168, F.Time.AddSeconds(2)), F.Commit("subject", 110)]));
        Assert.Equal("complete_valid", block.GetProperty("status").GetString());
        Assert.Empty(block.GetProperty("reasons").EnumerateArray());
        Assert.Equal(1, block.GetProperty("member_errors").GetProperty("subject").GetProperty("fatal_rows").GetInt64());
    }

    [Fact]
    public void Given_ZombieThatConsumedEveryMessage_When_Judged_Then_TheZombieObjectHoldsItsExactCounts()
    {
        JsonElement zombie = Judge(Build()).GetProperty("zombie");
        Assert.Equal(["held_at_start", "partitions", "consumed_rows", "consumed_messages"], zombie.EnumerateObject().Select(p => p.Name));
        Assert.Equal(1, zombie.GetProperty("held_at_start").GetInt64());
        Assert.Equal([0], zombie.GetProperty("partitions").EnumerateArray().Select(p => p.GetInt32()));
        Assert.Equal(10, zombie.GetProperty("consumed_rows").GetInt64());
        Assert.Equal(10, zombie.GetProperty("consumed_messages").GetInt64());
    }

    [Fact]
    public void Given_ZombieThatConsumedNothing_When_Judged_Then_PartitionsAreEmptyAndEveryMessageIsNeverProcessed()
    {
        JsonElement block = Judge(Build(zombie: [F.Assigned("zombie", 0, [0]), F.Commit("zombie", 110)]));
        JsonElement zombie = block.GetProperty("zombie");
        Assert.Empty(zombie.GetProperty("partitions").EnumerateArray());
        Assert.Equal(0, zombie.GetProperty("consumed_rows").GetInt64());
        Assert.Equal(0, zombie.GetProperty("consumed_messages").GetInt64());
        Assert.Equal(10, Never(block));
    }

    [Fact]
    public void Given_ZombieAssignedNothingAtStart_When_Judged_Then_ItsHeldAtStartIsZero()
    {
        JsonElement block = Judge(Build(zombie: [F.Assigned("zombie", 0, []), F.Commit("zombie", 110)], subject: [F.Assigned("subject", 0, [0]), F.Commit("subject", 110)]));
        Assert.Equal(0, block.GetProperty("zombie").GetProperty("held_at_start").GetInt64());
    }

    [Fact]
    public void Given_ZombieRowForTheLastMessageOfTheWindow_When_Judged_Then_ItIsZombieConsumedBecauseACompleteBlockReadsAnOffsetAtTheWindowEnd()
    {
        // A block is complete only when each partition's observed group offset is at least its window end, so the offset test of the zombie class never excludes a message of a complete block;
        // ZombieClassTests pins the comparison itself.
        JsonElement block = Judge(Build(zombie: [F.Assigned("zombie", 0, [0]), Consumed("zombie", 109), F.Commit("zombie", 110)],
            subject: [F.Assigned("subject", 0, []), .. Enumerable.Range(100, 9).Select(o => F.Processed("subject", o)), F.Commit("subject", 110)]));
        Assert.Equal(1, block.GetProperty("zombie").GetProperty("consumed_messages").GetInt64());
        Assert.Equal(0, Never(block));
        Assert.Equal(9, block.GetProperty("counts").GetProperty("processed_once").GetInt64());
    }

    // V2: the observed group offset of partition 3 is 12.
    private static Func<int, long, bool> Class(int observedPartition, long observed, params (int Partition, int Offset)[] zombieRows)
    {
        ConsumerMember zombie = Tag(F.Member("zombie", Baseline(), [], []), "C0");
        zombie = F.WithRows(zombie, [F.Assigned("zombie", 0, []), .. zombieRows.Select(r => Consumed("zombie", r.Offset, r.Partition))]);
        var read = new ConsumerOffsetRead("success", [observedPartition], F.Time, F.Time, 0, [new ConsumerObservedOffset(observedPartition, observed, 0)]);
        return C14Judgement.ZombieClass([F.Member("witness", Baseline(), [], []), zombie], read);
    }

    [Theory]
    [InlineData(10, true)]
    [InlineData(11, true)]
    [InlineData(12, false)]
    [InlineData(13, false)]
    public void Given_ObservedGroupOffsetOf12_When_Classified_Then_OnlyAZombieRowBelowItIsInTheClass(int offset, bool expected) =>
        Assert.Equal(expected, Class(3, 12, (3, 10), (3, 11), (3, 12), (3, 13))(3, offset));

    [Fact]
    public void Given_MessageWithoutAZombieRow_When_Classified_Then_ItIsNotInTheClass() => Assert.False(Class(5, 12, (3, 4))(5, 4));

    [Fact]
    public void Given_ZombieRowOnAnotherPartition_When_Classified_Then_ItIsNotInTheClass() => Assert.False(Class(3, 12, (5, 4))(3, 4));

    [Fact]
    public void Given_NoObservedOffsetForThePartition_When_Classified_Then_ItIsNotInTheClass() => Assert.False(Class(5, 12, (3, 4))(3, 4));

    [Fact]
    public void Given_NoCommittedOffset_When_Classified_Then_ItIsNotInTheClass() => Assert.False(Class(3, -1001, (3, 4))(3, 4));

    [Fact]
    public void Given_NoZombieMember_When_Classified_Then_NothingIsInTheClass() =>
        Assert.False(C14Judgement.ZombieClass([F.Member("witness", Baseline(), [], [])], F.Read())(0, 100));

    [Fact]
    public void Given_ZombieConsumedRowsOnANonZombieMember_When_Classified_Then_NothingIsInTheClass()
    {
        // The class is the zombie's alone: rows of the same kind, partition and offset on the witness or a subject are not in it, whatever the observed group offset is.
        // A zombie member is present, with a row at another offset, so the lookup reaches the row filter: the witness's row at offset 4 is not in the class and the zombie's row at offset 9 is.
        ConsumerMember witness = F.WithRows(F.Member("witness", Baseline(), [], []), [F.Assigned("witness", 0, []), Consumed("witness", 4, 3)]);
        ConsumerMember zombie = F.WithRows(Tag(F.Member("zombie", Baseline(), [], []), "C0"), [F.Assigned("zombie", 0, []), Consumed("zombie", 9, 3)]);
        var read = new ConsumerOffsetRead("success", [3], F.Time, F.Time, 0, [new ConsumerObservedOffset(3, 12, 0)]);
        Func<int, long, bool> inClass = C14Judgement.ZombieClass([witness, zombie], read);
        Assert.False(inClass(3, 4));
        Assert.True(inClass(3, 9));
    }

    [Fact]
    public void Given_MessageWithNoZombieRowAndNoProcessedRow_When_Judged_Then_ItIsNeverProcessed()
    {
        JsonElement block = Judge(Build(zombie: [F.Assigned("zombie", 0, [0]), .. Enumerable.Range(100, 9).Select(o => Consumed("zombie", o)), F.Commit("zombie", 110)]));
        Assert.Equal(1, Never(block));
        Assert.Equal(9, block.GetProperty("zombie").GetProperty("consumed_messages").GetInt64());
    }

    [Fact]
    public void Given_ZombieRowOnAnotherPartition_When_Judged_Then_ItDoesNotClassifyTheMessageAtTheSameOffset()
    {
        JsonElement block = Judge(Build(zombie: [F.Assigned("zombie", 0, [0]), Consumed("zombie", 100, partition: 3), F.Commit("zombie", 110)]));
        Assert.Equal(10, Never(block));
        Assert.Equal([3], block.GetProperty("zombie").GetProperty("partitions").EnumerateArray().Select(p => p.GetInt32()));
    }

    [Fact]
    public void Given_ZombieRowForAMessageTheSubjectProcessed_When_Judged_Then_ItIsNotCountedAsConsumedByTheZombie()
    {
        ConsumerJudgementRequest request = Build(zombie: [F.Assigned("zombie", 0, [0]), Consumed("zombie", 100), F.Commit("zombie", 110)],
            subject: [F.Assigned("subject", 0, []), .. Enumerable.Range(100, 10).Select(o => F.Processed("subject", o)), F.Commit("subject", 110)]);
        JsonElement block = Judge(request);
        Assert.Equal(0, block.GetProperty("zombie").GetProperty("consumed_messages").GetInt64());
        Assert.Equal(10, block.GetProperty("counts").GetProperty("processed_once").GetInt64());
    }

    [Fact]
    public void Given_NoGroupOffsetYet_When_Judged_Then_NoMessageIsConsumedByTheZombie()
    {
        ConsumerJudgementRequest request = Build();
        JsonElement block = ConsumerJudgement.Evaluate(request, new ConsumerOffsetRead("success", [0], F.Time.AddSeconds(7), F.Time.AddSeconds(8), 0, [new ConsumerObservedOffset(0, -1001, 0)])).Consumer;
        Assert.NotEqual("complete_valid", block.GetProperty("status").GetString());
    }

    [Fact]
    public void Given_ZombieThatCommittedNothing_When_Judged_Then_TheOtherMembersCommitsDecideAgreement()
    {
        ConsumerJudgementRequest request = Build(zombie: [F.Assigned("zombie", 0, [0]), .. Enumerable.Range(100, 10).Select(o => Consumed("zombie", o))]);
        Assert.Equal("complete_valid", Judge(request).GetProperty("status").GetString());
    }

    [Fact]
    public void Given_MemberErrorRowsOfEachMember_When_Judged_Then_TheyAreCountedPerMemberWithSortedDistinctCodes()
    {
        ConsumerRow Error(string member, int code, bool fatal) => new("consumer_error", member, 0, F.Time.AddSeconds(2), Source: "consume", ErrorCode: code, ErrorReason: "reason", IsFatal: fatal);
        ConsumerJudgementRequest request = Build(
            zombie: [F.Assigned("zombie", 0, [0]), .. Enumerable.Range(100, 10).Select(o => Consumed("zombie", o)), Error("zombie", -185, false), F.Commit("zombie", 110)],
            subject: [F.Assigned("subject", 0, []), Error("subject", 27, false), Error("subject", 27, false), Error("subject", -168, true), F.Commit("subject", 110)]);
        JsonElement errors = Judge(request).GetProperty("member_errors");
        JsonElement subject = errors.GetProperty("subject");
        Assert.Equal(["rows", "fatal_rows", "codes"], subject.EnumerateObject().Select(p => p.Name));
        Assert.Equal(3, subject.GetProperty("rows").GetInt64());
        Assert.Equal(1, subject.GetProperty("fatal_rows").GetInt64());
        Assert.Equal([-168L, 27L], subject.GetProperty("codes").EnumerateArray().Select(c => c.GetInt64()));
        Assert.Equal(0, errors.GetProperty("witness").GetProperty("rows").GetInt64());
        Assert.Empty(errors.GetProperty("witness").GetProperty("codes").EnumerateArray());
        Assert.Equal(1, errors.GetProperty("zombie").GetProperty("rows").GetInt64());
    }

    // V3
    [Fact]
    public void Given_ZombieWithAProcessedRow_When_Judged_Then_InvalidWithTheZombieReasonOnly()
    {
        JsonElement block = Judge(Build(zombie: [F.Assigned("zombie", 0, [0]), F.Processed("zombie", 100), F.Commit("zombie", 110)]));
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_zombie_invalid"], Reasons(block));
    }

    [Theory]
    [InlineData("witness")]
    [InlineData("subject")]
    public void Given_NonZombieWithAZombieConsumedRow_When_Judged_Then_InvalidWithTheZombieReasonOnly(string role)
    {
        ConsumerRow[] rows = [F.Assigned(role, 0, []), Consumed(role, 100), F.Commit(role, 110)];
        JsonElement block = Judge(role == "witness" ? Build(witness: rows) : Build(subject: rows));
        Assert.Equal(["consumer_zombie_invalid"], Reasons(block));
    }

    [Theory]
    [InlineData("zombie")]
    [InlineData("witness")]
    [InlineData("subject")]
    public void Given_C0MemberWithAFencedReceipt_When_Judged_Then_InvalidWithTheFencedReceiptReasonOnly(string role)
    {
        ConsumerJudgementRequest request = Build();
        request = F.SetMember(request, role, member => member with
        {
            FencedReceipt = new(member.Registration!.RunId, "C14", "C0", "C0", 1, role, role, member.Registration.JobName, member.Registration.PodUid, member.Registration.SourceCommit,
                member.Rows.Count, 1, 0, 82, "fenced", F.Time.AddSeconds(2), F.Time.AddSeconds(3))
        });
        JsonElement block = Judge(request);
        Assert.Equal("invalid", block.GetProperty("status").GetString());
        Assert.Equal(["consumer_fenced_receipt_invalid"], Reasons(block));
    }

    [Theory]
    [InlineData("zombie")]
    [InlineData("witness")]
    [InlineData("subject")]
    public void Given_C0MemberWithoutACompletionReceipt_When_Judged_Then_InvalidWithTheStopReason(string role)
    {
        JsonElement block = Judge(F.SetMember(Build(), role, member => member with { Completion = null }));
        Assert.Equal(["consumer_stop_invalid"], Reasons(block));
    }

    [Fact]
    public void Given_C0MemberWithAKillIntent_When_Judged_Then_InvalidWithTheStopReason()
    {
        JsonElement block = Judge(Build(subject: [F.Assigned("subject", 0, []), F.Kill(), F.Commit("subject", 110)]));
        Assert.Equal(["consumer_stop_invalid"], Reasons(block));
    }

    [Fact]
    public void Given_ZombieWithAGroupInstanceId_When_Judged_Then_InvalidWithTheConfigurationReason()
    {
        JsonElement block = Judge(Build(zombieUpdate: zombie => zombie with
        {
            Registration = zombie.Registration! with { EffectiveSettings = new SortedDictionary<string, string>(zombie.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["group.instance.id"] = "c14-zombie" } }
        }));
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(block));
    }

    [Fact]
    public void Given_ZombieWithASettingOtherThanTheBaseline_When_Judged_Then_InvalidWithTheConfigurationReason()
    {
        JsonElement block = Judge(Build(zombieUpdate: zombie => zombie with
        {
            Registration = zombie.Registration! with { EffectiveSettings = new SortedDictionary<string, string>(zombie.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["session.timeout.ms"] = "120000" } }
        }));
        Assert.Equal(["consumer_configuration_mismatch"], Reasons(block));
    }

    [Theory]
    [InlineData(2)]
    [InlineData(4)]
    public void Given_WrongNumberOfRegistrations_When_Judged_Then_InvalidWithTheRegistrationReason(int registrations)
    {
        JsonElement block = Judge(Build(registrations: registrations));
        Assert.Equal(["consumer_registration_invalid"], Reasons(block));
    }

    [Fact]
    public void Given_C0WithTwoSubjectsAndNoZombie_When_Judged_Then_InvalidWithTheRegistrationReason()
    {
        ConsumerJudgementRequest request = Build();
        request = F.SetMember(request, "zombie", member => member with { Registration = member.Registration! with { Role = "subject" } });
        Assert.Equal(["consumer_registration_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_StartSnapshotWithoutTheZombie_When_Judged_Then_InvalidWithTheStartReason()
    {
        ConsumerJudgementRequest request = Build();
        request = request with { Snapshot = request.Snapshot! with { Members = [new("subject", "subject", 0, 0), new("witness", "witness", 0, 0)] } };
        Assert.Equal(["consumer_start_assignment_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_StartSnapshotWithTheZombieUnderAnotherRole_When_Judged_Then_InvalidWithTheStartReason()
    {
        ConsumerJudgementRequest request = Build();
        request = request with { Snapshot = request.Snapshot! with { Members = [new("subject", "subject", 0, 0), new("witness", "witness", 0, 0), new("zombie", "witness", 0, 0)] } };
        Assert.Equal(["consumer_start_assignment_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_PartitionHeldByTheZombieAndTheSubject_When_Judged_Then_InvalidWithTheStartReason()
    {
        ConsumerJudgementRequest request = Build(subject: [F.Assigned("subject", 0, [0]), F.Commit("subject", 110)]);
        Assert.Equal(["consumer_start_assignment_invalid"], Reasons(Judge(request)));
    }

    [Fact]
    public void Given_OtherScenarioBlock_When_Judged_Then_ItCarriesNoC14Key()
    {
        JsonElement block = ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer;
        Assert.False(block.TryGetProperty("zombie", out _));
        Assert.False(block.TryGetProperty("member_errors", out _));
        Assert.False(block.TryGetProperty("fenced", out _));
    }
}
