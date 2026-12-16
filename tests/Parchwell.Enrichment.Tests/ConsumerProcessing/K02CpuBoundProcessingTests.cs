#pragma warning disable CA1707
using System.Globalization;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Plan k02-cpu-smoke 3A.3, tests M4 to M7: K02's admission, its plan, and the subject's CPU-bound processing.
public sealed class K02CpuBoundProcessingTests
{
    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K02_options_When_validated_Then_they_are_admitted(string phase)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("K02", phase, "subject");
        options.Validate();
        Assert.Equal("run1-" + phase.ToLowerInvariant() + "-r2-consumers", options.GroupId);
    }

    [Fact]
    public void Given_K02_phase_C2_When_validated_Then_identity_is_invalid()
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("K02", "C2", "subject");
        Assert.Equal("consumer_identity_invalid", Assert.Throws<InvalidOperationException>(options.Validate).Message);
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K02_When_asked_for_the_plans_Then_only_the_subject_is_cpu_bound_and_both_carry_the_interval(string configuration)
    {
        ConsumerProcessingPlan subject = Source("K02", configuration, "subject").GetPlan("K02", configuration)!;
        ConsumerProcessingPlan witness = Source("K02", configuration, "witness").GetPlan("K02", configuration)!;
        Assert.True(subject.CpuBound);
        Assert.False(witness.CpuBound);
        Assert.Equal(1000, subject.ResourceIntervalMs);
        Assert.Equal(1000, witness.ResourceIntervalMs);
        Assert.All([subject, witness], plan =>
        {
            Assert.True(plan.RecordsConsumerErrors);
            Assert.Equal(200, plan.ProcessingDelayMs);
            Assert.Equal(360000, plan.WindowMs);
            Assert.Empty(plan.ConsumerSettings);
            Assert.False(plan.StopConfigured);
            Assert.False(plan.Zombie);
            Assert.False(plan.FencedEnding);
            Assert.Null(plan.GroupInstanceId);
        });
    }

    [Fact]
    public void Given_another_scenario_When_asked_for_the_plan_Then_it_is_not_cpu_bound_and_has_no_interval()
    {
        ConsumerProcessingPlan plan = Source("C02", "C0", "subject").GetPlan("C02", "C0")!;
        Assert.False(plan.CpuBound);
        Assert.Null(plan.ResourceIntervalMs);
    }

    [Fact]
    public void Given_a_cpu_bound_witness_plan_When_applied_Then_it_is_refused()
    {
        ConsumerProcessingPlan plan = Source("K02", "C0", "subject").GetPlan("K02", "C0")! with { };
        var harness = new ConsumerTestHarness();
        using (harness)
        {
            ConsumerProcessingOptions witness = ScenarioPlanSourceTests.Options("K02", "C0", "witness");
            Assert.Equal("consumer_plan_invalid", Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(witness, harness.CreateBaseline())).Message);
        }
    }

    [Fact]
    public void Given_a_cpu_source_advancing_1_ms_per_read_When_burning_200_ms_Then_it_ends_after_200_ms_of_cpu_without_any_delay()
    {
        var clock = new CountingClock();
        var runtime = new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) };
        CpuBurner.Burn(runtime, clock, 200, CancellationToken.None);
        Assert.True(runtime.CpuTime >= TimeSpan.FromMilliseconds(200) + runtime.Start, runtime.CpuTime.ToString());
        Assert.True(runtime.Start + TimeSpan.FromMilliseconds(200) <= runtime.LastRead);
        Assert.Equal(0, clock.Timers);
    }

    [Fact]
    public void Given_a_source_that_never_advances_When_the_token_is_cancelled_at_5_ms_Then_burning_ends_with_a_cancellation_within_16_ms()
    {
        var clock = new CountingClock();
        using var source = new CancellationTokenSource();
        var runtime = new FakeRuntime { Step = TimeSpan.Zero, OnRead = () => { clock.Advance(1); if (clock.Milliseconds >= 5) source.Cancel(); } };
        Exception? caught = Record.Exception(() => CpuBurner.Burn(runtime, clock, 200, source.Token));
        Assert.IsAssignableFrom<OperationCanceledException>(caught);
        Assert.InRange(clock.Milliseconds, 5, 16);
        Assert.Equal(0, clock.Timers);
    }

    [Fact]
    public async Task Given_a_cpu_bound_subject_When_it_processes_a_message_Then_it_burns_200_ms_of_cpu_and_writes_the_processed_row_after()
    {
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K02";
        harness.Options.Phase = "C0";
        harness.Options.JobName = "run1-c0-r2-consumer-subject";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = 1000, ProcessingDelayMs = 200, CpuBound = true, RecordsConsumerErrors = true };
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(5));
        var runtime = new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) };
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), runtime));
        var processed = Assert.Single(harness.Store.Processed);
        Assert.Equal(5, processed.GetProperty("offset").GetInt64());
        Assert.True(runtime.LastRead - runtime.Start >= TimeSpan.FromMilliseconds(200));
        Assert.True(harness.Calls.IndexOf("append:processed") > harness.Calls.IndexOf("consume"));
    }

    [Fact]
    public async Task Given_a_cpu_bound_subject_When_a_message_has_duration_0_Then_no_computation_runs()
    {
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K02";
        harness.Options.Phase = "C0";
        harness.Options.JobName = "run1-c0-r2-consumer-subject";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = new ConsumerProcessingPlan { ConfigurationId = "C0", WindowMs = 1000, ProcessingDelayMs = 0, CpuBound = true, RecordsConsumerErrors = true };
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(5));
        var runtime = new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) };
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), runtime));
        Assert.Single(harness.Store.Processed);
        Assert.Equal(0, runtime.CpuReads);
    }

    [Fact]
    public async Task Given_a_K02_witness_When_it_processes_a_message_Then_it_waits_with_the_profile_delay_and_never_reads_cpu_time()
    {
        using var harness = new ConsumerTestHarness();
        harness.Options.ScenarioId = "K02";
        harness.Options.Phase = "C0";
        harness.Options.Role = "witness";
        harness.Options.JobName = "run1-c0-r2-consumer-witness";
        harness.Options.PodName = harness.Options.JobName + "-abcde";
        harness.Plan = Source("K02", "C0", "witness").GetPlan("K02", "C0")! with { WindowMs = 1000 };
        harness.Recorded.Polls.Enqueue(() => ConsumerTestHarness.Message(5));
        harness.Clock.ExpectProcessingTimers(3); // The resource timer is 1 and the watchdog is 2; the processing delay is timer 3.
        var runtime = new FakeRuntime { Step = TimeSpan.FromMilliseconds(1) };
        Assert.Equal(0, await K02Run.RunAsync(harness, new FakeCgroup(), runtime));
        Assert.Single(harness.Store.Processed);
        Assert.Equal(0, runtime.CpuReads);
        Assert.False(harness.Plan.CpuBound);
        Assert.Equal(200, harness.Plan.ProcessingDelayMs);
    }

    private static ScenarioConsumerProcessingPlanSource Source(string scenario, string phase, string role) =>
        new(Microsoft.Extensions.Options.Options.Create(ScenarioPlanSourceTests.Options(scenario, phase, role)), AppContext.BaseDirectory);
}

