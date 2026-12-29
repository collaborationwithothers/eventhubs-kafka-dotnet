using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Extensions.Options;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.Judge;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.Judge;

/// <summary>
/// Judge mode for the consumer pairs C01, C03 and C10 (items/521/plan-consumer-phase-judge.md, section 6).
/// Fixtures are the B04 judge fixture with the scenario relabelled and a <c>consumer</c> block added to each result.
/// </summary>
#pragma warning disable CA1707
public sealed class ConsumerPhaseJudgeTests
{
    private const string Run = "synthetic-c5";
    private static Task<Stores> BaseC0 => BuildAsync("C03", "C0");
    private static Task<Stores> BaseC1 => BuildAsync("C10", "C1");

        public static TheoryData<string> BrokenBlocks => new()
    {
        "missing", "extra-property", "schema-2", "status-done", "reasons-unordered", "invalid-without-reasons", "unknown-reason",
        "incomplete-with-counts", "complete-without-counts", "negative-once", "extra-rows-below-again", "foreign-group",
        "kill-zero", "kill-over-limit", "kill-without-reassignment", "reassignment-both-null", "reassignment-both-set",
        "reassignment-bad-reason", "reassignment-negative", "outcome-ok", "partitions-descending", "partitions-repeated",
        "timestamp-without-fraction", "not-attempted-with-error-code", "members-object", "reassignment-without-kill",
        "partition-negative", "offset-missing-error-code", "counts-extra-property", "committed-never-negative", "partitions-object",
        "processed-again-above-extra-rows", "complete-with-reasons", "duplicate-reasons", "incomplete-with-reassignment",
        "not-attempted-with-started", "not-attempted-with-ended", "schema-0", "membership-missing", "membership-extra-property",
        "membership-reordered", "membership-negative-rows", "membership-takeover-string", "membership-no-slow-rows", "membership-during-slow-number",
        "membership-without-counts"
    };

    private static void BreakBlock(string change, JsonObject block)
    {
        JsonObject counts() => block["counts"]!.AsObject();
        JsonObject offsetRead() => block["offset_read"]!.AsObject();
        switch (change)
        {
            case "missing": break;
            case "membership-missing": block.Remove("membership"); break;
            case "membership-extra-property": block["membership"]!["x"] = 0; break;
            case "membership-reordered":
                JsonNode first = block["membership"]!["slow_partition"]!.DeepClone();
                block["membership"]!.AsObject().Remove("slow_partition"); block["membership"]!["slow_partition"] = first; break;
            case "membership-negative-rows": block["membership"]!["subject_lost_rows"] = -1; break;
            case "membership-takeover-string": block["membership"]!["witness_takeover_microseconds"] = "61"; break;
            case "membership-no-slow-rows": block["membership"]!["slow_processed_rows"] = 0; break;
            case "membership-during-slow-number": block["membership"]!["witness_assigned_slow_partition_during_slow"] = 1; break;
            case "membership-without-counts":
                // A valid invalid block that keeps membership, so only the membership rule can fail it.
                block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_record_invalid"); block.Remove("counts"); break;
            case "extra-property": block["x"] = 0; break;
            case "schema-2": block["schema_version"] = 2; break;
            case "status-done": block["status"] = "done"; break;
            case "reasons-unordered":
                block["status"] = "invalid"; RemoveCounts(block);
                block["reasons"] = new JsonArray("consumer_stop_invalid", "consumer_record_invalid"); break;
            case "invalid-without-reasons": block["status"] = "invalid"; RemoveCounts(block); break;
            case "unknown-reason":
                block["status"] = "invalid"; RemoveCounts(block); block["reasons"] = new JsonArray("consumer_x"); break;
            case "incomplete-with-counts":
                block["status"] = "incomplete"; block["reasons"] = new JsonArray("consumer_completion_deadline"); break;
            case "complete-without-counts": block.Remove("counts"); break;
            case "negative-once": counts()["processed_once"] = -1; break;
            case "extra-rows-below-again": counts()["processed_again"] = 1; counts()["processed_again_extra_rows"] = 0; break;
            case "foreign-group": block["group_id"] = "synthetic-c5-c0-r1-consumers"; break;
            case "kill-zero": block["kill_count"] = 0; block["reassignment"] = Reassignment(5, null); break;
            case "kill-over-limit": block["kill_count"] = 1_000_001; block["reassignment"] = Reassignment(5, null); break;
            case "kill-without-reassignment": block["kill_count"] = 5; break;
            case "reassignment-both-null": block["kill_count"] = 5; block["reassignment"] = Reassignment(null, null); break;
            case "reassignment-both-set": block["kill_count"] = 5; block["reassignment"] = Reassignment(5, "different_nodes"); break;
            case "reassignment-bad-reason": block["kill_count"] = 5; block["reassignment"] = Reassignment(null, "late"); break;
            case "reassignment-negative": block["kill_count"] = 5; block["reassignment"] = Reassignment(-1, null); break;
            case "outcome-ok": offsetRead()["outcome"] = "ok"; break;
            case "partitions-descending": offsetRead()["requested_partitions"] = new JsonArray(1, 0); break;
            case "partitions-repeated": offsetRead()["requested_partitions"] = new JsonArray(0, 0); break;
            case "timestamp-without-fraction": offsetRead()["started_utc"] = "2026-11-16T10:00:00Z"; break;
            case "not-attempted-with-error-code":
                offsetRead()["outcome"] = "not_attempted"; offsetRead()["started_utc"] = null; offsetRead()["ended_utc"] = null;
                offsetRead()["error_code"] = 0; offsetRead()["offsets"] = new JsonArray(); break;
            case "members-object": block["members"] = new JsonObject(); break;
            case "reassignment-without-kill": block["reassignment"] = Reassignment(5, null); break;
            case "partition-negative": offsetRead()["requested_partitions"] = new JsonArray(-1, 0); break;
            case "offset-missing-error-code":
                offsetRead()["offsets"] = new JsonArray(new JsonObject { ["partition"] = 0, ["offset"] = 7 },
                    new JsonObject { ["partition"] = 1, ["offset"] = 9, ["error_code"] = 0 }); break;
            case "counts-extra-property": counts()["x"] = 0; break;
            case "committed-never-negative": counts()["committed_never_processed"] = -1; break;
            case "partitions-object": block["partitions"] = new JsonObject(); break;
            case "processed-again-above-extra-rows": counts()["processed_again"] = 3; break;
            case "complete-with-reasons": block["reasons"] = new JsonArray("consumer_stop_invalid"); break;
            case "duplicate-reasons":
                block["status"] = "invalid"; RemoveCounts(block);
                block["reasons"] = new JsonArray("consumer_record_invalid", "consumer_record_invalid"); break;
            case "incomplete-with-reassignment":
                block["status"] = "incomplete"; RemoveCounts(block); block["reasons"] = new JsonArray("consumer_completion_deadline");
                block["kill_count"] = 5; block["reassignment"] = Reassignment(5, null); break;
            case "not-attempted-with-started":
                offsetRead()["outcome"] = "not_attempted"; offsetRead()["ended_utc"] = null; offsetRead()["error_code"] = null; offsetRead()["offsets"] = new JsonArray(); break;
            case "not-attempted-with-ended":
                offsetRead()["outcome"] = "not_attempted"; offsetRead()["started_utc"] = null; offsetRead()["error_code"] = null; offsetRead()["offsets"] = new JsonArray(); break;
            case "schema-0": block["schema_version"] = 0; break;
            default: throw new ArgumentOutOfRangeException(nameof(change));
        }
    }

    [Fact]
    public async Task Given_FiveCompleteConsumerRepeats_When_Judged_Then_PublishesEachProjectionAndPhaseTotals()
    {
        Stores stores = (await BaseC0).Copy();
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        using (JsonDocument candidate = JsonDocument.Parse(bytes))
        {
            Assert.Equal(0, exit);
            JsonElement root = candidate.RootElement;
            Assert.Equal("complete_valid", root.GetProperty("status").GetString());
            foreach (JsonElement repeat in root.GetProperty("repeats").EnumerateArray())
                Assert.Equal(DefaultProjection(repeat.GetProperty("repeat").GetInt32()).ToJsonString(),
                    JsonNode.Parse(repeat.GetProperty("consumer").GetRawText())!.ToJsonString());
            Assert.Equal("""{"status":"complete_valid","reasons":[],"counts":{"processed_once":50,"processed_again":5,"processed_again_extra_rows":10,"committed_never_processed":0}}""",
                JsonNode.Parse(root.GetProperty("consumer").GetRawText())!.ToJsonString());
        }
    }


    private static Task<Stores> BaseB04 => BuildAsync("B04", "C0", addConsumer: false);

    private static JsonNode Parse(byte[] bytes) => JsonNode.Parse(bytes)!;
    private static JsonNode RepeatOf(JsonNode candidate, int repeat) => candidate["repeats"]![repeat - 1]!;
    private static string Text(JsonNode? node) => node is null ? "<absent>" : node.ToJsonString();

    private static Stores Mutated(Stores source, int repeat, Action<JsonObject> block, int exit = 0, string phase = "C0")
    {
        Stores copy = source.Copy();
        Apply(copy, phase, repeat, result => block(result["consumer"]!.AsObject()), exit);
        return copy;
    }

    private static readonly string[] CountFields = ["ok", "loss", "phantom", "reported_failure", "duplicate", "reorder"];
    private static readonly string[] StatusChanges = ["status-done", "reasons-unordered", "invalid-without-reasons", "unknown-reason", "incomplete-with-counts", "duplicate-reasons", "incomplete-with-reassignment", "membership-without-counts"];

