#pragma warning disable CA1707
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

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
    public void Given_the_K03_zombie_role_When_validated_Then_the_options_are_refused()
    {
        Assert.Equal("consumer_identity_invalid", Assert.Throws<InvalidOperationException>(ScenarioPlanSourceTests.Options("K03", "C0", "zombie").Validate).Message);
    }
}