// A clock whose time moves only when a test advances it, and that counts the timers made through it.
internal sealed class CountingClock : TimeProvider
{
    private long milliseconds;
    internal int Timers { get; private set; }
    internal long Milliseconds => Volatile.Read(ref milliseconds);
    internal void Advance(long amount) => Interlocked.Add(ref milliseconds, amount);
    public override long TimestampFrequency => 1000;
    public override long GetTimestamp() => Milliseconds;
    public override DateTimeOffset GetUtcNow() => DateTimeOffset.Parse("2026-11-15T00:00:00Z", CultureInfo.InvariantCulture).AddMilliseconds(Milliseconds);
    public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
    {
        Timers++;
        return base.CreateTimer(callback, state, dueTime, period);
    }
}

// A CPU-usage source that advances by Step on each read after the first, and reports what was read.
internal sealed class FakeRuntime : IProcessRuntime
{
    private TimeSpan now = TimeSpan.FromSeconds(10);
    internal TimeSpan Step { get; set; }
    internal Action? OnRead { get; set; }
    internal TimeSpan Start { get; } = TimeSpan.FromSeconds(10);
    internal TimeSpan LastRead { get; private set; } = TimeSpan.FromSeconds(10);
    internal int CpuReads { get; private set; }
    public TimeSpan CpuTime
    {
        get
        {
            OnRead?.Invoke();
            CpuReads++;
            LastRead = now;
            now += Step;
            return LastRead;
        }
    }
    public int ProcessorCount { get; set; } = 2;
    public int MinWorkerThreads { get; set; } = 2;
    public int MaxWorkerThreads { get; set; } = 32767;
}

// A cgroup whose limits are fixed and whose counters grow with each read.
internal sealed class FakeCgroup : ICgroupReader
{
    private long reads;
    internal CgroupLimits Limits { get; set; } = new(true, "40000 100000", "4294967296");
    internal List<CgroupCpuStat> Stats { get; } = [];
    internal int LimitReads { get; private set; }
    public CgroupLimits ReadLimits() { LimitReads++; return Limits; }
    public CgroupCpuStat ReadCpuStat()
    {
        reads++;
        var stat = new CgroupCpuStat(1000 * reads, 10 * reads, 4 * reads, 5000 * reads);
        Stats.Add(stat);
        return stat;
    }
}

// Runs the worker as the harness does, with a cgroup reader and a process runtime, which the harness does not pass.
internal static class K02Run
{
    internal static async Task<int> RunAsync(ConsumerTestHarness harness, ICgroupReader cgroup, IProcessRuntime runtime)
    {
        var worker = new ConsumerProcessingWorker(Microsoft.Extensions.Options.Options.Create(harness.Options),
            new ConsumerTestHarness.PlanSource(harness.Plan), harness.CreateBaseline,
            () => { return harness.Store; },
            harness.CreateConsumer,
            harness.Clock, code => harness.ExitCodes.Add(code), harness.SendSignal, harness.Error, cgroupReader: cgroup, processRuntime: runtime);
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