    [Theory]
    [MemberData(nameof(BrokenBlocks))]
    public async Task Given_BrokenConsumerBlock_When_Judged_Then_FailsJ3AndPublishesNoProjection(string change)
    {
        Stores stores = (await BaseC0).Copy();
        int exit = StatusChanges.Contains(change, StringComparer.Ordinal) ? 1 : 0;
        Apply(stores, "C0", 2, result =>
        {
            if (change == "missing") { result.Remove("consumer"); return; }
            JsonObject block = DefaultBlock(2);
            BreakBlock(change, block);
            result["consumer"] = block;
        }, exit);
        (int judgeExit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        JsonNode second = RepeatOf(candidate, 2);
        Assert.Equal(1, judgeExit);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Contains("j3_verifier_receipt", second["reasons"]!.AsArray().Select(x => x!.GetValue<string>()));
        Assert.Equal("incomplete", second["status"]!.GetValue<string>());
        Assert.Null(second["consumer"]);
        Assert.True(second.AsObject().ContainsKey("consumer"));
        Assert.Equal("incomplete", candidate["consumer"]!["status"]!.GetValue<string>());
        Assert.False(candidate["consumer"]!.AsObject().ContainsKey("counts"));
        Assert.Contains("j10_consumer_counts_unavailable", candidate["consumer"]!["reasons"]!.AsArray().Select(x => x!.GetValue<string>()));
        Assert.Equal("incomplete", candidate["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_ConsumerPropertyOnNonConsumerScenario_When_Judged_Then_FailsJ3()
    {
        Stores stores = (await BaseB04).Copy();
        Apply(stores, "C0", 2, result => result["consumer"] = new JsonObject());
        (_, byte[] bytes) = await JudgeAsync(stores, "B04", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.False(candidate["repeats"]![1]!["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.False(candidate.AsObject().ContainsKey("consumer"));
    }

    [Theory]
    [InlineData(1, "incomplete", true)]
    [InlineData(1, "complete_valid", false)]
    [InlineData(0, "incomplete", false)]
    [InlineData(0, "complete_valid", true)]
    public async Task Given_ReceiptExitAndStatuses_When_Judged_Then_J3FollowsTheConsumerExitRule(int exit, string consumerStatus, bool expected)
    {
        Stores stores = Mutated((await BaseC0), 2, block =>
        {
            block["status"] = consumerStatus;
            if (consumerStatus == "incomplete") { block["reasons"] = new JsonArray("consumer_completion_deadline"); RemoveCounts(block); }
        }, exit);
        (_, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        Assert.Equal(expected, RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_ConsumerIncompleteOnAcceptedRepeat_When_Judged_Then_KeepsProducerSideAndPublishesIncompletePhaseConsumer()
    {
        Stores stores = Mutated((await BaseC0), 3, block =>
        {
            block["status"] = "incomplete"; block["reasons"] = new JsonArray("consumer_completion_deadline"); RemoveCounts(block);
        }, 1);
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes), third = RepeatOf(candidate, 3);
        Assert.Equal(1, exit);
        Assert.Equal("complete_valid", third["status"]!.GetValue<string>());
        Assert.NotNull(third["counts"]);
        Assert.Equal("incomplete", third["consumer"]!["status"]!.GetValue<string>());
        Assert.NotNull(candidate["counts"]);
        Assert.Equal("""{"status":"incomplete","reasons":["consumer_completion_deadline","j10_consumer_counts_unavailable"]}""", Text(candidate["consumer"]));
        Assert.Equal("incomplete", candidate["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_ConsumerInvalidOnAcceptedRepeat_When_Judged_Then_PhaseConsumerAndCandidateAreInvalid()
    {
        Stores stores = Mutated((await BaseC0), 2, block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_record_invalid"); RemoveCounts(block);
        }, 1);
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(1, exit);
        Assert.Equal("invalid", candidate["consumer"]!["status"]!.GetValue<string>());
        Assert.Equal("invalid", candidate["status"]!.GetValue<string>());
    }

    private static async Task<Stores> ProducerIncompleteRepeat4(string[] consumerReasons)
    {
        Stores stores = (await BaseC0).Copy();
        Apply(stores, "C0", 4, result =>
        {
            result["status"] = "incomplete";
            foreach (string count in CountFields) result.Remove(count);
            result.Remove("duplicate_breakdown");
            result["consumer"]!["status"] = "invalid"; result["consumer"]!["reasons"] = new JsonArray(consumerReasons.Select(x => (JsonNode?)x).ToArray());
            RemoveCounts(result["consumer"]!.AsObject());
        }, 1);
        return stores;
    }

    [Fact]
    public async Task Given_ProducerSideOnlyReason_When_Judged_Then_RootFollowsTheProducerSide()
    {
        Stores stores = await ProducerIncompleteRepeat4(["producer_side_not_complete_valid"]);
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(1, exit);
        Assert.Equal("incomplete", RepeatOf(candidate, 4)["status"]!.GetValue<string>());
        Assert.Null(candidate["counts"]);
        Assert.Contains("j7_counts_unavailable", candidate["reasons"]!.AsArray().Select(x => x!.GetValue<string>()));
        Assert.Equal("incomplete", candidate["consumer"]!["status"]!.GetValue<string>());
        Assert.Equal("incomplete", candidate["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_ProducerSideReasonBesideAnotherReason_When_Judged_Then_PhaseConsumerIsInvalid()
    {
        Stores stores = await ProducerIncompleteRepeat4(["consumer_record_invalid", "producer_side_not_complete_valid"]);
        (_, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal("invalid", RepeatOf(candidate, 4)["consumer"]!["status"]!.GetValue<string>());
        Assert.Equal("invalid", candidate["consumer"]!["status"]!.GetValue<string>());
        Assert.Equal("invalid", candidate["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_RepeatThatFailsJ2_When_Judged_Then_ItsProjectionIsNullAndThePhaseConsumerIsIncomplete()
    {
        Stores stores = (await BaseC0).Copy();
        Assert.True(stores.Verifier.Remove(PhasePaths.StartLineCompletion(Run, "C0", 5)));
        (_, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.False(RepeatOf(candidate, 5)["checks"]!["j2_publication_unaccepted"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 5).AsObject().ContainsKey("consumer"));
        Assert.Null(RepeatOf(candidate, 5)["consumer"]);
        Assert.Equal("incomplete", candidate["consumer"]!["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_CountsThatOverflowWhenSummed_When_Judged_Then_PhaseCountsAreUnavailable()
    {
        Stores stores = (await BaseC0).Copy();
        foreach (int repeat in new[] { 1, 2 })
            stores = Mutated(stores, repeat, block => block["counts"]!["processed_once"] = long.MaxValue);
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(1, exit);
        Assert.Equal("""{"status":"incomplete","reasons":["j10_consumer_counts_unavailable"]}""", Text(candidate["consumer"]));
        Assert.Equal("incomplete", candidate["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_CountsThatSumToInt64Maximum_When_Judged_Then_PhaseCountsArePublished()
    {
        Stores stores = Mutated((await BaseC0), 1, block => block["counts"]!["processed_once"] = 9223372036854775767);
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(0, exit);
        Assert.Equal("""{"status":"complete_valid","reasons":[],"counts":{"processed_once":9223372036854775807,"processed_again":5,"processed_again_extra_rows":10,"committed_never_processed":0}}""", Text(candidate["consumer"]));
        Assert.Equal("complete_valid", candidate["status"]!.GetValue<string>());
    }

    [Fact]
    public async Task Given_KilledConsumerRepeats_When_Judged_Then_EachRepeatProjectsItsOwnReassignmentAndThePhaseHasNone()
    {
        Stores stores = (await BaseC1).Copy();
        JsonObject[] reassignments =
        [
            Reassignment(1234567, null), Reassignment(null, "different_nodes"), Reassignment(null, "no_reassignment"),
            Reassignment(null, "no_reassignment"), Reassignment(null, "no_reassignment")
        ];
        for (int repeat = 1; repeat <= 5; repeat++)
        {
            int index = repeat - 1;
            Apply(stores, "C1", repeat, result =>
            {
                result["consumer"]!["kill_count"] = 50;
                result["consumer"]!["reassignment"] = reassignments[index].DeepClone();
                result["consumer"]!["subject_commit_coverage"] = JsonNode.Parse(Coverage([0], []));
            });
        }
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C10", "C1");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(0, exit);
        for (int repeat = 1; repeat <= 5; repeat++)
        {
            Assert.Equal(reassignments[repeat - 1].ToJsonString(), Text(RepeatOf(candidate, repeat)["consumer"]!["reassignment"]));
            Assert.Equal(50, RepeatOf(candidate, repeat)["consumer"]!["kill_count"]!.GetValue<int>());
            Assert.Equal(Coverage([0], []), Text(RepeatOf(candidate, repeat)["consumer"]!["subject_commit_coverage"]));
        }
        Assert.False(candidate["consumer"]!.AsObject().ContainsKey("reassignment"));
    }

    private static string Coverage(int[] qualifying, int[] uncovered) =>
        $$"""{"qualifying_partitions":[{{string.Join(',', qualifying)}}],"uncovered_partitions":[{{string.Join(',', uncovered)}}]}""";

    private static Stores KilledC10(Stores source, string? coverage)
    {
        Stores stores = source.Copy();
        Apply(stores, "C1", 2, result =>
        {
            JsonObject block = result["consumer"]!.AsObject();
            block["kill_count"] = 50;
            block["reassignment"] = Reassignment(5, null);
            if (coverage is not null) block["subject_commit_coverage"] = JsonNode.Parse(coverage);
        });
        return stores;
    }
    [Fact]
    public async Task Given_ValidCommitCoverageOnACompleteC10KillBlock_CJ1_When_Judged_Then_J3PassesAndTheProjectionCarriesItUnchanged()
    {
        const string text = """{"qualifying_partitions":[0,1],"uncovered_partitions":[1]}""";
        (_, byte[] bytes) = await JudgeAsync(KilledC10(await BaseC1, text), "C10", "C1");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(text, Text(second["consumer"]!["subject_commit_coverage"]));
        Assert.False(Parse(bytes)["consumer"]!.AsObject().ContainsKey("subject_commit_coverage"));
    }

    [Theory]
    [InlineData("""{"qualifying_partitions":[],"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":[0,2147483647],"uncovered_partitions":[2147483647]}""")]
    public async Task Given_BoundaryCommitCoverage_CJ1_When_Judged_Then_J3PassesAndTheProjectionCarriesItUnchanged(string text)
    {
        (_, byte[] bytes) = await JudgeAsync(KilledC10(await BaseC1, text), "C10", "C1");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(text, Text(second["consumer"]!["subject_commit_coverage"]));
    }

    [Fact]
    public async Task Given_CompleteC10KillBlockWithoutCommitCoverage_CJ2_When_Judged_Then_J3FailsForThatSlot()
    {
        (_, byte[] bytes) = await JudgeAsync(KilledC10(await BaseC1, null), "C10", "C1");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Theory]
    [InlineData("""{"qualifying_partitions":[0],"uncovered_partitions":[],"x":1}""")]
    [InlineData("""{"uncovered_partitions":[],"qualifying_partitions":[0]}""")]
    [InlineData("""{"qualifying_partitions":[1,0],"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":[0,0],"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":[-1],"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":["0"],"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":[2147483648],"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":[0,1],"uncovered_partitions":[2]}""")]
    [InlineData("""{"qualifying_partitions":0,"uncovered_partitions":[]}""")]
    [InlineData("""{"qualifying_partitions":[0],"uncovered_partitions":null}""")]
    [InlineData("null")]
    public async Task Given_MalformedCommitCoverage_CJ3_When_Judged_Then_J3FailsForThatSlot(string coverage)
    {
        (_, byte[] bytes) = await JudgeAsync(KilledC10(await BaseC1, coverage), "C10", "C1");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Theory]
    [InlineData("kill_count_null")]
    [InlineData("invalid_status")]
    [InlineData("C03_block")]
    public async Task Given_CommitCoverageOnABlockThatMustNotHaveIt_CJ4_When_Judged_Then_J3FailsForThatSlot(string shape)
    {
        string coverage = Coverage([0], []);
        Stores stores;
        string scenario = "C10", phase = "C1";
        if (shape == "C03_block")
        {
            stores = Mutated(await BaseC0, 2, block => { block["kill_count"] = 5; block["reassignment"] = Reassignment(5, null); block["subject_commit_coverage"] = JsonNode.Parse(coverage); });
            scenario = "C03"; phase = "C0";
        }
        else if (shape == "kill_count_null")
            stores = Mutated(await BaseC1, 2, block => block["subject_commit_coverage"] = JsonNode.Parse(coverage), phase: "C1");
        else
            stores = Mutated(await BaseC1, 2, block =>
            {
                block["kill_count"] = 50;
                block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_record_invalid"); block.Remove("counts");
                block["subject_commit_coverage"] = JsonNode.Parse(coverage);
            }, exit: 1, phase: "C1");
        (_, byte[] bytes) = await JudgeAsync(stores, scenario, phase);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Theory]
    [InlineData("kill-one")]
    [InlineData("kill-million")]
    [InlineData("zero-processed-once")]
    [InlineData("not-attempted-without-error")]
    public async Task Given_BoundaryConsumerBlock_When_Judged_Then_J3PassesAndTheBlockIsProjected(string change)
    {
        JsonObject expectedBlock = DefaultBlock(2);
        Stores stores = Mutated((await BaseC0), 2, block =>
        {
            switch (change)
            {
                case "kill-one": block["kill_count"] = 1; block["reassignment"] = Reassignment(0, null); break;
                case "kill-million": block["kill_count"] = 1_000_000; block["reassignment"] = Reassignment(0, null); break;
                case "zero-processed-once":
                    block["counts"] = JsonNode.Parse("""{"processed_once":0,"processed_again":1,"processed_again_extra_rows":1,"committed_never_processed":0}"""); break;
                default:
                    block["offset_read"] = JsonNode.Parse("""{"outcome":"not_attempted","requested_partitions":[0,1],"started_utc":null,"ended_utc":null,"error_code":null,"offsets":[]}"""); break;
            }
            foreach (var property in block.ToList()) expectedBlock[property.Key] = property.Value?.DeepClone();
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        var expected = new JsonObject();
        foreach (string name in new[] { "status", "reasons", "group_id", "kill_count", "offset_read", "counts", "membership", "reassignment" })
            if (expectedBlock.TryGetPropertyValue(name, out JsonNode? value)) expected[name] = value?.DeepClone();
        Assert.Equal(expected.ToJsonString(), Text(second["consumer"]));
    }

    [Fact]
    public async Task Given_MembershipOnABlockOfAnotherConsumerScenario_When_Judged_Then_FailsJ3()
    {
        Stores stores = (await BaseC1).Copy();
        Apply(stores, "C1", 2, result => result["consumer"]!["membership"] = JsonNode.Parse(Membership));
        (int exit, byte[] bytes) = await JudgeAsync(stores, "C10", "C1");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.Equal(1, exit);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Theory]
    [InlineData(1, 0, true)]
    [InlineData(2, 0, false)]
    [InlineData(2, null, false)]
    public async Task Given_BoundaryMembershipValues_When_Judged_Then_J3PassesAndTheBlockIsProjected(int slowRows, int? takeover, bool during)
    {
        Stores stores = Mutated(await BaseC0, 2, block =>
        {
            block["membership"]!["slow_processed_rows"] = slowRows;
            block["membership"]!["witness_takeover_microseconds"] = takeover;
            block["membership"]!["witness_assigned_slow_partition_during_slow"] = during;
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C03", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(slowRows, second["consumer"]!["membership"]!["slow_processed_rows"]!.GetValue<int>());
        Assert.Equal(takeover, second["consumer"]!["membership"]!["witness_takeover_microseconds"]?.GetValue<int>());
    }

    [Fact]
    public async Task Given_FiveC03Repeats_When_Judged_Then_EachProjectionCarriesMembershipAfterCountsAndTheRootDoesNot()
    {
        (int exit, byte[] bytes) = await JudgeAsync((await BaseC0).Copy(), "C03", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(0, exit);
        for (int repeat = 1; repeat <= 5; repeat++)
        {
            JsonObject projection = RepeatOf(candidate, repeat)["consumer"]!.AsObject();
            string[] names = projection.Select(property => property.Key).ToArray();
            Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "membership"], names);
            Assert.Equal(Membership, Text(projection["membership"]));
        }
        Assert.Equal(["status", "reasons", "counts"], candidate["consumer"]!.AsObject().Select(property => property.Key).ToArray());
        using JsonDocument read = PhaseCandidateCodec.Read(bytes);
    }

    [Fact]
    public async Task Given_C03CandidateProjectionWithoutMembership_When_Read_Then_Rejects()
    {
        JsonObject root = await JudgedRoot();
        root["repeats"]![1]!["consumer"]!.AsObject().Remove("membership");
        Assert.Throws<FormatException>(() => PhaseCandidateCodec.Read(Encoding.UTF8.GetBytes(root.ToJsonString())));
    }

    [Fact]
    public async Task Given_NonConsumerPhase_When_Judged_Then_CandidateCarriesNoConsumerProperty()
    {
        Stores stores = (await BaseB04).Copy();
        (int exit, byte[] bytes) = await JudgeAsync(stores, "B04", "C0");
        JsonNode candidate = Parse(bytes);
        Assert.Equal(0, exit);
        Assert.False(candidate.AsObject().ContainsKey("consumer"));
        Assert.All(candidate["repeats"]!.AsArray(), repeat => Assert.False(repeat!.AsObject().ContainsKey("consumer")));
        using JsonDocument read = PhaseCandidateCodec.Read(bytes);
    }

    // Independent expected bytes for the new optional observation on the synthetic B04 candidate.
    private const string B04CandidateWithDuplicateBreakdown = """""{"schema_version":1,"synthetic":true,"scenario_id":"B04","configuration_id":"C0","run_id":"synthetic-c5","phase":"C0","source_commit":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","status":"complete_valid","gate":null,"versions":{"confluent_kafka":null,"dotnet":null,"librdkafka":null,"verifier":"1.0.0.0","workload_generator":"synthetic-producer"},"image_digests":{"loadgen":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","verifier":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"timings":{"duration_seconds":2030400,"judge_completed_utc":"2026-11-16T12:00:00.0000000\u002B00:00","worker_started_utc":"2026-10-24T00:00:00.0000000\u002B00:00"},"diagnostics":{"disconnect_increment":null,"error_codes":[],"max_throttle_ms":null,"request_timeout_increment":null,"rtt_p99_ms":null},"repeats":[{"repeat":1,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"pod-c5","probe_observation":null,"workload_observation":{"synthetic":true,"planned_attempts":1,"invoked_attempts":1,"terminal_observations":1,"fixed_profile_complete":true,"first_unexecuted_ordinal":null,"stages":[{"id":"ramp100","offered_attempts_per_second":100,"duration_seconds":60,"invoked_attempts":1,"delivered_observations":1,"failed_observations":0},{"id":"ramp300","offered_attempts_per_second":300,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp900","offered_attempts_per_second":900,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp1800","offered_attempts_per_second":1800,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0}]},"broker_count":{"role":"LoadGenProducer","client_id":"pod-c5","maximum":1,"first_post_drain":1,"lower_bound":true},"b04_recorded_evidence":{"delivery_error_codes":[],"fatal_errors":[]},"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"duplicate_breakdown":{"duplicate_same_attempt":0,"duplicate_different_attempt":0}},{"repeat":2,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"pod-c5","probe_observation":null,"workload_observation":{"synthetic":true,"planned_attempts":1,"invoked_attempts":1,"terminal_observations":1,"fixed_profile_complete":true,"first_unexecuted_ordinal":null,"stages":[{"id":"ramp100","offered_attempts_per_second":100,"duration_seconds":60,"invoked_attempts":1,"delivered_observations":1,"failed_observations":0},{"id":"ramp300","offered_attempts_per_second":300,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp900","offered_attempts_per_second":900,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp1800","offered_attempts_per_second":1800,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0}]},"broker_count":{"role":"LoadGenProducer","client_id":"pod-c5","maximum":1,"first_post_drain":1,"lower_bound":true},"b04_recorded_evidence":{"delivery_error_codes":[],"fatal_errors":[]},"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"duplicate_breakdown":{"duplicate_same_attempt":0,"duplicate_different_attempt":0}},{"repeat":3,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"pod-c5","probe_observation":null,"workload_observation":{"synthetic":true,"planned_attempts":1,"invoked_attempts":1,"terminal_observations":1,"fixed_profile_complete":true,"first_unexecuted_ordinal":null,"stages":[{"id":"ramp100","offered_attempts_per_second":100,"duration_seconds":60,"invoked_attempts":1,"delivered_observations":1,"failed_observations":0},{"id":"ramp300","offered_attempts_per_second":300,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp900","offered_attempts_per_second":900,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp1800","offered_attempts_per_second":1800,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0}]},"broker_count":{"role":"LoadGenProducer","client_id":"pod-c5","maximum":1,"first_post_drain":1,"lower_bound":true},"b04_recorded_evidence":{"delivery_error_codes":[],"fatal_errors":[]},"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"duplicate_breakdown":{"duplicate_same_attempt":0,"duplicate_different_attempt":0}},{"repeat":4,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"pod-c5","probe_observation":null,"workload_observation":{"synthetic":true,"planned_attempts":1,"invoked_attempts":1,"terminal_observations":1,"fixed_profile_complete":true,"first_unexecuted_ordinal":null,"stages":[{"id":"ramp100","offered_attempts_per_second":100,"duration_seconds":60,"invoked_attempts":1,"delivered_observations":1,"failed_observations":0},{"id":"ramp300","offered_attempts_per_second":300,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp900","offered_attempts_per_second":900,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp1800","offered_attempts_per_second":1800,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0}]},"broker_count":{"role":"LoadGenProducer","client_id":"pod-c5","maximum":1,"first_post_drain":1,"lower_bound":true},"b04_recorded_evidence":{"delivery_error_codes":[],"fatal_errors":[]},"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"duplicate_breakdown":{"duplicate_same_attempt":0,"duplicate_different_attempt":0}},{"repeat":5,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"pod-c5","probe_observation":null,"workload_observation":{"synthetic":true,"planned_attempts":1,"invoked_attempts":1,"terminal_observations":1,"fixed_profile_complete":true,"first_unexecuted_ordinal":null,"stages":[{"id":"ramp100","offered_attempts_per_second":100,"duration_seconds":60,"invoked_attempts":1,"delivered_observations":1,"failed_observations":0},{"id":"ramp300","offered_attempts_per_second":300,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp900","offered_attempts_per_second":900,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0},{"id":"ramp1800","offered_attempts_per_second":1800,"duration_seconds":60,"invoked_attempts":0,"delivered_observations":0,"failed_observations":0}]},"broker_count":{"role":"LoadGenProducer","client_id":"pod-c5","maximum":1,"first_post_drain":1,"lower_bound":true},"b04_recorded_evidence":{"delivery_error_codes":[],"fatal_errors":[]},"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"duplicate_breakdown":{"duplicate_same_attempt":0,"duplicate_different_attempt":0}}],"counts":{"ok":5,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"duplicate_breakdown":{"duplicate_same_attempt":0,"duplicate_different_attempt":0},"reasons":["version_unavailable"]}""""";

    [Fact]
    public async Task Given_FiveAcceptedB04Repeats_When_JudgedWithAFixedClock_Then_CandidateBytesEqualTheBaseOutput()
    {
        (_, byte[] bytes) = await JudgeAsync((await BaseB04).Copy(), "B04", "C0", new FixedWallClock());
        Assert.Equal(B04CandidateWithDuplicateBreakdown, Encoding.UTF8.GetString(bytes));
    }

    [Fact]
    public async Task Given_JudgedConsumerCandidate_When_Read_Then_TheCodecAccepts()
    {
        (_, byte[] bytes) = await JudgeAsync((await BaseC0).Copy(), "C03", "C0");
        using JsonDocument read = PhaseCandidateCodec.Read(bytes);
        Assert.Equal("C03", read.RootElement.GetProperty("scenario_id").GetString());
    }

    private static async Task<JsonObject> JudgedRoot()
    {
        (_, byte[] bytes) = await JudgeAsync((await BaseC0).Copy(), "C03", "C0");
        return Parse(bytes).AsObject();
    }

    [Theory]
    [InlineData("root-removed")]
    [InlineData("repeat-removed")]
    [InlineData("root-counts-with-incomplete")]
    [InlineData("root-extra-property")]
    public async Task Given_ConsumerCandidateWithoutItsShape_When_Read_Then_Rejects(string change)
    {
        JsonObject root = await JudgedRoot();
        switch (change)
        {
            case "root-removed": root.Remove("consumer"); break;
            case "repeat-removed": root["repeats"]![2]!.AsObject().Remove("consumer"); break;
            case "root-counts-with-incomplete": root["consumer"]!["status"] = "incomplete"; break;
            default: root["consumer"]!["x"] = 0; break;
        }
        Assert.Throws<FormatException>(() => PhaseCandidateCodec.Read(Encoding.UTF8.GetBytes(root.ToJsonString())));
    }

    [Theory]
    [InlineData("root-object")]
    [InlineData("repeat-null")]
    public async Task Given_NonConsumerCandidateWithConsumerProperty_When_Read_Then_Rejects(string change)
    {
        JsonObject root = Parse(await Judge(await BaseB04, "B04")).AsObject();
        if (change == "root-object") root["consumer"] = new JsonObject();
        else root["repeats"]![0]!["consumer"] = null;
        Assert.Throws<FormatException>(() => PhaseCandidateCodec.Read(Encoding.UTF8.GetBytes(root.ToJsonString())));
    }

    private static async Task<byte[]> Judge(Stores stores, string scenario) => (await JudgeAsync(stores.Copy(), scenario, "C0")).Bytes;

    [Theory]
    [InlineData("C1", "C0")]
    [InlineData("C3", "C3")]
    [InlineData("C0", "C1")]
    public async Task Given_ConsumerCandidateWithAMismatchedPair_When_Read_Then_Rejects(string phase, string configuration)
    {
        JsonObject root = await JudgedRoot();
        root["phase"] = phase; root["configuration_id"] = configuration;
        Assert.Throws<FormatException>(() => PhaseCandidateCodec.Read(Encoding.UTF8.GetBytes(root.ToJsonString())));
    }

    public static TheoryData<int> ShapeCases => new() { 1, 2, 3, 4, 5, 6, 7, 8, 9 };

    [Theory]
    [MemberData(nameof(ShapeCases))]
    public async Task Given_ConsumerShapeBreak_When_Read_Then_Rejects(int number)
    {
        JsonObject root = await JudgedRoot();
        JsonNode repeat = root["repeats"]![1]!;
        switch (number)
        {
            case 1: repeat["consumer"]!["x"] = 0; break;
            case 2: repeat["consumer"]!["status"] = "done"; break;
            case 3: repeat["consumer"]!["offset_read"]!["outcome"] = "ok"; break;
            case 4: root["consumer"]!["status"] = "done"; break;
            case 5: root["consumer"] = JsonNode.Parse("""{"status":"incomplete","reasons":["b","a"]}"""); break;
            case 6: root["consumer"] = JsonNode.Parse("""{"status":"incomplete","reasons":["a","a"]}"""); break;
            case 7: root["consumer"] = JsonNode.Parse(ReasonObject(101)); break;
            case 8: root["consumer"]!.AsObject().Remove("counts"); break;
            default: root["consumer"]!["counts"]!["processed_once"] = -1; break;
        }
        Assert.Throws<FormatException>(() => PhaseCandidateCodec.Read(Encoding.UTF8.GetBytes(root.ToJsonString())));
    }

    [Fact]
    public async Task Given_HundredConsumerReasons_When_Read_Then_TheCodecAccepts()
    {
        JsonObject root = await JudgedRoot();
        root["consumer"] = JsonNode.Parse(ReasonObject(100));
        using JsonDocument read = PhaseCandidateCodec.Read(Encoding.UTF8.GetBytes(root.ToJsonString()));
        Assert.Equal(100, read.RootElement.GetProperty("consumer").GetProperty("reasons").GetArrayLength());
    }

    private static string ReasonObject(int count) =>
        """{"status":"incomplete","reasons":[""" + string.Join(",", Enumerable.Range(0, count).Select(i => $"\"r{i:000}\"")) + "]}";

    private static PhaseJudgement Judgement(string status, string[] reasons, int failingRepeat = 0)
    {
        PhaseRepeatResult[] repeats = Enumerable.Range(1, 5).Select(i => new PhaseRepeatResult(i, "complete_valid", [],
            new PhaseRepeatChecks(true, i != failingRepeat, true, true, true, true, false), null, null, null)).ToArray();
        return new PhaseJudgement(status, null, null, repeats, reasons);
    }

    private static ConsumerProjection Projection(string status, string[] reasons, long once = 10, bool counts = true) =>
        new(status, reasons, counts ? new ConsumerCounts(once, 1, 2, 0) : null, default);

    [Fact]
    public void Given_TypedInputs_When_EvaluatedDirectly_Then_ProducesTheRowsOfTheJudgeTests()
    {
        ConsumerProjection ok = Projection("complete_valid", []);
        ConsumerProjection[] five = [ok, ok, ok, ok, ok];

        ConsumerPhaseResult complete = ConsumerPhaseJudge.Evaluate(Judgement("complete_valid", []), five);
        Assert.Equal(("complete_valid", "complete_valid"), (complete.Status, complete.RootStatus));
        Assert.Equal(new ConsumerCounts(50, 5, 10, 0), complete.Counts);

        ConsumerProjection deadline = Projection("incomplete", ["consumer_completion_deadline"], counts: false);
        ConsumerPhaseResult incomplete = ConsumerPhaseJudge.Evaluate(Judgement("complete_valid", []), [ok, ok, deadline, ok, ok]);
        Assert.Equal(("incomplete", "incomplete"), (incomplete.Status, incomplete.RootStatus));
        Assert.Equal("consumer_completion_deadline,j10_consumer_counts_unavailable", string.Join(',', incomplete.Reasons));
        Assert.Null(incomplete.Counts);

        ConsumerProjection invalid = Projection("invalid", ["consumer_record_invalid"], counts: false);
        Assert.Equal(("invalid", "invalid"), Pair(ConsumerPhaseJudge.Evaluate(Judgement("complete_valid", []), [ok, invalid, ok, ok, ok])));

        ConsumerProjection producerOnly = Projection("invalid", ["producer_side_not_complete_valid"], counts: false);
        Assert.Equal(("incomplete", "incomplete"), Pair(ConsumerPhaseJudge.Evaluate(Judgement("incomplete", ["j7_counts_unavailable"]), [ok, ok, ok, producerOnly, ok])));

        ConsumerProjection mixed = Projection("invalid", ["consumer_record_invalid", "producer_side_not_complete_valid"], counts: false);
        Assert.Equal(("invalid", "invalid"), Pair(ConsumerPhaseJudge.Evaluate(Judgement("incomplete", ["j7_counts_unavailable"]), [ok, ok, ok, mixed, ok])));

        ConsumerPhaseResult missing = ConsumerPhaseJudge.Evaluate(Judgement("incomplete", []), [ok, ok, ok, ok, null]);
        Assert.Equal(("incomplete", "incomplete"), (missing.Status, missing.RootStatus));

        ConsumerProjection big = Projection("complete_valid", [], long.MaxValue);
        ConsumerPhaseResult overflow = ConsumerPhaseJudge.Evaluate(Judgement("complete_valid", []), [big, big, ok, ok, ok]);
        Assert.Equal(("incomplete", "j10_consumer_counts_unavailable"), (overflow.Status, string.Join(',', overflow.Reasons)));

        ConsumerPhaseResult failedGate = ConsumerPhaseJudge.Evaluate(Judgement("incomplete", [], failingRepeat: 2), five);
        Assert.Equal("incomplete", failedGate.Status);
    }

    // C04's three keys (plan c04-run 3D.5 and requirement V11).
    private const string C04Errors = """{"witness":0,"subject_1":1,"subject_2":0,"subject_3":0}""";
    private const string C04Events = """{"witness":{"assigned":0,"revoked":1,"lost":0},"subject_1":{"assigned":0,"revoked":0,"lost":0},"subject_2":{"assigned":0,"revoked":0,"lost":0},"subject_3":{"assigned":0,"revoked":0,"lost":0}}""";
    private const string C04Restarts = """[{"instance":2,"registered_to_assigned_microseconds":5000000,"witness_assigned":1,"witness_revoked":1,"witness_lost":0},{"instance":3,"registered_to_assigned_microseconds":null,"witness_assigned":0,"witness_revoked":0,"witness_lost":2}]""";
    private const string C04C1Errors = """{"witness":0,"subject_1":0}""";
    private const string C04C1Events = """{"witness":{"assigned":0,"revoked":0,"lost":0},"subject_1":{"assigned":0,"revoked":2,"lost":0}}""";

    /// <summary>A C04 block: C0 has kill count 20, three subject instances and <c>restart_rebalance</c>; C1 has no kill count, one subject and no <c>restart_rebalance</c>.</summary>
    private static JsonObject C04Block(int repeat, string phase)
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        bool c0 = phase == "C0";
        block["kill_count"] = c0 ? 20 : null;
        block["member_consumer_errors"] = JsonNode.Parse(c0 ? C04Errors : C04C1Errors);
        block["rebalance_events"] = JsonNode.Parse(c0 ? C04Events : C04C1Events);
        if (c0) block["restart_rebalance"] = JsonNode.Parse(C04Restarts);
        return block;
    }

    private static async Task<Stores> BuildC04(string phase, Action<JsonObject>? change = null)
    {
        // C04 reads its committed definition: another item's text relabelled as C04 fails its consumer_processing declaration check.
        Stores stores = await BuildAsync("C04", phase, addConsumer: false, sourceId: "C04");
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = C04Block(repeat, phase);
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            });
        return stores;
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidC04Blocks_When_Judged_Then_J3PassesAndTheProjectionCarriesTheThreeKeysAfterSubjectCommitCoverage(string phase)
    {
        (int exit, byte[] bytes) = await JudgeAsync(await BuildC04(phase), "C04", phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        string[] names = second["consumer"]!.AsObject().Select(p => p.Key).ToArray();
        string[] expected = phase == "C0"
            ? ["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "member_consumer_errors", "rebalance_events", "restart_rebalance"]
            : ["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "member_consumer_errors", "rebalance_events"];
        Assert.Equal(expected, names);
        Assert.Equal(phase == "C0" ? C04Errors : C04C1Errors, Text(second["consumer"]!["member_consumer_errors"]));
        Assert.Equal(phase == "C0" ? C04Events : C04C1Events, Text(second["consumer"]!["rebalance_events"]));
        if (phase == "C0") Assert.Equal(C04Restarts, Text(second["consumer"]!["restart_rebalance"]));
    }

    [Theory]
    [InlineData("C0", "missing_rebalance_events")]
    [InlineData("C0", "missing_errors")]
    [InlineData("C0", "missing_restarts")]
    [InlineData("C0", "restarts_wrong_length")]
    [InlineData("C0", "restart_instance_out_of_order")]
    [InlineData("C0", "reassignment_present")]
    [InlineData("C0", "subject_key_gap")]
    [InlineData("C0", "negative_event_count")]
    [InlineData("C0", "extra_event_key")]
    [InlineData("C0", "restart_negative_microseconds")]
    [InlineData("C0", "two_subjects")]
    [InlineData("C0", "no_subject_keys")]
    [InlineData("C0", "four_subjects")]
    [InlineData("C1", "three_subjects")]
    [InlineData("C1", "restarts_present")]
    [InlineData("C1", "missing_rebalance_events")]
    public async Task Given_C04BlockThatBreaksItsKeyRules_When_Judged_Then_J3FailsForThatSlot(string phase, string change)
    {
        Stores stores = await BuildC04(phase, block =>
        {
            switch (change)
            {
                case "missing_rebalance_events": block.Remove("rebalance_events"); break;
                case "missing_errors": block.Remove("member_consumer_errors"); break;
                case "missing_restarts": block.Remove("restart_rebalance"); break;
                case "restarts_wrong_length": block["restart_rebalance"] = JsonNode.Parse(C04Restarts)!.AsArray().Take(1).Aggregate(new JsonArray(), (array, item) => { array.Add(item!.DeepClone()); return array; }); break;
                case "restart_instance_out_of_order": block["restart_rebalance"]![0]!["instance"] = 3; break;
                case "reassignment_present": block["reassignment"] = Reassignment(5, null); break;
                case "subject_key_gap": block["member_consumer_errors"] = JsonNode.Parse("""{"witness":0,"subject_1":0,"subject_3":0}"""); break;
                case "negative_event_count": block["rebalance_events"]!["witness"]!["lost"] = -1; break;
                case "extra_event_key": block["rebalance_events"]!["witness"]!["x"] = 0; break;
                case "restart_negative_microseconds": block["restart_rebalance"]![0]!["registered_to_assigned_microseconds"] = -1; break;
                case "two_subjects":
                    block["member_consumer_errors"] = JsonNode.Parse("""{"witness":0,"subject_1":0,"subject_2":0}""");
                    block["rebalance_events"] = JsonNode.Parse("""{"witness":{"assigned":0,"revoked":0,"lost":0},"subject_1":{"assigned":0,"revoked":0,"lost":0},"subject_2":{"assigned":0,"revoked":0,"lost":0}}""");
                    block["restart_rebalance"] = JsonNode.Parse(C04Restarts)!.AsArray().Take(1).Aggregate(new JsonArray(), (array, item) => { array.Add(item!.DeepClone()); return array; }); break;
                case "no_subject_keys":
                    block["member_consumer_errors"] = JsonNode.Parse("""{"witness":0}""");
                    block["rebalance_events"] = JsonNode.Parse("""{"witness":{"assigned":0,"revoked":0,"lost":0}}"""); block["restart_rebalance"] = new JsonArray(); break;
                case "four_subjects":
                    block["member_consumer_errors"] = JsonNode.Parse("""{"witness":0,"subject_1":0,"subject_2":0,"subject_3":0,"subject_4":0}"""); break;
                case "three_subjects":
                    block["member_consumer_errors"] = JsonNode.Parse(C04Errors); block["rebalance_events"] = JsonNode.Parse(C04Events); break;
                case "restarts_present": block["restart_rebalance"] = JsonNode.Parse(C04Restarts); break;
                default: throw new ArgumentOutOfRangeException(nameof(change));
            }
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C04", phase);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Theory]
    [InlineData("C03")]
    [InlineData("C10")]
    public async Task Given_ABlockOfAnotherScenarioWithTheC04Keys_When_Judged_Then_J3FailsForThatSlot(string scenario)
    {
        Stores stores = await BuildAsync(scenario, "C0");
        Apply(stores, "C0", 2, result => { JsonObject block = result["consumer"]!.AsObject(); block["member_consumer_errors"] = JsonNode.Parse(C04C1Errors); });
        (_, byte[] bytes) = await JudgeAsync(stores, scenario, "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // plan c09-run of issue 1066, 3C.3 and 3C.4, test V7: the one key of C09, after every other key and in the projection.
    private const string C09Member = """{"explicit_rows":21,"callback_rows":0,"consumer_error_codes":[-1,5],"partitions":[{"partition":0,"calls":21,"successful":21,"max_successful_in_10_s":21,"span_microseconds":2010000},{"partition":3,"calls":2,"successful":1,"max_successful_in_10_s":1,"span_microseconds":5}],"statistics":{"rows":2,"last_report_time":1798459200,"offset_commit_requests_max":4}}""";
    private const string C09Witness = """{"explicit_rows":0,"callback_rows":1,"consumer_error_codes":[],"partitions":[],"statistics":{"rows":0,"last_report_time":null,"offset_commit_requests_max":null}}""";
    private const string C09Rate = """{"state":"above_limit","max_successful_in_10_s":21}""";
    private const string C09Client = """{"failed":[{"error_code":16,"count":1},{"error_code":25,"count":1}],"duration_microseconds_median":6500,"duration_microseconds_max":100000,"throttle_time":{"state":"recorded","max_ms":120}}""";
    private const string C09LastCommit = """[{"partition":0,"highest_processed_offset":104,"highest_committed_offset":105,"processed_not_committed":0,"not_processed_by_subject":45,"last_commit_microseconds":10000,"successful_in_last_10_s":21},{"partition":3,"highest_processed_offset":1,"highest_committed_offset":null,"processed_not_committed":2,"not_processed_by_subject":0,"last_commit_microseconds":null,"successful_in_last_10_s":null}]""";

    private static JsonObject C09Key(string phase) => JsonNode.Parse(
        $$"""{"rate":{{(phase == "C1" ? C09Rate : "null")}},"client":{{(phase == "C1" ? C09Client : "null")}},"members":{"subject":{{C09Member}},"witness":{{C09Witness}}},"last_commit":{{C09LastCommit}}}""")!.AsObject();

    private static async Task<JsonNode> C09Slot(string phase, Action<JsonObject>? change = null, string scenario = "C09", int? exit = null)
    {
        Stores stores = await BuildStop(scenario, phase);
        Apply(stores, phase, 2, result => change?.Invoke(result["consumer"]!.AsObject()), exit);
        (_, byte[] bytes) = await JudgeAsync(stores, scenario, phase);
        return RepeatOf(Parse(bytes), 2);
    }

    private static bool Passes(JsonNode slot) => slot["checks"]!["j3_verifier_receipt"]!.GetValue<bool>();

    private static void Incomplete(JsonObject block, string reason)
    {
        block["status"] = "incomplete"; block["reasons"] = new JsonArray(reason);
        foreach (string key in new[] { "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop" }) block.Remove(key);
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidC09Blocks_When_Judged_Then_J3PassesAndTheProjectionEndsWithC09(string phase)
    {
        JsonNode slot = await C09Slot(phase);
        Assert.True(Passes(slot));
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events",
            "subject_commit_entries_after_stop", "c09"], slot["consumer"]!.AsObject().Select(p => p.Key).ToArray());
        Assert.Equal(C09Key(phase).ToJsonString(), Text(slot["consumer"]!["c09"]));
    }

    [Theory]
    [InlineData("consumer_commit_frontier_short")]
    [InlineData("consumer_completion_deadline")]
    [InlineData("consumer_commit_rate_not_reached")]
    public async Task Given_AnIncompleteC1BlockThatNeedsC09_When_Judged_Then_ItPassesOnlyWithTheKey(string reason)
    {
        Assert.True(Passes(await C09Slot("C1", block => Incomplete(block, reason), exit: 1)));
        Assert.False(Passes(await C09Slot("C1", block => { Incomplete(block, reason); block.Remove("c09"); }, exit: 1)));
        Assert.False(Passes(await C09Slot("C1", block => { Incomplete(block, reason); block["c09"] = C09Key("C0"); }, exit: 1)));
    }

    [Theory]
    [InlineData("C1", "consumer_commit_unresolved_at_stop")]
    [InlineData("C1", "consumer_last_commit_unavailable")]
    [InlineData("C0", "consumer_commit_frontier_short")]
    [InlineData("C0", "consumer_completion_deadline")]
    public async Task Given_AnIncompleteBlockWithoutDiagnostics_When_Judged_Then_ItPassesOnlyWithoutC09(string phase, string reason)
    {
        Assert.True(Passes(await C09Slot(phase, block => { Incomplete(block, reason); block.Remove("c09"); }, exit: 1)));
        Assert.False(Passes(await C09Slot(phase, block => Incomplete(block, reason), exit: 1)));
    }

    [Theory]
    [InlineData("consumer_explicit_commit_record_invalid")]
    [InlineData("consumer_commit_unresolved_at_stop")]
    [InlineData("consumer_commit_rate_not_reached")]
    [InlineData("consumer_last_commit_unavailable")]
    public async Task Given_AC09ReasonInAC18Block_When_Judged_Then_J3Fails(string reason) =>
        Assert.False(Passes(await C09Slot("C1", block => Incomplete(block, reason), "C18", exit: 1)));

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_AC18BlockWithC09_When_Judged_Then_J3Fails(string phase) =>
        Assert.False(Passes(await C09Slot(phase, block => block["c09"] = C09Key(phase), "C18")));

    // A candidate's projection is read without its configuration.
    [Theory]
    [InlineData("consumer_commit_rate_not_reached", "C1", true)]
    [InlineData("consumer_commit_rate_not_reached", null, false)]
    [InlineData("consumer_commit_frontier_short", "C1", true)]
    [InlineData("consumer_commit_frontier_short", "C0", false)]
    [InlineData("consumer_commit_frontier_short", null, true)]
    public void Given_AnIncompleteC09Projection_When_ReadWithoutItsConfiguration_Then_OnlyAC1KeyOrAnAllowedAbsencePasses(string reason, string? keyOf, bool passes)
    {
        JsonObject block = StopBlock(2, "C1", "C09");
        Incomplete(block, reason);
        var projection = new JsonObject();
        foreach (string name in new[] { "status", "reasons", "group_id", "kill_count", "offset_read" }) projection[name] = block[name]?.DeepClone();
        if (keyOf is not null) projection["c09"] = C09Key(keyOf);
        using JsonDocument document = JsonDocument.Parse(projection.ToJsonString());
        Assert.Equal(passes, ConsumerEvidenceRules.ReadProjection(document.RootElement, projection["group_id"]!.GetValue<string>(), "C09") is not null);
    }

    [Theory]
    [InlineData("missing", "")]
    [InlineData("extra", "")]
    [InlineData("extra", "rate")]
    [InlineData("extra", "client")]
    [InlineData("extra", "client.throttle_time")]
    [InlineData("extra", "client.failed.0")]
    [InlineData("extra", "members")]
    [InlineData("extra", "members.subject")]
    [InlineData("extra", "members.subject.partitions.0")]
    [InlineData("extra", "members.subject.statistics")]
    [InlineData("extra", "last_commit.0")]
    [InlineData("null", "rate")]
    [InlineData("null", "client")]
    [InlineData("\"not_reached\"", "rate.state")]
    [InlineData("\"other\"", "rate.state")]
    [InlineData("20", "rate.max_successful_in_10_s")]
    [InlineData("22", "rate.max_successful_in_10_s")]
    [InlineData("null", "client.throttle_time.max_ms")]
    [InlineData("0", "client.throttle_time.max_ms")]
    [InlineData("\"none_recorded\"", "client.throttle_time.state")]
    [InlineData("\"unavailable\"", "client.throttle_time.state")]
    [InlineData("\"other\"", "client.throttle_time.state")]
    [InlineData("-1", "client.duration_microseconds_median")]
    [InlineData("-1", "client.duration_microseconds_max")]
    [InlineData("25", "client.failed.0.error_code")]
    [InlineData("-1", "client.failed.0.count")]
    [InlineData("-1", "members.subject.explicit_rows")]
    [InlineData("-1", "members.witness.callback_rows")]
    [InlineData("[5,-1]", "members.subject.consumer_error_codes")]
    [InlineData("0", "members.subject.partitions.1.partition")]
    [InlineData("22", "members.subject.partitions.0.successful")]
    [InlineData("-1", "members.subject.partitions.0.span_microseconds")]
    [InlineData("-1", "members.subject.statistics.rows")]
    [InlineData("-1", "members.subject.statistics.last_report_time")]
    [InlineData("-1", "members.subject.statistics.offset_commit_requests_max")]
    [InlineData("[]", "last_commit")]
    [InlineData("{}", "last_commit")]
    [InlineData("{}", "client.failed")]
    [InlineData("{}", "members.subject.partitions")]
    [InlineData("\"21\"", "rate.max_successful_in_10_s")]
    [InlineData("1.5", "client.failed.0.error_code")]
    [InlineData("\"16\"", "client.failed.0.error_code")]
    [InlineData("5", "rate.state")]
    [InlineData("5", "client.throttle_time.state")]
    [InlineData("0", "last_commit.1.partition")]
    [InlineData("-1", "last_commit.0.not_processed_by_subject")]
    [InlineData("-1", "last_commit.0.highest_committed_offset")]
    public async Task Given_AMalformedCompleteC1Key_When_Judged_Then_J3Fails(string value, string path)
    {
        Assert.False(Passes(await C09Slot("C1", block =>
        {
            if (value == "missing") { block.Remove("c09"); return; }
            JsonNode node = block["c09"]!;
            string[] names = path.Split('.', StringSplitOptions.RemoveEmptyEntries);
            foreach (string name in value == "extra" ? names : names[..^1]) node = int.TryParse(name, out int index) ? node[index]! : node[name]!;
            if (value == "extra") node.AsObject()["extra"] = 1; else node.AsObject()[names[^1]] = JsonNode.Parse(value);
        })));
    }

    [Fact]
    public async Task Given_ARateOrClientInC0_When_Judged_Then_J3Fails()
    {
        Assert.False(Passes(await C09Slot("C0", block => block["c09"] = C09Key("C1"))));
        Assert.False(Passes(await C09Slot("C0", block => block["c09"]!["client"] = JsonNode.Parse(C09Client))));
    }

    [Fact]
    public async Task Given_AnInvalidC09Block_When_Judged_Then_J3PassesOnlyWithoutC09()
    {
        static void Invalid(JsonObject block)
        {
            Incomplete(block, "consumer_explicit_commit_record_invalid");
            block["status"] = "invalid";
        }
        Assert.True(Passes(await C09Slot("C1", block => { Invalid(block); block.Remove("c09"); }, exit: 1)));
        Assert.False(Passes(await C09Slot("C1", Invalid, exit: 1)));
    }

    // c09 belongs to an incomplete block with exactly one reason: neither an invalid block nor one with two reasons holds it.
    [Theory]
    [InlineData("invalid", new[] { "consumer_commit_frontier_short" })]
    [InlineData("incomplete", new[] { "consumer_commit_frontier_short", "consumer_completion_deadline" })]
    [InlineData("incomplete", new[] { "consumer_completion_deadline", "consumer_commit_frontier_short" })]
    public async Task Given_C09OutsideOneIncompleteReason_When_Judged_Then_J3Fails(string status, string[] reasons) =>
        Assert.False(Passes(await C09Slot("C1", block =>
        {
            Incomplete(block, reasons[0]);
            block["status"] = status;
            block["reasons"] = new JsonArray(reasons.Select(r => (JsonNode?)r).ToArray());
        }, exit: 1)));

    // Each half of "a C1 block has a rate": both rate and client are null, so they agree with each other.
    [Fact]
    public async Task Given_ACompleteC1BlockWithoutRateAndClient_When_Judged_Then_J3Fails() =>
        Assert.False(Passes(await C09Slot("C1", block => block["c09"] = C09Key("C0"))));

    [Theory]
    [InlineData("\"demand_above_limit\"", "rate.state")]
    [InlineData("\"none_recorded\"", "client.throttle_time")]
    [InlineData("\"unavailable\"", "client.throttle_time")]
    public async Task Given_EveryStateOfACompleteC1Key_When_Judged_Then_J3Passes(string state, string path) =>
        Assert.True(Passes(await C09Slot("C1", block =>
        {
            if (path == "rate.state") block["c09"]!["rate"]!["state"] = JsonNode.Parse(state);
            else block["c09"]!["client"]!["throttle_time"] = JsonNode.Parse($$"""{"state":{{state}},"max_ms":null}""");
        })));

    [Fact]
    public async Task Given_ARateNotReachedBlockInThatState_When_Judged_Then_J3Passes() =>
        Assert.True(Passes(await C09Slot("C1", block =>
        {
            Incomplete(block, "consumer_commit_rate_not_reached");
            block["c09"]!["rate"]!["state"] = "not_reached";
        }, exit: 1)));

    [Fact]
    public async Task Given_MoreThan64ErrorCodes_When_Judged_Then_J3Fails()
    {
        static JsonArray Codes(int count) => new(Enumerable.Range(0, count).Select(i => (JsonNode)JsonValue.Create(i)!).ToArray());
        Assert.True(Passes(await C09Slot("C1", block => block["c09"]!["members"]!["subject"]!["consumer_error_codes"] = Codes(64))));
        Assert.False(Passes(await C09Slot("C1", block => block["c09"]!["members"]!["subject"]!["consumer_error_codes"] = Codes(65))));
    }

    // The stop keys of C18 and C02 and the two keys of C02 (plan c02-run 3D.3).
    private static readonly string[] StopKeyNames = ["reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", "steady_run", "witness_rejoin"];
    private const string StopMargin = """{"shutdown_outcome":"ok","receipt_microseconds":750000,"process_end_microseconds":null}""";
    private const string StopErrors = """{"subject":0,"witness":0}""";
    private const string StopEvents = """{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":1,"revoked":0,"lost":0}}""";
    private const string SteadyRun = """{"subject":{"assigned":0,"revoked":0,"lost":0,"consumer_errors":0},"witness":{"assigned":0,"revoked":1,"lost":0,"consumer_errors":0}}""";
    private const string WitnessRejoin = """{"detection_microseconds":2500000,"detection_event":"revoked","commit_rows_to_detection":2,"commit_error_codes_to_detection":[22,25],"commit_rows_after_detection":1,"commit_error_codes_after_detection":[27],"unavailable_reason":null}""";

    /// <summary>A stop block: <c>reassignment</c> and the four stop keys, and for C02 also <c>steady_run</c> and <c>witness_rejoin</c> after them.</summary>
    private static JsonObject StopBlock(int repeat, string phase, string scenario)
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        block["reassignment"] = Reassignment(4500000, null);
        block["shutdown_margin"] = JsonNode.Parse(StopMargin);
        block["consumer_errors"] = JsonNode.Parse(StopErrors);
        block["partition_events"] = JsonNode.Parse(StopEvents);
        block["subject_commit_entries_after_stop"] = 2;
        if (scenario == "C02")
        {
            block["steady_run"] = JsonNode.Parse(SteadyRun);
            block["witness_rejoin"] = JsonNode.Parse(WitnessRejoin);
        }
        if (scenario == "C09") block["c09"] = C09Key(phase);
        return block;
    }

    private static async Task<Stores> BuildStop(string scenario, string phase, Action<JsonObject>? change = null)
    {
        // The scenario's committed definition supplies its consumer_processing declaration, so the source ID is the scenario.
        Stores stores = await BuildAsync(scenario, phase, addConsumer: false, sourceId: scenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = StopBlock(repeat, phase, scenario);
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            });
        return stores;
    }

    // V13 and V17
    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidC02Blocks_When_Judged_Then_J3PassesAndTheProjectionPlacesTheTwoKeysAfterTheC04Keys(string phase)
    {
        (int exit, byte[] bytes) = await JudgeAsync(await BuildStop("C02", phase), "C02", phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events",
            "subject_commit_entries_after_stop", "steady_run", "witness_rejoin"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
        Assert.Equal(SteadyRun, Text(second["consumer"]!["steady_run"]));
        Assert.Equal(WitnessRejoin, Text(second["consumer"]!["witness_rejoin"]));
    }

    // V14 and V15
    [Theory]
    [InlineData("missing_steady_run")]
    [InlineData("missing_witness_rejoin")]
    [InlineData("extra_key")]
    [InlineData("steady_member_missing")]
    [InlineData("steady_negative")]
    [InlineData("steady_extra_count")]
    [InlineData("codes_descending")]
    [InlineData("codes_repeated")]
    [InlineData("codes_zero")]
    [InlineData("codes_not_array")]
    [InlineData("detection_event_unknown")]
    [InlineData("detection_event_lost_without_time")]
    [InlineData("detection_time_without_event")]
    [InlineData("detection_time_negative")]
    [InlineData("unavailable_with_values")]
    [InlineData("unavailable_unknown_reason")]
    [InlineData("available_commit_rows_null")]
    [InlineData("available_commit_rows_negative")]
    [InlineData("rejoin_missing_key")]
    public async Task Given_C02BlockThatBreaksItsKeyRules_When_Judged_Then_J3FailsForThatSlot(string change)
    {
        Stores stores = await BuildStop("C02", "C0", block =>
        {
            switch (change)
            {
                case "missing_steady_run": block.Remove("steady_run"); break;
                case "missing_witness_rejoin": block.Remove("witness_rejoin"); break;
                case "extra_key": block["x"] = 0; break;
                case "steady_member_missing": block["steady_run"]!.AsObject().Remove("witness"); break;
                case "steady_negative": block["steady_run"]!["witness"]!["revoked"] = -1; break;
                case "steady_extra_count": block["steady_run"]!["subject"]!["x"] = 0; break;
                case "codes_descending": block["witness_rejoin"]!["commit_error_codes_to_detection"] = JsonNode.Parse("[25,22]"); break;
                case "codes_repeated": block["witness_rejoin"]!["commit_error_codes_after_detection"] = JsonNode.Parse("[27,27]"); break;
                case "codes_zero": block["witness_rejoin"]!["commit_error_codes_after_detection"] = JsonNode.Parse("[0]"); break;
                case "codes_not_array": block["witness_rejoin"]!["commit_error_codes_to_detection"] = 22; break;
                case "detection_event_unknown": block["witness_rejoin"]!["detection_event"] = "assigned"; break;
                case "detection_event_lost_without_time": block["witness_rejoin"]!["detection_event"] = "lost"; block["witness_rejoin"]!["detection_microseconds"] = null; break;
                case "detection_time_without_event": block["witness_rejoin"]!["detection_event"] = null; break;
                case "detection_time_negative": block["witness_rejoin"]!["detection_microseconds"] = -1; break;
                case "unavailable_with_values": block["witness_rejoin"]!["unavailable_reason"] = "different_nodes"; break;
                case "unavailable_unknown_reason": block["witness_rejoin"] = JsonNode.Parse("""{"detection_microseconds":null,"detection_event":null,"commit_rows_to_detection":null,"commit_error_codes_to_detection":null,"commit_rows_after_detection":null,"commit_error_codes_after_detection":null,"unavailable_reason":"late"}"""); break;
                case "available_commit_rows_null": block["witness_rejoin"]!["commit_rows_to_detection"] = null; break;
                case "available_commit_rows_negative": block["witness_rejoin"]!["commit_rows_after_detection"] = -1; break;
                case "rejoin_missing_key": block["witness_rejoin"]!.AsObject().Remove("commit_error_codes_after_detection"); break;
                default: throw new ArgumentOutOfRangeException(nameof(change));
            }
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C02", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Theory]
    [InlineData("different_nodes")]
    [InlineData("no_reassignment")]
    public async Task Given_C02BlockWithAnUnavailableRejoin_When_Judged_Then_J3Passes(string reason)
    {
        Stores stores = await BuildStop("C02", "C1", block => block["witness_rejoin"] = JsonNode.Parse(
            $$"""{"detection_microseconds":null,"detection_event":null,"commit_rows_to_detection":null,"commit_error_codes_to_detection":null,"commit_rows_after_detection":null,"commit_error_codes_after_detection":null,"unavailable_reason":"{{reason}}"}"""));
        (_, byte[] bytes) = await JudgeAsync(stores, "C02", "C1");
        Assert.True(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_C02BlockWithNoDetection_When_Judged_Then_J3Passes()
    {
        Stores stores = await BuildStop("C02", "C0", block =>
        {
            block["witness_rejoin"]!["detection_event"] = null; block["witness_rejoin"]!["detection_microseconds"] = null;
            block["witness_rejoin"]!["commit_rows_after_detection"] = 0; block["witness_rejoin"]!["commit_error_codes_after_detection"] = new JsonArray();
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C02", "C0");
        Assert.True(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // R4-5
    [Theory]
    [InlineData("steady_run")]
    [InlineData("witness_rejoin")]
    public async Task Given_C18BlockWithAC02Key_When_Judged_Then_J3FailsForThatSlot(string key)
    {
        Stores stores = await BuildStop("C18", "C0", block => block[key] = JsonNode.Parse(key == "steady_run" ? SteadyRun : WitnessRejoin));
        (_, byte[] bytes) = await JudgeAsync(stores, "C18", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_ValidC18Blocks_When_Judged_Then_J3PassesWithoutTheC02Keys()
    {
        (int exit, byte[] bytes) = await JudgeAsync(await BuildStop("C18", "C0"), "C18", "C0");
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.False(second["consumer"]!.AsObject().ContainsKey("steady_run"));
    }

    // An incomplete or invalid block carries neither key.
    [Theory]
    [InlineData("steady_run", "invalid", "consumer_record_invalid")]
    [InlineData("witness_rejoin", "invalid", "consumer_record_invalid")]
    [InlineData("steady_run", "incomplete", "consumer_record_unavailable")]
    [InlineData("witness_rejoin", "incomplete", "consumer_record_unavailable")]
    public async Task Given_IncompleteOrInvalidC02BlockWithAC02Key_When_Judged_Then_J3FailsForThatSlot(string key, string status, string reason)
    {
        Stores stores = await BuildStop("C02", "C0", block =>
        {
            block["status"] = status; block["reasons"] = new JsonArray(reason); block.Remove("counts");
            foreach (string name in StopKeyNames)
                if (name != key) block.Remove(name);
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C02", "C0");
        Assert.False(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // The stop keys of C07 and its four overlap keys (plan c07-run 3D.3): three members in the per-member keys, a reassignment without a member, and the four keys after the stop keys.
    private static readonly string[] OverlapKeyNames = ["overlap_assigned_before_stop", "witness_held_at_start", "witness_revoked", "witness_gap"];
    private const string OverlapErrors = """{"subject":0,"successor":0,"witness":0}""";
    private const string OverlapEvents = """{"subject":{"assigned":0,"revoked":1,"lost":0},"successor":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":1,"revoked":0,"lost":0}}""";
    private const string WitnessRevoked = """{"join":{"revoked_rows":1,"revoked_partitions":6,"lost_rows":1,"lost_partitions":1},"leave":{"revoked_rows":0,"revoked_partitions":0,"lost_rows":0,"lost_partitions":0}}""";
    private const string WitnessGap = """{"join_microseconds":119600000,"leave_microseconds":3500000}""";

    private static JsonObject OverlapBlock(int repeat, string phase)
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        block["reassignment"] = Reassignment(2000000, null);
        block["shutdown_margin"] = JsonNode.Parse(StopMargin);
        block["consumer_errors"] = JsonNode.Parse(OverlapErrors);
        block["partition_events"] = JsonNode.Parse(OverlapEvents);
        block["subject_commit_entries_after_stop"] = 2;
        block["overlap_assigned_before_stop"] = true;
        block["witness_held_at_start"] = 16;
        block["witness_revoked"] = JsonNode.Parse(WitnessRevoked);
        block["witness_gap"] = JsonNode.Parse(WitnessGap);
        return block;
    }

    private static async Task<Stores> BuildOverlap(string phase, Action<JsonObject>? change = null, string sourceScenario = "C07", int? exitOfRepeat2 = null)
    {
        Stores stores = await BuildAsync(sourceScenario, phase, addConsumer: false, sourceId: sourceScenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = OverlapBlock(repeat, phase);
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            }, repeat == 2 ? exitOfRepeat2 : null);
        return stores;
    }

    // V11
    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidC07Blocks_When_Judged_Then_J3PassesAndTheProjectionPlacesTheFourKeysAfterTheStopKeys(string phase)
    {
        (int exit, byte[] bytes) = await JudgeAsync(await BuildOverlap(phase), "C07", phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events",
            "subject_commit_entries_after_stop", "overlap_assigned_before_stop", "witness_held_at_start", "witness_revoked", "witness_gap"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
        Assert.Equal(WitnessRevoked, Text(second["consumer"]!["witness_revoked"]));
        Assert.Equal(WitnessGap, Text(second["consumer"]!["witness_gap"]));
    }

    // V12 to V14
    [Theory]
    [InlineData("missing_overlap_assigned")]
    [InlineData("missing_held_at_start")]
    [InlineData("missing_witness_revoked")]
    [InlineData("missing_witness_gap")]
    [InlineData("extra_key")]
    [InlineData("overlap_assigned_not_boolean")]
    [InlineData("held_at_start_negative")]
    [InlineData("held_at_start_null")]
    [InlineData("revoked_member_missing")]
    [InlineData("revoked_extra_key")]
    [InlineData("revoked_join_null")]
    [InlineData("revoked_join_negative")]
    [InlineData("revoked_leave_missing_count")]
    [InlineData("revoked_leave_object_without_takeover")]
    [InlineData("revoked_leave_null_with_takeover")]
    [InlineData("gap_missing_key")]
    [InlineData("gap_extra_key")]
    [InlineData("gap_join_negative")]
    [InlineData("gap_leave_negative")]
    [InlineData("gap_leave_present_without_takeover")]
    [InlineData("reassignment_with_member")]
    [InlineData("two_member_errors")]
    [InlineData("two_member_events")]
    public async Task Given_C07BlockThatBreaksItsKeyRules_When_Judged_Then_J3FailsForThatSlot(string change)
    {
        Stores stores = await BuildOverlap("C0", block =>
        {
            switch (change)
            {
                case "missing_overlap_assigned": block.Remove("overlap_assigned_before_stop"); break;
                case "missing_held_at_start": block.Remove("witness_held_at_start"); break;
                case "missing_witness_revoked": block.Remove("witness_revoked"); break;
                case "missing_witness_gap": block.Remove("witness_gap"); break;
                case "extra_key": block["x"] = 0; break;
                case "overlap_assigned_not_boolean": block["overlap_assigned_before_stop"] = 1; break;
                case "held_at_start_negative": block["witness_held_at_start"] = -1; break;
                case "held_at_start_null": block["witness_held_at_start"] = null; break;
                case "revoked_member_missing": block["witness_revoked"]!.AsObject().Remove("leave"); break;
                case "revoked_extra_key": block["witness_revoked"]!["x"] = 0; break;
                case "revoked_join_null": block["witness_revoked"]!["join"] = null; break;
                case "revoked_join_negative": block["witness_revoked"]!["join"]!["revoked_partitions"] = -1; break;
                case "revoked_leave_missing_count": block["witness_revoked"]!["leave"]!.AsObject().Remove("lost_partitions"); break;
                case "revoked_leave_object_without_takeover": block["reassignment"] = Reassignment(null, "no_reassignment"); block["witness_gap"]!["leave_microseconds"] = null; break;
                case "revoked_leave_null_with_takeover": block["witness_revoked"]!["leave"] = null; break;
                case "gap_missing_key": block["witness_gap"]!.AsObject().Remove("join_microseconds"); break;
                case "gap_extra_key": block["witness_gap"]!["x"] = 0; break;
                case "gap_join_negative": block["witness_gap"]!["join_microseconds"] = -1; break;
                case "gap_leave_negative": block["witness_gap"]!["leave_microseconds"] = -1; break;
                case "gap_leave_present_without_takeover": block["reassignment"] = Reassignment(null, "no_reassignment"); block["witness_revoked"]!["leave"] = null; break;
                case "reassignment_with_member": block["reassignment"] = JsonNode.Parse("""{"microseconds":2000000,"unavailable_reason":null,"member":"witness"}"""); break;
                case "two_member_errors": block["consumer_errors"] = JsonNode.Parse("""{"subject":0,"witness":0}"""); break;
                case "two_member_events": block["partition_events"] = JsonNode.Parse("""{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":0}}"""); break;
                default: throw new ArgumentOutOfRangeException(nameof(change));
            }
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.False(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Null(second["consumer"]);
    }

    [Fact]
    public async Task Given_C07BlockWithNoTakeover_When_Judged_Then_J3PassesWithANullLeaveAndNullLeaveGap()
    {
        Stores stores = await BuildOverlap("C1", block =>
        {
            block["reassignment"] = Reassignment(null, "different_nodes");
            block["witness_revoked"]!["leave"] = null; block["witness_gap"]!["leave_microseconds"] = null;
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C1");
        Assert.True(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_C07BlockWithATakeoverAndNoMessageAfterIt_When_Judged_Then_J3PassesWithANullLeaveGap()
    {
        Stores stores = await BuildOverlap("C1", block => block["witness_gap"]!["leave_microseconds"] = null);
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C1");
        Assert.True(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // R4-5: the four keys belong to C07 alone.
    [Theory]
    [InlineData("C18")]
    [InlineData("C02")]
    public async Task Given_OtherStopScenarioBlockWithTheC07Keys_When_Judged_Then_J3FailsForThatSlot(string scenario)
    {
        Stores stores = await BuildStop(scenario, "C0", block =>
        {
            block["overlap_assigned_before_stop"] = true; block["witness_held_at_start"] = 16;
            block["witness_revoked"] = JsonNode.Parse(WitnessRevoked); block["witness_gap"] = JsonNode.Parse(WitnessGap);
        });
        (_, byte[] bytes) = await JudgeAsync(stores, scenario, "C0");
        Assert.False(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Theory]
    [InlineData("overlap_assigned_before_stop")]
    [InlineData("witness_gap")]
    public async Task Given_InvalidC07BlockWithAC07Key_When_Judged_Then_J3FailsForThatSlot(string key)
    {
        Stores stores = await BuildOverlap("C0", block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_record_invalid"); block.Remove("counts");
            foreach (string name in (string[])["reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", .. OverlapKeyNames])
                if (name != key) block.Remove(name);
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C0");
        Assert.False(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_InvalidC07BlockWithTheOverlapUnconfirmedReason_When_Judged_Then_J3PassesWithNoCountsAndNoStopKeys()
    {
        Stores stores = await BuildOverlap("C0", block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_overlap_unconfirmed"); block.Remove("counts");
            foreach (string name in (string[])["reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", .. OverlapKeyNames])
                block.Remove(name);
        }, exitOfRepeat2: 1);
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
        Assert.Equal("""["consumer_overlap_unconfirmed"]""", Text(second["consumer"]!["reasons"]));
    }

    [Fact]
    public async Task Given_C07BlockWithTheOverlapUnconfirmedReasonAndStopKeys_When_Judged_Then_J3FailsBecauseAnInvalidBlockCarriesNone()
    {
        Stores stores = await BuildOverlap("C0", block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_overlap_unconfirmed"); block.Remove("counts");
        });
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C0");
        Assert.False(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_OneUnconfirmedC07Repeat_When_Judged_Then_TheConsumerObjectIsInvalidWithThatReason()
    {
        Stores stores = await BuildOverlap("C0");
        Apply(stores, "C0", 3, result =>
        {
            JsonObject block = DefaultBlockWithoutMembership(3, "C0");
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_overlap_unconfirmed"); block.Remove("counts");
            result["consumer"] = block;
        }, 1);
        (_, byte[] bytes) = await JudgeAsync(stores, "C07", "C0");
        JsonNode root = Parse(bytes);
        Assert.Equal("invalid", root["consumer"]!["status"]!.GetValue<string>());
        Assert.Contains("consumer_overlap_unconfirmed", root["consumer"]!["reasons"]!.AsArray().Select(r => r!.GetValue<string>()));
    }

    // The five keys of C14 (plan c14-run 3D.3): C0 has a zombie object and null for the three C1 keys; C1 has the three C1 keys as objects and null for the zombie.
    private static readonly string[] C14KeyNames = ["zombie", "member_errors", "fenced", "fence_takeover", "witness_revoked"];
    private const string C14ZombieObject = """{"held_at_start":1,"partitions":[0,3],"consumed_rows":5,"consumed_messages":4}""";
    private const string C14ZombieErrors = """{"subject":{"rows":0,"fatal_rows":0,"codes":[]},"witness":{"rows":0,"fatal_rows":0,"codes":[]},"zombie":{"rows":1,"fatal_rows":0,"codes":[-185]}}""";
    private const string C14OverlapErrors = """{"subject":{"rows":2,"fatal_rows":1,"codes":[-168,82]},"witness":{"rows":0,"fatal_rows":0,"codes":[]},"overlap":{"rows":0,"fatal_rows":0,"codes":[]}}""";
    private const string C14PartitionEventsC0 = """{"subject":{"assigned":1,"revoked":1,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":1},"zombie":{"assigned":0,"revoked":0,"lost":0}}""";
    private const string C14PartitionEventsC1 = """{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":1,"lost":0},"overlap":{"assigned":1,"revoked":0,"lost":0}}""";
    private const string C14Fenced = """{"first":{"error_code":82,"fatal_utc":"2026-12-10T10:00:04.1234567Z"},"overlap":null}""";
    private const string C14Takeover = """{"microseconds":-2058000,"unavailable_reason":null}""";
    private const string C14WitnessRevoked = """{"revoked_rows":1,"revoked_partitions":6,"lost_rows":1,"lost_partitions":1}""";

    private static JsonObject C14Block(int repeat, string phase)
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        block["partition_events"] = JsonNode.Parse(phase == "C0" ? C14PartitionEventsC0 : C14PartitionEventsC1);
        block["zombie"] = phase == "C0" ? JsonNode.Parse(C14ZombieObject) : null;
        block["member_errors"] = JsonNode.Parse(phase == "C0" ? C14ZombieErrors : C14OverlapErrors);
        block["fenced"] = phase == "C0" ? null : JsonNode.Parse(C14Fenced);
        block["fence_takeover"] = phase == "C0" ? null : JsonNode.Parse(C14Takeover);
        block["witness_revoked"] = phase == "C0" ? null : JsonNode.Parse(C14WitnessRevoked);
        return block;
    }

    private static async Task<Stores> BuildC14(string phase, Action<JsonObject>? change = null, string sourceScenario = "C14", int? exitOfRepeat2 = null)
    {
        Stores stores = await BuildAsync(sourceScenario, phase, addConsumer: false, sourceId: sourceScenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = C14Block(repeat, phase);
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            }, repeat == 2 ? exitOfRepeat2 : null);
        return stores;
    }

    private static async Task<bool> C14SlotPasses(string phase, Action<JsonObject>? change = null, string scenario = "C14")
    {
        (_, byte[] bytes) = await JudgeAsync(await BuildC14(phase, change, scenario), scenario, phase);
        return RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>();
    }

    // k02-run R4-5 and R4-6 (plan 3D.3): the one key of K02, after every other key and in the projection.
    private const string K02MemberObject = """{"cgroup_v2":true,"cpu_max":"20000 100000","memory_max":"4294967296","processor_count":1,"thread_pool_min_worker_threads":1,"thread_pool_max_worker_threads":32767,"throttling":{"resource_rows":2,"usage_usec":61000000,"nr_periods":3423,"nr_throttled":2956,"throttled_usec":107200000},"processing":{"rows":3,"duration_microseconds_max":1075018},"steady_events":{"assigned":1,"revoked":1,"lost":0},"steady_errors":{"rows":1,"fatal_rows":0,"codes":[-185]},"statistics":{"rows":3,"last_rebalance_cnt":3,"rebalance_reasons":["group is rebalancing"]}}""";

    private static JsonObject K02Block(int repeat, string phase, bool withKey = true)
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        if (withKey) block["k02"] = JsonNode.Parse($$"""{"subject":{{K02MemberObject}},"witness":{{K02MemberObject}}}""");
        return block;
    }

    private static async Task<(int Exit, JsonNode Candidate)> JudgeK02(string phase, Action<JsonObject>? change = null, string scenario = "K02", bool withKey = true)
    {
        Stores stores = await BuildAsync(scenario, phase, addConsumer: false, sourceId: scenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = K02Block(repeat, phase, withKey);
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            });
        (int exit, byte[] bytes) = await JudgeAsync(stores, scenario, phase);
        return (exit, Parse(bytes));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidK02Blocks_When_Judged_Then_J3PassesAndTheProjectionEndsWithK02(string phase)
    {
        (int exit, JsonNode candidate) = await JudgeK02(phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(candidate, 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "k02"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
    }

    [Theory]
    [InlineData("missing_k02")]
    [InlineData("missing_subject")]
    [InlineData("extra_member")]
    [InlineData("missing_statistics")]
    [InlineData("extra_throttling_key")]
    [InlineData("codes_unsorted")]
    [InlineData("lost_negative")]
    public async Task Given_AK02BlockOutsideTheShape_When_Judged_Then_J3FailsForThatSlot(string fault)
    {
        (_, JsonNode candidate) = await JudgeK02("C1", block =>
        {
            JsonObject k02 = block["k02"]!.AsObject();
            switch (fault)
            {
                case "missing_k02": block.Remove("k02"); break;
                case "missing_subject": k02.Remove("subject"); break;
                case "extra_member": k02["overlap"] = k02["witness"]!.DeepClone(); break;
                case "missing_statistics": k02["subject"]!.AsObject().Remove("statistics"); break;
                case "extra_throttling_key": k02["subject"]!["throttling"]!["extra"] = 1; break;
                case "codes_unsorted": k02["subject"]!["steady_errors"]!["codes"] = JsonNode.Parse("[25,-185]"); break;
                default: k02["subject"]!["steady_events"]!["lost"] = -1; break;
            }
        });
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK02BlockWithoutTheKey_When_Judged_Then_J3FailsForEveryRepeat()
    {
        (_, JsonNode candidate) = await JudgeK02("C1", withKey: false);
        for (int repeat = 1; repeat <= 5; repeat++)
            Assert.False(RepeatOf(candidate, repeat)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AnotherScenariosBlockWithAK02Key_When_Judged_Then_OnlyTheKeyMakesJ3FailForThatSlot()
    {
        // C10 without a kill count has no extra key, so the same block passes without k02 and fails with it.
        (_, JsonNode with) = await JudgeK02("C1", scenario: "C10");
        (_, JsonNode without) = await JudgeK02("C1", scenario: "C10", withKey: false);
        Assert.True(RepeatOf(without, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.False(RepeatOf(with, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // k03-run R4-5 and R4-6 (plan 3D.3): the one key of K03, after every other key and in the projection.
    private const string K03SubjectObject = """{"cgroup_v2":true,"cpu_max":"150000 100000","memory_max":"201326592","server_gc":false,"gc_total_available_memory_bytes":150994944,"ending":"oom_killed","processed_rows":1083,"consumer_errors":{"rows":0,"fatal_rows":0,"codes":[]},"memory":{"resource_rows":3,"memory_current_max":253202432,"memory_peak_max":null,"gc_committed_bytes_max":133222400,"gc_heap_size_bytes_max":108617608,"gc_total_memory_bytes_max":133375720,"outside_gc_bytes":119980032,"events_last":{"max":2,"oom":1,"oom_kill":0}}}""";
    private const string K03WitnessObject = """{"cgroup_v2":true,"cpu_max":"150000 100000","memory_max":"4294967296","server_gc":false,"gc_total_available_memory_bytes":3221225472,"ending":"completion_receipt","processed_rows":7,"consumer_errors":{"rows":3,"fatal_rows":1,"codes":[-185,25]},"memory":{"resource_rows":1,"memory_current_max":100,"memory_peak_max":null,"gc_committed_bytes_max":101,"gc_heap_size_bytes_max":90,"gc_total_memory_bytes_max":95,"outside_gc_bytes":-1,"events_last":{"max":0,"oom":0,"oom_kill":0}}}""";

    private static JsonObject K03Block(int repeat, string phase, bool withKey = true)
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        if (withKey) block["k03"] = JsonNode.Parse($$"""{"subject":{{K03SubjectObject}},"witness":{{K03WitnessObject}}}""");
        return block;
    }

    private static async Task<(int Exit, JsonNode Candidate)> JudgeK03(string phase, Action<JsonObject>? change = null, string scenario = "K03", bool withKey = true, int? secondExit = null)
    {
        Stores stores = await BuildAsync(scenario, phase, addConsumer: false, sourceId: scenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = K03Block(repeat, phase, withKey);
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            }, repeat == 2 ? secondExit : null);
        (int exit, byte[] bytes) = await JudgeAsync(stores, scenario, phase);
        return (exit, Parse(bytes));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidK03Blocks_When_Judged_Then_J3PassesAndTheProjectionEndsWithK03(string phase)
    {
        (int exit, JsonNode candidate) = await JudgeK03(phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(candidate, 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "k03"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
    }

    [Theory]
    [InlineData("missing_k03")]
    [InlineData("missing_subject")]
    [InlineData("extra_member")]
    [InlineData("missing_memory")]
    [InlineData("extra_events_last_key")]
    [InlineData("extra_member_key")]
    [InlineData("ending_none")]
    [InlineData("ending_not_string")]
    [InlineData("codes_unsorted")]
    [InlineData("codes_duplicate")]
    [InlineData("processed_rows_negative")]
    [InlineData("resource_rows_negative")]
    [InlineData("memory_current_max_negative")]
    [InlineData("events_oom_negative")]
    [InlineData("gc_total_available_negative")]
    [InlineData("server_gc_string")]
    [InlineData("outside_gc_string")]
    [InlineData("cpu_max_number")]
    [InlineData("memory_max_number")]
    [InlineData("cgroup_v2_string")]
    [InlineData("fatal_rows_negative")]
    [InlineData("errors_rows_negative")]
    [InlineData("memory_peak_negative")]
    [InlineData("gc_committed_negative")]
    [InlineData("gc_heap_negative")]
    [InlineData("gc_total_negative")]
    [InlineData("events_max_negative")]
    [InlineData("events_oom_kill_negative")]
    public async Task Given_AK03BlockOutsideTheShape_When_Judged_Then_J3FailsForThatSlot(string fault)
    {
        (_, JsonNode candidate) = await JudgeK03("C1", block =>
        {
            JsonObject k03 = block["k03"]!.AsObject();
            JsonObject subject = k03["subject"]!.AsObject();
            switch (fault)
            {
                case "missing_k03": block.Remove("k03"); break;
                case "missing_subject": k03.Remove("subject"); break;
                case "extra_member": k03["overlap"] = k03["witness"]!.DeepClone(); break;
                case "missing_memory": subject.Remove("memory"); break;
                case "extra_events_last_key": subject["memory"]!["events_last"]!["extra"] = 1; break;
                case "extra_member_key": subject["extra"] = 1; break;
                case "ending_none": subject["ending"] = "none"; break;
                case "ending_not_string": subject["ending"] = 1; break;
                case "codes_unsorted": k03["witness"]!["consumer_errors"]!["codes"] = JsonNode.Parse("[25,-185]"); break;
                case "codes_duplicate": k03["witness"]!["consumer_errors"]!["codes"] = JsonNode.Parse("[25,25]"); break;
                case "processed_rows_negative": subject["processed_rows"] = -1; break;
                case "resource_rows_negative": subject["memory"]!["resource_rows"] = -1; break;
                case "memory_current_max_negative": subject["memory"]!["memory_current_max"] = -1; break;
                case "events_oom_negative": subject["memory"]!["events_last"]!["oom"] = -1; break;
                case "gc_total_available_negative": subject["gc_total_available_memory_bytes"] = -1; break;
                case "server_gc_string": subject["server_gc"] = "false"; break;
                case "cpu_max_number": subject["cpu_max"] = 1; break;
                case "memory_max_number": subject["memory_max"] = 1; break;
                case "cgroup_v2_string": subject["cgroup_v2"] = "true"; break;
                case "fatal_rows_negative": subject["consumer_errors"]!["fatal_rows"] = -1; break;
                case "errors_rows_negative": subject["consumer_errors"]!["rows"] = -1; break;
                case "memory_peak_negative": subject["memory"]!["memory_peak_max"] = -1; break;
                case "gc_committed_negative": subject["memory"]!["gc_committed_bytes_max"] = -1; break;
                case "gc_heap_negative": subject["memory"]!["gc_heap_size_bytes_max"] = -1; break;
                case "gc_total_negative": subject["memory"]!["gc_total_memory_bytes_max"] = -1; break;
                case "events_max_negative": subject["memory"]!["events_last"]!["max"] = -1; break;
                case "events_oom_kill_negative": subject["memory"]!["events_last"]!["oom_kill"] = -1; break;
                default: subject["memory"]!["outside_gc_bytes"] = "1"; break;
            }
        });
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK03MemberWithNoResourceRow_When_Judged_Then_J3AcceptsTheNullsAndZeroRows()
    {
        (_, JsonNode candidate) = await JudgeK03("C1", block =>
        {
            JsonObject witness = block["k03"]!["witness"]!.AsObject();
            witness["memory"] = JsonNode.Parse("""{"resource_rows":0,"memory_current_max":null,"memory_peak_max":null,"gc_committed_bytes_max":null,"gc_heap_size_bytes_max":null,"gc_total_memory_bytes_max":null,"outside_gc_bytes":null,"events_last":{"max":null,"oom":null,"oom_kill":null}}""");
        });
        Assert.True(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Theory]
    [InlineData("invalid", "consumer_record_invalid")]
    [InlineData("incomplete", "consumer_completion_deadline")]
    public async Task Given_AK03BlockThatIsNotComplete_When_Judged_Then_ItCarriesNoK03KeyAndJ3AcceptsThat(string status, string reason)
    {
        (_, JsonNode without) = await JudgeK03("C1", block => { block["status"] = status; block["reasons"] = new JsonArray(reason); block.Remove("counts"); block.Remove("k03"); }, secondExit: 1);
        (_, JsonNode with) = await JudgeK03("C1", block => { block["status"] = status; block["reasons"] = new JsonArray(reason); block.Remove("counts"); }, secondExit: 1);
        Assert.True(RepeatOf(without, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.False(RepeatOf(with, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK03BlockWithoutTheKey_When_Judged_Then_J3FailsForEveryRepeat()
    {
        (_, JsonNode candidate) = await JudgeK03("C1", withKey: false);
        for (int repeat = 1; repeat <= 5; repeat++)
            Assert.False(RepeatOf(candidate, repeat)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AnotherScenariosBlockWithAK03Key_When_Judged_Then_OnlyTheKeyMakesJ3FailForThatSlot()
    {
        // C10 without a kill count has no extra key, so the same block passes without k03 and fails with it.
        (_, JsonNode with) = await JudgeK03("C1", scenario: "C10");
        (_, JsonNode without) = await JudgeK03("C1", scenario: "C10", withKey: false);
        Assert.True(RepeatOf(without, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.False(RepeatOf(with, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK02BlockCarryingAK03Key_When_Judged_Then_J3FailsForThatSlot()
    {
        (_, JsonNode candidate) = await JudgeK02("C1", block => block["k03"] = JsonNode.Parse($$"""{"subject":{{K03SubjectObject}},"witness":{{K03WitnessObject}}}"""));
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 1)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // h02-run W4 (plan 3B.2): an H02 block has counts and no scenario key, and the judge accepts it without a change to its rules.
    private static async Task<(int Exit, JsonNode Candidate)> JudgeH02(Action<JsonObject>? change = null)
    {
        Stores stores = await BuildAsync("H02", "C0", addConsumer: false, sourceId: "H02");
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, "C0", repeat, result =>
            {
                JsonObject block = DefaultBlockWithoutMembership(repeat, "C0");
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            });
        (int exit, byte[] bytes) = await JudgeAsync(stores, "H02", "C0");
        return (exit, Parse(bytes));
    }

    [Fact]
    public async Task Given_ValidH02Blocks_When_Judged_Then_J3PassesAndTheBlockHasNoScenarioKey()
    {
        (int exit, JsonNode candidate) = await JudgeH02();
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(candidate, 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
    }

    [Theory]
    [InlineData("membership")]
    [InlineData("reassignment")]
    [InlineData("k04")]
    public async Task Given_AnH02BlockWithAScenarioKey_When_Judged_Then_J3FailsForThatSlot(string key)
    {
        (_, JsonNode candidate) = await JudgeH02(block => block[key] = key == "reassignment" ? Reassignment(4500000, null) : new JsonObject());
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 1)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // k04-run V4 (plan 3C.4): the one key of K04, after every other key and in the projection.
    private const string K04MemberObject = """{"resolv_ndots":5,"resolv_search_count":4,"resolv_nameserver_count":1,"pauses":{"started":5,"ended":5},"consumer_errors":{"rows":0,"fatal_rows":0,"codes":[]},"connections":{"reports":32,"final_report":true,"handles":17,"connects":57,"reconnects":40},"dns":{"resolutions":58,"event_hubs":580,"absolute_a":58,"absolute_aaaa":58,"search_a":232,"search_aaaa":232,"other":9,"unparsed":0,"distinct_search_names":4,"rows":[{"class":"absolute","type":"A","rcode":"NOERROR","count":58},{"class":"absolute","type":"AAAA","rcode":"NOERROR","count":58},{"class":"other","type":"A","rcode":"NOERROR","count":9},{"class":"search","type":"A","rcode":"NXDOMAIN","count":232},{"class":"search","type":"AAAA","rcode":"NXDOMAIN","count":232}]}}""";

    private static async Task<(int Exit, JsonNode Candidate)> JudgeK04(string phase, Action<JsonObject>? change = null, string scenario = "K04", bool withKey = true, int? secondExit = null)
    {
        Stores stores = await BuildAsync(scenario, phase, addConsumer: false, sourceId: scenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, phase, repeat, result =>
            {
                JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
                if (withKey) block["k04"] = JsonNode.Parse($$$"""{"subject":{{{K04MemberObject}}},"witness":{{{K04MemberObject}}}}""");
                if (repeat == 2) change?.Invoke(block);
                result["consumer"] = block;
            }, repeat == 2 ? secondExit : null);
        (int exit, byte[] bytes) = await JudgeAsync(stores, scenario, phase);
        return (exit, Parse(bytes));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_ValidK04Blocks_When_Judged_Then_J3PassesAndTheProjectionEndsWithK04(string phase)
    {
        (int exit, JsonNode candidate) = await JudgeK04(phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(candidate, 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "k04"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
    }

    [Theory]
    [InlineData("missing_k04")]
    [InlineData("missing_subject")]
    [InlineData("extra_member")]
    [InlineData("extra_member_key")]
    [InlineData("missing_dns")]
    [InlineData("ndots_negative")]
    [InlineData("search_count_string")]
    [InlineData("nameservers_negative")]
    [InlineData("pauses_extra")]
    [InlineData("started_negative")]
    [InlineData("ended_negative")]
    [InlineData("errors_rows_negative")]
    [InlineData("fatal_rows_negative")]
    [InlineData("codes_unsorted")]
    [InlineData("connections_extra")]
    [InlineData("reports_negative")]
    [InlineData("final_report_null")]
    [InlineData("handles_negative")]
    [InlineData("connects_negative")]
    [InlineData("reconnects_negative")]
    [InlineData("resolutions")]
    [InlineData("event_hubs")]
    [InlineData("absolute_a")]
    [InlineData("absolute_aaaa")]
    [InlineData("search_a")]
    [InlineData("search_aaaa")]
    [InlineData("other")]
    [InlineData("unparsed_negative")]
    [InlineData("search_names_negative")]
    [InlineData("row_count_zero")]
    [InlineData("rows_out_of_order")]
    [InlineData("dns_extra")]
    [InlineData("witness_extra_key")]
    [InlineData("witness_resolutions")]
    [InlineData("total_string")]
    public async Task Given_AK04BlockOutsideTheShape_When_Judged_Then_J3FailsForThatSlot(string fault)
    {
        (_, JsonNode candidate) = await JudgeK04("C1", block =>
        {
            JsonObject k04 = block["k04"]!.AsObject();
            JsonObject subject = k04["subject"]!.AsObject();
            JsonObject connections = subject["connections"]!.AsObject();
            JsonObject dns = subject["dns"]!.AsObject();
            switch (fault)
            {
                case "missing_k04": block.Remove("k04"); break;
                case "missing_subject": k04.Remove("subject"); break;
                case "extra_member": k04["overlap"] = k04["witness"]!.DeepClone(); break;
                case "extra_member_key": subject["extra"] = 1; break;
                case "missing_dns": subject.Remove("dns"); break;
                case "ndots_negative": subject["resolv_ndots"] = -1; break;
                case "search_count_string": subject["resolv_search_count"] = "4"; break;
                case "nameservers_negative": subject["resolv_nameserver_count"] = -1; break;
                case "pauses_extra": subject["pauses"]!["extra"] = 1; break;
                case "started_negative": subject["pauses"]!["started"] = -1; break;
                case "ended_negative": subject["pauses"]!["ended"] = -1; break;
                case "errors_rows_negative": subject["consumer_errors"]!["rows"] = -1; break;
                case "fatal_rows_negative": subject["consumer_errors"]!["fatal_rows"] = -1; break;
                case "codes_unsorted": subject["consumer_errors"]!["codes"] = JsonNode.Parse("[2,1]"); break;
                case "connections_extra": connections["extra"] = 1; break;
                case "reports_negative": connections["reports"] = -1; break;
                case "final_report_null": connections["final_report"] = null; break;
                case "handles_negative": connections["handles"] = -1; break;
                case "connects_negative": connections["connects"] = -1; break;
                case "reconnects_negative": connections["reconnects"] = -1; break;
                case "resolutions": dns["resolutions"] = 57; break;
                case "event_hubs": dns["event_hubs"] = 579; break;
                case "absolute_a": dns["absolute_a"] = 57; break;
                case "absolute_aaaa": dns["absolute_aaaa"] = 57; break;
                case "search_a": dns["search_a"] = 231; break;
                case "search_aaaa": dns["search_aaaa"] = 231; break;
                case "other": dns["other"] = 8; break;
                case "unparsed_negative": dns["unparsed"] = -1; break;
                case "search_names_negative": dns["distinct_search_names"] = -1; break;
                case "row_count_zero": dns["rows"]![0]!["count"] = 0; break;
                case "rows_out_of_order": dns["rows"]![0]!["class"] = "search"; break;
                case "witness_extra_key": k04["witness"]!["extra"] = 1; break;
                case "total_string": dns["other"] = "9"; break;
                case "witness_resolutions": k04["witness"]!["dns"]!["resolutions"] = 57; break;
                default: dns["extra"] = 1; break;
            }
        });
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 1)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK04MemberWhoseCountersSayNothing_When_Judged_Then_J3AcceptsTheNulls()
    {
        (_, JsonNode candidate) = await JudgeK04("C1", block =>
        {
            JsonObject witness = block["k04"]!["witness"]!.AsObject();
            witness["resolv_ndots"] = null;
            witness["connections"]!["connects"] = null;
            witness["connections"]!["reconnects"] = null;
        });
        Assert.True(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Theory]
    [InlineData("invalid", "consumer_record_invalid")]
    [InlineData("incomplete", "consumer_completion_deadline")]
    public async Task Given_AK04BlockThatIsNotComplete_When_Judged_Then_J3AcceptsItOnlyWithoutTheK04Key(string status, string reason)
    {
        (_, JsonNode without) = await JudgeK04("C1", block => { block["status"] = status; block["reasons"] = new JsonArray(reason); block.Remove("counts"); block.Remove("k04"); }, secondExit: 1);
        (_, JsonNode with) = await JudgeK04("C1", block => { block["status"] = status; block["reasons"] = new JsonArray(reason); block.Remove("counts"); }, secondExit: 1);
        Assert.True(RepeatOf(without, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.False(RepeatOf(with, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK04MemberWithNoFinalReportNullResolverCountsAndNoDnsRow_When_Judged_Then_J3Passes()
    {
        (_, JsonNode candidate) = await JudgeK04("C1", block =>
        {
            JsonObject witness = block["k04"]!["witness"]!.AsObject();
            witness["resolv_search_count"] = null; witness["resolv_nameserver_count"] = null;
            witness["connections"]!["final_report"] = false;
            witness["dns"] = JsonNode.Parse("""{"resolutions":0,"event_hubs":0,"absolute_a":0,"absolute_aaaa":0,"search_a":0,"search_aaaa":0,"other":0,"unparsed":0,"distinct_search_names":0,"rows":[]}""");
        });
        Assert.True(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    [Fact]
    public async Task Given_AK03BlockCarryingAK04Key_When_Judged_Then_J3FailsForThatSlot()
    {
        (_, JsonNode candidate) = await JudgeK03("C1", block => block["k04"] = JsonNode.Parse($$$"""{"subject":{{{K04MemberObject}}},"witness":{{{K04MemberObject}}}}"""));
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 1)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // Issue #1051 (R5): absolute_a must match its rows even when resolutions equals absolute_a.
    [Theory]
    [InlineData(57)]
    [InlineData(59)]
    public async Task Given_AK04BlockWhoseAbsoluteAAndResolutionsDifferFromTheRows_When_Judged_Then_J3FailsForThatSlot(int total)
    {
        (_, JsonNode candidate) = await JudgeK04("C1", block =>
        {
            JsonObject dns = block["k04"]!["subject"]!["dns"]!.AsObject();
            dns["absolute_a"] = total;
            dns["resolutions"] = total;
        });
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 1)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // Issue #1051 (R6): consumer_errors rejects any key beyond rows, fatal_rows, and codes.
    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public async Task Given_AK04ConsumerErrorsWithAnExtraKey_When_Judged_Then_J3FailsForThatSlot(string member)
    {
        (_, JsonNode candidate) = await JudgeK04("C1", block => block["k04"]![member]!["consumer_errors"]!["extra"] = 1);
        Assert.False(RepeatOf(candidate, 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.True(RepeatOf(candidate, 1)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // R4-5
    [Theory]
    [InlineData("C0", C14ZombieObject, C14ZombieErrors)]
    [InlineData("C1", null, C14OverlapErrors)]
    public async Task Given_ValidC14Blocks_When_Judged_Then_J3PassesAndTheProjectionPlacesPartitionEventsAndTheFiveKeysAfterCounts(string phase, string? zombie, string errors)
    {
        (int exit, byte[] bytes) = await JudgeAsync(await BuildC14(phase), "C14", phase);
        Assert.Equal(0, exit);
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "partition_events", .. C14KeyNames], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
        // A JSON null reads as no node, so the key list above shows that the null is there.
        Assert.Equal(zombie is null ? "<absent>" : zombie, Text(second["consumer"]!["zombie"]));
        Assert.Equal(errors, Text(second["consumer"]!["member_errors"]));
    }

    // Decision 7627134722 point 1: a whole, valid block of the other configuration's shape fails only the handler's shape check against its ConfigurationId.
    [Theory]
    [InlineData("C0", "C1")]
    [InlineData("C1", "C0")]
    public async Task Given_WholeValidC14BlockOfTheOtherConfigurationsShape_When_Judged_Then_J3FailsForThatSlot(string phase, string shape)
    {
        bool passes = await C14SlotPasses(phase, block =>
        {
            JsonObject other = C14Block(2, shape);
            foreach (string name in (string[])["partition_events", .. C14KeyNames]) block[name] = other[name]?.DeepClone();
        });
        Assert.False(passes);
    }

    [Theory]
    [InlineData("C0", "missing_zombie")]
    [InlineData("C0", "missing_member_errors")]
    [InlineData("C0", "missing_fenced")]
    [InlineData("C0", "missing_fence_takeover")]
    [InlineData("C0", "missing_witness_revoked")]
    [InlineData("C0", "extra_key")]
    [InlineData("C0", "zombie_extra_key")]
    [InlineData("C0", "zombie_missing_count")]
    [InlineData("C0", "zombie_negative_count")]
    [InlineData("C0", "zombie_partitions_unsorted")]
    [InlineData("C0", "zombie_partitions_negative")]
    [InlineData("C0", "zombie_partitions_not_array")]
    [InlineData("C0", "errors_overlap_key")]
    [InlineData("C0", "errors_missing_zombie")]
    [InlineData("C0", "errors_extra_member")]
    [InlineData("C0", "errors_row_missing_key")]
    [InlineData("C0", "errors_negative_rows")]
    [InlineData("C0", "errors_negative_fatal_rows")]
    [InlineData("C0", "errors_codes_unsorted")]
    [InlineData("C0", "errors_codes_repeat")]
    [InlineData("C0", "errors_codes_not_integer")]
    [InlineData("C0", "errors_codes_not_array")]
    [InlineData("C0", "fenced_set_in_c0")]
    [InlineData("C0", "takeover_set_in_c0")]
    [InlineData("C0", "witness_revoked_set_in_c0")]
    [InlineData("C1", "zombie_set_in_c1")]
    [InlineData("C1", "errors_zombie_key")]
    [InlineData("C1", "errors_missing_overlap")]
    [InlineData("C1", "fenced_null")]
    [InlineData("C1", "fenced_missing_overlap")]
    [InlineData("C1", "fenced_extra_key")]
    [InlineData("C1", "fenced_first_missing_code")]
    [InlineData("C1", "fenced_first_extra_key")]
    [InlineData("C1", "fenced_code_text")]
    [InlineData("C1", "fenced_time_malformed")]
    [InlineData("C1", "fenced_time_not_text")]
    [InlineData("C1", "takeover_null")]
    [InlineData("C1", "takeover_missing_reason")]
    [InlineData("C1", "takeover_both_null")]
    [InlineData("C1", "takeover_both_set")]
    [InlineData("C1", "takeover_not_integer")]
    [InlineData("C1", "takeover_reason_unknown")]
    [InlineData("C1", "takeover_reason_not_text")]
    [InlineData("C1", "not_fenced_with_a_first_instance")]
    [InlineData("C1", "no_fenced_first_without_not_fenced")]
    [InlineData("C1", "revoked_null")]
    [InlineData("C1", "revoked_missing_count")]
    [InlineData("C1", "revoked_negative")]
    [InlineData("C1", "revoked_extra_key")]
    public async Task Given_C14BlockThatBreaksItsKeyRules_When_Judged_Then_J3FailsForThatSlot(string phase, string change)
    {
        bool passes = await C14SlotPasses(phase, block =>
        {
            switch (change)
            {
                case "missing_zombie": block.Remove("zombie"); break;
                case "missing_member_errors": block.Remove("member_errors"); break;
                case "missing_fenced": block.Remove("fenced"); break;
                case "missing_fence_takeover": block.Remove("fence_takeover"); break;
                case "missing_witness_revoked": block.Remove("witness_revoked"); break;
                case "extra_key": block["x"] = 0; break;
                case "zombie_extra_key": block["zombie"]!["x"] = 0; break;
                case "zombie_missing_count": block["zombie"]!.AsObject().Remove("consumed_rows"); break;
                case "zombie_negative_count": block["zombie"]!["consumed_messages"] = -1; break;
                case "zombie_partitions_unsorted": block["zombie"]!["partitions"] = new JsonArray(3, 0); break;
                case "zombie_partitions_negative": block["zombie"]!["partitions"] = new JsonArray(-1); break;
                case "zombie_partitions_not_array": block["zombie"]!["partitions"] = 0; break;
                case "errors_overlap_key": block["member_errors"]!.AsObject().Remove("zombie"); block["member_errors"]!["overlap"] = JsonNode.Parse("""{"rows":0,"fatal_rows":0,"codes":[]}"""); break;
                case "errors_missing_zombie": block["member_errors"]!.AsObject().Remove("zombie"); break;
                case "errors_extra_member": block["member_errors"]!["other"] = JsonNode.Parse("""{"rows":0,"fatal_rows":0,"codes":[]}"""); break;
                case "errors_row_missing_key": block["member_errors"]!["subject"]!.AsObject().Remove("codes"); break;
                case "errors_negative_rows": block["member_errors"]!["subject"]!["rows"] = -1; break;
                case "errors_negative_fatal_rows": block["member_errors"]!["subject"]!["fatal_rows"] = -1; break;
                case "errors_codes_unsorted": block["member_errors"]!["subject"]!["codes"] = new JsonArray(27, -168); break;
                case "errors_codes_repeat": block["member_errors"]!["subject"]!["codes"] = new JsonArray(27, 27); break;
                case "errors_codes_not_integer": block["member_errors"]!["subject"]!["codes"] = new JsonArray("27"); break;
                case "errors_codes_not_array": block["member_errors"]!["subject"]!["codes"] = 27; break;
                case "fenced_set_in_c0": block["fenced"] = JsonNode.Parse(C14Fenced); break;
                case "takeover_set_in_c0": block["fence_takeover"] = JsonNode.Parse(C14Takeover); break;
                case "witness_revoked_set_in_c0": block["witness_revoked"] = JsonNode.Parse(C14WitnessRevoked); break;
                case "zombie_set_in_c1": block["zombie"] = JsonNode.Parse(C14ZombieObject); break;
                case "errors_zombie_key": block["member_errors"]!.AsObject().Remove("overlap"); block["member_errors"]!["zombie"] = JsonNode.Parse("""{"rows":0,"fatal_rows":0,"codes":[]}"""); break;
                case "errors_missing_overlap": block["member_errors"]!.AsObject().Remove("overlap"); break;
                case "fenced_null": block["fenced"] = null; break;
                case "fenced_missing_overlap": block["fenced"]!.AsObject().Remove("overlap"); break;
                case "fenced_extra_key": block["fenced"]!["x"] = null; break;
                case "fenced_first_missing_code": block["fenced"]!["first"]!.AsObject().Remove("error_code"); break;
                case "fenced_first_extra_key": block["fenced"]!["first"]!["x"] = 0; break;
                case "fenced_code_text": block["fenced"]!["first"]!["error_code"] = "82"; break;
                case "fenced_time_malformed": block["fenced"]!["first"]!["fatal_utc"] = "2026-12-10T10:00:04Z"; break;
                case "fenced_time_not_text": block["fenced"]!["first"]!["fatal_utc"] = 1; break;
                case "takeover_null": block["fence_takeover"] = null; break;
                case "takeover_missing_reason": block["fence_takeover"]!.AsObject().Remove("unavailable_reason"); break;
                case "takeover_both_null": block["fence_takeover"]!["microseconds"] = null; break;
                case "takeover_both_set": block["fence_takeover"]!["unavailable_reason"] = "no_reassignment"; break;
                case "takeover_not_integer": block["fence_takeover"]!["microseconds"] = "1"; break;
                case "takeover_reason_unknown": block["fence_takeover"]!["microseconds"] = null; block["fence_takeover"]!["unavailable_reason"] = "other"; break;
                case "takeover_reason_not_text": block["fence_takeover"]!["microseconds"] = null; block["fence_takeover"]!["unavailable_reason"] = 1; break;
                case "not_fenced_with_a_first_instance": block["fence_takeover"]!["microseconds"] = null; block["fence_takeover"]!["unavailable_reason"] = "not_fenced"; break;
                case "no_fenced_first_without_not_fenced": block["fenced"]!["first"] = null; break;
                case "revoked_null": block["witness_revoked"] = null; break;
                case "revoked_missing_count": block["witness_revoked"]!.AsObject().Remove("lost_rows"); break;
                case "revoked_negative": block["witness_revoked"]!["lost_partitions"] = -1; break;
                default: block["witness_revoked"]!["x"] = 0; break;
            }
        });
        Assert.False(passes);
    }

    [Theory]
    [InlineData("""{"microseconds":null,"unavailable_reason":"not_fenced"}""")]
    [InlineData("""{"microseconds":null,"unavailable_reason":"different_nodes"}""")]
    [InlineData("""{"microseconds":null,"unavailable_reason":"no_reassignment"}""")]
    [InlineData("""{"microseconds":2500000,"unavailable_reason":null}""")]
    [InlineData("""{"microseconds":0,"unavailable_reason":null}""")]
    public async Task Given_C14C1TakeoverValue_When_Judged_Then_J3AcceptsEachAvailableAndEachUnavailableShape(string takeover)
    {
        bool unavailableAsNotFenced = takeover.Contains("not_fenced", StringComparison.Ordinal);
        Assert.True(await C14SlotPasses("C1", block =>
        {
            block["fence_takeover"] = JsonNode.Parse(takeover);
            if (unavailableAsNotFenced) block["fenced"]!["first"] = null;
        }));
    }

    [Fact]
    public async Task Given_C14C1BlockWithBothInstancesFenced_When_Judged_Then_J3Passes() =>
        Assert.True(await C14SlotPasses("C1", block => block["fenced"]!["overlap"] = JsonNode.Parse("""{"error_code":25,"fatal_utc":"2026-12-10T10:00:05.0000000Z"}""")));

    [Fact]
    public async Task Given_C14C1BlockWithNeitherInstanceFenced_When_Judged_Then_J3PassesWithNotFenced() =>
        Assert.True(await C14SlotPasses("C1", block =>
        {
            block["fenced"]!["first"] = null; block["fence_takeover"] = JsonNode.Parse("""{"microseconds":null,"unavailable_reason":"not_fenced"}""");
        }));

    // The five keys belong to C14 alone.
    [Theory]
    [InlineData("C07")]
    [InlineData("C04")]
    [InlineData("C03")]
    public async Task Given_OtherScenarioBlockWithTheC14Keys_When_Judged_Then_J3FailsForThatSlot(string scenario)
    {
        Stores stores = await BuildAsync(scenario, "C0", addConsumer: false, sourceId: scenario);
        for (int repeat = 1; repeat <= 5; repeat++)
            Apply(stores, "C0", repeat, result => result["consumer"] = C14Block(repeat, "C0"), null);
        (_, byte[] bytes) = await JudgeAsync(stores, scenario, "C0");
        Assert.False(RepeatOf(Parse(bytes), 2)["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
    }

    // V5, revision 6 (R4-9, Q14 (A)): the member counts of partition_events.
    [Theory]
    [InlineData("C0", "missing")]
    [InlineData("C1", "missing")]
    [InlineData("C0", "overlap_key_in_place_of_zombie")]
    [InlineData("C1", "zombie_key_in_place_of_overlap")]
    [InlineData("C0", "missing_member")]
    [InlineData("C0", "extra_member")]
    [InlineData("C0", "lost_negative")]
    [InlineData("C1", "assigned_not_integer")]
    [InlineData("C1", "fourth_count_key")]
    [InlineData("C1", "missing_count_key")]
    [InlineData("C1", "not_an_object")]
    public async Task Given_C14BlockWithBadPartitionEvents_When_Judged_Then_J3FailsForThatSlot(string phase, string change)
    {
        bool passes = await C14SlotPasses(phase, block =>
        {
            switch (change)
            {
                case "missing": block.Remove("partition_events"); break;
                case "overlap_key_in_place_of_zombie": block["partition_events"]!["overlap"] = block["partition_events"]!["zombie"]!.DeepClone(); block["partition_events"]!.AsObject().Remove("zombie"); break;
                case "zombie_key_in_place_of_overlap": block["partition_events"]!["zombie"] = block["partition_events"]!["overlap"]!.DeepClone(); block["partition_events"]!.AsObject().Remove("overlap"); break;
                case "missing_member": block["partition_events"]!.AsObject().Remove("witness"); break;
                case "extra_member": block["partition_events"]!["other"] = block["partition_events"]!["witness"]!.DeepClone(); break;
                case "lost_negative": block["partition_events"]!["witness"]!["lost"] = -1; break;
                case "assigned_not_integer": block["partition_events"]!["overlap"]!["assigned"] = "1"; break;
                case "fourth_count_key": block["partition_events"]!["witness"]!["x"] = 0; break;
                case "missing_count_key": block["partition_events"]!["witness"]!.AsObject().Remove("revoked"); break;
                default: block["partition_events"] = 0; break;
            }
        });
        Assert.False(passes);
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_InvalidC14BlockCarryingPartitionEvents_When_Judged_Then_J3FailsForThatSlot(string phase) =>
        Assert.False(await C14SlotPasses(phase, block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_record_invalid"); block.Remove("counts");
            foreach (string name in C14KeyNames) block.Remove(name);
        }));

    [Theory]
    [InlineData("zombie")]
    [InlineData("member_errors")]
    [InlineData("fenced")]
    [InlineData("fence_takeover")]
    [InlineData("witness_revoked")]
    public async Task Given_InvalidC14BlockWithAC14Key_When_Judged_Then_J3FailsForThatSlot(string key)
    {
        bool passes = await C14SlotPasses("C1", block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_record_invalid"); block.Remove("counts");
            block.Remove("partition_events");
            foreach (string name in C14KeyNames)
                if (name != key) block.Remove(name);
        });
        Assert.False(passes);
    }

    [Theory]
    [InlineData("consumer_fenced_receipt_invalid")]
    [InlineData("consumer_zombie_invalid")]
    public async Task Given_InvalidC14BlockWithANewReason_When_Judged_Then_J3PassesWithNoCountsAndNoC14Keys(string reason)
    {
        Stores stores = await BuildC14("C0", block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray(reason); block.Remove("counts"); block.Remove("partition_events");
            foreach (string name in C14KeyNames) block.Remove(name);
        }, exitOfRepeat2: 1);
        (_, byte[] bytes) = await JudgeAsync(stores, "C14", "C0");
        JsonNode second = RepeatOf(Parse(bytes), 2);
        Assert.True(second["checks"]!["j3_verifier_receipt"]!.GetValue<bool>());
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read"], second["consumer"]!.AsObject().Select(p => p.Key).ToArray());
        Assert.Equal($"""["{reason}"]""", Text(second["consumer"]!["reasons"]));
    }

    [Fact]
    public async Task Given_C14BlockWithAnUnknownReason_When_Judged_Then_J3FailsForThatSlot() =>
        Assert.False(await C14SlotPasses("C0", block =>
        {
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_zombie"); block.Remove("counts"); block.Remove("partition_events");
            foreach (string name in C14KeyNames) block.Remove(name);
        }));

    [Fact]
    public async Task Given_C14BlockWithAStopKey_When_Judged_Then_J3FailsForThatSlot() =>
        Assert.False(await C14SlotPasses("C1", block => block["reassignment"] = Reassignment(1, null)));

    [Fact]
    public async Task Given_OneZombieInvalidC14Repeat_When_Judged_Then_TheConsumerObjectIsInvalidWithThatReason()
    {
        Stores stores = await BuildC14("C0");
        Apply(stores, "C0", 3, result =>
        {
            JsonObject block = DefaultBlockWithoutMembership(3, "C0");
            block["status"] = "invalid"; block["reasons"] = new JsonArray("consumer_zombie_invalid"); block.Remove("counts");
            result["consumer"] = block;
        }, 1);
        (_, byte[] bytes) = await JudgeAsync(stores, "C14", "C0");
        JsonNode root = Parse(bytes);
        Assert.Equal("invalid", root["consumer"]!["status"]!.GetValue<string>());
        Assert.Contains("consumer_zombie_invalid", root["consumer"]!["reasons"]!.AsArray().Select(r => r!.GetValue<string>()));
    }

    private static (string, string) Pair(ConsumerPhaseResult result) => (result.Status, result.RootStatus);

    internal sealed record Stores(Dictionary<string, byte[]> Verifier, Dictionary<string, byte[]> Ledger)
    {
        internal Stores Copy() => new(new(Verifier, StringComparer.Ordinal), new(Ledger, StringComparer.Ordinal));
    }

    private static JsonObject Reassignment(long? microseconds, string? reason) =>
        new() { ["microseconds"] = microseconds, ["unavailable_reason"] = reason };

    /// <summary>The fixture change that C03's membership rule forces (plan 7.1, option a): a block without <c>counts</c> carries no <c>membership</c> either.</summary>
    private static void RemoveCounts(JsonObject block) { block.Remove("counts"); block.Remove("membership"); }

    private const string Membership = """{"slow_partition":3,"slow_offset":10,"slow_processed_rows":2,"subject_lost_rows":1,"subject_revoked_rows":0,"witness_assigned_rows":2,"witness_assigned_slow_partition_during_slow":true,"witness_takeover_microseconds":61000000,"subject_commit_entries_after_lost":0}""";

    private static JsonObject DefaultBlock(int repeat, string phase = "C0", string scenario = "C03")
    {
        JsonObject block = DefaultBlockWithoutMembership(repeat, phase);
        if (scenario != "C03") return block;
        // Insert after counts, as the verifier writes it.
        var withMembership = new JsonObject();
        foreach (var property in block.ToList())
        {
            block.Remove(property.Key);
            withMembership[property.Key] = property.Value;
            if (property.Key == "counts") withMembership["membership"] = JsonNode.Parse(Membership);
        }
        return withMembership;
    }

    private static JsonObject DefaultBlockWithoutMembership(int repeat, string phase) => JsonNode.Parse($$$"""
        {"schema_version":1,"status":"complete_valid","reasons":[],"group_id":"{{{Run}}}-{{{phase.ToLowerInvariant()}}}-r{{{repeat}}}-consumers","kill_count":null,
         "members":[],"offset_read":{"outcome":"success","requested_partitions":[0,1],"started_utc":"2026-11-16T10:00:00.0000000Z","ended_utc":"2026-11-16T10:00:01.0000000Z","error_code":0,
         "offsets":[{"partition":0,"offset":7,"error_code":0},{"partition":1,"offset":9,"error_code":0}]},
         "partitions":[],"diagnostics":[],
         "counts":{"processed_once":10,"processed_again":1,"processed_again_extra_rows":2,"committed_never_processed":0}}
        """)!.AsObject();

    private static JsonObject DefaultProjection(int repeat, string phase = "C0", string scenario = "C03")
    {
        JsonObject block = DefaultBlock(repeat, phase, scenario);
        var projection = new JsonObject();
        foreach (string name in new[] { "status", "reasons", "group_id", "kill_count", "offset_read", "counts", "membership", "reassignment" })
            if (block.TryGetPropertyValue(name, out JsonNode? value)) projection[name] = value?.DeepClone();
        return projection;
    }

    private static async Task<Stores> BuildAsync(string scenario, string phase, bool addConsumer = true, string sourceId = "B04")
    {
        var verifier = new Dictionary<string, byte[]>(StringComparer.Ordinal);
        var ledger = new Dictionary<string, byte[]>(StringComparer.Ordinal);
        for (int repeat = 1; repeat <= 5; repeat++)
        {
            using var fixture = new HostEvidenceBuilder(scenarioId: scenario, scenarioSourceId: sourceId, phase: phase);
            fixture.ConfigureRepeat(repeat, phase);
            fixture.SetThrottleWindow(0);
            var completion = new VerifierCompletionState();
            int exit = await fixture.Verify(completion).ExecuteAsync(TestContext.Current.CancellationToken);
            Assert.Equal(0, exit);
            completion.MarkReturned(fixture.Options, exit, CancellationToken.None, CancellationToken.None);
            Assert.True(completion.TryGetBlobReceipt(out _, out string receiptName, out byte[] receiptBytes));
            await fixture.CreateAsync(receiptName, receiptBytes, CancellationToken.None);
            foreach (var item in fixture.VerifierObjects) verifier[item.Key] = item.Value;
            foreach (var item in fixture.LedgerObjects) ledger[item.Key] = item.Value;
        }
        var stores = new Stores(verifier, ledger);
        for (int repeat = 1; repeat <= 5 && addConsumer; repeat++)
            Apply(stores, phase, repeat, result => result["consumer"] = DefaultBlock(repeat, phase, scenario));
        return stores;
    }

    /// <summary>Changes one result, refreshes the receipt's reference to it and optionally sets the receipt's exit code.</summary>
    private static void Apply(Stores stores, string phase, int repeat, Action<JsonObject> change, int? exit = null)
    {
        string resultName = PhasePaths.Result(Run, phase, repeat);
        JsonObject result = JsonNode.Parse(stores.Verifier[resultName])!.AsObject();
        change(result);
        byte[] bytes = Encoding.UTF8.GetBytes(result.ToJsonString());
        stores.Verifier[resultName] = bytes;
        string receiptName = PhasePaths.VerifyCompletion(Run, phase, repeat);
        JsonObject receipt = JsonNode.Parse(stores.Verifier[receiptName])!.AsObject();
        JsonObject reference = receipt["artifacts"]![0]!.AsObject();
        reference["length"] = bytes.LongLength;
        reference["sha256"] = Convert.ToHexStringLower(SHA256.HashData(bytes));
        if (exit is int code) receipt["handler_exit_code"] = code;
        stores.Verifier[receiptName] = Encoding.UTF8.GetBytes(receipt.ToJsonString());
    }

    private static async Task<(int Exit, byte[] Bytes)> JudgeAsync(Stores stores, string scenario, string phase, TimeProvider? clock = null)
    {
        var verifier = new MemoryVerifierStore(stores.Verifier);
        var options = new VerifierHostOptions
        {
            Mode = "judge", ScenarioId = scenario, ConfigurationId = phase, RunId = Run, Phase = phase, SourceCommit = new string('a', 40),
            VerifierCommit = new string('a', 40), JobName = $"{Run}-{phase.ToLowerInvariant()}-judge", PodName = "judge-pod",
            VerifierContainer = "verifier", LedgerContainer = "ledger", CandidateOutputName = $"{Run}/{phase}/candidate.json",
            IoTimeout = TimeSpan.FromSeconds(1), MaxDiagnosticsPerCheck = 16, MaxOutputBytes = 16_777_216,
            LoadGenImage = "loadgen:tag@sha256:" + new string('b', 64), VerifierImage = "verifier:tag@sha256:" + new string('c', 64)
        };
        int exit = await new JudgeHandler(Options.Create(options), verifier, new MemoryProducerStore(stores.Ledger), clock ?? TimeProvider.System)
            .ExecuteAsync(TestContext.Current.CancellationToken);
        return (exit, verifier.Created!);
    }

    /// <summary>A clock whose wall time is fixed, so candidate bytes are reproducible. Timers and elapsed time stay real.</summary>
    internal sealed class FixedWallClock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => new(2026, 11, 16, 12, 0, 0, TimeSpan.Zero);
    }

    private sealed class MemoryVerifierStore(Dictionary<string, byte[]> objects) : IVerifierArtifactStore
    {
        public byte[]? Created { get; private set; }
        public Task<byte[]?> ReadAsync(string name, CancellationToken cancellationToken) =>
            Task.FromResult(objects.TryGetValue(name, out byte[]? value) ? value : null);
        public Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken) => Task.FromResult(new BlobListing(
            objects.Keys.Where(n => n.StartsWith(prefix, StringComparison.Ordinal)).Order(StringComparer.Ordinal).ToArray(), 1, true));
        public Task CreateAsync(string name, byte[] content, CancellationToken cancellationToken) { Created = content; objects[name] = content; return Task.CompletedTask; }
    }

    private sealed class MemoryProducerStore(Dictionary<string, byte[]> objects) : IProducerArtifactStore
    {
        public Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken) => Task.FromResult(new BlobListing(
            objects.Keys.Where(n => n.StartsWith(prefix, StringComparison.Ordinal)).Order(StringComparer.Ordinal).ToArray(), 1, true));
        public Task<byte[]?> ReadAsync(string name, CancellationToken cancellationToken) =>
            Task.FromResult(objects.TryGetValue(name, out byte[]? value) ? value : null);
    }
}
