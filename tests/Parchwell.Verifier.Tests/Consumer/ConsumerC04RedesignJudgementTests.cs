using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The existing consumer judgement applied to the redesigned C04 runs (plan c04-redesign, requirements D6 to D8): C0 with a witness that takes the
/// partition only after the third instance has been killed, and C1 with two stops of the subject's process. The fixture has one partition and ten
/// offsets, so the registration times and the first pause's partition-event times follow the plan's timelines (3.9 and 3.10) in seconds after the first registration, not the run's scale. The second pause's rows are placed for the test, not at the 3.10 times, and the kill-intent and processed rows keep the fixture's default times. No outcome here depends on those times.
/// </summary>
public sealed class ConsumerC04RedesignJudgementTests
{
    private const int WindowMs = 420000;
    private static readonly DateTimeOffset R = F.Time;

    private static Dictionary<string, string> Settings() => new(StringComparer.Ordinal)
    {
        ["enable.auto.commit"] = "true", ["isolation.level"] = "read_uncommitted", ["max.poll.interval.ms"] = "300000", ["debug"] = "cgrp"
    };

    private static ConsumerRow Event(string member, string kind, int[] partitions, DateTimeOffset time) => new("partition_event", member, 0, time, Event: kind, Partitions: partitions);
    private static ConsumerRow ErrorRow(string member, int seconds) => new("consumer_error", member, 0, R.AddSeconds(seconds), Source: "consume", ErrorCode: -195, ErrorReason: "synthetic");

