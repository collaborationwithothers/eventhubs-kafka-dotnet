using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for C07: the committed file, its close stop at 180000 ms, its overlap at 60000 ms,
// its two subject instances, its one cooperative-sticky replacement, and the override entry that admits partition.assignment.strategy for C07.
[Trait("Category", "Unit")]
public sealed class C07ConsumerProcessingDefinitionTests
{
    private const string Profile = "c07-consumer";
    private const string C1Marker = "    C1:\n      stop";

    [Fact]
    public async Task Given_CommittedC07File_When_Loading_Then_ExposesTheStopTheOverlapTheInstancesAndTheWindow()
    {
        var loaded = await Load(Text("scenarios/C07/scenario.yaml"));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(900000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        foreach (string configuration in new[] { "C0", "C1" })
        {
            Assert.Equal(new ConsumerStopDeclaration(180000, "close"), processing.Stops[configuration]);
            Assert.Equal(new ConsumerOverlapDeclaration(60000), processing.Overlaps[configuration]);
            Assert.Equal(2, processing.SubjectInstances[configuration]);
        }
        Assert.Equal(2, processing.Stops.Count);
        Assert.Equal(2, processing.Overlaps.Count);
        Assert.Equal(2, processing.SubjectInstances.Count);
        Assert.True(processing.EveryMemberSettings);
        Assert.Empty(processing.Configurations);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.StaticMemberships);
        Assert.Empty(processing.DebugContexts);
        Assert.Empty(processing.Pauses);
        Assert.Empty(loaded.Definition.Configurations["C0"].Overrides);
        var replacement = Assert.Single(Assert.Single(loaded.Definition.Configurations["C1"].Overrides).Value);
        Assert.Equal(("partition.assignment.strategy", "cooperative-sticky"), (replacement.Key, replacement.Value.Value));
    }

    [Fact]
    public async Task Given_CommittedC07File_When_Resolving_Then_OnlyC1ReplacesTheAssignmentStrategy()
    {
        var loaded = await Load(Text("scenarios/C07/scenario.yaml"));
        using var services = ScenarioTestData.Provider(KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer, KafkaClientRole.VerifierConsumer);
        var resolved = new ScenarioResolver(services.GetRequiredService<KafkaConfigurationFactory>()).Resolve(loaded);
        var c0 = resolved.Configurations["C0"].Roles[KafkaClientRole.EnrichmentConsumer].Settings;
        var c1 = resolved.Configurations["C1"].Roles[KafkaClientRole.EnrichmentConsumer].Settings;
        Assert.DoesNotContain(c0, pair => pair.Value.Override is not null);
        Assert.Equal("range,roundrobin", c0["partition.assignment.strategy"].Value);
        Assert.Equal("cooperative-sticky", c1["partition.assignment.strategy"].Value);
        Assert.Equal("partition.assignment.strategy", Assert.Single(c1, pair => pair.Value.Override is not null).Key);
        Assert.Equal("C07", c1["partition.assignment.strategy"].Override!.ScenarioId);
    }

