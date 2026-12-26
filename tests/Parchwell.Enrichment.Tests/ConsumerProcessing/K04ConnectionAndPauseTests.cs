#pragma warning disable CA1707
using System.Globalization;
using System.Text.Json;
using Parchwell.Enrichment.ConsumerProcessing;
using Parchwell.Scenarios;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Plan k04-dns-smoke, tests M3 to M6: K04's trial settings, pause schedule, registration fields and connections rows.
// Plan k04-run, tests M2 to M5: the declared settings and pauses, and the wait for the last statistics report.
public sealed class K04ConnectionAndPauseTests
{
    private static readonly string[] RegistrationFields = ["schema_version", "kind", "run_id", "scenario_id", "configuration_id", "phase", "repeat_number", "role", "instance_id",
        "job_name", "pod_name", "pod_uid", "node_name", "source_commit", "group_id", "cgroup_v2", "cpu_max", "memory_max", "resolv_ndots",
        "resolv_search_count", "resolv_nameserver_count", "effective_settings", "registered_utc"];

    [Theory]
    [InlineData(1000, 0, 0, 0)]
    [InlineData(1000, 10000, 5, 20000)]
    [InlineData(0, 10000, 5, 20000)]
    [InlineData(1000, 0, 1, 300000)]
    public async Task Given_one_of_the_four_trials_When_the_subject_registers_Then_the_settings_are_applied(int ttl, int idle, int count, int pauseMs)
    {
        using var harness = K04Harness(1000, "subject");
        Trial(harness, ttl, idle, count, pauseMs);
        Assert.Equal(0, await Run(harness));
        JsonElement settings = harness.Store.Registration!.Value.GetProperty("effective_settings");
        Assert.Equal(ttl.ToString(CultureInfo.InvariantCulture), settings.GetProperty("broker.address.ttl").GetString());
        Assert.Equal(idle.ToString(CultureInfo.InvariantCulture), settings.GetProperty("connections.max.idle.ms").GetString());
        Assert.Equal(ttl.ToString(CultureInfo.InvariantCulture), harness.Configuration!.Get("broker.address.ttl"));
    }

    [Fact]
    public async Task Given_no_trial_settings_When_the_subject_runs_Then_it_keeps_the_baseline_and_never_pauses()
    {
        using var harness = K04Harness(200000, "subject");
        Assert.Equal(0, await Run(harness));
        JsonElement settings = harness.Store.Registration!.Value.GetProperty("effective_settings");
        Assert.Equal("1000", settings.GetProperty("broker.address.ttl").GetString());
        Assert.Equal("0", settings.GetProperty("connections.max.idle.ms").GetString());
        Assert.Empty(harness.Recorded.Pauses);
    }

    public static TheoryData<string, string, int?, int?, int?, int?> Refused() => new()
    {
        { "K04", "subject", null, 10000, 5, 20000 },
        { "K04", "subject", 999, 10000, 5, 20000 },
        { "K04", "subject", 1000, 10000, 4, 20000 },
        { "K04", "witness", 1000, 10000, 5, 20000 },
        { "K03", "subject", 1000, 10000, 5, 20000 },
    };

    [Theory]
    [MemberData(nameof(Refused))]
    public async Task Given_another_combination_role_or_scenario_When_the_member_starts_Then_it_is_refused_before_a_consumer_exists(
        string scenario, string role, int? ttl, int? idle, int? count, int? pauseMs)
    {
        using var harness = K04Harness(1000, role);
        harness.Options.ScenarioId = scenario;
        (harness.Options.BrokerAddressTtlMs, harness.Options.ConnectionsMaxIdleMs, harness.Options.PauseCount, harness.Options.PauseMs) = (ttl, idle, count, pauseMs);
        Assert.Equal(1, await Run(harness));
        Assert.Contains("reason=consumer_identity_invalid", harness.Error.ToString(), StringComparison.Ordinal);
        Assert.Equal(0, harness.ConsumerFactories);
    }

