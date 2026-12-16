#pragma warning disable CA1707
using System.Text.Json;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Plan k02-cpu-smoke 3A.4, tests M8 to M11: the cgroup reader, K02's registration fields, and the resource rows.
public sealed class K02CgroupAndResourceRowTests
{
    private static readonly string[] K02RegistrationFields = ["schema_version", "kind", "run_id", "scenario_id", "configuration_id", "phase", "repeat_number", "role", "instance_id",
        "job_name", "pod_name", "pod_uid", "node_name", "source_commit", "group_id", "cgroup_v2", "cpu_max", "memory_max", "processor_count",
        "thread_pool_min_worker_threads", "thread_pool_max_worker_threads", "effective_settings", "registered_utc"];

    private static readonly string[] ResourceRowFields = ["schema_version", "kind", "instance_id", "row_sequence", "usage_usec", "nr_periods", "nr_throttled", "throttled_usec", "event_utc"];

    [Fact]
    public void Given_cgroup_files_When_read_Then_the_text_and_counters_are_returned()
    {
        using var root = new TemporaryRoot();
        root.Write("cgroup.controllers", "cpu memory\n");
        root.Write("cpu.max", "40000 100000\n");
        root.Write("memory.max", "4294967296\n");
        root.Write("cpu.stat", "usage_usec 123\nuser_usec 100\nsystem_usec 23\nnr_periods 10\nnr_throttled 4\nthrottled_usec 5678\n");
        var reader = new CgroupReader(root.Path);
        Assert.Equal(new CgroupLimits(true, "40000 100000", "4294967296"), reader.ReadLimits());
        Assert.Equal(new CgroupCpuStat(123, 10, 4, 5678), reader.ReadCpuStat());
    }

    [Fact]
    public void Given_an_empty_root_When_read_Then_every_value_is_null_and_cgroup_v2_is_false()
    {
        using var root = new TemporaryRoot();
        var reader = new CgroupReader(root.Path);
        Assert.Equal(new CgroupLimits(false, null, null), reader.ReadLimits());
        Assert.Equal(new CgroupCpuStat(null, null, null, null), reader.ReadCpuStat());
    }

    [Fact]
    public void Given_a_root_that_does_not_exist_When_read_Then_nothing_throws()
    {
        var reader = new CgroupReader(System.IO.Path.Combine(System.IO.Path.GetTempPath(), "k02-missing-" + Guid.NewGuid().ToString("N")));
        Assert.Equal(new CgroupLimits(false, null, null), reader.ReadLimits());
        Assert.Equal(new CgroupCpuStat(null, null, null, null), reader.ReadCpuStat());
    }

    [Fact]
    public void Given_bad_cpu_stat_values_When_read_Then_only_those_keys_are_null()
    {
        using var root = new TemporaryRoot();
        root.Write("cpu.stat", "usage_usec 123\nnr_periods -1\nnr_throttled x\nthrottled_usec 99999999999999999999\n");
        Assert.Equal(new CgroupCpuStat(123, null, null, null), new CgroupReader(root.Path).ReadCpuStat());
        root.Write("cpu.stat", "usage_usec 1\nnr_periods 2\nnr_throttled 3\nthrottled_usec 9223372036854775807\n");
        Assert.Equal(new CgroupCpuStat(1, 2, 3, long.MaxValue), new CgroupReader(root.Path).ReadCpuStat());
    }

    [Fact]
    public void Given_a_cpu_max_of_4097_and_4096_bytes_When_read_Then_4097_is_null_and_4096_is_its_text()
    {
        using var root = new TemporaryRoot();
        root.Write("cpu.max", new string('a', 4097));
        Assert.Null(new CgroupReader(root.Path).ReadLimits().CpuMax);
        string exact = new('b', 4096);
        root.Write("cpu.max", exact);
        Assert.Equal(exact, new CgroupReader(root.Path).ReadLimits().CpuMax);
        root.Write("cpu.max", new string('c', 4095) + "\n");
        Assert.Equal(new string('c', 4095), new CgroupReader(root.Path).ReadLimits().CpuMax);
    }