    [Theory]
    [InlineData("C01", "c01-consumer", false)]
    [InlineData("C02", "c01-consumer", true)]
    [InlineData("C03", "c03-consumer", false)]
    [InlineData("C04", "c04-consumer", false)]
    [InlineData("C06", "c01-consumer", false)]
    [InlineData("C10", "c03-consumer", false)]
    [InlineData("C18", "c01-consumer", false)]
    public async Task Given_AnotherConsumerItem_When_Loading_Then_OverlapsAreEmptyAndTheFlagIsTrueForC02Only(string item, string profile, bool everyMember)
    {
        var source = new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", Text($"scenarios/{item}/scenario.yaml")),
            ($"scenarios/profiles/{profile}.yaml", Text($"scenarios/profiles/{profile}.yaml")));
        var loaded = await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
        Assert.Empty(loaded.Definition.ConsumerProcessing!.Overlaps);
        Assert.Equal(everyMember, loaded.Definition.ConsumerProcessing.EveryMemberSettings);
    }

    [Fact]
    public async Task Given_C07WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text("scenarios/C07/scenario.yaml");
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_EntryWithoutOverlap_When_Loading_Then_Shape(string configuration)
    {
        string yaml = InConfiguration(Text("scenarios/C07/scenario.yaml"), configuration, "      overlap: {after_start_line_ms: 60000}\n", "");
        await AssertOnly("consumer_processing_shape", $"consumer_processing.configurations.{configuration}", yaml);
    }

    [Theory]
    [InlineData("C0", "after_start_line_ms: 59999")]
    [InlineData("C0", "after_start_line_ms: 60001")]
    [InlineData("C1", "after_start_line_ms: 59999")]
    [InlineData("C1", "after_start_line_ms: 60001")]
    public async Task Given_OverlapOffThe60000Literal_When_Loading_Then_LiteralAtTheOverlapTime(string configuration, string overlap)
    {
        string yaml = InConfiguration(Text("scenarios/C07/scenario.yaml"), configuration, "overlap: {after_start_line_ms: 60000}", "overlap: {" + overlap + "}");
        await AssertOnly("consumer_processing_literal", $"consumer_processing.configurations.{configuration}.overlap.after_start_line_ms", yaml);
    }

    [Theory]
    [InlineData("C0", "1")]
    [InlineData("C0", "3")]
    [InlineData("C1", "1")]
    [InlineData("C1", "3")]
    public async Task Given_SubjectInstancesOffTwo_When_Loading_Then_LiteralAtTheInstanceCount(string configuration, string count)
    {
        string yaml = InConfiguration(Text("scenarios/C07/scenario.yaml"), configuration, "subject_instances: 2", "subject_instances: " + count);
        await AssertOnly("consumer_processing_literal", $"consumer_processing.configurations.{configuration}.subject_instances", yaml);
    }

    [Theory]
    [InlineData("C0", "after_start_line_ms: 60000")]
    [InlineData("C0", "after_start_line_ms: 179999")]
    [InlineData("C1", "after_start_line_ms: 180001")]
    [InlineData("C1", "after_start_line_ms: 60000")]
    public async Task Given_StopTimeOffThe180000Literal_When_Loading_Then_LiteralAtTheStopTime(string configuration, string stop)
    {
        string yaml = InConfiguration(Text("scenarios/C07/scenario.yaml"), configuration, "stop: {after_start_line_ms: 180000,", "stop: {" + stop + ",");
        await AssertOnly("consumer_processing_literal", $"consumer_processing.configurations.{configuration}.stop.after_start_line_ms", yaml);
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public async Task Given_StopWithDispose_When_Loading_Then_LiteralAtTheShutdownMode(string configuration)
    {
        string yaml = InConfiguration(Text("scenarios/C07/scenario.yaml"), configuration, "shutdown_mode: close}", "shutdown_mode: dispose}");
        await AssertOnly("consumer_processing_literal", $"consumer_processing.configurations.{configuration}.stop.shutdown_mode", yaml);
    }

    [Theory]
    [InlineData("899999")]
    [InlineData("900001")]
    [InlineData("360000")]
    public async Task Given_WindowOffThe900000Literal_When_Loading_Then_LiteralAtTheWindow(string window)
    {
        string yaml = Replace(Text("scenarios/C07/scenario.yaml"), "window_ms: 900000", "window_ms: " + window);
        await AssertOnly("consumer_processing_literal", "consumer_processing.window_ms", yaml);
    }

    public static TheoryData<string, string, string> WrongReplacements() => new()
    {
        { "C1 replaces nothing", "  C1:\n    EnrichmentConsumer:\n      partition.assignment.strategy: cooperative-sticky\n", "  C1: {}\n" },
        { "C0 replaces the strategy", "  C0: {}\n", "  C0:\n    EnrichmentConsumer:\n      partition.assignment.strategy: cooperative-sticky\n" },
        { "C1 replaces with range", "partition.assignment.strategy: cooperative-sticky", "partition.assignment.strategy: range" },
        { "C1 replaces with the baseline pair", "partition.assignment.strategy: cooperative-sticky", "partition.assignment.strategy: range,roundrobin" },
        { "C1 adds the session timeout", "      partition.assignment.strategy: cooperative-sticky\n", "      partition.assignment.strategy: cooperative-sticky\n      session.timeout.ms: 45000\n" }
    };

    [Theory]
    [MemberData(nameof(WrongReplacements))]
    public async Task Given_WrongReplacements_When_Loading_Then_Experiment(string name, string from, string to)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text("scenarios/C07/scenario.yaml"), from, to));
    }

    // The loader holds C07 to its one fixed replacement, so these cases load a plain definition (no consumer_processing) and resolve it under the id C07.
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
              partition.assignment.strategy: cooperative-sticky
        fault:
          live: {kind: none}
          component: {kind: none}
        repeats: 5
        gate: {kind: none}
        measures:
          - {id: client.fatal_error, role: LoadGenProducer}

        """;

    [Theory]
    [InlineData("partition.assignment.strategy: cooperative-sticky", "")]
    [InlineData("partition.assignment.strategy: range", "setting_out_of_range")]
    [InlineData("partition.assignment.strategy: roundrobin", "setting_out_of_range")]
    [InlineData("partition.assignment.strategy: range,roundrobin", "setting_out_of_range")]
    [InlineData("partition.assignment.strategy: cooperative-sticky,range", "setting_out_of_range")]
    [InlineData("partition.assignment.strategy: omit", "setting_out_of_range")]
    public async Task Given_AssignmentStrategyOverride_When_ResolvingUnderC07_Then_TheResolverAppliesTheAllowedValues(string setting, string code)
    {
        string yaml = Replace(ResolverDefinition, "partition.assignment.strategy: cooperative-sticky", setting);
        string actualCode = "";
        string actualPath = "";
        try
        {
            var source = new InMemoryScenarioSource(("scenarios/C05/scenario.yaml", yaml), ("scenarios/profiles/saturation-ramp.yaml", Text("scenarios/profiles/saturation-ramp.yaml")));
            var loaded = await ScenarioTestData.Loader(source).LoadAsync("C05", TestContext.Current.CancellationToken);
            var asC07 = new LoadedScenario(loaded.Definition with { Id = "C07" }, loaded.Profile);
            using var services = ScenarioTestData.Provider(KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer);
            new ScenarioResolver(services.GetRequiredService<KafkaConfigurationFactory>()).Resolve(asC07);
        }
        catch (ScenarioValidationException error)
        {
            actualCode = error.Diagnostics[0].Code;
            actualPath = error.Diagnostics[0].FieldPath;
        }
        Assert.Equal(code, actualCode);
        if (code.Length != 0) Assert.Equal("configurations.C1.EnrichmentConsumer.partition.assignment.strategy", actualPath);
    }

    private static async Task AssertOnly(string code, string path, string yaml)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        Assert.NotEmpty(error.Diagnostics);
        Assert.All(error.Diagnostics, diagnostic => Assert.Equal((code, path), (diagnostic.Code, diagnostic.FieldPath)));
    }

    // Replaces text inside one configuration's entry of consumer_processing only: C0's entry runs up to C1's, and C1's to the end of the file.
    private static string InConfiguration(string text, string configuration, string from, string to)
    {
        int c1 = text.IndexOf(C1Marker, StringComparison.Ordinal);
        Assert.True(c1 > 0);
        return configuration == "C1"
            ? text[..c1] + Replace(text[c1..], from, to)
            : Replace(text[..c1], from, to) + text[c1..];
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
        var source = new InMemoryScenarioSource(("scenarios/C07/scenario.yaml", yaml), ($"scenarios/profiles/{Profile}.yaml", Text($"scenarios/profiles/{Profile}.yaml")));
        return await ScenarioTestData.Loader(source).LoadAsync("C07", TestContext.Current.CancellationToken);
    }
}
