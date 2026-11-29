#pragma warning disable CA1707
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects the production consumer plan source for C06 (the packaged scenario file, the subject and witness plans).
public sealed class ScenarioStaticPlanSourceTests
{
    private static ScenarioConsumerProcessingPlanSource Source(ConsumerProcessingOptions options) =>
        new(Microsoft.Extensions.Options.Options.Create(options), AppContext.BaseDirectory);

    [Theory]
    [InlineData("C0", "subject", null)]
    [InlineData("C0", "witness", null)]
    [InlineData("C1", "subject", "c06-subject")]
    [InlineData("C1", "witness", "c06-witness")]
    public void Given_C06_When_PlanBuilt_Then_RolesGetTheirInstanceIds(string phase, string role, string? instanceId)
    {
        bool subject = role == "subject";
        ConsumerProcessingPlan plan = Source(ScenarioPlanSourceTests.Options("C06", phase, role)).GetPlan("C06", phase)!;
        Assert.Equal(phase, plan.ConfigurationId);
        Assert.Equal(instanceId, plan.GroupInstanceId);
        Assert.Equal("cgrp", plan.DebugContexts);
        Assert.Equal(subject, plan.StopConfigured);
        Assert.Equal(subject ? "close" : null, plan.ShutdownMode);
        Assert.True(plan.RecordsConsumerErrors);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.SlowMessage);
        Assert.Equal(200, plan.ProcessingDelayMs);
        Assert.Equal(360000, plan.WindowMs);
        if (subject)
        {
            KeyValuePair<string, string> setting = Assert.Single(plan.ConsumerSettings);
            Assert.Equal(("session.timeout.ms", "120000"), (setting.Key, setting.Value));
        }
        else Assert.Empty(plan.ConsumerSettings);
    }

    [Theory]
    [InlineData("C0", "subject")]
    [InlineData("C0", "witness")]
    [InlineData("C1", "subject")]
    [InlineData("C1", "witness")]
    public void Given_C18_When_PlanBuilt_Then_GroupInstanceIdIsNull(string phase, string role) =>
        Assert.Null(Source(ScenarioPlanSourceTests.Options("C18", phase, role)).GetPlan("C18", phase)!.GroupInstanceId);

    [Theory]
    [InlineData("C0", "subject")]
    [InlineData("C0", "witness")]
    [InlineData("C1", "subject")]
    [InlineData("C1", "witness")]
    public void Given_C18_When_PlanBuilt_Then_DebugContextsIsNull(string phase, string role) =>
        Assert.Null(Source(ScenarioPlanSourceTests.Options("C18", phase, role)).GetPlan("C18", phase)!.DebugContexts);

    [Theory]
    [InlineData("C03", "C0", "subject")]
    [InlineData("C03", "C0", "witness")]
    [InlineData("C03", "C1", "subject")]
    [InlineData("C03", "C1", "witness")]
    [InlineData("C10", "C0", "subject")]
    [InlineData("C10", "C0", "witness")]
    [InlineData("C10", "C1", "subject")]
    [InlineData("C10", "C1", "witness")]
    [InlineData("C01", "C0", "subject")]
    [InlineData("C01", "C0", "witness")]
    [InlineData("C01", "C1", "subject")]
    [InlineData("C01", "C1", "witness")]
    public void Given_OtherConsumerItems_When_PlanBuilt_Then_DebugContextsIsNull(string scenario, string phase, string role) =>
        Assert.Null(Source(ScenarioPlanSourceTests.Options(scenario, phase, role)).GetPlan(scenario, phase)!.DebugContexts);

    [Fact]
    public void Given_BuildOutput_When_Listed_Then_C06ScenarioIsPresent() =>
        Assert.True(File.Exists(Path.Combine(AppContext.BaseDirectory, "scenarios/C06/scenario.yaml")));
}
