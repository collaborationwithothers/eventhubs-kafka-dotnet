using System.Text;
using System.Text.Json;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects ADR-022 Amendment 4, "Commit-statistics rows" (plan c09-commit-smoke 3A.6, test M6).
[Trait("Category", "Unit")]
public sealed class C09CommitStatisticsRowTests
{
    private const string Other = "\"sasl_ssl://ns.example:9093/0\":{\"name\":\"sasl_ssl://ns.example:9093/0\",\"throttle\":{\"max\":900,\"cnt\":3}}";
    private const string Coordinator = "\"GroupCoordinator\":{\"name\":\"GroupCoordinator\",\"req\":{\"OffsetCommit\":42},\"throttle\":{\"max\":120,\"cnt\":2}}";

    private static string Report(string brokers) => "{\"time\":1798459200,\"brokers\":{" + brokers + "}}";

    private static (long?, long?, long?, long?) Values(string raw)
    {
        byte[] line = ConsumerRecordCodec.CommitStatistics("pod-1", 3, raw, DateTimeOffset.UnixEpoch);
        Assert.DoesNotContain("ns.example", Encoding.UTF8.GetString(line), StringComparison.Ordinal);
        using JsonDocument document = JsonDocument.Parse(line);
        JsonElement row = document.RootElement;
        Assert.Equal(["schema_version", "kind", "instance_id", "row_sequence", "report_time", "offset_commit_requests", "throttle_max_ms",
            "throttle_count", "event_utc"], row.EnumerateObject().Select(property => property.Name));
        Assert.Equal("commit_statistics", row.GetProperty("kind").GetString());
        long? Read(string name) => row.GetProperty(name).ValueKind == JsonValueKind.Null ? null : row.GetProperty(name).GetInt64();
        return (Read("report_time"), Read("offset_commit_requests"), Read("throttle_max_ms"), Read("throttle_count"));
    }

    // The literal rows of plan c09-verifier-records section 6 (test T1), which C09ArtifactCodecTests reads.
    [Theory]
    [InlineData(true, """{"schema_version":1,"kind":"commit_statistics","instance_id":"subject","row_sequence":3,"report_time":1798459200,"offset_commit_requests":42,"throttle_max_ms":120,"throttle_count":2,"event_utc":"2026-12-28T12:00:00.7000000Z"}""")]
    [InlineData(false, """{"schema_version":1,"kind":"commit_statistics","instance_id":"subject","row_sequence":3,"report_time":null,"offset_commit_requests":null,"throttle_max_ms":null,"throttle_count":null,"event_utc":"2026-12-28T12:00:00.7000000Z"}""")]
    public void Given_a_report_or_other_text_When_recorded_Then_the_bytes_are_the_literal_line(bool report, string expected)
    {
        var time = new DateTimeOffset(2026, 12, 28, 12, 0, 0, 700, TimeSpan.Zero);

        byte[] line = ConsumerRecordCodec.CommitStatistics("subject", 3, report ? Report(Coordinator) : "not json", time);

        Assert.Equal(expected + "\n", Encoding.UTF8.GetString(line));
    }

    [Fact]
    public void Given_a_report_with_the_coordinator_When_recorded_Then_its_four_values_are_taken_from_that_entry() =>
        Assert.Equal((1798459200L, 42L, 120L, 2L), Values(Report(Other + "," + Coordinator)));

    [Fact]
    public void Given_no_coordinator_entry_When_recorded_Then_only_the_time_is_set() =>
        Assert.Equal((1798459200L, null, null, null), Values(Report(Other)));

    [Fact]
    public void Given_no_OffsetCommit_count_When_recorded_Then_only_that_value_is_null() =>
        Assert.Equal((1798459200L, null, 120L, 2L), Values(Report(Coordinator.Replace("\"OffsetCommit\":42", "", StringComparison.Ordinal))));

    [Theory]
    [InlineData("not json")]
    [InlineData("[]")]
    public void Given_text_that_is_not_a_report_When_recorded_Then_all_four_values_are_null(string raw) =>
        Assert.Equal((null, null, null, null), Values(raw));

    [Fact]
    public async Task Given_a_C09_member_When_statistics_arrive_before_and_after_Close_Then_only_the_earlier_ones_are_recorded()
    {
        using var harness = new ConsumerTestHarness
        {
            Plan = new ConsumerProcessingPlan { ConfigurationId = "C1", WindowMs = 1000, RecordsCommitStatistics = true }
        };
        harness.Options.ScenarioId = "C09";
        harness.Recorded.Polls.Enqueue(() => { harness.Handlers.StatisticsReported!(harness.Consumer, Report(Coordinator)); return null; });
        harness.Recorded.OnDispose = () => harness.Handlers.StatisticsReported!(harness.Consumer, Report(Coordinator));

        Assert.Equal(0, await harness.RunAsync());

        Assert.Single(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "commit_statistics");
    }
}
