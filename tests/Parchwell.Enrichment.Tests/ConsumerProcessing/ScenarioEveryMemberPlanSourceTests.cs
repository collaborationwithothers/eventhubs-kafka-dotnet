#pragma warning disable CA1707
using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Enrichment.ConsumerProcessing;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects the production consumer plan source for C02 and C07 (the packaged scenario files): the configuration's replacement reaches every member,
// the witness included, and the witness of every other item keeps the baseline settings (ADR-022 Amendment 2, "Group settings").
public sealed class ScenarioEveryMemberPlanSourceTests
{
    private static ScenarioConsumerProcessingPlanSource Source(ConsumerProcessingOptions options) =>
        new(Microsoft.Extensions.Options.Options.Create(options), AppContext.BaseDirectory);

    [Theory]
    [InlineData("subject", "C1", "close", true)]
    [InlineData("witness", "C1", null, false)]
    [InlineData("subject", "C0", "close", true)]
    [InlineData("witness", "C0", null, false)]
    public void Given_C02_role_and_phase_When_asked_for_the_plan_Then_C1_gives_both_members_the_heartbeat_and_only_the_subject_the_stop(string role, string phase, string? mode, bool stop)
    {
        ConsumerProcessingPlan plan = Source(ScenarioPlanSourceTests.Options("C02", phase, role)).GetPlan("C02", phase)!;
        Assert.Equal(phase, plan.ConfigurationId);
        Assert.Equal(stop, plan.StopConfigured);
        Assert.Equal(mode, plan.ShutdownMode);
        Assert.True(plan.RecordsConsumerErrors);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.SlowMessage);
        Assert.Null(plan.GroupInstanceId);
        Assert.Null(plan.DebugContexts);
        Assert.Equal(200, plan.ProcessingDelayMs);
        Assert.Equal(360000, plan.WindowMs);
        if (phase == "C1") Assert.Equal([KeyValuePair.Create("heartbeat.interval.ms", "10000")], plan.ConsumerSettings);
        else Assert.Empty(plan.ConsumerSettings);
    }

    // c07-run T1-4: both members of C07 carry the cooperative-sticky assignor in C1 and the baseline in C0; only the subject carries the stop.
    [Theory]
    [InlineData("subject", "C1", "close", true)]
    [InlineData("witness", "C1", null, false)]
    [InlineData("subject", "C0", "close", true)]
    [InlineData("witness", "C0", null, false)]
    public void Given_C07_role_and_phase_When_asked_for_the_plan_Then_C1_gives_both_members_the_assignor_and_only_the_subject_the_stop(string role, string phase, string? mode, bool stop)
    {
        ConsumerProcessingPlan plan = Source(ScenarioPlanSourceTests.Options("C07", phase, role)).GetPlan("C07", phase)!;
        Assert.Equal(phase, plan.ConfigurationId);
        Assert.Equal(stop, plan.StopConfigured);
        Assert.Equal(mode, plan.ShutdownMode);
        Assert.True(plan.RecordsConsumerErrors);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.SlowMessage);
        Assert.Null(plan.GroupInstanceId);
        Assert.Null(plan.DebugContexts);
        Assert.Equal(100, plan.ProcessingDelayMs);
        Assert.Equal(900000, plan.WindowMs);
        if (phase == "C1") Assert.Equal([KeyValuePair.Create("partition.assignment.strategy", "cooperative-sticky")], plan.ConsumerSettings);
        else Assert.Empty(plan.ConsumerSettings);
    }

    [Theory]
    [InlineData("C2")]
    [InlineData("probe")]
    public void Given_a_configuration_C07_does_not_have_When_asked_for_the_plan_Then_it_returns_null(string phase) =>
        Assert.Null(Source(ScenarioPlanSourceTests.Options("C07", "C0", "subject")).GetPlan("C07", phase));

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_C07_C1_plan_When_applied_to_the_baseline_configuration_Then_the_member_assignor_is_cooperative_sticky(string role)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("C07", "C1", role);
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.EnrichmentConsumer, baseline =>
        {
            baseline.NamespaceName = options.NamespaceName;
            baseline.ClientId = options.PodName;
            baseline.EnrichmentGroupId = options.GroupId;
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        ConsumerConfig configuration = provider.GetRequiredService<KafkaConfigurationFactory>().CreateEnrichmentConsumer().Configuration;
        Assert.Equal("range,roundrobin", configuration.Get("partition.assignment.strategy"));
        Source(options).GetPlan("C07", "C1")!.ApplyAndValidate(options, configuration);
        Assert.Equal("cooperative-sticky", configuration.Get("partition.assignment.strategy"));
        Assert.Equal(30000, configuration.SessionTimeoutMs);
    }

    [Theory]
    [InlineData("cooperative-sticky", true)]
    [InlineData("range", false)]
    [InlineData("roundrobin", false)]
    [InlineData("range,roundrobin", false)]
    [InlineData("cooperative-sticky,range", false)]
    [InlineData("", false)]
    public void Given_an_assignment_strategy_When_the_plan_is_applied_Then_only_cooperative_sticky_is_valid(string value, bool valid)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("C07", "C1", "witness");
        var plan = new ConsumerProcessingPlan
        {
            ConfigurationId = "C1", WindowMs = 900000,
            ConsumerSettings = new Dictionary<string, string> { ["partition.assignment.strategy"] = value }
        };
        var configuration = new ConsumerConfig();
        if (valid) plan.ApplyAndValidate(options, configuration);
        else Assert.Equal("consumer_plan_invalid", Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(options, configuration)).Message);
    }

    [Theory]
    [InlineData("C04", "C1", "witness")]
    [InlineData("C06", "C0", "witness")]
    [InlineData("C06", "C1", "witness")]
    [InlineData("C01", "C1", "witness")]
    [InlineData("C18", "C1", "witness")]
    [InlineData("C03", "C1", "witness")]
    [InlineData("C10", "C1", "witness")]
    public void Given_another_item_When_asked_for_the_witness_plan_Then_it_keeps_the_baseline_settings(string scenario, string phase, string role)
    {
        ConsumerProcessingPlan plan = Source(ScenarioPlanSourceTests.Options(scenario, phase, role)).GetPlan(scenario, phase)!;
        Assert.Empty(plan.ConsumerSettings);
    }

    [Theory]
    [InlineData("C2")]
    [InlineData("probe")]
    public void Given_a_configuration_C02_does_not_have_When_asked_for_the_plan_Then_it_returns_null(string phase) =>
        Assert.Null(Source(ScenarioPlanSourceTests.Options("C02", "C0", "subject")).GetPlan("C02", phase));

    [Theory]
    [InlineData("subject")]
    [InlineData("witness")]
    public void Given_C02_C1_plan_When_applied_to_the_baseline_configuration_Then_the_member_heartbeat_is_10000_and_the_session_timeout_stays_30000(string role)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("C02", "C1", role);
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.EnrichmentConsumer, baseline =>
        {
            baseline.NamespaceName = options.NamespaceName;
            baseline.ClientId = options.PodName;
            baseline.EnrichmentGroupId = options.GroupId;
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        ConsumerConfig configuration = provider.GetRequiredService<KafkaConfigurationFactory>().CreateEnrichmentConsumer().Configuration;
        Assert.Equal(3000, configuration.HeartbeatIntervalMs);
        Source(options).GetPlan("C02", "C1")!.ApplyAndValidate(options, configuration);
        Assert.Equal(10000, configuration.HeartbeatIntervalMs);
        Assert.Equal(30000, configuration.SessionTimeoutMs);
    }

    [Theory]
    [InlineData("1", true)]
    [InlineData("3600000", true)]
    [InlineData("0", false)]
    [InlineData("3600001", false)]
    [InlineData("x", false)]
    public void Given_a_heartbeat_interval_When_the_plan_is_applied_Then_only_an_integer_from_1_to_3600000_is_valid(string value, bool valid)
    {
        ConsumerProcessingOptions options = ScenarioPlanSourceTests.Options("C02", "C1", "witness");
        var plan = new ConsumerProcessingPlan
        {
            ConfigurationId = "C1", WindowMs = 360000,
            ConsumerSettings = new Dictionary<string, string> { ["heartbeat.interval.ms"] = value }
        };
        var configuration = new ConsumerConfig();
        if (valid) plan.ApplyAndValidate(options, configuration);
        else Assert.Equal("consumer_plan_invalid", Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(options, configuration)).Message);
    }
}