    private static ConsumerMember Member(string role, string id, DateTimeOffset registered, string phase, IEnumerable<ConsumerRow> rows, bool receipt)
    {
        ConsumerMember member = F.Member(role, Settings(), [], []);
        member = member with
        {
            Registration = member.Registration! with
            {
                ScenarioId = "C04", ConfigurationId = phase, Phase = phase, InstanceId = id, PodName = id, PodUid = id + "-uid", RegisteredUtc = registered,
                EffectiveSettings = new SortedDictionary<string, string>(member.Registration.EffectiveSettings.ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal), StringComparer.Ordinal) { ["client.id"] = id }
            }
        };
        return F.WithRows(member, rows, receipt);
    }

    private static IEnumerable<ConsumerRow> Processed(string member, int from, int count) => Enumerable.Range(from, count).Select(offset => F.Processed(member, offset));

    /// <summary>C0 of the redesign: three instances killed at their own kill intents, and a witness that is revoked in each restart and takes the partition 190 s in.</summary>
    private static ConsumerJudgementRequest BuildC0(long finalCommit = 110)
    {
        ConsumerMember[] members =
        [
            Member("subject", "subject", R, "C0", [F.Assigned("subject", 0, [0], R.AddSeconds(5)), .. Processed("subject", 100, 3), F.Kill("subject")], false),
            Member("subject", "subject2", R.AddSeconds(60), "C0", [F.Assigned("subject2", 0, [0], R.AddSeconds(65)), .. Processed("subject2", 103, 3), F.Kill("subject2")], false),
            Member("subject", "subject3", R.AddSeconds(120), "C0", [F.Assigned("subject3", 0, [0], R.AddSeconds(125)), .. Processed("subject3", 106, 3), F.Kill("subject3")], false),
            Member("witness", "witness", R, "C0",
            [
                F.Assigned("witness", 0, [], R), Event("witness", "revoked", [], R.AddSeconds(62)), Event("witness", "revoked", [], R.AddSeconds(122)),
                Event("witness", "assigned", [0], R.AddSeconds(190)), F.Processed("witness", 109), F.Commit("witness", finalCommit)
            ], true)
        ];
        Dictionary<string, string> settings = Settings();
        ConsumerJudgementRequest request = F.Create();
        return request with
        {
            ScenarioId = "C04", ConfigurationId = "C0", Phase = "C0",
            Plan = request.Plan with { KillCount = 4, SubjectInstances = 3, DebugContexts = "cgrp", RebalanceWindowMs = WindowMs, SubjectSettings = settings, WitnessSettings = settings },
            Artifacts = request.Artifacts with { Members = members, RegistrationCount = members.Length }
        };
    }

    /// <summary>C1 of the redesign: one subject, stopped twice, which records two lost and two assigned rows, a failed commit entry and two consume errors, and a witness that is revoked and assigned twice per stop.</summary>
    private static ConsumerJudgementRequest BuildC1()
    {
        ConsumerMember subject = Member("subject", "subject", R, "C1",
        [
            F.Assigned("subject", 0, [0], R.AddSeconds(5)), .. Processed("subject", 100, 5),
            Event("subject", "lost", [0], R.AddSeconds(62)), Event("subject", "assigned", [0], R.AddSeconds(68)), ErrorRow("subject", 62),
            .. Processed("subject", 105, 3),
            Event("subject", "lost", [0], R.AddSeconds(140)), Event("subject", "assigned", [0], R.AddSeconds(146)), ErrorRow("subject", 140),
            .. Processed("subject", 108, 2), F.Commit("subject", 109, entryError: 1)
        ], true);
        ConsumerMember witness = Member("witness", "witness", R, "C1",
        [
            F.Assigned("witness", 0, [], R),
            Event("witness", "revoked", [], R.AddSeconds(55)), Event("witness", "assigned", [0], R.AddSeconds(56)), Event("witness", "revoked", [0], R.AddSeconds(64)), Event("witness", "assigned", [], R.AddSeconds(65)),
            Event("witness", "revoked", [], R.AddSeconds(133)), Event("witness", "assigned", [0], R.AddSeconds(134)), Event("witness", "revoked", [0], R.AddSeconds(142)), Event("witness", "assigned", [], R.AddSeconds(143)),
            .. Processed("witness", 100, 10), F.Commit("witness", 110)
        ], true);
        Dictionary<string, string> settings = Settings();
        ConsumerJudgementRequest request = F.Create();
        return request with
        {
            ScenarioId = "C04", ConfigurationId = "C1", Phase = "C1",
            Plan = request.Plan with { KillCount = null, SubjectInstances = 1, DebugContexts = "cgrp", RebalanceWindowMs = WindowMs, SubjectSettings = settings, WitnessSettings = settings },
            Artifacts = request.Artifacts with { Members = [subject, witness], RegistrationCount = 2 }
        };
    }

    private static JsonElement Judge(ConsumerJudgementRequest request, long committed = 110) => ConsumerJudgement.Evaluate(request, F.Read(committed)).Consumer;
    private static string[] Reasons(JsonElement block) => block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()!).ToArray();
    private static string Status(JsonElement block) => block.GetProperty("status").GetString()!;
    private static long Count(JsonElement block, string member, string kind) => block.GetProperty("rebalance_events").GetProperty(member).GetProperty(kind).GetInt64();

    // D6
    [Fact]
    public void Given_AC0RepeatWhoseWitnessTakesThePartitionAfterTheThirdKill_When_Judged_Then_CompleteValidWithTwoRestartEntries()
    {
        JsonElement block = Judge(BuildC0());
        Assert.Equal("complete_valid", Status(block));
        Assert.Empty(Reasons(block));
        JsonElement[] restarts = block.GetProperty("restart_rebalance").EnumerateArray().ToArray();
        Assert.Equal([2, 3], restarts.Select(entry => entry.GetProperty("instance").GetInt32()));
        Assert.All(restarts, entry =>
        {
            Assert.Equal(5_000_000L, entry.GetProperty("registered_to_assigned_microseconds").GetInt64());
            Assert.True(entry.GetProperty("witness_revoked").GetInt64() >= 1);
        });
    }

    // D6 boundary: the same repeat with the final commit one below the end offset is incomplete, not invalid.
    [Fact]
    public void Given_TheSameC0RepeatWithTheFinalCommitOneBelowTheEnd_When_Judged_Then_IncompleteCommitFrontierShort()
    {
        JsonElement block = Judge(BuildC0(finalCommit: 109), committed: 109);
        Assert.Equal("incomplete", Status(block));
        Assert.Equal(["consumer_commit_frontier_short"], Reasons(block));
    }

    // D7
    [Fact]
    public void Given_AC1RepeatWithTwoStopsOfTheSubject_When_Judged_Then_CompleteValidWithTheCountedEvents()
    {
        JsonElement block = Judge(BuildC1());
        Assert.Equal("complete_valid", Status(block));
        Assert.Empty(Reasons(block));
        Assert.Equal((4L, 4L, 0L), (Count(block, "witness", "revoked"), Count(block, "witness", "assigned"), Count(block, "witness", "lost")));
        Assert.Equal((2L, 2L, 0L), (Count(block, "subject_1", "lost"), Count(block, "subject_1", "assigned"), Count(block, "subject_1", "revoked")));
        JsonElement errors = block.GetProperty("member_consumer_errors");
        Assert.Equal((2L, 0L), (errors.GetProperty("subject_1").GetInt64(), errors.GetProperty("witness").GetInt64()));
        Assert.Equal(10L, block.GetProperty("counts").GetProperty("processed_again").GetInt64());
    }

    // D7 boundary: the offset of the failed commit entry cannot be the broker's final value.
    [Fact]
    public void Given_TheBrokersFinalValueIsTheFailedCommitEntrysOffset_When_Judged_Then_CommitRecordDisagreement()
    {
        JsonElement block = Judge(BuildC1(), committed: 109);
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_commit_record_disagreement", Reasons(block));
    }

    // D8
    [Fact]
    public void Given_ThePauseBeforeTheSnapshotsSecondRead_When_Judged_Then_StartAssignmentInvalid()
    {
        ConsumerJudgementRequest request = BuildC1();
        long firstLost = request.Artifacts.Members.Single(m => m.Registration!.Role == "subject").Rows.First(r => r.Kind == "partition_event" && r.Event == "lost").RowSequence;
        request = request with
        {
            Snapshot = request.Snapshot! with
            {
                Members = request.Snapshot.Members.Select(m => m.InstanceId == "subject" ? m with { SecondReadLastRowSequence = firstLost } : m).ToArray()
            }
        };
        JsonElement block = Judge(request);
        Assert.Equal("invalid", Status(block));
        Assert.Contains("consumer_start_assignment_invalid", Reasons(block));
    }
}
