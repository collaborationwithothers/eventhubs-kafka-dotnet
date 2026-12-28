using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Enrichment.ConsumerProcessing;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects plan c09-commit-smoke 3A.5 and 3A.6 (tests M3, M4 and M5): the commit mode, the explicit commit order and its row.
[Trait("Category", "Unit")]
public sealed class C09ExplicitCommitTests
{
    // The literal rows of plan c09-verifier-records section 6 (test T1). C09ArtifactCodecTests reads the same text, so writer and reader cannot drift apart.
    [Theory]
    [InlineData("returned", """{"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"returned","error_code":0,"error_reason":null,"submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[{"topic":"document-events","partition":16,"offset":42,"error_code":0}],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}""")]
    [InlineData("partition", """{"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"partition_exception","error_code":0,"error_reason":null,"submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[{"topic":"document-events","partition":16,"offset":42,"error_code":25}],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}""")]
    [InlineData("request", """{"schema_version":1,"kind":"commit","instance_id":"subject","row_sequence":2,"source":"explicit","outcome":"request_exception","error_code":16,"error_reason":"synthetic","submitted":{"topic":"document-events","partition":16,"offset":42},"offsets":[],"commit_started_utc":"2026-12-28T12:00:00.0000000Z","commit_ended_utc":"2026-12-28T12:00:00.7000000Z","event_utc":"2026-12-28T12:00:00.7000000Z"}""")]
    public void Given_each_outcome_When_the_explicit_commit_row_is_written_Then_its_bytes_are_the_literal_line(string outcome, string expected)
    {
        var submitted = new TopicPartitionOffset("document-events", new Partition(16), new Offset(42));
        KafkaException? failure = outcome switch
        {
            "partition" => new TopicPartitionOffsetException([new TopicPartitionOffsetError(submitted, new Error((ErrorCode)25))]),
            "request" => new KafkaException(new Error((ErrorCode)16, "synthetic")),
            _ => null
        };
        var started = new DateTimeOffset(2026, 12, 28, 12, 0, 0, TimeSpan.Zero);
        DateTimeOffset ended = started.AddMilliseconds(700);

        byte[] line = ConsumerRecordCodec.ExplicitCommit("subject", 2, submitted, failure, started, ended, ended);

        Assert.Equal(expected + "\n", System.Text.Encoding.UTF8.GetString(line));
    }

    private static ConsumerProcessingPlan Plan(string mode, string autoCommit = "false") => new()
    {
        ConfigurationId = "C1", WindowMs = 1000, CommitMode = mode, RecordsConsumerErrors = true,
        ConsumerSettings = mode == "explicit" || autoCommit == "false"
            ? new Dictionary<string, string> { ["enable.auto.commit"] = autoCommit }
            : new Dictionary<string, string>()
    };

