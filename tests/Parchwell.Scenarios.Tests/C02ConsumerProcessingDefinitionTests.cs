using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for C02: the committed file, its two close stops, its heartbeat replacement,
// the every-member flag that only C02 sets, and the override entry that admits heartbeat.interval.ms for C02.
[Trait("Category", "Unit")]
public sealed class C02ConsumerProcessingDefinitionTests
{
    private const string ProfileSlug = "c01-consumer";
    private const string C1Replacement = "  C1:\n    EnrichmentConsumer:\n      heartbeat.interval.ms: 10000\n";

    [Fact]
    public async Task Given_CommittedC02File_When_Loading_Then_ExposesTwoCloseStopsTheWindowAndTheEveryMemberFlag()
    {
        var loaded = await Load(Text("scenarios/C02/scenario.yaml"));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(360000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(2, processing.Stops.Count);
        Assert.Equal(new ConsumerStopDeclaration(60000, "close"), processing.Stops["C0"]);
        Assert.Equal(new ConsumerStopDeclaration(60000, "close"), processing.Stops["C1"]);
        Assert.True(processing.EveryMemberSettings);
        Assert.Empty(processing.Configurations);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.SubjectInstances);
        Assert.Empty(processing.StaticMemberships);
        Assert.Empty(processing.DebugContexts);
        Assert.Empty(processing.Pauses);
        Assert.Empty(loaded.Definition.Configurations["C0"].Overrides);
        var replacement = Assert.Single(Assert.Single(loaded.Definition.Configurations["C1"].Overrides).Value);
        Assert.Equal(("heartbeat.interval.ms", "10000"), (replacement.Key, replacement.Value.Value));
    }

    [Fact]
    public async Task Given_CommittedC02File_When_Resolving_Then_OnlyC1ReplacesTheHeartbeatInterval()
    {
        var loaded = await Load(Text("scenarios/C02/scenario.yaml"));
        using var services = ScenarioTestData.Provider(KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer, KafkaClientRole.VerifierConsumer);
        var resolved = new ScenarioResolver(services.GetRequiredService<KafkaConfigurationFactory>()).Resolve(loaded);
        var c0 = resolved.Configurations["C0"].Roles[KafkaClientRole.EnrichmentConsumer].Settings;
        var c1 = resolved.Configurations["C1"].Roles[KafkaClientRole.EnrichmentConsumer].Settings;
        Assert.DoesNotContain(c0, pair => pair.Value.Override is not null);
        Assert.Equal("3000", c0["heartbeat.interval.ms"].Value);
        Assert.Equal("30000", c0["session.timeout.ms"].Value);
        Assert.Equal("10000", c1["heartbeat.interval.ms"].Value);
        Assert.Equal("30000", c1["session.timeout.ms"].Value);
        Assert.Equal("heartbeat.interval.ms", Assert.Single(c1, pair => pair.Value.Override is not null).Key);
        Assert.Equal("C02", c1["heartbeat.interval.ms"].Override!.ScenarioId);
    }