    [Fact]
    public async Task Given_a_K02_member_When_it_registers_Then_the_six_keys_sit_between_group_id_and_effective_settings_in_order()
    {
        using var harness = K02Harness(2000);
        var runtime = new FakeRuntime { ProcessorCount = 3, MinWorkerThreads = 3, MaxWorkerThreads = 32767 };
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), runtime));
        JsonElement registration = harness.Store.Registration!.Value;
        Assert.Equal(K02RegistrationFields, registration.EnumerateObject().Select(property => property.Name));
        Assert.True(registration.GetProperty("cgroup_v2").GetBoolean());
        Assert.Equal("40000 100000", registration.GetProperty("cpu_max").GetString());
        Assert.Equal("4294967296", registration.GetProperty("memory_max").GetString());
        Assert.Equal(3, registration.GetProperty("processor_count").GetInt32());
        Assert.Equal(3, registration.GetProperty("thread_pool_min_worker_threads").GetInt32());
        Assert.Equal(32767, registration.GetProperty("thread_pool_max_worker_threads").GetInt32());
    }

    [Fact]
    public void Given_the_real_runtime_When_read_Then_processor_count_equals_the_environments()
    {
        var runtime = new ProcessRuntime();
        Assert.Equal(Environment.ProcessorCount, runtime.ProcessorCount);
        ThreadPool.GetMinThreads(out int minimum, out _);
        ThreadPool.GetMaxThreads(out int maximum, out _);
        Assert.Equal(minimum, runtime.MinWorkerThreads);
        Assert.Equal(maximum, runtime.MaxWorkerThreads);
        Assert.True(runtime.CpuTime >= TimeSpan.Zero);
    }

    [Fact]
    public async Task Given_missing_cgroup_files_When_a_K02_member_runs_Then_it_still_registers_and_completes_with_null_values()
    {
        using var harness = K02Harness(1000);
        var cgroup = new FakeCgroup { Limits = new CgroupLimits(false, null, null) };
        Assert.Equal(0, await K02Run.RunAsync(harness, cgroup, new FakeRuntime()));
        JsonElement registration = harness.Store.Registration!.Value;
        Assert.False(registration.GetProperty("cgroup_v2").GetBoolean());
        Assert.Equal(JsonValueKind.Null, registration.GetProperty("cpu_max").ValueKind);
        Assert.Equal(JsonValueKind.Null, registration.GetProperty("memory_max").ValueKind);
        Assert.NotNull(harness.Store.Completion);
    }

    [Fact]
    public async Task Given_a_K02_member_When_it_consumes_3500_ms_and_closes_Then_resource_rows_frame_the_record_in_order_and_sequences_are_dense()
    {
        using var harness = K02Harness(3500);
        var cgroup = new FakeCgroup();
        Assert.Equal(0, await K02Run.RunAsync(harness, cgroup, new FakeRuntime()));
        List<string> kinds = harness.Store.Rows.Select(row => row.GetProperty("kind").GetString()!).ToList();
        Assert.Equal("resource", kinds[0]);
        Assert.Equal("partition_event", kinds[1]);
        Assert.Equal(["resource", "partition_event", "resource", "resource", "resource", "resource"], kinds.Where(kind => kind != "commit"));
        Assert.Equal(Enumerable.Range(0, harness.Store.Rows.Count).Select(index => (long)index), harness.Store.Rows.Select(row => row.GetProperty("row_sequence").GetInt64()));
        Assert.Equal(["registration", "append:resource", "construct", "subscribe"], harness.Calls.Take(4));
        // The last resource row follows close and precedes the completion receipt, and nothing follows the receipt.
        int close = harness.Calls.IndexOf("close-returned");
        int lastResource = harness.Calls.LastIndexOf("append:resource");
        Assert.True(close < lastResource && lastResource < harness.Calls.IndexOf("completion"));
        Assert.Equal("completion", harness.Calls[^1]);
        JsonElement first = harness.Store.Rows.First(row => row.GetProperty("kind").GetString() == "resource");
        Assert.Equal(ResourceRowFields, first.EnumerateObject().Select(property => property.Name));
        Assert.Equal(5, cgroup.Stats.Count);
        Assert.Equal(cgroup.Stats.Select(stat => stat.UsageUsec), harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "resource").Select(row => (long?)row.GetProperty("usage_usec").GetInt64()));
        Assert.Equal(5, harness.Store.Rows.Count(row => row.GetProperty("kind").GetString() == "resource"));
        // The periodic rows fall at 1000, 2000 and 3000 ms of the fake clock after the first row, which is written at time 0.
        DateTimeOffset origin = harness.Clock.GetUtcNow() - TimeSpan.FromMilliseconds(harness.Clock.GetTimestamp());
        List<double> offsets = harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "resource")
            .Select(row => (DateTimeOffset.Parse(row.GetProperty("event_utc").GetString()!, System.Globalization.CultureInfo.InvariantCulture) - origin).TotalMilliseconds).ToList();
        Assert.Equal(0, offsets[0]);
        Assert.Equal([1000d, 2000d, 3000d], offsets.Skip(1).Take(3));
        Assert.True(offsets[4] >= 3500);
    }

    [Fact]
    public async Task Given_a_plan_without_a_resource_interval_When_a_member_runs_Then_no_resource_row_is_written()
    {
        using var harness = K02Harness(3500);
        harness.Plan = harness.Plan with { ResourceIntervalMs = null };
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), new FakeRuntime()));
        Assert.DoesNotContain(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "resource");
        Assert.Empty(harness.ExitCodes);
    }

    [Fact]
    public async Task Given_a_store_that_fails_the_second_resource_append_When_a_K02_member_runs_Then_it_ends_non_zero_without_a_completion()
    {
        using var harness = K02Harness(5000);
        int resources = 0;
        harness.Store.FailAppend = row => row.GetProperty("kind").GetString() == "resource" && ++resources == 2;
        harness.Recorded.Polls.Enqueue(() => null);
        for (int offset = 0; offset < 60; offset++) harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(1));
        var unobserved = new List<Exception>();
        EventHandler<UnobservedTaskExceptionEventArgs> handler = (_, arguments) => unobserved.Add(arguments.Exception);
        TaskScheduler.UnobservedTaskException += handler;
        try
        {
            int exit = await K02Run.RunAsync(harness, new FakeCgroup(), new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) });
            GC.Collect();
            GC.WaitForPendingFinalizers();
            Assert.Equal(1, exit);
            Assert.Null(harness.Store.Completion);
            Assert.Contains("consumer_record_append_failed", harness.Error.ToString(), StringComparison.Ordinal);
            Assert.Empty(unobserved);
            // No processed row follows the failed append.
            int failedAt = harness.Calls.IndexOf("append:resource", harness.Calls.IndexOf("append:resource") + 1);
            Assert.DoesNotContain("append:processed", harness.Calls.Skip(failedAt + 1));
        }
        finally { TaskScheduler.UnobservedTaskException -= handler; }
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

    private sealed class TemporaryRoot : IDisposable
    {
        internal string Path { get; } = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "k02-cgroup-" + Guid.NewGuid().ToString("N"));
        internal TemporaryRoot() => Directory.CreateDirectory(Path);
        internal void Write(string name, string text) => File.WriteAllText(System.IO.Path.Combine(Path, name), text);
        public void Dispose() => Directory.Delete(Path, true);
    }
}
