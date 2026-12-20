#pragma warning disable CA1707
using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Enrichment.ConsumerProcessing;
using Parchwell.Enrichment.Tests.Rehearsal;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Plan k03-memory-smoke 6.1, tests M3 to M6: K03's cgroup memory reads, registration fields and memory resource rows.
public sealed class K03CgroupAndResourceRowTests
{
    private static readonly string[] K03RegistrationFields = ["schema_version", "kind", "run_id", "scenario_id", "configuration_id", "phase", "repeat_number", "role", "instance_id",
        "job_name", "pod_name", "pod_uid", "node_name", "source_commit", "group_id", "cgroup_v2", "cpu_max", "memory_max", "server_gc",
        "gc_total_available_memory_bytes", "effective_settings", "registered_utc"];

    private static readonly string[] ResourceRowFields = ["schema_version", "kind", "instance_id", "row_sequence", "memory_current", "memory_peak", "memory_events_max",
        "memory_events_oom", "memory_events_oom_kill", "gc_total_memory_bytes", "gc_heap_size_bytes", "gc_committed_bytes", "event_utc"];

    [Fact]
    public void Given_memory_files_When_read_Then_the_counters_are_returned()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.current", "104857600\n");
        root.Write("memory.peak", "134217728\n");
        root.Write("memory.events", "low 0\nhigh 0\nmax 3\noom 1\noom_kill 2\noom_group_kill 0\n");
        Assert.Equal(new CgroupMemoryStat(104857600, 134217728, 3, 1, 2), new CgroupReader(root.Path).ReadMemory());
    }

    [Fact]
    public void Given_a_missing_memory_peak_When_read_Then_only_that_value_is_null()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.current", "5\n");
        root.Write("memory.events", "max 0\noom 0\noom_kill 0\n");
        Assert.Equal(new CgroupMemoryStat(5, null, 0, 0, 0), new CgroupReader(root.Path).ReadMemory());
    }

    [Fact]
    public void Given_a_memory_current_that_is_not_an_integer_When_read_Then_it_is_null()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.current", "max\n");
        Assert.Null(new CgroupReader(root.Path).ReadMemory().Current);
        root.Write("memory.current", "-1\n");
        Assert.Null(new CgroupReader(root.Path).ReadMemory().Current);
    }

    [Fact]
    public void Given_a_memory_current_above_64_bits_When_read_Then_it_is_null_and_the_largest_64_bit_value_reads()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.current", "18446744073709551616\n");
        Assert.Null(new CgroupReader(root.Path).ReadMemory().Current);
        root.Write("memory.current", "9223372036854775807\n");
        Assert.Equal(long.MaxValue, new CgroupReader(root.Path).ReadMemory().Current);
        // 9223372036854775808 fits 64 bits unsigned but not the signed value the row holds.
        root.Write("memory.current", "9223372036854775808\n");
        Assert.Null(new CgroupReader(root.Path).ReadMemory().Current);
    }

    [Fact]
    public void Given_a_memory_events_file_of_4097_and_4096_bytes_When_read_Then_4097_gives_all_null_and_4096_is_read()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.events", "max 7\n" + new string('x', 4091));
        Assert.Equal(new CgroupMemoryStat(null, null, null, null, null), new CgroupReader(root.Path).ReadMemory());
        root.Write("memory.events", "max 7\n" + new string('x', 4090));
        Assert.Equal(7, new CgroupReader(root.Path).ReadMemory().EventsMax);
    }

    [Fact]
    public void Given_a_memory_events_file_without_oom_When_read_Then_only_that_key_is_null()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.events", "low 0\nhigh 0\nmax 3\noom_kill 1\n");
        Assert.Equal(new CgroupMemoryStat(null, null, 3, null, 1), new CgroupReader(root.Path).ReadMemory());
    }

    [Fact]
    public void Given_a_root_that_does_not_exist_When_memory_is_read_Then_nothing_throws_and_every_value_is_null()
    {
        var reader = new CgroupReader(System.IO.Path.Combine(System.IO.Path.GetTempPath(), "k03-missing-" + Guid.NewGuid().ToString("N")));
        Assert.Equal(new CgroupMemoryStat(null, null, null, null, null), reader.ReadMemory());
    }

    [Fact]
    public void Given_the_real_garbage_collector_When_read_Then_the_figures_are_the_runtimes()
    {
        GcMemoryFigures figures = new GcMemoryRuntime().Read();
        Assert.Equal(System.Runtime.GCSettings.IsServerGC, figures.ServerGc);
        Assert.True(figures.TotalMemory > 0);
        Assert.True(figures.TotalAvailableMemoryBytes >= 0 && figures.HeapSizeBytes >= 0 && figures.TotalCommittedBytes >= 0);
    }

    [Fact]
    public async Task Given_a_K03_member_When_it_registers_Then_the_five_keys_sit_between_group_id_and_effective_settings_in_order()
    {
        using var harness = K03Harness(2000);
        var cgroup = new FakeCgroup { Limits = new CgroupLimits(true, "max 100000", "268435456") };
        Assert.Equal(0, await Run(harness, cgroup, new FakeMemoryCgroup(), new FakeGc { ServerGc = false, TotalAvailable = 3221225472 }));
        JsonElement registration = harness.Store.Registration!.Value;
        Assert.Equal(K03RegistrationFields, registration.EnumerateObject().Select(property => property.Name));
        Assert.True(registration.GetProperty("cgroup_v2").GetBoolean());
        Assert.Equal("max 100000", registration.GetProperty("cpu_max").GetString());
        Assert.Equal("268435456", registration.GetProperty("memory_max").GetString());
        Assert.False(registration.GetProperty("server_gc").GetBoolean());
        Assert.Equal(3221225472, registration.GetProperty("gc_total_available_memory_bytes").GetInt64());
    }

    [Fact]
    public async Task Given_a_K02_member_When_it_registers_Then_the_marker_keeps_its_six_keys_and_no_K03_key()
    {
        using var harness = K03Harness(1000);
        harness.Options.ScenarioId = "K02";
        harness.Plan = harness.Plan with { CpuBound = true };
        Assert.Equal(0, await Run(harness, new FakeCgroup(), new FakeMemoryCgroup(), new FakeGc()));
        JsonElement registration = harness.Store.Registration!.Value;
        Assert.Equal(["cgroup_v2", "cpu_max", "memory_max", "processor_count", "thread_pool_min_worker_threads", "thread_pool_max_worker_threads"],
            registration.EnumerateObject().Select(property => property.Name).SkipWhile(name => name != "group_id").Skip(1).TakeWhile(name => name != "effective_settings"));
    }

    [Fact]
    public async Task Given_a_K03_member_When_it_consumes_and_closes_Then_memory_resource_rows_frame_the_record_and_hold_the_read_values()
    {
        using var harness = K03Harness(3500);
        var memory = new FakeMemoryCgroup { Fixed = new CgroupMemoryStat(104857600, 134217728, 3, 1, 0) };
        var gc = new FakeGc { TotalMemory = 50331648, HeapSize = 67108864, Committed = 83886080 };
        Assert.Equal(0, await Run(harness, new FakeCgroup(), memory, gc));
        List<JsonElement> rows = harness.Store.Rows.Where(row => row.GetProperty("kind").GetString() == "resource").ToList();
        Assert.Equal(5, rows.Count);
        Assert.Equal(["registration", "append:resource", "construct", "subscribe"], harness.Calls.Take(4));
        Assert.True(harness.Calls.IndexOf("close-returned") < harness.Calls.LastIndexOf("append:resource") && harness.Calls.LastIndexOf("append:resource") < harness.Calls.IndexOf("completion"));
        JsonElement first = rows[0];
        Assert.Equal(ResourceRowFields, first.EnumerateObject().Select(property => property.Name));
        Assert.Equal(104857600, first.GetProperty("memory_current").GetInt64());
        Assert.Equal(134217728, first.GetProperty("memory_peak").GetInt64());
        Assert.Equal(3, first.GetProperty("memory_events_max").GetInt64());
        Assert.Equal(1, first.GetProperty("memory_events_oom").GetInt64());
        Assert.Equal(0, first.GetProperty("memory_events_oom_kill").GetInt64());
        Assert.Equal(50331648, first.GetProperty("gc_total_memory_bytes").GetInt64());
        Assert.Equal(67108864, first.GetProperty("gc_heap_size_bytes").GetInt64());
        Assert.Equal(83886080, first.GetProperty("gc_committed_bytes").GetInt64());
        Assert.Equal(Enumerable.Range(0, harness.Store.Rows.Count).Select(index => (long)index), harness.Store.Rows.Select(row => row.GetProperty("row_sequence").GetInt64()));
        // One read of each source per row; the garbage collector is also read once for the registration marker. The cpu.stat of K02 is never read.
        Assert.Equal(5, memory.Reads);
        Assert.Equal(6, gc.Reads);
        Assert.DoesNotContain(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "resource" && row.TryGetProperty("usage_usec", out _));
    }

    [Fact]
    public async Task Given_a_worker_given_only_a_cgroup_reader_When_a_K03_member_runs_Then_it_writes_memory_rows_from_that_reader_root()
    {
        using var root = new TemporaryRoot();
        root.Write("cgroup.controllers", "cpu memory\n");
        root.Write("memory.max", "268435456\n");
        root.Write("memory.current", "777\n");
        root.Write("memory.peak", "888\n");
        root.Write("memory.events", "max 1\noom 2\noom_kill 3\n");
        using var harness = K03Harness(1000);
        var worker = new ConsumerProcessingWorker(Microsoft.Extensions.Options.Options.Create(harness.Options),
            new ConsumerTestHarness.PlanSource(harness.Plan), harness.CreateBaseline, () => harness.Store, harness.CreateConsumer,
            harness.Clock, code => harness.ExitCodes.Add(code), harness.SendSignal, harness.Error, cgroupReader: new CgroupReader(root.Path),
            processRuntime: new FakeRuntime(), gcRuntime: new FakeGc());
        Task<int> execution = Task.Run(() => worker.ExecuteAsync(harness.StopSource.Token));
        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        while (!execution.IsCompleted)
        {
            await Task.Delay(1, deadline.Token);
            if (execution.IsCompleted) break;
            harness.Clock.AdvanceProcessingTimer();
        }
        Assert.Equal(0, await execution);
        Assert.Equal("268435456", harness.Store.Registration!.Value.GetProperty("memory_max").GetString());
        JsonElement first = harness.Store.Rows.First(row => row.GetProperty("kind").GetString() == "resource");
        Assert.Equal(777, first.GetProperty("memory_current").GetInt64());
        Assert.Equal(888, first.GetProperty("memory_peak").GetInt64());
        Assert.Equal(1, first.GetProperty("memory_events_max").GetInt64());
        Assert.Equal(2, first.GetProperty("memory_events_oom").GetInt64());
        Assert.Equal(3, first.GetProperty("memory_events_oom_kill").GetInt64());
    }

    [Fact]
    public async Task Given_null_memory_values_When_a_row_is_written_Then_the_keys_are_present_with_null()
    {
        using var harness = K03Harness(1000);
        var memory = new FakeMemoryCgroup { Fixed = new CgroupMemoryStat(null, null, null, null, null) };
        Assert.Equal(0, await Run(harness, new FakeCgroup(), memory, new FakeGc()));
        JsonElement first = harness.Store.Rows.First(row => row.GetProperty("kind").GetString() == "resource");
        foreach (string key in ResourceRowFields.Skip(4).Take(5)) Assert.Equal(JsonValueKind.Null, first.GetProperty(key).ValueKind);
    }

    [Fact]
    public async Task Given_a_K03_member_with_a_statistics_callback_When_it_runs_Then_no_statistics_row_is_written_and_processing_waits()
    {
        using var harness = K03Harness(3500);
        Assert.False(harness.Plan.CpuBound);
        Assert.Equal(0, await Run(harness, new FakeCgroup(), new FakeMemoryCgroup(), new FakeGc()));
        Assert.Null(harness.Handlers.StatisticsReported);
        Assert.DoesNotContain(harness.Store.Rows, row => row.GetProperty("kind").GetString() == "statistics");
    }

    // Plan k03-memory-smoke 3A.5, design finding 1 of plan check 7883096117: the production host resolves the memory reader from the registered cgroup reader,
    // so a K03 member host under the rehearsal registration reads the files of the rehearsal directory, not the host's own cgroup.
    [Fact]
    public void Given_the_rehearsal_cgroup_registration_When_the_production_host_resolves_the_memory_reader_Then_it_reads_the_rehearsal_directory()
    {
        using var root = new TemporaryRoot();
        root.Write("memory.current", "0\n");
        root.Write("memory.peak", "0\n");
        root.Write("memory.events", "low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\noom_group_kill 0\n");
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K03";
        Dictionary<string, string?> configuration = ConsumerProcessingHostTests.HostConfiguration(harness.Options);
        using var host = Program.BuildConsumerProcessingHost(builder =>
        {
            builder.Configuration.Sources.Clear();
            builder.Configuration.AddInMemoryCollection(configuration);
            EnrichmentRehearsalHost.RegisterCgroupReader(builder.Services, root.Path);
        });
        Assert.Equal(new CgroupMemoryStat(0, 0, 0, 0, 0), host.Services.GetRequiredService<ICgroupMemoryReader>().ReadMemory());
    }

    [Fact]
    public void Given_no_rehearsal_registration_When_the_production_host_resolves_the_memory_reader_Then_it_is_the_production_cgroup_reader()
    {
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K03";
        Dictionary<string, string?> configuration = ConsumerProcessingHostTests.HostConfiguration(harness.Options);
        using var host = Program.BuildConsumerProcessingHost(builder =>
        {
            builder.Configuration.Sources.Clear();
            builder.Configuration.AddInMemoryCollection(configuration);
        });
        Assert.IsType<CgroupReader>(host.Services.GetRequiredService<ICgroupMemoryReader>());
        Assert.Same(host.Services.GetRequiredService<ICgroupReader>(), host.Services.GetRequiredService<ICgroupMemoryReader>());
    }

    [Fact]
    public void Given_a_registered_cgroup_reader_without_memory_reads_When_the_production_host_resolves_the_memory_reader_Then_it_fails_closed()
    {
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K03";
        Dictionary<string, string?> configuration = ConsumerProcessingHostTests.HostConfiguration(harness.Options);
        using var host = Program.BuildConsumerProcessingHost(builder =>
        {
            builder.Configuration.Sources.Clear();
            builder.Configuration.AddInMemoryCollection(configuration);
            builder.Services.AddSingleton<ICgroupReader>(new FakeCgroup());
        });
        Assert.Equal("consumer_memory_reader_unavailable",
            Assert.Throws<InvalidOperationException>(() => host.Services.GetRequiredService<ICgroupMemoryReader>()).Message);
    }

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public async Task Given_a_K03_member_When_it_processes_a_message_Then_it_waits_and_never_reads_cpu_time(string role)
    {
        using var harness = K03Harness(1000);
        harness.Options.Role = role;
        harness.Options.JobName = $"run1-c0-r2-consumer-{role}";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(5));
        harness.Clock.ExpectProcessingTimers(3); // The resource timer is 1 and the watchdog is 2; the processing delay is timer 3.
        var runtime = new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) };
        Assert.Equal(0, await K03Run.RunAsync(harness, new FakeCgroup(), new FakeMemoryCgroup(), new FakeGc(), runtime));
        Assert.Single(harness.Store.Processed);
        Assert.Equal(0, runtime.CpuReads);
    }

    private static Task<int> Run(ConsumerTestHarness harness, ICgroupReader cgroup, ICgroupMemoryReader memory, IGcMemoryRuntime gc) =>
        K03Run.RunAsync(harness, cgroup, memory, gc);

    private static ConsumerTestHarness K03Harness(int windowMs)
    {
        var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K03";
        harness.Options.Phase = "C0";
        harness.Options.JobName = "run1-c0-r2-consumer-subject";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = windowMs, ProcessingDelayMs = 200, RecordsConsumerErrors = true, ResourceIntervalMs = 1000 };
        return harness;
    }

    private sealed class TemporaryRoot : IDisposable
    {
        internal string Path { get; } = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "k03-cgroup-" + Guid.NewGuid().ToString("N"));
        internal TemporaryRoot() => Directory.CreateDirectory(Path);
        internal void Write(string name, string text) => File.WriteAllText(System.IO.Path.Combine(Path, name), text);
        public void Dispose() => Directory.Delete(Path, true);
    }
}

