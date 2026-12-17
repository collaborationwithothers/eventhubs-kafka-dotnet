using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707 // Repository test naming convention.

// Protects the production consumer verification plan source for K02 (plan k02-run of issue 922, 3D.1, test V1): one subject instance, the definition's window and the subject's CPU limit,
// with no kill count, stop, slow message, rebalance window or member window, and the chart budgets accepting each plan.
[Collection("VerifierEnvironment")]
public sealed class ScenarioCpuVerificationPlanSourceTests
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
    [InlineData("C0", 1500)]
    [InlineData("C1", 200)]
    public void Given_K02_When_the_production_source_is_asked_Then_it_returns_the_cpu_plan_and_the_chart_budgets_accept_it(string phase, int limit)
    {
        VerifierHostOptions options = Options("K02", phase);
        Assert.True(Source(options).TryGetPlan("K02", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((limit, 480000, 1), (plan!.SubjectCpuLimitMillicores, plan.WindowMs, plan.SubjectInstances));
        Assert.Null(plan.KillCount);
        Assert.Null(plan.SlowMessageMode);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.RebalanceWindowMs);
        Assert.Null(plan.MemberWindowMs);
        Assert.Null(plan.OverlapConfirmed);
        Assert.Null(plan.ZombieSettings);
        Assert.False(plan.FencedEnding);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K02_When_the_settings_are_read_Then_both_members_hold_the_baseline_settings(string phase)
    {
        Assert.True(Source(Options("K02", phase)).TryGetPlan("K02", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(plan!.WitnessSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal), plan.SubjectSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.DoesNotContain("debug", plan.SubjectSettings.Keys);
        Assert.DoesNotContain("group.instance.id", plan.SubjectSettings.Keys);
    }

    [Fact]
    public void Given_K02C2_When_the_production_source_is_asked_Then_it_has_no_plan()
    {
        Assert.False(Source(Options("K02", "C2")).TryGetPlan("K02", "C2", out ConsumerVerificationPlan? plan));
        Assert.Null(plan);
    }

    [Fact]
    public void Given_a_cpu_plan_with_a_slow_message_or_a_second_instance_or_no_limit_When_validated_Then_it_is_rejected()
    {
        VerifierHostOptions options = Options("K02", "C1");
        Assert.True(Source(options).TryGetPlan("K02", "C1", out ConsumerVerificationPlan? plan));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { SlowMessageMode = "inline" }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { SubjectInstances = 2, MemberWindowMs = 1000 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { SubjectCpuLimitMillicores = null }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { SubjectCpuLimitMillicores = 0 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { KillCount = 5 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { ShutdownMode = "close" }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { RebalanceWindowMs = 1000 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { WindowMs = null }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { FencedEnding = true }, options));
    }
}
#pragma warning restore CA1707
