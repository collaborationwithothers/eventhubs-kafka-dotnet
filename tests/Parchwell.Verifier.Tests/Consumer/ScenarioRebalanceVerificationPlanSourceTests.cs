using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707 // Repository test naming convention.

// Protects the production consumer verification plan source for C04 (plan c04-run 3D.2): three subject instances with the kill count in C0, one in C1, the window that bounds the
// rebalance counts, and the debug contexts every member holds, with the chart budgets accepting each plan.
[Collection("VerifierEnvironment")]
public sealed class ScenarioRebalanceVerificationPlanSourceTests
{
    private static VerifierHostOptions Options(string scenario, string phase)
    {
        VerifierHostOptions options = VerifierHostTestOptions.ValidOptions("verify");
        options.Mode = "consumer-verify";
        options.ScenarioId = scenario;
        options.Phase = phase;
        options.ConfigurationId = phase;
        options.ConsumerRecordContainer = "consumer-record";
        options.CleanupTimeout = TimeSpan.FromSeconds(10);
        options.IoTimeout = TimeSpan.FromSeconds(10);
        options.TokenTimeout = TimeSpan.FromSeconds(10);
        options.MetadataTimeout = TimeSpan.FromSeconds(10);
        options.WatermarkTimeout = TimeSpan.FromSeconds(10);
        options.BlobIoTimeout = TimeSpan.FromSeconds(30);
        options.SafetyStop = TimeSpan.FromMinutes(10);
        options.ProcessLifetime = TimeSpan.FromMinutes(12);
        return options;
    }

    private static ScenarioConsumerVerificationPlanSource Source(VerifierHostOptions options) => new(options, new() { MaxDocumentCharacters = 1048576, MaxNestingDepth = 32, MaxScalarCharacters = 65536, MaxParserEvents = 100000 }, AppContext.BaseDirectory);

    [Theory]
    [InlineData("C0", 20, 3)]
    [InlineData("C1", null, 1)]
    public void Given_C04_When_the_production_source_is_asked_Then_it_returns_the_rebalance_plan_and_the_chart_budgets_accept_it(string phase, int? killCount, int instances)
    {
        VerifierHostOptions options = Options("C04", phase);
        Assert.True(Source(options).TryGetPlan("C04", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((killCount, instances, 420000, "cgrp"), (plan!.KillCount, plan.SubjectInstances, plan.RebalanceWindowMs, plan.DebugContexts));
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.SlowMessageMode);
        Assert.Null(plan.MemberWindowMs);
        Assert.Null(plan.SubjectInstanceId);
        Assert.Null(plan.WitnessInstanceId);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0", "30000")]
    [InlineData("C1", "6000")]
    public void Given_C04_When_the_settings_are_read_Then_every_member_holds_debug_and_the_witness_keeps_the_baseline_session_timeout(string phase, string subjectSession)
    {
        Assert.True(Source(Options("C04", phase)).TryGetPlan("C04", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal("cgrp", plan!.SubjectSettings["debug"]);
        Assert.Equal("cgrp", plan.WitnessSettings["debug"]);
        Assert.Equal(subjectSession, plan.SubjectSettings["session.timeout.ms"]);
        Assert.Equal("30000", plan.WitnessSettings["session.timeout.ms"]);
        Assert.DoesNotContain("group.instance.id", plan.SubjectSettings.Keys);
    }

    // V3: the C02 witness runs the configuration's replaced setting, the C04 witness keeps the baseline (ADR-022 Amendment 2, "Group settings").
    [Theory]
    [InlineData("C0", "3000")]
    [InlineData("C1", "10000")]
    public void Given_C02_When_the_production_source_is_asked_Then_every_member_expects_the_configurations_heartbeat_interval(string phase, string heartbeat)
    {
        VerifierHostOptions options = Options("C02", phase);
        Assert.True(Source(options).TryGetPlan("C02", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(heartbeat, plan!.SubjectSettings["heartbeat.interval.ms"]);
        Assert.Equal(heartbeat, plan.WitnessSettings["heartbeat.interval.ms"]);
        Assert.Equal("30000", plan.SubjectSettings["session.timeout.ms"]);
        Assert.Equal("30000", plan.WitnessSettings["session.timeout.ms"]);
        Assert.Equal("close", plan.ShutdownMode);
        Assert.Null(plan.KillCount);
        Assert.Equal(1, plan.SubjectInstances);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Fact]
    public void Given_C02_When_the_witness_settings_are_read_Then_they_equal_the_subjects_settings_in_both_configurations()
    {
        foreach (string phase in new[] { "C0", "C1" })
        {
            Assert.True(Source(Options("C02", phase)).TryGetPlan("C02", phase, out ConsumerVerificationPlan? plan));
            Assert.Equal(plan!.SubjectSettings.OrderBy(p => p.Key, StringComparer.Ordinal), plan.WitnessSettings.OrderBy(p => p.Key, StringComparer.Ordinal));
        }
    }

    [Theory]
    [InlineData(3, 20, true)]
    [InlineData(4, 20, false)]
    [InlineData(0, 20, false)]
    [InlineData(2, null, false)]
    [InlineData(1, null, true)]
    public void Given_a_rebalance_plan_When_the_instance_count_and_kill_count_vary_Then_only_one_to_three_instances_with_a_kill_count_when_several_are_valid(int instances, int? killCount, bool valid)
    {
        VerifierHostOptions options = Options("C04", "C0");
        Assert.True(Source(options).TryGetPlan("C04", "C0", out ConsumerVerificationPlan? plan));
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan! with { SubjectInstances = instances, KillCount = killCount }, options));
    }

    [Fact]
    public void Given_a_rebalance_plan_When_a_stop_or_member_window_field_is_added_Then_it_is_invalid()
    {
        VerifierHostOptions options = Options("C04", "C0");
        Assert.True(Source(options).TryGetPlan("C04", "C0", out ConsumerVerificationPlan? plan));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { ShutdownMode = "close" }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { MemberWindowMs = 360000 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { WindowMs = 360000, SlowMessageMode = "inline" }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { RebalanceWindowMs = 0 }, options));
        Assert.True(ConsumerPlanValidation.IsValid(plan with { RebalanceWindowMs = 1 }, options));
    }

    [Fact]
    public void Given_C04_When_a_plan_without_a_rebalance_window_has_three_instances_Then_it_is_invalid()
    {
        VerifierHostOptions options = Options("C04", "C0");
        Assert.True(Source(options).TryGetPlan("C04", "C0", out ConsumerVerificationPlan? plan));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { RebalanceWindowMs = null }, options));
    }
}
