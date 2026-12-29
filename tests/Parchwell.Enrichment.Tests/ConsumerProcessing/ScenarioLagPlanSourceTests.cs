#pragma warning disable CA1707
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects the production consumer plan source and the member identity for H02 (plan h02-run 3B.2, test W3): both members run the baseline, in C0 alone.
public sealed class ScenarioLagPlanSourceTests
{
    private static ScenarioConsumerProcessingPlanSource Source(ConsumerProcessingOptions options) =>
        new(Microsoft.Extensions.Options.Options.Create(options), AppContext.BaseDirectory);

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_H02_C0_When_asked_for_the_plan_Then_it_holds_the_delay_and_the_window_and_nothing_else(string role)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("H02", "C0", role);
        Assert.Null(Record.Exception(options.Validate));
        ConsumerProcessingPlan plan = Source(options).GetPlan("H02", "C0")!;
        Assert.Equal(("C0", 4500, 900000), (plan.ConfigurationId, plan.ProcessingDelayMs, plan.WindowMs));
        Assert.Null(plan.SlowMessage);
        Assert.Null(plan.KillCount);
        Assert.False(plan.StopConfigured);
        Assert.Null(plan.ShutdownMode);
        Assert.False(plan.RecordsConsumerErrors);
        Assert.False(plan.RecordsConnections);
        Assert.Null(plan.IdlePauses);
        Assert.False(plan.Zombie);
        Assert.False(plan.FencedEnding);
        Assert.Null(plan.GroupInstanceId);
        Assert.Null(plan.DebugContexts);
        Assert.False(plan.CpuBound);
        Assert.Null(plan.ResourceIntervalMs);
        Assert.Null(plan.CommitMode);
        Assert.False(plan.RecordsCommitStatistics);
        Assert.Empty(plan.ConsumerSettings);
    }

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_H02_C1_When_validated_or_asked_for_the_plan_Then_it_is_refused(string role)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("H02", "C1", role);
        Assert.Equal("consumer_identity_invalid", Assert.Throws<InvalidOperationException>(options.Validate).Message);
        Assert.Null(Source(options).GetPlan("H02", "C1"));
    }
}
