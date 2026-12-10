#pragma warning disable CA1707
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects the plan source for C14: the zombie's null group.instance.id and baseline settings, the static members of C1 and the subject's fenced ending.
public sealed class ScenarioC14PlanSourceTests
{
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
        Assert.Equal("120000", Assert.Single(plan.ConsumerSettings).Value);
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
}
