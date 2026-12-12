#pragma warning disable CA1707
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects ADR-022 Amendment 2, "Fenced ending": a C14 C1 subject that receives a fatal error records it, disposes its consumer without Close and writes a fenced receipt.
public sealed class FencedEndingTests
{
    private static ConsumerTestHarness Harness(string scenario = "C14", string role = "subject", bool fenced = true)
    {
        var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = scenario;
        harness.Options.Role = role;
        harness.Options.JobName = $"run1-c1-r2-consumer-{role}";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C1", WindowMs = 1000, RecordsConsumerErrors = true, FencedEnding = fenced };
        return harness;
    }

    private static readonly Error Fatal = new(ErrorCode.FencedInstanceId, "synthetic fenced", true);

    private static JsonElement[] ErrorRows(ConsumerTestHarness harness) =>
        harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "consumer_error").ToArray();

    [Fact]
    public async Task Given_a_fatal_consume_exception_after_two_messages_When_subject_runs_Then_it_ends_fenced()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(0));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(1));
        harness.Recorded.Polls.Enqueue(() => throw new ConsumeException(new ConsumeResult<byte[], byte[]>(), Fatal));
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(2));
        Assert.Equal(0, await harness.RunAsync());
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.Equal(("consume", 82, true), (row.GetProperty("source").GetString(), row.GetProperty("error_code").GetInt32(), row.GetProperty("is_fatal").GetBoolean()));
        Assert.Equal(0, harness.Recorded.CloseCalls);
        Assert.Equal(1, harness.Calls.Count(call => call == "dispose"));
        JsonElement receipt = harness.Store.FencedReceipt!.Value;
        Assert.Equal("consumer_fenced_receipt", receipt.GetProperty("kind").GetString());
        Assert.Equal(82, receipt.GetProperty("error_code").GetInt32());
        Assert.Equal("synthetic fenced", receipt.GetProperty("error_reason").GetString());
        Assert.Equal(row.GetProperty("event_utc").GetString(), receipt.GetProperty("fatal_utc").GetString());
        Assert.Equal(2, receipt.GetProperty("messages_processed").GetInt64());
        Assert.Equal(harness.Store.Rows.Count, receipt.GetProperty("rows").GetInt64());
        Assert.False(receipt.TryGetProperty("closed_utc", out _));
        Assert.Null(harness.Store.Completion);
        Assert.Equal("fenced-receipt", harness.Calls[^1]);
        Assert.Empty(harness.Error.ToString());
        // The message queued after the fatal error is never polled.
        Assert.Single(harness.Recorded.Polls);
    }

    [Fact]
    public async Task Given_the_error_handler_reports_a_fatal_error_while_consume_returns_a_message_When_subject_runs_Then_that_message_is_not_processed()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => { harness.RaiseError(Fatal); return ConsumerTestHarness.Message(5); });
        Assert.Equal(0, await harness.RunAsync());
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.Equal("error_handler", row.GetProperty("source").GetString());
        Assert.Empty(harness.Store.Processed);
        Assert.Equal(0, harness.Recorded.CloseCalls);
        JsonElement receipt = harness.Store.FencedReceipt!.Value;
        Assert.Equal(row.GetProperty("event_utc").GetString(), receipt.GetProperty("fatal_utc").GetString());
        Assert.Equal(0, receipt.GetProperty("messages_processed").GetInt64());
    }

    [Fact]
    public async Task Given_two_fatal_rows_When_subject_runs_Then_the_receipt_names_the_first()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() =>
        {
            harness.RaiseError(new Error(ErrorCode.FencedInstanceId, "first", true));
            harness.Clock.Advance(50);
            throw new ConsumeException(new ConsumeResult<byte[], byte[]>(), new Error(ErrorCode.Local_Fatal, "second", true));
        });
        Assert.Equal(0, await harness.RunAsync());
        Assert.Equal(["error_handler", "consume"], ErrorRows(harness).Select(row => row.GetProperty("source").GetString()));
        JsonElement receipt = harness.Store.FencedReceipt!.Value;
        Assert.Equal(82, receipt.GetProperty("error_code").GetInt32());
        Assert.Equal("first", receipt.GetProperty("error_reason").GetString());
        Assert.Equal(ErrorRows(harness)[0].GetProperty("event_utc").GetString(), receipt.GetProperty("fatal_utc").GetString());
    }

    [Fact]
    public async Task Given_the_receipt_upload_fails_When_subject_is_fenced_Then_it_fails_with_the_receipt_reason()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Store.FailFencedReceipt = true;
        harness.Recorded.Polls.Enqueue(() => throw new ConsumeException(new ConsumeResult<byte[], byte[]>(), Fatal));
        Assert.Equal(1, await harness.RunAsync());
        Assert.StartsWith("consumer_processing_failed reason=consumer_fenced_receipt_failed ", harness.Error.ToString(), StringComparison.Ordinal);
        Assert.Null(harness.Store.Completion);
        Assert.Null(harness.Store.FencedReceipt);
    }

    [Theory]
    [InlineData("C14", "witness")]
    [InlineData("C07", "subject")]
    public async Task Given_a_member_without_the_fenced_ending_When_fatal_error_Then_todays_path_runs(string scenario, string role)
    {
        using ConsumerTestHarness harness = Harness(scenario, role, fenced: false);
        harness.Recorded.Polls.Enqueue(() => throw new ConsumeException(new ConsumeResult<byte[], byte[]>(), Fatal));
        Assert.Equal(1, await harness.RunAsync());
        Assert.Single(ErrorRows(harness));
        Assert.StartsWith("consumer_processing_failed reason=consumer_fatal_error ", harness.Error.ToString(), StringComparison.Ordinal);
        Assert.Equal(1, harness.Recorded.CloseCalls);
        Assert.Null(harness.Store.Completion);
        Assert.Null(harness.Store.FencedReceipt);
    }

    [Fact]
    public async Task Given_a_fenced_ending_plan_on_a_witness_When_validated_Then_it_is_rejected()
    {
        using ConsumerTestHarness harness = Harness("C14", "witness", fenced: true);
        Assert.Equal(1, await harness.RunAsync());
        Assert.StartsWith("consumer_processing_failed reason=consumer_plan_invalid ", harness.Error.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task Given_a_fatal_error_handler_event_during_close_When_subject_runs_Then_it_writes_a_fenced_receipt_instead_of_completion()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(0));
        harness.Recorded.OnClose = () => harness.RaiseError(Fatal);
        Assert.Equal(0, await harness.RunAsync());
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.Equal(("error_handler", 82, true), (row.GetProperty("source").GetString(), row.GetProperty("error_code").GetInt32(), row.GetProperty("is_fatal").GetBoolean()));
        JsonElement receipt = harness.Store.FencedReceipt!.Value;
        Assert.Equal("consumer_fenced_receipt", receipt.GetProperty("kind").GetString());
        Assert.Equal(82, receipt.GetProperty("error_code").GetInt32());
        Assert.Equal("synthetic fenced", receipt.GetProperty("error_reason").GetString());
        Assert.Equal(row.GetProperty("event_utc").GetString(), receipt.GetProperty("fatal_utc").GetString());
        Assert.Equal(1, receipt.GetProperty("messages_processed").GetInt64());
        Assert.Equal(harness.Store.Rows.Count, receipt.GetProperty("rows").GetInt64());
        Assert.False(receipt.TryGetProperty("closed_utc", out _));
        Assert.Null(harness.Store.Completion);
        Assert.Equal("fenced-receipt", harness.Calls[^1]);
    }

    [Fact]
    public async Task Given_a_fatal_error_handler_event_and_fatal_close_exception_When_subject_runs_Then_it_disposes_and_writes_a_fenced_receipt()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(0));
        harness.Recorded.OnClose = () => { harness.RaiseError(Fatal); throw new KafkaException(Fatal); };
        Assert.Equal(0, await harness.RunAsync());
        Assert.Equal(1, harness.Calls.Count(call => call == "dispose"));
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.Equal(("error_handler", 82, true), (row.GetProperty("source").GetString(), row.GetProperty("error_code").GetInt32(), row.GetProperty("is_fatal").GetBoolean()));
        JsonElement receipt = harness.Store.FencedReceipt!.Value;
        Assert.Equal(82, receipt.GetProperty("error_code").GetInt32());
        Assert.Equal("synthetic fenced", receipt.GetProperty("error_reason").GetString());
        Assert.Equal(row.GetProperty("event_utc").GetString(), receipt.GetProperty("fatal_utc").GetString());
        Assert.Equal(1, receipt.GetProperty("messages_processed").GetInt64());
        Assert.Equal(harness.Store.Rows.Count, receipt.GetProperty("rows").GetInt64());
        Assert.False(receipt.TryGetProperty("closed_utc", out _));
        Assert.Null(harness.Store.Completion);
        Assert.Empty(harness.Error.ToString());
    }

    [Fact]
    public async Task Given_a_fatal_error_observed_after_last_poll_before_finally_When_subject_runs_Then_it_disposes_without_close_and_writes_fenced_receipt()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(0));
        harness.Recorded.OnStore = _ => { harness.RaiseError(Fatal); harness.Clock.Advance(900); };
        Assert.Equal(0, await harness.RunAsync());
        Assert.Equal(0, harness.Recorded.CloseCalls);
        Assert.Equal(1, harness.Calls.Count(call => call == "dispose"));
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.Equal(("error_handler", 82, true), (row.GetProperty("source").GetString(), row.GetProperty("error_code").GetInt32(), row.GetProperty("is_fatal").GetBoolean()));
        JsonElement receipt = harness.Store.FencedReceipt!.Value;
        Assert.Equal(82, receipt.GetProperty("error_code").GetInt32());
        Assert.Equal(row.GetProperty("event_utc").GetString(), receipt.GetProperty("fatal_utc").GetString());
        Assert.Equal(1, receipt.GetProperty("messages_processed").GetInt64());
        Assert.Equal(harness.Store.Rows.Count, receipt.GetProperty("rows").GetInt64());
        Assert.False(receipt.TryGetProperty("closed_utc", out _));
        Assert.Null(harness.Store.Completion);
    }

    [Fact]
    public async Task Given_a_non_fatal_error_during_close_When_fenced_subject_runs_Then_it_writes_completion_receipt()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Recorded.OnClose = () => harness.RaiseError(new Error(ErrorCode.Local_Transport, "transient", false));
        Assert.Equal(0, await harness.RunAsync());
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.False(row.GetProperty("is_fatal").GetBoolean());
        Assert.NotNull(harness.Store.Completion);
        Assert.Null(harness.Store.FencedReceipt);
    }

    [Fact]
    public async Task Given_an_append_failure_on_fatal_error_during_close_When_fenced_subject_runs_Then_it_fails_without_receipt()
    {
        using ConsumerTestHarness harness = Harness();
        harness.Store.FailAppend = row => row.GetProperty("kind").GetString() == "consumer_error";
        harness.Recorded.OnClose = () => harness.RaiseError(Fatal);
        Assert.Equal(1, await harness.RunAsync());
        Assert.StartsWith("consumer_processing_failed reason=consumer_record_append_failed ", harness.Error.ToString(), StringComparison.Ordinal);
        Assert.Null(harness.Store.Completion);
        Assert.Null(harness.Store.FencedReceipt);
    }

    [Fact]
    public async Task Given_a_member_without_fenced_ending_When_fatal_error_during_close_Then_no_fenced_receipt_is_written()
    {
        using ConsumerTestHarness harness = Harness("C14", "witness", fenced: false);
        harness.Recorded.OnClose = () => harness.RaiseError(Fatal);
        Assert.Equal(0, await harness.RunAsync());
        JsonElement row = Assert.Single(ErrorRows(harness));
        Assert.True(row.GetProperty("is_fatal").GetBoolean());
        Assert.Null(harness.Store.FencedReceipt);
        Assert.NotNull(harness.Store.Completion);
    }

    // c14-run T1-7: the plan source gives each C14 member its role, instance id and settings.
    private static ConsumerProcessingPlan Plan(string phase, string role) =>
        new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(ScenarioPlanSourceTests.Options("C14", phase, role)), AppContext.BaseDirectory)
            .GetPlan("C14", phase)!;

    [Fact]
    public void Given_C0_zombie_When_planned_Then_a_zombie_with_no_instance_id_and_the_baseline()
    {
        ConsumerProcessingPlan plan = Plan("C0", "zombie");
        Assert.True(plan.Zombie);
        Assert.False(plan.FencedEnding);
        Assert.Null(plan.GroupInstanceId);
        Assert.Empty(plan.ConsumerSettings);
        Assert.True(plan.RecordsConsumerErrors);
        Assert.False(plan.StopConfigured);
        Assert.Null(plan.SlowMessage);
        Assert.Null(plan.KillCount);
        Assert.Equal(360000, plan.WindowMs);
    }

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_C0_application_member_When_planned_Then_no_zombie_no_fence_no_instance_id(string role)
    {
        ConsumerProcessingPlan plan = Plan("C0", role);
        Assert.False(plan.Zombie);
        Assert.False(plan.FencedEnding);
        Assert.Null(plan.GroupInstanceId);
        Assert.Empty(plan.ConsumerSettings);
    }

    [Fact]
    public void Given_C1_subject_When_planned_Then_static_member_with_the_120000_timeout_and_the_fenced_ending()
    {
        ConsumerProcessingPlan plan = Plan("C1", "subject");
        Assert.Equal("c14-subject", plan.GroupInstanceId);
        var setting = Assert.Single(plan.ConsumerSettings);
        Assert.Equal(("session.timeout.ms", "120000"), (setting.Key, setting.Value));
        Assert.True(plan.FencedEnding);
        Assert.False(plan.Zombie);
        Assert.False(plan.StopConfigured);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.DebugContexts);
    }

    [Fact]
    public void Given_C1_witness_When_planned_Then_static_member_at_the_baseline_without_a_fenced_ending()
    {
        ConsumerProcessingPlan plan = Plan("C1", "witness");
        Assert.Equal("c14-witness", plan.GroupInstanceId);
        Assert.Empty(plan.ConsumerSettings);
        Assert.False(plan.FencedEnding);
        Assert.False(plan.Zombie);
    }

    [Theory]
    [InlineData("C06", "C1", "subject")]
    [InlineData("C07", "C1", "subject")]
    public void Given_another_item_When_planned_Then_no_zombie_and_no_fenced_ending(string scenario, string phase, string role)
    {
        ConsumerProcessingPlan plan = new ScenarioConsumerProcessingPlanSource(
            Microsoft.Extensions.Options.Options.Create(ScenarioPlanSourceTests.Options(scenario, phase, role)), AppContext.BaseDirectory).GetPlan(scenario, phase)!;
        Assert.False(plan.Zombie);
        Assert.False(plan.FencedEnding);
    }

    // c14-run T1-10: the rehearsal store writes fenced-receipt.json once, create-only, as it writes completion.json.
    [Fact]
    public async Task Given_a_fenced_receipt_When_written_twice_Then_the_first_is_kept_and_the_second_fails()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        string root = Path.Combine(Path.GetTempPath(), "rehearsal-fenced-" + Guid.NewGuid().ToString("N"));
        try
        {
            var files = new Rehearsal.RehearsalFileStore(root);
            var store = new Rehearsal.FileConsumerRecordStore(files, "run1/C1/r2/consumer/pod/");
            byte[] first = System.Text.Encoding.UTF8.GetBytes("{\"kind\":\"consumer_fenced_receipt\"}");
            await store.WriteFencedReceiptAsync(first, cancel);
            const string Name = "run1/C1/r2/consumer/pod/fenced-receipt.json";
            Assert.Equal(first, files.ReadAll(Rehearsal.FileConsumerRecordStore.Container, Name));
            await Assert.ThrowsAsync<Rehearsal.RehearsalStoreConditionException>(() => store.WriteFencedReceiptAsync("{}"u8.ToArray(), cancel));
            Assert.Equal(first, files.ReadAll(Rehearsal.FileConsumerRecordStore.Container, Name));
            Assert.Empty(files.List(Rehearsal.FileConsumerRecordStore.Container, "run1/C1/r2/consumer/pod/completion.json"));
        }
        finally { if (Directory.Exists(root)) Directory.Delete(root, recursive: true); }
    }
}
