using System.Text.Json;
using System.Text.Json.Nodes;
using Parchwell.Verifier.Judge;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The judge's reading (J3) of a consumer block of C18 and of the other consumer scenarios, with the four stop keys.</summary>
public sealed class ConsumerStopEvidenceTests
{
    private static readonly string[] StopKeys = ["shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop"];

    private static JsonObject C18Block() =>
        JsonNode.Parse(ConsumerJudgement.Evaluate(ConsumerStopJudgementTests.Build(processEnd: F.Time.AddSeconds(5)), F.Read()).Consumer.GetRawText())!.AsObject();

    private static ConsumerProjection? ReadBlock(JsonObject block, string scenario) =>
        ConsumerEvidenceRules.ReadBlock(JsonSerializer.SerializeToElement(block), F.Group, scenario);

    private static JsonObject C06Block() =>
        JsonNode.Parse(ConsumerJudgement.Evaluate(ConsumerSuccessorJudgementTests.Build(), F.Read()).Consumer.GetRawText())!.AsObject();

    // V12 (plan c06-run 6.3)
    // C06 has no C04 key: a C06 block that carries one fails J3 (plan c04-run V11).
    [Theory]
    [InlineData("member_consumer_errors", """{"witness":0,"subject_1":0}""")]
    [InlineData("rebalance_events", """{"witness":{"assigned":0,"revoked":0,"lost":0},"subject_1":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("restart_rebalance", "[]")]
    public void Given_C06BlockWithAC04Key_When_Read_Then_Rejected(string key, string json)
    {
        JsonObject block = C06Block();
        block[key] = JsonNode.Parse(json);
        Assert.Null(ReadBlock(block, "C06"));
    }

    [Fact]
    public void Given_CompleteC06Block_When_Read_Then_Accepted() => Assert.NotNull(ReadBlock(C06Block(), "C06"));

    [Fact]
    public void Given_C06Block_When_Projected_Then_TheTwoSuccessorKeysFollowTheStopKeysInOrder()
    {
        ConsumerProjection projection = ReadBlock(C06Block(), "C06")!;
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "reassignment", .. StopKeys, "witness_rebalance", "successor_same_partitions"],
            projection.Json.EnumerateObject().Select(p => p.Name));
    }

    [Theory]
    [InlineData("shutdown_margin")]
    [InlineData("consumer_errors")]
    [InlineData("partition_events")]
    [InlineData("subject_commit_entries_after_stop")]
    [InlineData("reassignment")]
    [InlineData("witness_rebalance")]
    [InlineData("successor_same_partitions")]
    public void Given_C06BlockMissingAKey_When_Read_Then_Rejected(string key)
    {
        JsonObject block = C06Block();
        block.Remove(key);
        Assert.Null(ReadBlock(block, "C06"));
    }

    [Theory]
    [InlineData("consumer_errors", """{"subject":0,"witness":0}""")]
    [InlineData("consumer_errors", """{"subject":0,"successor":0,"witness":0,"extra":0}""")]
    [InlineData("consumer_errors", """{"subject":0,"successor":-1,"witness":0}""")]
    [InlineData("partition_events", """{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("partition_events", """{"subject":{"assigned":0,"revoked":0,"lost":0},"successor":{"assigned":0,"revoked":0},"witness":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("reassignment", """{"microseconds":1,"unavailable_reason":null,"member":"subject"}""")]
    [InlineData("reassignment", """{"microseconds":1,"unavailable_reason":null,"member":null}""")]
    [InlineData("reassignment", """{"microseconds":null,"unavailable_reason":"no_reassignment","member":"witness"}""")]
    [InlineData("reassignment", """{"microseconds":1,"unavailable_reason":null}""")]
    [InlineData("witness_rebalance", """{"assigned":0,"revoked":0,"lost":0}""")]
    [InlineData("witness_rebalance", """{"assigned":0,"revoked":0,"lost":-1,"observed_microseconds":0}""")]
    [InlineData("witness_rebalance", """{"assigned":0,"revoked":0,"lost":0,"observed_microseconds":"1"}""")]
    [InlineData("successor_same_partitions", "\"yes\"")]
    [InlineData("successor_same_partitions", "1")]
    public void Given_C06BlockWithAMalformedKey_When_Read_Then_Rejected(string key, string json)
    {
        JsonObject block = C06Block();
        block[key] = JsonNode.Parse(json);
        Assert.Null(ReadBlock(block, "C06"));
    }

    [Theory]
    [InlineData("""{"microseconds":1,"unavailable_reason":null,"member":"witness"}""")]
    [InlineData("""{"microseconds":1,"unavailable_reason":null,"member":"successor"}""")]
    [InlineData("""{"microseconds":null,"unavailable_reason":"different_nodes","member":null}""")]
    [InlineData("""{"microseconds":null,"unavailable_reason":"no_reassignment","member":null}""")]
    public void Given_C06ReassignmentOfEachShape_When_Read_Then_Accepted(string json)
    {
        JsonObject block = C06Block();
        block["reassignment"] = JsonNode.Parse(json);
        Assert.NotNull(ReadBlock(block, "C06"));
    }

    [Theory]
    [InlineData("true")]
    [InlineData("false")]
    [InlineData("null")]
    public void Given_C06SuccessorSamePartitionsOfEachShape_When_Read_Then_Accepted(string json)
    {
        JsonObject block = C06Block();
        block["successor_same_partitions"] = JsonNode.Parse(json);
        Assert.NotNull(ReadBlock(block, "C06"));
    }

    [Theory]
    [InlineData("witness_rebalance")]
    [InlineData("successor_same_partitions")]
    public void Given_C18BlockWithAC06Key_When_Read_Then_Rejected(string key)
    {
        JsonObject block = C18Block();
        block[key] = key == "witness_rebalance" ? JsonNode.Parse("""{"assigned":0,"revoked":0,"lost":0,"observed_microseconds":0}""") : JsonNode.Parse("true");
        Assert.Null(ReadBlock(block, "C18"));
    }

    [Fact]
    public void Given_C18ReassignmentWithAMember_When_Read_Then_Rejected()
    {
        JsonObject block = C18Block();
        block["reassignment"] = JsonNode.Parse("""{"microseconds":1,"unavailable_reason":null,"member":"witness"}""");
        Assert.Null(ReadBlock(block, "C18"));
    }

    [Fact]
    public void Given_C18ShapedBlock_When_ReadAsC06_Then_Rejected() => Assert.Null(ReadBlock(C18Block(), "C06"));

    [Fact]
    public void Given_C06ShapedBlock_When_ReadAsC18_Then_Rejected() => Assert.Null(ReadBlock(C06Block(), "C18"));

    [Fact]
    public void Given_SuccessorInvalidReason_When_Read_Then_Accepted()
    {
        JsonObject block = C06Block();
        block["status"] = "invalid";
        block["reasons"] = JsonNode.Parse("""["consumer_successor_invalid"]""");
        foreach (string key in new[] { "counts", "reassignment", "shutdown_margin", "consumer_errors", "partition_events", "subject_commit_entries_after_stop", "witness_rebalance", "successor_same_partitions" }) block.Remove(key);
        Assert.NotNull(ReadBlock(block, "C06"));
    }

    [Fact]
    public void Given_CompleteC18Block_When_Read_Then_Accepted() => Assert.NotNull(ReadBlock(C18Block(), "C18"));

    [Fact]
    public void Given_C18Block_When_Projected_Then_TheStopKeysFollowReassignmentInOrder()
    {
        ConsumerProjection projection = ReadBlock(C18Block(), "C18")!;
        Assert.Equal(["status", "reasons", "group_id", "kill_count", "offset_read", "counts", "reassignment", .. StopKeys], projection.Json.EnumerateObject().Select(p => p.Name));
    }

    [Theory]
    [InlineData("shutdown_margin")]
    [InlineData("consumer_errors")]
    [InlineData("partition_events")]
    [InlineData("subject_commit_entries_after_stop")]
    [InlineData("reassignment")]
    public void Given_C18BlockMissingAKey_When_Read_Then_Rejected(string key)
    {
        JsonObject block = C18Block();
        block.Remove(key);
        Assert.Null(ReadBlock(block, "C18"));
    }

    [Theory]
    [InlineData("shutdown_margin", """{"shutdown_outcome":"cancelled","receipt_microseconds":1,"process_end_microseconds":null}""")]
    [InlineData("shutdown_margin", """{"shutdown_outcome":"ok","receipt_microseconds":-1,"process_end_microseconds":null}""")]
    [InlineData("shutdown_margin", """{"shutdown_outcome":"ok","receipt_microseconds":1}""")]
    [InlineData("shutdown_margin", """{"shutdown_outcome":"ok","receipt_microseconds":1,"process_end_microseconds":"x"}""")]
    [InlineData("consumer_errors", """{"subject":-1,"witness":0}""")]
    [InlineData("consumer_errors", """{"subject":0}""")]
    [InlineData("partition_events", """{"subject":{"assigned":0,"revoked":0},"witness":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("partition_events", """{"subject":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("subject_commit_entries_after_stop", "-1")]
    [InlineData("subject_commit_entries_after_stop", "\"1\"")]
    public void Given_C18BlockWithAMalformedStopKey_When_Read_Then_Rejected(string key, string json)
    {
        JsonObject block = C18Block();
        block[key] = JsonNode.Parse(json);
        Assert.Null(ReadBlock(block, "C18"));
    }

    [Fact]
    public void Given_ProcessEndNullFromAnotherPodUid_When_Read_Then_Accepted()
    {
        JsonObject block = JsonNode.Parse(ConsumerJudgement.Evaluate(ConsumerStopJudgementTests.Build(processEnd: F.Time.AddSeconds(5), podUid: "other"), F.Read()).Consumer.GetRawText())!.AsObject();
        Assert.Equal(JsonValueKind.Null, JsonSerializer.SerializeToElement(block)!.GetProperty("shutdown_margin").GetProperty("process_end_microseconds").ValueKind);
        Assert.NotNull(ReadBlock(block, "C18"));
    }

    [Theory]
    [InlineData("ok"), InlineData("failed"), InlineData("timed_out")]
    public void Given_EachShutdownOutcome_When_Read_Then_Accepted(string outcome)
    {
        JsonObject block = C18Block();
        block["shutdown_margin"]!["shutdown_outcome"] = outcome;
        Assert.NotNull(ReadBlock(block, "C18"));
    }

    [Fact]
    public void Given_ZeroCommitEntriesAndZeroCounts_When_Read_Then_Accepted()
    {
        JsonObject block = C18Block();
        block["subject_commit_entries_after_stop"] = 0;
        block["consumer_errors"] = JsonNode.Parse("""{"subject":0,"witness":0}""");
        block["partition_events"] = JsonNode.Parse("""{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":0}}""");
        Assert.NotNull(ReadBlock(block, "C18"));
    }

    [Theory]
    [InlineData("""{"subject":{"assigned":-1,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("""{"subject":{"assigned":0,"revoked":-1,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":0}}""")]
    [InlineData("""{"subject":{"assigned":0,"revoked":0,"lost":0},"witness":{"assigned":0,"revoked":0,"lost":-1}}""")]
    public void Given_NegativePartitionEventCount_When_Read_Then_Rejected(string json)
    {
        JsonObject block = C18Block();
        block["partition_events"] = JsonNode.Parse(json);
        Assert.Null(ReadBlock(block, "C18"));
    }

    [Fact]
    public void Given_ZeroReceiptMicroseconds_When_Read_Then_Accepted()
    {
        JsonObject block = C18Block();
        block["shutdown_margin"]!["receipt_microseconds"] = 0;
        Assert.NotNull(ReadBlock(block, "C18"));
    }

    [Fact]
    public void Given_NegativeProcessEnd_When_Read_Then_Accepted()
    {
        JsonObject block = C18Block();
        block["shutdown_margin"]!["process_end_microseconds"] = -5;
        Assert.NotNull(ReadBlock(block, "C18"));
    }

    [Theory]
    [InlineData("C01")]
    [InlineData("C10")]
    public void Given_BlockOfAnotherScenarioWithAStopKey_When_Read_Then_Rejected(string scenario)
    {
        JsonObject block = JsonNode.Parse(ConsumerJudgement.Evaluate(F.Create(), F.Read()).Consumer.GetRawText())!.AsObject();
        Assert.NotNull(ReadBlock(block, scenario));
        block["consumer_errors"] = JsonNode.Parse("""{"subject":0,"witness":0}""");
        Assert.Null(ReadBlock(block, scenario));
    }

    [Theory]
    [InlineData("consumer_stop_before_processing")]
    [InlineData("consumer_stop_receipt_missing")]
    public void Given_IncompleteC18BlockWithAStopReason_When_Read_Then_Accepted(string reason)
    {
        JsonObject block = JsonNode.Parse(ConsumerJudgement.Evaluate(ConsumerStopJudgementTests.Build(receipt: reason == "consumer_stop_before_processing"
            ? true : false, subjectRows: reason == "consumer_stop_before_processing"
            ? [F.Assigned("subject", 0, [0]), ConsumerStopJudgementTests.StopRow(), F.Commit("subject", 110)] : null), F.Read()).Consumer.GetRawText())!.AsObject();
        ConsumerProjection? projection = ReadBlock(block, "C18");
        Assert.NotNull(projection);
        Assert.Equal("incomplete", projection.Status);
        Assert.Equal([reason], projection.Reasons);
    }
}
