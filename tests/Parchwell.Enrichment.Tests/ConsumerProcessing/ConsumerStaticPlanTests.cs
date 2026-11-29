#pragma warning disable CA1707
using System.Globalization;
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Enrichment.ConsumerProcessing;
using Xunit;

namespace Parchwell.Enrichment.Tests.ConsumerProcessing;

// Protects the static-member rules of the plan: the group.instance.id and debug checks, the absence of each when the plan leaves it null, and the registration marker.
public sealed class ConsumerStaticPlanTests
{
    private static readonly DateTimeOffset Time = DateTimeOffset.Parse("2026-11-29T10:00:05Z", CultureInfo.InvariantCulture);

    private static ConsumerProcessingPlan Plan(string? instanceId) => new() { ConfigurationId = "C1", WindowMs = 1000, GroupInstanceId = instanceId };

    [Theory]
    [InlineData("a", true)]
    [InlineData("c06-subject", true)]
    [InlineData("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", true)]
    [InlineData("", false)]
    [InlineData("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", false)]
    [InlineData("C06-subject", false)]
    [InlineData("c06_subject", false)]
    [InlineData("c06 subject", false)]
    public void Given_GroupInstanceId_When_Applied_Then_SetOrRejected(string instanceId, bool valid)
    {
        Assert.Equal(64, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".Length);
        var configuration = new ConsumerConfig();
        ConsumerProcessingPlan plan = Plan(instanceId);
        if (valid)
        {
            plan.ApplyAndValidate(ConsumerTestHarness.ValidOptions(), configuration);
            Assert.Equal(instanceId, configuration.GroupInstanceId);
        }
        else
        {
            Assert.Equal("consumer_plan_invalid", Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(ConsumerTestHarness.ValidOptions(), configuration)).Message);
            Assert.Null(configuration.Get("group.instance.id"));
        }
    }

    [Fact]
    public void Given_NoGroupInstanceId_When_Applied_Then_NotSet()
    {
        var configuration = new ConsumerConfig();
        Plan(null).ApplyAndValidate(ConsumerTestHarness.ValidOptions(), configuration);
        Assert.Null(configuration.Get("group.instance.id"));
    }

    [Fact]
    public void Given_GroupInstanceIdAsSetting_When_Applied_Then_NotSupported()
    {
        ConsumerProcessingPlan plan = Plan(null) with
        {
            ConsumerSettings = new Dictionary<string, string>(StringComparer.Ordinal) { ["group.instance.id"] = "c06-subject" }
        };
        Assert.Equal("consumer_setting_not_supported",
            Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(ConsumerTestHarness.ValidOptions(), new ConsumerConfig())).Message);
    }

    [Theory]
    [InlineData("cgrp", true)]
    [InlineData("all", false)]
    [InlineData("cgrp,topic", false)]
    [InlineData("CGRP", false)]
    [InlineData("", false)]
    public void Given_DebugContexts_When_Applied_Then_SetOrRejected(string contexts, bool valid)
    {
        var configuration = new ConsumerConfig();
        ConsumerProcessingPlan plan = Plan(null) with { DebugContexts = contexts };
        if (valid)
        {
            plan.ApplyAndValidate(ConsumerTestHarness.ValidOptions(), configuration);
            Assert.Equal("cgrp", configuration.Get("debug"));
        }
        else
        {
            Assert.Equal("consumer_plan_invalid", Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(ConsumerTestHarness.ValidOptions(), configuration)).Message);
            Assert.Null(configuration.Get("debug"));
        }
    }

    [Fact]
    public void Given_NoDebugContexts_When_Applied_Then_NotSet()
    {
        var configuration = new ConsumerConfig();
        Plan(null).ApplyAndValidate(ConsumerTestHarness.ValidOptions(), configuration);
        Assert.Null(configuration.Get("debug"));
    }

    [Fact]
    public void Given_DebugAsSetting_When_Applied_Then_NotSupported()
    {
        ConsumerProcessingPlan plan = Plan(null) with
        {
            ConsumerSettings = new Dictionary<string, string>(StringComparer.Ordinal) { ["debug"] = "cgrp" }
        };
        Assert.Equal("consumer_setting_not_supported",
            Assert.Throws<InvalidOperationException>(() => plan.ApplyAndValidate(ConsumerTestHarness.ValidOptions(), new ConsumerConfig())).Message);
    }

    [Fact]
    public void Given_StaticPlan_When_Registered_Then_EffectiveSettingsHoldInstanceId()
    {
        ConsumerProcessingOptions options = ConsumerTestHarness.ValidOptions();
        var configuration = new ConsumerConfig();
        ConsumerProcessingPlan debugPlan = Plan("c06-subject") with { DebugContexts = "cgrp" };
        debugPlan.ApplyAndValidate(options, configuration);
        using (JsonDocument document = JsonDocument.Parse(ConsumerRecordCodec.Registration(options, debugPlan, configuration, Time)))
        {
            JsonElement settings = document.RootElement.GetProperty("effective_settings");
            Assert.Equal("c06-subject", settings.GetProperty("group.instance.id").GetString());
            Assert.Equal("cgrp", settings.GetProperty("debug").GetString());
        }
        var dynamicConfiguration = new ConsumerConfig();
        Plan(null).ApplyAndValidate(options, dynamicConfiguration);
        using JsonDocument without = JsonDocument.Parse(ConsumerRecordCodec.Registration(options, Plan(null), dynamicConfiguration, Time));
        Assert.False(without.RootElement.GetProperty("effective_settings").TryGetProperty("group.instance.id", out _));
        Assert.False(without.RootElement.GetProperty("effective_settings").TryGetProperty("debug", out _));
    }
}