    [Theory]
    [InlineData("C01", "c01-consumer")]
    [InlineData("C03", "c03-consumer")]
    [InlineData("C04", "c04-consumer")]
    [InlineData("C06", "c01-consumer")]
    [InlineData("C10", "c03-consumer")]
    [InlineData("C18", "c01-consumer")]
    public async Task Given_AnotherConsumerItem_When_Loading_Then_TheEveryMemberFlagIsFalse(string item, string profile)
    {
        var source = new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", Text($"scenarios/{item}/scenario.yaml")),
            ($"scenarios/profiles/{profile}.yaml", Text($"scenarios/profiles/{profile}.yaml")));
        var loaded = await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
        Assert.False(loaded.Definition.ConsumerProcessing!.EveryMemberSettings);
    }

    [Fact]
    public async Task Given_C18CloseWithDispose_When_Loading_Then_C18sC1StillRequiresDispose()
    {
        var source = new InMemoryScenarioSource(("scenarios/C18/scenario.yaml", Text("scenarios/C18/scenario.yaml")),
            ($"scenarios/profiles/{ProfileSlug}.yaml", Text($"scenarios/profiles/{ProfileSlug}.yaml")));
        var loaded = await ScenarioTestData.Loader(source).LoadAsync("C18", TestContext.Current.CancellationToken);
        Assert.Equal("close", loaded.Definition.ConsumerProcessing!.Stops["C0"].ShutdownMode);
        Assert.Equal("dispose", loaded.Definition.ConsumerProcessing.Stops["C1"].ShutdownMode);
    }

    [Fact]
    public async Task Given_C02WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text("scenarios/C02/scenario.yaml");
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    [Fact]
    public async Task Given_C1StopWithDispose_When_Loading_Then_LiteralAtTheShutdownMode()
    {
        string yaml = Replace(Text("scenarios/C02/scenario.yaml"), "C1:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}",
            "C1:\n      stop: {after_start_line_ms: 60000, shutdown_mode: dispose}");
        await AssertOnly("consumer_processing_literal", "consumer_processing.configurations.C1.stop.shutdown_mode", yaml);
    }

    [Fact]
    public async Task Given_C0StopWithDispose_When_Loading_Then_LiteralAtTheShutdownMode()
    {
        string yaml = Replace(Text("scenarios/C02/scenario.yaml"), "C0:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}",
            "C0:\n      stop: {after_start_line_ms: 60000, shutdown_mode: dispose}");
        await AssertOnly("consumer_processing_literal", "consumer_processing.configurations.C0.stop.shutdown_mode", yaml);
    }

    [Theory]
    [InlineData("after_start_line_ms: 59999")]
    [InlineData("after_start_line_ms: 60001")]
    public async Task Given_StopTimeOffThe60000Literal_When_Loading_Then_LiteralAtTheStopTime(string stop)
    {
        string yaml = Replace(Text("scenarios/C02/scenario.yaml"), "C1:\n      stop: {after_start_line_ms: 60000,", "C1:\n      stop: {" + stop + ",");
        await AssertOnly("consumer_processing_literal", "consumer_processing.configurations.C1.stop.after_start_line_ms", yaml);
    }

    public static TheoryData<string, string, string> WrongReplacements() => new()
    {
        { "C1 replaces nothing", C1Replacement, "  C1: {}\n" },
        { "C0 replaces the heartbeat interval", "  C0: {}\n", "  C0:\n    EnrichmentConsumer:\n      heartbeat.interval.ms: 10000\n" },
        { "C1 heartbeat 10001", C1Replacement, "  C1:\n    EnrichmentConsumer:\n      heartbeat.interval.ms: 10001\n" },
        { "C1 heartbeat 9999", C1Replacement, "  C1:\n    EnrichmentConsumer:\n      heartbeat.interval.ms: 9999\n" },
        { "C1 adds the session timeout", C1Replacement, C1Replacement + "      session.timeout.ms: 45000\n" }
    };

    [Theory]
    [MemberData(nameof(WrongReplacements))]
    public async Task Given_WrongReplacements_When_Loading_Then_Experiment(string name, string from, string to)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text("scenarios/C02/scenario.yaml"), from, to));
    }

    // The loader holds C02 to its one fixed replacement, so these cases load a plain definition (no consumer_processing) and resolve it under the id C02.
    private const string ResolverDefinition = """
        schema_version: 1
        id: C05
        baseline: Parchwell.Kafka
        roles:
          - LoadGenProducer
          - EnrichmentConsumer
        profile: profiles/saturation-ramp.yaml
        configurations:
          C0: {}
          C1:
            EnrichmentConsumer:
              heartbeat.interval.ms: 10000
        fault:
          live: {kind: none}
          component: {kind: none}
        repeats: 5
        gate: {kind: none}
        measures:
          - {id: client.fatal_error, role: LoadGenProducer}

        """;

    [Theory]
    [InlineData("heartbeat.interval.ms: 1", "")]
    [InlineData("heartbeat.interval.ms: 10000", "")]
    [InlineData("heartbeat.interval.ms: 3600000", "")]
    [InlineData("heartbeat.interval.ms: 0", "setting_out_of_range")]
    [InlineData("heartbeat.interval.ms: 3600001", "setting_out_of_range")]
    [InlineData("heartbeat.interval.ms: 3000", "no_op_override")]
    [InlineData("heartbeat.interval.ms: omit", "setting_out_of_range")]
    [InlineData("heartbeat.interval.ms: \"10000\"", "int32_required")]
    public async Task Given_HeartbeatIntervalOverride_When_ResolvingUnderC02_Then_TheResolverAppliesTheIntegerRange(string setting, string code)
    {
        string yaml = Replace(ResolverDefinition, "heartbeat.interval.ms: 10000", setting);
        string actual = "";
        try
        {
            var source = new InMemoryScenarioSource(("scenarios/C05/scenario.yaml", yaml), ("scenarios/profiles/saturation-ramp.yaml", Text("scenarios/profiles/saturation-ramp.yaml")));
            var loaded = await ScenarioTestData.Loader(source).LoadAsync("C05", TestContext.Current.CancellationToken);
            var asC02 = new LoadedScenario(loaded.Definition with { Id = "C02" }, loaded.Profile);
            using var services = ScenarioTestData.Provider(KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer);
            new ScenarioResolver(services.GetRequiredService<KafkaConfigurationFactory>()).Resolve(asC02);
        }
        catch (ScenarioValidationException error)
        {
            actual = error.Diagnostics[0].Code;
        }
        Assert.Equal(code, actual);
    }

    private static async Task AssertOnly(string code, string path, string yaml)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        Assert.NotEmpty(error.Diagnostics);
        Assert.All(error.Diagnostics, diagnostic => Assert.Equal((code, path), (diagnostic.Code, diagnostic.FieldPath)));
    }

    private static string Replace(string text, string from, string to)
    {
        Assert.Equal(1, text.Split(from, StringSplitOptions.None).Length - 1);
        return text.Replace(from, to, StringComparison.Ordinal);
    }

    private static string Root()
    {
        string root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "Parchwell.slnx"))) root = Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        return root;
    }

    private static string Text(string path) => File.ReadAllText(Path.Combine(Root(), path));

    private static async Task<LoadedScenario> Load(string yaml)
    {
        var source = new InMemoryScenarioSource(("scenarios/C02/scenario.yaml", yaml), ($"scenarios/profiles/{ProfileSlug}.yaml", Text($"scenarios/profiles/{ProfileSlug}.yaml")));
        return await ScenarioTestData.Loader(source).LoadAsync("C02", TestContext.Current.CancellationToken);
    }
}