    private static ConsumerTestHarness Harness(ConsumerProcessingPlan plan, params (long Offset, int Partition)[] messages)
    {
        var harness = new ConsumerTestHarness { Plan = plan };
        harness.Options.ScenarioId = "C09";
        foreach ((long offset, int partition) in messages)
            harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(offset, partition));
        return harness;
    }

    private static JsonElement[] Commits(ConsumerTestHarness harness) =>
        harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "commit").ToArray();

    [Fact]
    public async Task Given_explicit_mode_When_a_message_is_processed_Then_it_is_committed_and_recorded_before_the_next_consume()
    {
        using var harness = Harness(Plan("explicit"), (41, 16));
        harness.Recorded.OnCommit = _ => harness.Clock.Advance(700);

        Assert.Equal(0, await harness.RunAsync());

        int processed = harness.Calls.IndexOf("append:processed");
        Assert.Equal(["append:processed", "commit:41", "append:commit", "consume"], harness.Calls.Skip(processed).Take(4));
        Assert.Empty(harness.Recorded.StoredOffsets);
        JsonElement row = Assert.Single(Commits(harness));
        Assert.Equal(["schema_version", "kind", "instance_id", "row_sequence", "source", "outcome", "error_code", "error_reason",
            "submitted", "offsets", "commit_started_utc", "commit_ended_utc", "event_utc"], row.EnumerateObject().Select(property => property.Name));
        Assert.Equal(("explicit", "returned", 0), (row.GetProperty("source").GetString(), row.GetProperty("outcome").GetString(), row.GetProperty("error_code").GetInt32()));
        Assert.Equal(JsonValueKind.Null, row.GetProperty("error_reason").ValueKind);
        Assert.Equal(42, row.GetProperty("submitted").GetProperty("offset").GetInt64());
        Assert.Equal(16, row.GetProperty("submitted").GetProperty("partition").GetInt32());
        JsonElement offset = Assert.Single(row.GetProperty("offsets").EnumerateArray());
        Assert.Equal((42L, 0), (offset.GetProperty("offset").GetInt64(), offset.GetProperty("error_code").GetInt32()));
        Assert.Equal(TimeSpan.FromMilliseconds(700),
            row.GetProperty("commit_ended_utc").GetDateTimeOffset() - row.GetProperty("commit_started_utc").GetDateTimeOffset());
    }

    [Fact]
    public async Task Given_a_partition_error_When_the_commit_fails_Then_the_row_carries_it_and_the_next_message_is_processed()
    {
        using var harness = Harness(Plan("explicit"), (41, 0), (42, 0));
        harness.Recorded.OnCommit = message =>
        {
            if (message.Offset.Value != 41) return;
            throw new TopicPartitionOffsetException([new TopicPartitionOffsetError(message.TopicPartition, message.Offset + 1, new Error((ErrorCode)25))]);
        };

        Assert.Equal(0, await harness.RunAsync());

        JsonElement[] rows = Commits(harness);
        Assert.Equal(2, rows.Length);
        Assert.Equal(("partition_exception", 0), (rows[0].GetProperty("outcome").GetString(), rows[0].GetProperty("error_code").GetInt32()));
        Assert.Equal(25, Assert.Single(rows[0].GetProperty("offsets").EnumerateArray()).GetProperty("error_code").GetInt32());
        Assert.Equal("returned", rows[1].GetProperty("outcome").GetString());
        Assert.Equal(2, harness.Store.Processed.Count());
    }

    [Fact]
    public async Task Given_a_request_error_When_the_commit_fails_Then_the_row_has_no_offsets_and_the_member_goes_on()
    {
        using var harness = Harness(Plan("explicit"), (41, 0), (42, 0));
        harness.Recorded.OnCommit = message =>
        {
            if (message.Offset.Value == 41) throw new KafkaException(new Error((ErrorCode)16));
        };

        Assert.Equal(0, await harness.RunAsync());

        JsonElement[] rows = Commits(harness);
        Assert.Equal(("request_exception", 16), (rows[0].GetProperty("outcome").GetString(), rows[0].GetProperty("error_code").GetInt32()));
        Assert.Equal(JsonValueKind.String, rows[0].GetProperty("error_reason").ValueKind);
        Assert.Empty(rows[0].GetProperty("offsets").EnumerateArray());
        Assert.Equal(2, harness.Store.Processed.Count());
    }

    [Fact]
    public async Task Given_a_fatal_error_When_the_commit_fails_Then_the_row_is_written_before_the_member_ends()
    {
        using var harness = Harness(Plan("explicit"), (41, 0), (42, 0));
        harness.Recorded.OnCommit = _ => throw new KafkaException(new Error(ErrorCode.Local_Fatal, "synthetic", isFatal: true));

        Assert.Equal(1, await harness.RunAsync());

        Assert.Equal("request_exception", Assert.Single(Commits(harness)).GetProperty("outcome").GetString());
        Assert.Single(harness.Store.Processed);
        Assert.Contains("reason=consumer_fatal_error", harness.Error.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task Given_automatic_mode_When_a_message_is_processed_Then_the_offset_is_stored_and_never_committed()
    {
        using var harness = Harness(Plan("auto", "true") with { ConsumerSettings = new Dictionary<string, string>() }, (41, 0));

        Assert.Equal(0, await harness.RunAsync());

        Assert.Equal([42L], harness.Recorded.StoredOffsets);
        Assert.Equal(0, harness.Recorded.CommitCalls);
        Assert.Empty(Commits(harness));
    }

    [Theory]
    [InlineData("explicit", false)]
    [InlineData("auto", true)]
    public async Task Given_a_mode_that_disagrees_with_the_setting_When_starting_Then_no_consumer_is_built(string mode, bool setOff)
    {
        using var harness = Harness(Plan(mode) with
        {
            ConsumerSettings = setOff ? new Dictionary<string, string> { ["enable.auto.commit"] = "false" } : new Dictionary<string, string>()
        });

        Assert.Equal(1, await harness.RunAsync());

        Assert.Equal(0, harness.ConsumerFactories);
        Assert.Contains("reason=consumer_plan_invalid", harness.Error.ToString(), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_the_packaged_C1_plan_When_applied_Then_both_members_commit_explicitly_without_auto_commit(string role)
    {
        ConsumerProcessingOptions identity = ConsumerTestHarness.ValidOptions();
        identity.ScenarioId = "C09";
        identity.Role = role;
        identity.JobName = identity.JobName.Replace("subject", role, StringComparison.Ordinal);
        identity.PodName = identity.JobName + "-abcde";
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(identity), Root());

        ConsumerProcessingPlan plan = Assert.IsType<ConsumerProcessingPlan>(source.GetPlan("C09", "C1"));
        using var harness = new ConsumerTestHarness();
        ConsumerConfig configuration = harness.CreateBaseline();
        identity.Validate();
        plan.ApplyAndValidate(identity, configuration);

        Assert.Equal(("explicit", 480000, "feature"), (plan.CommitMode, plan.WindowMs, plan.DebugContexts));
        Assert.True(plan.RecordsCommitStatistics);
        Assert.True(plan.RecordsConsumerErrors);
        Assert.False(configuration.EnableAutoCommit);
        Assert.Equal("feature", configuration.Debug);
    }

    // The registration marker is the evidence of each member's effective settings (ADR-022, "Registration").
    [Fact]
    public async Task Given_the_packaged_C1_witness_When_it_runs_Then_its_marker_shows_auto_commit_off()
    {
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "C09";
        harness.Options.Role = "witness";
        harness.Options.JobName = harness.Options.JobName.Replace("subject", "witness", StringComparison.Ordinal);
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(harness.Options), Root());
        // The window is cut to one second so that the run ends on the test clock.
        harness.Plan = Assert.IsType<ConsumerProcessingPlan>(source.GetPlan("C09", "C1")) with { WindowMs = 1000 };

        Assert.Equal(0, await harness.RunAsync());

        JsonElement settings = harness.Store.Registration!.Value.GetProperty("effective_settings");
        Assert.Equal("false", settings.GetProperty("enable.auto.commit").GetString());
        Assert.Equal("feature", settings.GetProperty("debug").GetString());
    }

    private static string Root()
    {
        DirectoryInfo? directory = new(AppContext.BaseDirectory);
        while (directory is not null)
        {
            if (File.Exists(Path.Combine(directory.FullName, "scenarios", "C09", "scenario.yaml"))) return directory.FullName;
            directory = directory.Parent;
        }
        throw new DirectoryNotFoundException("repository_root_not_found");
    }
}