internal sealed class FakeMemoryCgroup : ICgroupMemoryReader
{
    internal CgroupMemoryStat Fixed { get; set; } = new(1, 2, 3, 4, 5);
    internal int Reads { get; private set; }
    public CgroupMemoryStat ReadMemory() { Reads++; return Fixed; }
}

internal sealed class FakeGc : IGcMemoryRuntime
{
    internal bool ServerGc { get; set; }
    internal long TotalAvailable { get; set; } = 1000;
    internal long TotalMemory { get; set; } = 10;
    internal long HeapSize { get; set; } = 20;
    internal long Committed { get; set; } = 30;
    internal int Reads { get; private set; }
    public GcMemoryFigures Read() { Reads++; return new GcMemoryFigures(ServerGc, TotalAvailable, TotalMemory, HeapSize, Committed); }
}

// Runs the worker as K02Run does, with the K03 memory reads injected.
internal static class K03Run
{
    internal static async Task<int> RunAsync(ConsumerTestHarness harness, ICgroupReader cgroup, ICgroupMemoryReader memory, IGcMemoryRuntime gc, FakeRuntime? runtime = null)
    {
        var worker = new ConsumerProcessingWorker(Microsoft.Extensions.Options.Options.Create(harness.Options),
            new ConsumerTestHarness.PlanSource(harness.Plan), harness.CreateBaseline,
            () => { return harness.Store; },
            harness.CreateConsumer,
            harness.Clock, code => harness.ExitCodes.Add(code), harness.SendSignal, harness.Error, cgroupReader: cgroup, processRuntime: runtime ?? new FakeRuntime(),
            memoryReader: memory, gcRuntime: gc);
        Task<int> execution = Task.Run(() => worker.ExecuteAsync(harness.StopSource.Token));
        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(10));
        while (!execution.IsCompleted)
        {
            await Task.Delay(1, deadline.Token);
            if (execution.IsCompleted) break;
            harness.Clock.AdvanceProcessingTimer();
        }
        return await execution;
    }
}

