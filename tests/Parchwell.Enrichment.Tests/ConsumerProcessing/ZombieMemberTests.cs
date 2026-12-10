#pragma warning disable CA1707
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects ADR-022 Amendment 2, "Zombie": a C14 C0 zombie consumes and records each message, stores its offset and processes nothing.
public sealed class ZombieMemberTests
{
    private static ConsumerTestHarness Harness()
    {
        var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "C14";
        harness.Options.Phase = "C0";
        harness.Options.Role = "zombie";
        harness.Options.JobName = "run1-c0-r2-consumer-zombie";
        harness.Options.PodName = "run1-c0-r2-consumer-zombie-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = 1000, RecordsConsumerErrors = true, Zombie = true, ProcessingDelayMs = 200 };
        return harness;
    }

    [Fact]
    public async Task Given_three_messages_When_zombie_runs_Then_three_zombie_rows_three_stores_and_no_processing()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(10, 3));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(11, 3));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(4, 7));
        Assert.Equal(0, await harness.RunAsync());
        JsonElement[] rows = harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "zombie_consumed").ToArray();
        Assert.Equal([(3, 10L), (3, 11L), (7, 4L)], rows.Select(row => (row.GetProperty("partition").GetInt32(), row.GetProperty("offset").GetInt64())));
        Assert.All(rows, row => Assert.Equal(
            ["schema_version", "kind", "instance_id", "row_sequence", "partition", "offset", "event_utc"],
            row.EnumerateObject().Select(property => property.Name)));
        Assert.Equal(harness.Store.Rows.Select((_, index) => (long)index), harness.Store.Rows.Select(row => row.GetProperty("row_sequence").GetInt64()));
        Assert.Equal([11L, 12L, 5L], harness.Recorded.StoredOffsets);
        Assert.Empty(harness.Store.Processed);
        Assert.DoesNotContain("processing_started_utc", string.Join(',', harness.Store.Rows.Select(row => row.GetRawText())), StringComparison.Ordinal);
        JsonElement completion = harness.Store.Completion!.Value;
        Assert.Equal(0, completion.GetProperty("messages_processed").GetInt64());
        Assert.Equal("zombie", completion.GetProperty("role").GetString());
        Assert.Equal(harness.Store.Rows.Count, completion.GetProperty("rows").GetInt64());
        // No processing delay is taken: the fake clock moves only inside Consume, 100 ms per poll, so every gap between polls is exactly that.
        Assert.All(harness.Recorded.PollTimes.Zip(harness.Recorded.PollTimes.Skip(1), (first, second) => harness.Clock.GetElapsedTime(first, second)),
            gap => Assert.Equal(TimeSpan.FromMilliseconds(100), gap));
    }

    [Fact]
    public async Task Given_a_non_fatal_consume_error_When_zombie_runs_Then_one_error_row_and_it_goes_on()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => throw new ConsumeException(new ConsumeResult<byte[], byte[]>(), new Error(ErrorCode.Local_Transport, "synthetic transport", false)));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(1, 0));
        Assert.Equal(0, await harness.RunAsync());
        JsonElement error = Assert.Single(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "consumer_error");
        Assert.Equal(-195, error.GetProperty("error_code").GetInt32());
        Assert.Single(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "zombie_consumed");
        Assert.NotNull(harness.Store.Completion);
        Assert.Null(harness.Store.FencedReceipt);
    }

    [Fact]
    public async Task Given_a_fatal_consume_error_When_zombie_runs_Then_todays_failure_path_runs()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => throw new ConsumeException(new ConsumeResult<byte[], byte[]>(), new Error(ErrorCode.FencedInstanceId, "synthetic fenced", true)));
        Assert.Equal(1, await harness.RunAsync());
        Assert.StartsWith("consumer_processing_failed reason=consumer_fatal_error ", harness.Error.ToString(), StringComparison.Ordinal);
        Assert.Null(harness.Store.Completion);
        Assert.Null(harness.Store.FencedReceipt);
    }

    [Theory]
    [InlineData(false, true, false, true)]
    [InlineData(true, false, false, true)]
    [InlineData(true, true, true, true)]
    [InlineData(true, true, false, false)]
    public void Given_zombie_plan_and_role_When_validated_Then_they_must_agree(bool zombie, bool zombieRole, bool instanceId, bool rejected)
    {
        var plan = new ConsumerProcessingPlan
        {
            ConfigurationId = "C0", WindowMs = 1000, Zombie = zombie, RecordsConsumerErrors = true, GroupInstanceId = instanceId ? "c14-witness" : null
        };
        ConsumerProcessingOptions options = ConsumerTestHarness.ValidOptions();
        options.Phase = "C0";
        options.Role = zombieRole ? "zombie" : "witness";
        var configuration = new ConsumerConfig();
        if (rejected) Assert.Equal("consumer_plan_invalid", Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(options, configuration)).Message);
        else plan.ApplyAndValidate(options, configuration);
    }
}
