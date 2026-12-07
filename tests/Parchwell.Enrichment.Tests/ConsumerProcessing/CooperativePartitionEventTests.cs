#pragma warning disable CA1707
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects the worker's in-memory holding under the two assignors (ADR-022 Amendment 2, "Holdings"; Confluent.Kafka v2.16.0 ConsumerBuilder.cs lines 434 to 516).
// The holding decides which buffered messages survive a pause and which partitions resume, so these tests drive an incremental assignment during a pause.
// The harness assigns partitions 0 and 1 when the consumer subscribes; every sequence below starts from that.
public sealed class CooperativePartitionEventTests
{
    private static readonly int[] PartitionZeroOne = [0, 1];
    private static readonly int[] PartitionTwo = [2];
    private static readonly int[] PartitionOne = [1];
    private static readonly long[] CooperativeOffsets = [0, 1, 3];
    private static readonly long[] EagerOffsets = [0, 3];
    private static readonly int[] PartitionZero = [0];

    private static TopicPartition Partition(int number) => new("document-events", number);

    // Message 0 on partition 0 is the slow one; the worker pauses and polls for the next four callbacks: two buffered messages (partitions 0 and 1),
    // then the assignment of partition 2, a buffered message on partition 2, and the revocation of partition 1.
    private static ConsumerTestHarness Sequence(bool cooperative)
    {
        var harness = new ConsumerTestHarness();
        harness.Plan = harness.Plan with
        {
            WindowMs = 2000,
            SlowMessage = new ConsumerSlowMessage(1, 1000, "pause"),
            ConsumerSettings = cooperative
                ? new Dictionary<string, string> { ["partition.assignment.strategy"] = "cooperative-sticky" }
                : new Dictionary<string, string>()
        };
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(0));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(1, 0));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(2, 1));
        harness.Recorded.Polls.Enqueue(() =>
        {
            harness.Recorded.Assignment.Add(Partition(2));
            harness.Handlers.Assigned(harness.Consumer, [Partition(2)]);
            return null;
        });
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(3, 2));
        harness.Recorded.Polls.Enqueue(() =>
        {
            harness.Revoke(false, 1);
            return null;
        });
        return harness;
    }

    private static int[][] PartitionRows(ConsumerTestHarness harness, string name) =>
        harness.Store.Rows
            .Where(row => row.GetProperty("kind").GetString() == "partition_event" && row.GetProperty("event").GetString() == name)
            .Select(row => row.GetProperty("partitions").EnumerateArray().Select(item => item.GetInt32()).ToArray())
            .ToArray();

    [Fact]
    public async Task Given_cooperative_strategy_When_assigned_adds_partition_2_and_revoked_removes_1_Then_the_holding_is_0_and_2()
    {
        using ConsumerTestHarness harness = Sequence(cooperative: true);
        Assert.Equal(0, await harness.RunAsync());
        // The holding is {0, 1}, then {0, 1, 2}, then {0, 2}: the message on partition 1 is dropped when partition 1 is revoked, and no other.
        Assert.Equal(CooperativeOffsets, harness.Store.Processed.Select(row => row.GetProperty("offset").GetInt64()));
        Assert.Equal(PartitionZero, Assert.Single(harness.Recorded.Resumes).Select(partition => partition.Partition.Value));
        // The rows are the callbacks' partitions, not the holdings.
        Assert.Equal([PartitionZeroOne, PartitionTwo], PartitionRows(harness, "assigned"));
        Assert.Equal([PartitionOne], PartitionRows(harness, "revoked"));
    }

    [Fact]
    public async Task Given_eager_strategy_When_assigned_adds_partition_2_Then_the_holding_is_replaced_by_2_and_the_buffered_messages_of_0_and_1_are_dropped()
    {
        using ConsumerTestHarness harness = Sequence(cooperative: false);
        Assert.Equal(0, await harness.RunAsync());
        // The holding is {0, 1}, then {2}, then {2}: a later eager assignment is the whole holding.
        Assert.Equal(EagerOffsets, harness.Store.Processed.Select(row => row.GetProperty("offset").GetInt64()));
        Assert.Empty(Assert.Single(harness.Recorded.Resumes));
        Assert.Equal([PartitionZeroOne, PartitionTwo], PartitionRows(harness, "assigned"));
        Assert.Equal([PartitionOne], PartitionRows(harness, "revoked"));
    }
}
