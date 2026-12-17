#pragma warning disable CA1707
using System.Text;
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Plan k02-run of issue 922, 6.1 tests M3 to M5: K02's statistics rows (3A.3).
public sealed class K02StatisticsRowTests
{
    private static readonly string[] StatisticsRowFields = ["schema_version", "kind", "instance_id", "row_sequence", "cgrp_state", "cgrp_join_state", "cgrp_stateage_ms",
        "cgrp_rebalance_cnt", "cgrp_rebalance_age_ms", "cgrp_rebalance_reason", "cgrp_assignment_size", "event_utc"];

    private const string FullStatistics = "{\"cgrp\": {\"state\": \"up\", \"stateage\": 1200, \"join_state\": \"steady\", \"rebalance_cnt\": 2, \"rebalance_age\": 900, \"rebalance_reason\": \"group is rebalancing\", \"assignment_size\": 16}}";

    [Fact]
    public async Task Given_three_callbacks_between_messages_and_one_after_close_When_a_K02_member_runs_Then_three_rows_are_written_with_dense_sequences()
    {
        using var harness = K02Harness(3500);
        void Raise(string text) => harness.Handlers.StatisticsReported!(harness.Consumer, text);
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(1));
        harness.Recorded.Polls.Enqueue(() => { Raise(FullStatistics); Raise("{}"); Raise("{}"); return ConsumerTestHarness.Message(2); });
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) }));
        List<JsonElement> statistics = harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "statistics").ToList();
        Assert.Equal(3, statistics.Count);
        int before = harness.Store.Rows.Count;
        // A callback after Close has returned appends nothing.
        harness.Handlers.StatisticsReported!(harness.Consumer, FullStatistics);
        Assert.Equal(before, harness.Store.Rows.Count);
        Assert.Equal(Enumerable.Range(0, harness.Store.Rows.Count).Select(index => (long)index), harness.Store.Rows.Select(row => row.GetProperty("row_sequence").GetInt64()));
        JsonElement first = statistics[0];
        Assert.Equal(StatisticsRowFields, first.EnumerateObject().Select(property => property.Name));
        Assert.Equal("up", first.GetProperty("cgrp_state").GetString());
        Assert.Equal("steady", first.GetProperty("cgrp_join_state").GetString());
        Assert.Equal(1200, first.GetProperty("cgrp_stateage_ms").GetInt64());
        Assert.Equal(2, first.GetProperty("cgrp_rebalance_cnt").GetInt64());
        Assert.Equal(900, first.GetProperty("cgrp_rebalance_age_ms").GetInt64());
        Assert.Equal("group is rebalancing", first.GetProperty("cgrp_rebalance_reason").GetString());
        Assert.Equal(16, first.GetProperty("cgrp_assignment_size").GetInt64());
        Assert.Equal(harness.Options.PodName, first.GetProperty("instance_id").GetString());
        Assert.Equal(JsonValueKind.Null, statistics[1].GetProperty("cgrp_state").ValueKind);
    }

    [Fact]
    public async Task Given_a_callback_after_Close_has_returned_but_before_the_record_closes_When_a_K02_member_runs_Then_no_row_is_written_for_it()
    {
        using var harness = K02Harness(1000);
        var cgroup = new CallbackAfterCloseCgroup(harness, () => harness.Handlers.StatisticsReported!(harness.Consumer, FullStatistics));
        Assert.Equal(0, await K02Run.RunAsync(harness, cgroup, new FakeRuntime()));
        Assert.True(cgroup.Raised);
        Assert.DoesNotContain(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "statistics");
    }

    [Fact]
    public async Task Given_a_callback_during_Close_When_a_K02_member_runs_Then_its_row_is_written_before_the_closing_resource_row()
    {
        using var harness = K02Harness(1000);
        harness.Recorded.OnClose = () => harness.Handlers.StatisticsReported!(harness.Consumer, FullStatistics);
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), new FakeRuntime()));
        Assert.Equal(1, harness.Store.Rows.Count(row => row.GetProperty("kind").GetString() == "statistics"));
        Assert.True(harness.Calls.IndexOf("append:statistics") < harness.Calls.LastIndexOf("append:resource"));
    }

    [Fact]
    public async Task Given_a_failing_statistics_append_When_a_K02_member_runs_Then_the_failure_does_not_reach_the_consume_loop_and_the_member_ends_non_zero()
    {
        using var harness = K02Harness(3500);
        harness.Store.FailAppend = row => row.GetProperty("kind").GetString() == "statistics";
        harness.Recorded.Polls.Enqueue(() => { harness.Handlers.StatisticsReported!(harness.Consumer, FullStatistics); return ConsumerTestHarness.Message(1); });
        Assert.Equal(1, await K02Run.RunAsync(harness, new FakeCgroup(), new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) }));
        Assert.Contains("consumer_record_append_failed", harness.Error.ToString(), StringComparison.Ordinal);
        Assert.Null(harness.Store.Completion);
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("[1]")]
    [InlineData("not json")]
    [InlineData("")]
    [InlineData("{\"cgrp\": 5}")]
    [InlineData("{\"cgrp\": []}")]
    public void Given_text_without_a_usable_cgrp_object_When_a_row_is_built_Then_the_seven_fields_are_null(string raw)
    {
        JsonElement row = Row(raw);
        Assert.Equal(StatisticsRowFields, row.EnumerateObject().Select(property => property.Name));
        foreach (string name in StatisticsRowFields.Skip(4).Take(7)) Assert.Equal(JsonValueKind.Null, row.GetProperty(name).ValueKind);
    }

    [Fact]
    public void Given_fields_of_another_type_When_a_row_is_built_Then_only_those_fields_are_null()
    {
        JsonElement row = Row("{\"cgrp\": {\"rebalance_cnt\": \"2\", \"state\": 5, \"stateage\": 1.5, \"assignment_size\": 9223372036854775808, \"join_state\": \"wait\", \"rebalance_age\": 7}}");
        Assert.Equal(JsonValueKind.Null, row.GetProperty("cgrp_rebalance_cnt").ValueKind);
        Assert.Equal(JsonValueKind.Null, row.GetProperty("cgrp_state").ValueKind);
        Assert.Equal(JsonValueKind.Null, row.GetProperty("cgrp_stateage_ms").ValueKind);
        Assert.Equal(JsonValueKind.Null, row.GetProperty("cgrp_assignment_size").ValueKind);
        Assert.Equal(JsonValueKind.Null, row.GetProperty("cgrp_rebalance_reason").ValueKind);
        Assert.Equal("wait", row.GetProperty("cgrp_join_state").GetString());
        Assert.Equal(7, row.GetProperty("cgrp_rebalance_age_ms").GetInt64());
    }

    [Fact]
    public void Given_a_rebalance_reason_of_300_characters_When_a_row_is_built_Then_it_keeps_the_first_256()
    {
        string reason = new string('a', 128) + new string('b', 128) + new string('c', 44);
        JsonElement row = Row("{\"cgrp\": {\"rebalance_reason\": \"" + reason + "\"}}");
        Assert.Equal(reason[..256], row.GetProperty("cgrp_rebalance_reason").GetString());
        JsonElement exact = Row("{\"cgrp\": {\"rebalance_reason\": \"" + reason[..256] + "\"}}");
        Assert.Equal(reason[..256], exact.GetProperty("cgrp_rebalance_reason").GetString());
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Given_a_plan_with_or_without_a_resource_interval_When_the_handlers_are_set_Then_the_native_capture_receives_every_text_and_only_K02_has_a_row_callback(bool k02)
    {
        var received = new List<string>();
        var rows = new List<string>();
        var handlers = new ConsumerProcessingHandlers((_, _) => { }, (_, _) => { }, (_, _) => { }, (_, _) => { },
            StatisticsReported: k02 ? (_, raw) => rows.Add(raw) : null);
        var builder = new StatisticsBuilder(new ConsumerConfig());
        ConsumerProcessingBuilderConfiguration.SetHandlers(builder, handlers, (_, raw) => received.Add(raw));
        builder.Raise("one");
        builder.Raise("two");
        Assert.Equal(["one", "two"], received);
        Assert.Equal(k02 ? ["one", "two"] : [], rows);
    }

    [Fact]
    public async Task Given_a_plan_without_a_resource_interval_When_a_member_runs_Then_no_statistics_callback_is_set_and_no_row_is_written()
    {
        using var harness = K02Harness(1000);
        harness.Plan = harness.Plan with { ResourceIntervalMs = null };
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), new FakeRuntime()));
        Assert.Null(harness.Handlers.StatisticsReported);
        Assert.DoesNotContain(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "statistics");
    }

    [Fact]
    public void Given_a_lone_surrogate_escape_in_a_string_field_When_a_row_is_built_Then_that_field_is_null_and_nothing_throws()
    {
        JsonElement row = Row("{\"cgrp\": {\"state\": \"\\ud800\", \"join_state\": \"steady\"}}");
        Assert.Equal(JsonValueKind.Null, row.GetProperty("cgrp_state").ValueKind);
        Assert.Equal("steady", row.GetProperty("cgrp_join_state").GetString());
    }

    private static JsonElement Row(string raw)
    {
        byte[] line = ConsumerRecordCodec.Statistics("member-1", 7, raw, DateTimeOffset.Parse("2026-12-17T00:00:00Z", System.Globalization.CultureInfo.InvariantCulture));
        Assert.Equal((byte)'\n', line[^1]);
        using JsonDocument document = JsonDocument.Parse(Encoding.UTF8.GetString(line));
        return document.RootElement.Clone();
    }

    private static ConsumerTestHarness K02Harness(int windowMs)
    {
        var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K02";
        harness.Options.Phase = "C0";
        harness.Options.JobName = "run1-c0-r2-consumer-subject";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = windowMs, ProcessingDelayMs = 200, CpuBound = true, RecordsConsumerErrors = true, ResourceIntervalMs = 1000 };
        return harness;
    }

    // Raises a statistics callback from the closing resource row's read, which happens after Close has returned and before the record closes.
    private sealed class CallbackAfterCloseCgroup(ConsumerTestHarness harness, Action raise) : ICgroupReader
    {
        private readonly FakeCgroup inner = new();
        internal bool Raised { get; private set; }
        public CgroupLimits ReadLimits() => inner.ReadLimits();
        public CgroupCpuStat ReadCpuStat()
        {
            if (!Raised && harness.Calls.Contains("close-returned")) { Raised = true; raise(); }
            return inner.ReadCpuStat();
        }
    }

    // Exposes the statistics handler that Confluent.Kafka keeps on the builder, so a test can raise a callback without a broker.
    private sealed class StatisticsBuilder(ConsumerConfig configuration) : ConsumerBuilder<byte[], byte[]>(configuration)
    {
        internal void Raise(string raw) => StatisticsHandler(null!, raw);
    }
}
