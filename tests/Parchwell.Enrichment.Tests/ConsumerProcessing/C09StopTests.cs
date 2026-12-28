using System.Globalization;
using System.Text.Json;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects plan c09-run 3A.3 (test M3): the order of a stopped C09 subject's commits, stop row, Close and receipt, with the packaged plan.
[Trait("Category", "Unit")]
public sealed class C09StopTests
{
    // A statistics report without a brokers object: the row is written with null values, which is all these tests need.
    private const string Report = "{\"time\":1798459200}";

    [Fact]
    public async Task Given_a_C1_subject_processing_a_message_When_it_is_stopped_Then_it_commits_that_message_before_the_stop_row_and_Close()
    {
        using ConsumerTestHarness harness = Subject("C1");
        harness.Recorded.OnCommit = _ => harness.Clock.Advance(700);
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(41));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(42));
        Func<DateTimeOffset?> stoppedAt = StopDuringTheDelay(harness);

        Assert.Equal(0, await harness.RunAsync());

        Assert.Equal(["append:processed", "commit:41", "append:commit", "append:stop_observed", "close", "close-returned", "dispose", "stop-receipt"],
            harness.Calls.SkipWhile(call => call != "append:processed"));
        JsonElement commit = Assert.Single(harness.Store.Rows, row => Kind(row) == "commit");
        Assert.Equal("explicit", commit.GetProperty("source").GetString());
        Assert.Equal(42, commit.GetProperty("submitted").GetProperty("offset").GetInt64());
        AssertStopAndReceipt(harness, stoppedAt());
        Assert.Equal(1, harness.Recorded.CommitCalls);
        Assert.Empty(harness.Recorded.StoredOffsets);
    }

    [Fact]
    public async Task Given_a_C0_subject_processing_a_message_When_it_is_stopped_Then_it_stores_the_offset_and_Close_commits_after_the_stop_row()
    {
        using ConsumerTestHarness harness = Subject("C0");
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(41));
        harness.Recorded.OnClose = () => harness.Handlers.OffsetsCommitted(harness.Consumer, ConsumerProcessingWorkerTests.CommitResult());
        Func<DateTimeOffset?> stoppedAt = StopDuringTheDelay(harness);

        Assert.Equal(0, await harness.RunAsync());

        Assert.Equal(["append:processed", "store:41", "append:stop_observed", "close", "append:commit", "close-returned", "dispose", "stop-receipt"],
            harness.Calls.SkipWhile(call => call != "append:processed"));
        Assert.Equal("callback", Assert.Single(harness.Store.Rows, row => Kind(row) == "commit").GetProperty("source").GetString());
        AssertStopAndReceipt(harness, stoppedAt());
        Assert.Equal(0, harness.Recorded.CommitCalls);
    }

    [Fact]
    public async Task Given_a_C1_subject_between_messages_When_it_is_stopped_Then_it_makes_no_further_Commit()
    {
        using ConsumerTestHarness harness = Subject("C1");
        harness.Recorded.OnCommit = _ => { };
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(41));
        harness.Clock.ExpectProcessingTimers(2); // Watchdog is timer 1; the inline delay is timer 2.
        harness.Recorded.Polls.Enqueue(() => { harness.StopSource.Cancel(); return null; });

        Assert.Equal(0, await harness.RunAsync());

        Assert.Equal(1, harness.Recorded.CommitCalls);
        Assert.Equal(["append:stop_observed", "close", "close-returned", "dispose", "stop-receipt"],
            harness.Calls.SkipWhile(call => call != "append:stop_observed"));
    }

    [Fact]
    public async Task Given_a_stopped_subject_When_statistics_arrive_during_and_after_Close_Then_only_the_first_report_is_recorded()
    {
        using ConsumerTestHarness harness = Subject("C1");
        harness.Recorded.Polls.Enqueue(() => { harness.StopSource.Cancel(); return null; });
        harness.Recorded.OnClose = () => harness.Handlers.StatisticsReported!(harness.Consumer, Report);
        harness.Recorded.OnDispose = () => harness.Handlers.StatisticsReported!(harness.Consumer, Report);

        Assert.Equal(0, await harness.RunAsync());

        Assert.Single(harness.Store.Rows, row => Kind(row) == "commit_statistics");
        Assert.True(harness.Calls.IndexOf("append:commit_statistics") < harness.Calls.IndexOf("close-returned"));
    }

    // Stops 50 ms into the profile's 100 ms processing delay and returns when the stop was requested.
    private static Func<DateTimeOffset?> StopDuringTheDelay(ConsumerTestHarness harness)
    {
        DateTimeOffset? stoppedAt = null;
        harness.Clock.ExpectProcessingTimers(2); // Watchdog is timer 1; the inline delay is timer 2.
        harness.DuringTimerWait = () =>
        {
            if (stoppedAt is null && harness.Clock.NextTimer is { } due && due - harness.Clock.GetTimestamp() == 100)
            {
                harness.Clock.Advance(50);
                stoppedAt = harness.Clock.GetUtcNow();
                harness.StopSource.Cancel();
            }
        };
        return () => stoppedAt;
    }

    private static void AssertStopAndReceipt(ConsumerTestHarness harness, DateTimeOffset? stoppedAt)
    {
        Assert.NotNull(stoppedAt);
        JsonElement stop = Assert.Single(harness.Store.Rows, row => Kind(row) == "stop_observed");
        Assert.Equal(stoppedAt, DateTimeOffset.Parse(stop.GetProperty("event_utc").GetString()!, CultureInfo.InvariantCulture));
        JsonElement receipt = harness.Store.StopReceipt!.Value;
        Assert.Equal(("close", "ok"), (receipt.GetProperty("shutdown_mode").GetString(), receipt.GetProperty("shutdown_outcome").GetString()));
    }

    private static ConsumerTestHarness Subject(string configuration)
    {
        var harness = new ConsumerTestHarness();
        ConsumerProcessingOptions identity = harness.Options;
        identity.ScenarioId = "C09";
        identity.Phase = configuration;
        identity.JobName = identity.JobName.Replace("-c1-", "-" + configuration.ToLowerInvariant() + "-", StringComparison.Ordinal);
        identity.PodName = identity.JobName + "-abcde";
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(identity), Root());
        harness.Plan = Assert.IsType<ConsumerProcessingPlan>(source.GetPlan("C09", configuration));
        return harness;
    }

    private static string? Kind(JsonElement row) => row.GetProperty("kind").GetString();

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