// Plan k03-memory-smoke 6.1, test M7: the production plan source and the options admit K03 with C0 or C1, and refuse any other configuration.
public sealed class K03PlanSourceTests
{
    [Theory]
    [InlineData("C0", "subject")]
    [InlineData("C0", "witness")]
    [InlineData("C1", "subject")]
    [InlineData("C1", "witness")]
    public void Given_K03_When_asked_for_the_plan_Then_both_members_record_errors_and_resource_rows_and_wait(string phase, string role)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("K03", phase, role);
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(options), AppContext.BaseDirectory);
        ConsumerProcessingPlan plan = source.GetPlan("K03", phase)!;
        Assert.Equal(phase, plan.ConfigurationId);
        Assert.Equal(200, plan.ProcessingDelayMs);
        Assert.Equal(480000, plan.WindowMs);
        Assert.Equal(1000, plan.ResourceIntervalMs);
        Assert.True(plan.RecordsConsumerErrors);
        Assert.False(plan.CpuBound);
        Assert.Null(plan.SlowMessage);
        Assert.Null(plan.KillCount);
        Assert.False(plan.StopConfigured);
        Assert.Null(plan.GroupInstanceId);
        Assert.Empty(plan.ConsumerSettings);
    }

    [Theory]
    [InlineData("C2")]
    [InlineData("probe")]
    public void Given_K03_with_another_configuration_When_asked_for_the_plan_Then_it_is_refused(string phase)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("K03", "C0", "subject");
        var source = new ScenarioConsumerProcessingPlanSource(Microsoft.Extensions.Options.Options.Create(options), AppContext.BaseDirectory);
        Assert.Null(source.GetPlan("K03", phase));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K03_options_When_validated_Then_they_are_accepted(string phase)
    {
        Assert.Null(Record.Exception(ScenarioPlanSourceTests.Options("K03", phase, "subject").Validate));
    }

    [Fact]
    public void Given_K03_phase_C2_When_validated_Then_identity_is_invalid()
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("K03", "C2", "subject");
        Assert.Equal("consumer_identity_invalid", Assert.Throws<InvalidOperationException>(options.Validate).Message);
    }

    [Fact]
    public void Given_the_K03_zombie_role_When_validated_Then_the_options_are_refused()
    {
        Assert.Equal("consumer_identity_invalid", Assert.Throws<InvalidOperationException>(ScenarioPlanSourceTests.Options("K03", "C0", "zombie").Validate).Message);
    }
}