    [Fact]
    public async Task Given_the_second_trial_When_the_window_runs_Then_five_pauses_start_each_60_s_and_resume_20_s_later()
    {
        using var harness = K04Harness(480000, "subject");
        Trial(harness, 1000, 10000, 5, 20000);
        Assert.Equal(0, await Run(harness));
        List<JsonElement> pauses = Rows(harness, "pause");
        Assert.Equal(10, pauses.Count);
        Assert.Equal(5, harness.Recorded.Pauses.Count);
        Assert.Equal(5, harness.Recorded.Resumes.Count);
        for (int index = 0; index < 5; index++)
        {
            AssertPause(pauses[index * 2], "started", index + 1, (index + 1) * 60000);
            AssertPause(pauses[index * 2 + 1], "ended", index + 1, (index + 1) * 60000 + 20000);
        }
        Assert.Equal(["schema_version", "kind", "instance_id", "row_sequence", "event", "pause_number", "event_utc"], pauses[0].EnumerateObject().Select(property => property.Name));
    }

    [Fact]
    public async Task Given_a_time_1_ms_before_the_first_pause_When_the_loop_passes_Then_it_does_not_pause_until_the_next_pass()
    {
        using var harness = K04Harness(70000, "subject");
        Trial(harness, 1000, 10000, 5, 20000);
        int pausedBefore = -1;
        // The first poll ends at 59999 ms, so the next pass must not pause.
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(59899); return null; });
        harness.Recorded.Polls.Enqueue(() => { pausedBefore = harness.Recorded.Pauses.Count; return null; });
        Assert.Equal(0, await Run(harness));
        Assert.Equal(0, pausedBefore);
        AssertPause(Rows(harness, "pause")[0], "started", 1, 60099);
    }

    [Fact]
    public async Task Given_a_message_returned_during_a_pause_When_the_pause_ends_Then_it_is_processed_once_after_resume()
    {
        using var harness = K04Harness(90000, "subject");
        Trial(harness, 1000, 10000, 5, 20000);
        EnqueueUntilFirstPause(harness);
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(5));
        Assert.Equal(0, await Run(harness));
        Assert.Single(harness.Store.Processed);
        Assert.True(harness.Calls.IndexOf("resume") < harness.Calls.IndexOf("append:processed"));
        Assert.Equal([6L], harness.Recorded.StoredOffsets);
    }

    [Fact]
    public async Task Given_a_partition_revoked_during_a_pause_When_it_ends_Then_it_is_not_resumed_and_its_message_is_dropped()
    {
        using var harness = K04Harness(90000, "subject");
        Trial(harness, 1000, 10000, 5, 20000);
        EnqueueUntilFirstPause(harness);
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(5));
        harness.Recorded.Polls.Enqueue(() => { harness.Revoke(false, 0); return null; });
        Assert.Equal(0, await Run(harness));
        Assert.Equal([1], Assert.Single(harness.Recorded.Resumes).Select(partition => partition.Partition.Value));
        Assert.Empty(harness.Store.Processed);
    }

    [Fact]
    public async Task Given_a_resolv_conf_When_a_member_registers_Then_only_the_counts_are_recorded_in_order()
    {
        using var file = new TemporaryFile("# a comment\nnameserver 10.0.0.10\nsearch a.b c.d e.f\noptions ndots:5\n");
        using var harness = K04Harness(1000, "witness");
        var cgroup = new FakeCgroup { Limits = new CgroupLimits(true, "150000 100000", "4294967296") };
        Assert.Equal(0, await Run(harness, cgroup, new ResolvConfReader(file.Path)));
        JsonElement registration = harness.Store.Registration!.Value;
        Assert.Equal(RegistrationFields, registration.EnumerateObject().Select(property => property.Name));
        Assert.Equal(5, registration.GetProperty("resolv_ndots").GetInt32());
        Assert.Equal(3, registration.GetProperty("resolv_search_count").GetInt32());
        Assert.Equal(1, registration.GetProperty("resolv_nameserver_count").GetInt32());
        Assert.Equal("150000 100000", registration.GetProperty("cpu_max").GetString());
        Assert.DoesNotContain("a.b", registration.GetRawText(), StringComparison.Ordinal);
    }

    [Fact]
    public void Given_an_unreadable_or_ndots_free_resolv_conf_When_read_Then_nulls_follow_and_nothing_throws()
    {
        Assert.Equal(new ResolvConfFacts(null, null, null), new ResolvConfReader("/nonexistent/k04/resolv.conf").Read());
        using var file = new TemporaryFile("nameserver 10.0.0.10\nnameserver 10.0.0.11\n");
        Assert.Equal(new ResolvConfFacts(null, 0, 2), new ResolvConfReader(file.Path).Read());
        using var last = new TemporaryFile("search a b\nsearch c\noptions ndots:2 ndots:5\n");
        Assert.Equal(new ResolvConfFacts(5, 1, 0), new ResolvConfReader(last.Path).Read());
        using var others = new TemporaryFile("options ndots:5 timeout:2 attempts:3\n");
        Assert.Equal(new ResolvConfFacts(5, 0, 0), new ResolvConfReader(others.Path).Read());
    }

    [Fact]
    public async Task Given_a_statistics_callback_When_it_arrives_Then_one_row_holds_the_non_internal_brokers_without_names()
    {
        using var harness = K04Harness(1000, "subject");
        const string Host = "synthetic-eh.servicebus.windows.net";
        string Broker(string source, int node, string state) =>
            $"{{\"name\":\"{Host}:9093/{node}\",\"nodeid\":{node},\"source\":\"{source}\",\"state\":\"{state}\",\"connects\":2,\"disconnects\":1,\"txidle\":10,\"rxidle\":\"x\"}}";
        string raw = $"{{\"brokers\":{{\"d\":{Broker("logical", -1, "UP")},\"b\":{Broker("learned", 0, "INIT")},\"c\":{Broker("internal", -1, "UP")},\"a\":{Broker("configured", -1, "UP")}}}}}";
        harness.Recorded.Polls.Enqueue(() => { harness.Handlers.StatisticsReported!(harness.Consumer, raw); return null; });
        harness.Recorded.Polls.Enqueue(() => { harness.Handlers.StatisticsReported!(harness.Consumer, "not json"); return null; });
        harness.Recorded.OnClose = () => harness.Handlers.StatisticsReported!(harness.Consumer, raw);
        harness.Recorded.OnDispose = () => harness.Handlers.StatisticsReported!(harness.Consumer, raw);
        Assert.Equal(0, await Run(harness));
        List<JsonElement> rows = Rows(harness, "connections");
        // The callback during Close appends one more row; the one after Close returns appends none.
        Assert.Equal(3, rows.Count);
        JsonElement[] brokers = rows[0].GetProperty("brokers").EnumerateArray().ToArray();
        Assert.Equal(["configured", "learned", "logical"], brokers.Select(broker => broker.GetProperty("source").GetString()));
        Assert.Equal(["source", "node_id", "state", "connects", "disconnects", "txidle_us", "rxidle_us"], brokers[0].EnumerateObject().Select(property => property.Name));
        Assert.Equal(-1, brokers[0].GetProperty("node_id").GetInt32());
        Assert.Equal(10, brokers[0].GetProperty("txidle_us").GetInt64());
        Assert.Equal(JsonValueKind.Null, brokers[0].GetProperty("rxidle_us").ValueKind);
        Assert.DoesNotContain(Host, rows[0].GetRawText(), StringComparison.Ordinal);
        Assert.Empty(rows[1].GetProperty("brokers").EnumerateArray());
        Assert.Empty(Rows(harness, "statistics"));
        Assert.Empty(Rows(harness, "resource"));
    }

    // A failed append ends the run through the consume loop, never by throwing into librdkafka's callback.
    [Fact]
    public async Task Given_a_failing_append_When_a_statistics_callback_arrives_Then_the_callback_does_not_throw_and_the_run_fails()
    {
        using var harness = K04Harness(1000, "subject");
        harness.Store.FailAppend = row => row.GetProperty("kind").GetString() == "connections";
        Exception? thrown = null;
        harness.Recorded.Polls.Enqueue(() => { thrown = Record.Exception(() => harness.Handlers.StatisticsReported!(harness.Consumer, "{}")); return null; });
        Assert.Equal(1, await Run(harness));
        Assert.Null(thrown);
        Assert.Contains("reason=consumer_record_append_failed", harness.Error.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public void Given_a_resolv_conf_of_65536_and_65537_characters_When_read_Then_only_the_longer_one_is_unreadable()
    {
        const string Line = "nameserver 10.0.0.10\n";
        using var atCap = new TemporaryFile(Line + new string('#', 65536 - Line.Length));
        Assert.Equal(new ResolvConfFacts(null, 0, 1), new ResolvConfReader(atCap.Path).Read());
        using var over = new TemporaryFile(Line + new string('#', 65537 - Line.Length));
        Assert.Equal(new ResolvConfFacts(null, null, null), new ResolvConfReader(over.Path).Read());
    }

    [Fact]
    public void Given_indented_keywords_When_read_Then_they_do_not_count()
    {
        using var file = new TemporaryFile(" nameserver 10.0.0.10\n\tsearch a b\n options ndots:5\n");
        Assert.Equal(new ResolvConfFacts(null, 0, 0), new ResolvConfReader(file.Path).Read());
    }

    [Fact]
    public void Given_broken_broker_entries_When_the_row_is_built_Then_only_the_broken_part_is_lost()
    {
        const string Raw = "{\"brokers\":{\"a\":1,\"b\":{\"source\":\"\\ud800\",\"nodeid\":3}}}";
        JsonElement broker = Assert.Single(Brokers(Raw));
        Assert.Equal(JsonValueKind.Null, broker.GetProperty("source").ValueKind);
        Assert.Equal(3, broker.GetProperty("node_id").GetInt32());
        Assert.Empty(Brokers("[]"));
        Assert.Empty(Brokers("{}"));
        Assert.Empty(Brokers("{\"brokers\":[]}"));
    }

    [Fact]
    public void Given_a_nameserver_line_without_a_value_When_read_Then_it_does_not_count()
    {
        using var file = new TemporaryFile("nameserver\noptions timeout:5\n");
        Assert.Equal(new ResolvConfFacts(null, 0, 0), new ResolvConfReader(file.Path).Read());
    }

    [Fact]
    public void Given_a_count_that_is_not_an_integer_When_the_row_is_built_Then_it_is_null() =>
        Assert.Equal(JsonValueKind.Null, Assert.Single(Brokers("{\"brokers\":{\"a\":{\"connects\":1.5}}}")).GetProperty("connects").ValueKind);

    [Fact]
    public void Given_an_ndots_value_that_is_not_a_number_or_a_path_that_cannot_be_opened_When_read_Then_nulls_follow()
    {
        using var file = new TemporaryFile("options ndots:x\n");
        Assert.Equal(new ResolvConfFacts(null, 0, 0), new ResolvConfReader(file.Path).Read());
        // Opening a directory is refused with UnauthorizedAccessException, as a file without read permission is, also when the test runs as root.
        Assert.Equal(new ResolvConfFacts(null, null, null), new ResolvConfReader(System.IO.Path.GetTempPath()).Read());
    }

    private static JsonElement[] Brokers(string raw)
    {
        using JsonDocument row = JsonDocument.Parse(ConsumerRecordCodec.Connections("instance", 0, raw, DateTimeOffset.UnixEpoch));
        return row.RootElement.Clone().GetProperty("brokers").EnumerateArray().ToArray();
    }

    [Theory]
    [InlineData("C0", "subject")]
    [InlineData("C1", "witness")]
    public void Given_K04_When_asked_for_the_plan_Then_both_members_record_errors_and_connections_and_wait(string phase, string role)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("K04", phase, role);
        Assert.Null(Record.Exception(options.Validate));
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(options), AppContext.BaseDirectory);
        ConsumerProcessingPlan plan = source.GetPlan("K04", phase)!;
        Assert.True(plan.RecordsConsumerErrors);
        Assert.True(plan.RecordsConnections);
        Assert.Null(plan.ResourceIntervalMs);
        Assert.False(plan.CpuBound);
        Assert.Equal(480000, plan.WindowMs);
        // Only the subject gets the replaced setting and the pauses (plan k04-run 3A.1 and 3A.3).
        Assert.Equal(role == "subject" ? ["connections.max.idle.ms"] : [], plan.ConsumerSettings.Keys);
        Assert.Equal(role == "subject" ? new ConsumerIdlePauseDeclaration(5, 60000, 20000) : null, plan.IdlePauses);
    }

    [Theory]
    [InlineData("C0", "subject", "1000", "10000", 5)]
    [InlineData("C1", "subject", "0", "10000", 5)]
    [InlineData("C0", "witness", "1000", "0", 0)]
    [InlineData("C1", "witness", "1000", "0", 0)]
    public async Task Given_the_packaged_scenario_When_a_member_runs_Then_it_shows_its_settings_and_only_the_subject_pauses(
        string phase, string role, string ttl, string idle, int pauses)
    {
        using var harness = PackagedHarness(phase, role);
        Assert.Equal(0, await Run(harness));
        JsonElement settings = harness.Store.Registration!.Value.GetProperty("effective_settings");
        Assert.Equal(ttl, settings.GetProperty("broker.address.ttl").GetString());
        Assert.Equal(idle, settings.GetProperty("connections.max.idle.ms").GetString());
        Assert.Equal(pauses, harness.Recorded.Pauses.Count);
        Assert.Equal(pauses, harness.Recorded.Resumes.Count);
        List<JsonElement> rows = Rows(harness, "pause");
        for (int index = 0; index < pauses; index++)
        {
            AssertPause(rows[index * 2], "started", index + 1, (index + 1) * 60000);
            AssertPause(rows[index * 2 + 1], "ended", index + 1, (index + 1) * 60000 + 20000);
        }
    }

    [Fact]
    public async Task Given_a_declared_pause_1_ms_away_When_the_loop_passes_Then_it_pauses_only_on_the_next_pass()
    {
        using var harness = DeclaredHarness(70000, count: 1);
        int pausedBefore = -1;
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(59899); return null; });
        harness.Recorded.Polls.Enqueue(() => { pausedBefore = harness.Recorded.Pauses.Count; return null; });
        Assert.Equal(0, await Run(harness));
        Assert.Equal(0, pausedBefore);
        AssertPause(Rows(harness, "pause")[0], "started", 1, 60099);
    }

    [Fact]
    public async Task Given_the_smoke_options_When_the_subject_has_declared_settings_Then_the_options_win()
    {
        using var harness = PackagedHarness("C0", "subject");
        Trial(harness, 1000, 0, 0, 0);
        Assert.Equal(0, await Run(harness));
        Assert.Equal("0", harness.Store.Registration!.Value.GetProperty("effective_settings").GetProperty("connections.max.idle.ms").GetString());
        Assert.Empty(harness.Recorded.Pauses);
    }

    [Fact]
    public async Task Given_a_report_after_the_window_When_it_arrives_Then_its_row_follows_window_ended_and_Close_follows()
    {
        using var harness = K04Harness(480000, "subject");
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(479900); return null; });
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(400); harness.Handlers.StatisticsReported!(harness.Consumer, "{}"); return null; });
        Assert.Equal(0, await Run(harness));
        Assert.Equal(["window_ended", "connections"], Kinds(harness).Where(kind => kind is "window_ended" or "connections"));
        Assert.Equal(480000, harness.Recorded.PollTimes[^1]);
        Assert.Equal(1, harness.Recorded.CloseCalls);
        JsonElement ended = Assert.Single(Rows(harness, "window_ended"));
        Assert.Equal(["schema_version", "kind", "instance_id", "row_sequence", "event_utc"], ended.EnumerateObject().Select(property => property.Name));
    }

    [Theory]
    [InlineData(499999, 499999)]
    [InlineData(500000, 480000)]
    public async Task Given_no_report_after_the_window_When_20000_ms_pass_Then_the_member_closes_and_not_before(long then, long lastPoll)
    {
        using var harness = K04Harness(480000, "subject");
        // A report before the window ends does not end the wait.
        harness.Recorded.Polls.Enqueue(() => { harness.Handlers.StatisticsReported!(harness.Consumer, "{}"); harness.Clock.Advance(479900); return null; });
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(then - harness.Clock.GetTimestamp()); return null; });
        Assert.Equal(0, await Run(harness));
        Assert.Equal(lastPoll, harness.Recorded.PollTimes[^1]);
        Assert.Equal(1, harness.Recorded.CloseCalls);
        Assert.Equal(["connections", "window_ended"], Kinds(harness).Where(kind => kind is "window_ended" or "connections"));
    }

    [Fact]
    public async Task Given_a_message_returned_after_the_window_When_the_member_waits_Then_it_is_processed()
    {
        using var harness = K04Harness(480000, "subject");
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(479900); return null; });
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(485000 - harness.Clock.GetTimestamp()); return ConsumerTestHarness.Message(5); });
        Assert.Equal(0, await Run(harness));
        Assert.Single(harness.Store.Processed);
    }

    [Fact]
    public async Task Given_a_pause_due_after_the_window_When_the_member_waits_Then_it_does_not_start()
    {
        using var harness = DeclaredHarness(110000, count: 2);
        Assert.Equal(0, await Run(harness));
        Assert.Single(harness.Recorded.Pauses);
        Assert.True(harness.Recorded.PollTimes[^1] >= 120000);
    }

    [Fact]
    public async Task Given_a_member_that_records_no_connections_When_its_window_elapses_Then_it_closes_at_once_without_a_new_row()
    {
        using var harness = K04Harness(1000, "subject");
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = 1000 };
        Assert.Equal(0, await Run(harness));
        Assert.Empty(Rows(harness, "window_ended"));
        Assert.Equal(900, harness.Recorded.PollTimes[^1]);
    }

    [Theory]
    [InlineData("witness", 5, 60000, 20000)]
    [InlineData("subject", 0, 60000, 20000)]
    [InlineData("subject", 5, 0, 20000)]
    [InlineData("subject", 5, 60000, 0)]
    public void Given_idle_pauses_on_another_role_or_below_1_When_applied_Then_the_plan_is_invalid(string role, int count, int everyMs, int durationMs)
    {
        var plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = 480000, IdlePauses = new ConsumerIdlePauseDeclaration(count, everyMs, durationMs) };
        var error = Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(ScenarioPlanSourceTests.Options("K04", "C0", role), new Confluent.Kafka.ConsumerConfig()));
        Assert.Equal("consumer_plan_invalid", error.Message);
    }

    [Theory]
    [InlineData("broker.address.ttl", "0", true)]
    [InlineData("broker.address.ttl", "86400000", true)]
    [InlineData("broker.address.ttl", "86400001", false)]
    [InlineData("broker.address.ttl", "-1", false)]
    [InlineData("connections.max.idle.ms", "0", true)]
    [InlineData("connections.max.idle.ms", "2147483647", true)]
    [InlineData("connections.max.idle.ms", "2147483648", false)]
    [InlineData("connections.max.idle.ms", "-1", false)]
    public void Given_a_declared_connection_setting_at_its_bounds_When_applied_Then_only_the_range_is_accepted(string key, string value, bool accepted)
    {
        var plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = 480000, ConsumerSettings = new Dictionary<string, string> { [key] = value } };
        var configuration = new Confluent.Kafka.ConsumerConfig();
        Exception? error = Record.Exception(() => plan.ApplyAndValidate(ScenarioPlanSourceTests.Options("K04", "C0", "subject"), configuration));
        if (!accepted)
        {
            Assert.Equal("consumer_plan_invalid", Assert.IsType<InvalidOperationException>(error).Message);
            return;
        }
        Assert.Null(error);
        Assert.Equal(value, configuration.Get(key));
    }

    private static IEnumerable<string?> Kinds(ConsumerTestHarness harness) => harness.Store.Rows.Select(row => row.GetProperty("kind").GetString());

    private static ConsumerTestHarness DeclaredHarness(int windowMs, int count)
    {
        ConsumerTestHarness harness = K04Harness(windowMs, "subject");
        harness.Plan = harness.Plan! with { IdlePauses = new ConsumerIdlePauseDeclaration(count, 60000, 20000) };
        return harness;
    }

    private static ConsumerTestHarness PackagedHarness(string phase, string role)
    {
        ConsumerTestHarness harness = K04Harness(1000, role);
        harness.Options.Phase = phase;
        harness.Options.JobName = $"run1-{phase.ToLowerInvariant()}-r2-consumer-{role}";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(harness.Options), AppContext.BaseDirectory);
        harness.Plan = source.GetPlan("K04", phase)!;
        return harness;
    }

    private static void EnqueueUntilFirstPause(ConsumerTestHarness harness)
    {
        harness.Recorded.Polls.Enqueue(() => { harness.Clock.Advance(59800); return null; });
        harness.Recorded.Polls.Enqueue(() => null);
    }

    private static void AssertPause(JsonElement row, string eventName, int number, long milliseconds)
    {
        Assert.Equal(eventName, row.GetProperty("event").GetString());
        Assert.Equal(number, row.GetProperty("pause_number").GetInt32());
        DateTimeOffset start = DateTimeOffset.Parse("2026-11-15T00:00:00Z", CultureInfo.InvariantCulture);
        Assert.Equal(start.AddMilliseconds(milliseconds), DateTimeOffset.Parse(row.GetProperty("event_utc").GetString()!, CultureInfo.InvariantCulture));
    }

    private static List<JsonElement> Rows(ConsumerTestHarness harness, string kind) =>
        harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == kind).ToList();

    private static void Trial(ConsumerTestHarness harness, int ttl, int idle, int count, int pauseMs) =>
        (harness.Options.BrokerAddressTtlMs, harness.Options.ConnectionsMaxIdleMs, harness.Options.PauseCount, harness.Options.PauseMs) = (ttl, idle, count, pauseMs);

    private static ConsumerTestHarness K04Harness(int windowMs, string role)
    {
        var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K04";
        harness.Options.Phase = "C0";
        harness.Options.Role = role;
        harness.Options.JobName = $"run1-c0-r2-consumer-{role}";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = windowMs, RecordsConsumerErrors = true, RecordsConnections = true };
        return harness;
    }

    private static async Task<int> Run(ConsumerTestHarness harness, ICgroupReader? cgroup = null, IResolvConfReader? resolv = null)
    {
        var worker = new ConsumerProcessingWorker(Microsoft.Extensions.Options.Options.Create(harness.Options),
            new ConsumerTestHarness.PlanSource(harness.Plan), harness.CreateBaseline, () => harness.Store, harness.CreateConsumer,
            harness.Clock, code => harness.ExitCodes.Add(code), harness.SendSignal, harness.Error,
            cgroupReader: cgroup ?? new FakeCgroup(), resolvReader: resolv ?? new ResolvConfReader("/nonexistent/k04/resolv.conf"));
        return await worker.ExecuteAsync(harness.StopSource.Token).WaitAsync(TimeSpan.FromSeconds(30));
    }

    private sealed class TemporaryFile : IDisposable
    {
        internal string Path { get; } = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "k04-resolv-" + Guid.NewGuid().ToString("N"));
        internal TemporaryFile(string text) => File.WriteAllText(Path, text);
        public void Dispose() => File.Delete(Path);
    }
}
