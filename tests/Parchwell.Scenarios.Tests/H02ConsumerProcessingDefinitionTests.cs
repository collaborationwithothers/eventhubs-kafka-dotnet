using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", and "Profile schema" for H02 (plan h02-run 3B.1 and 3B.2, test W1).
[Trait("Category", "Unit")]
public sealed class H02ConsumerProcessingDefinitionTests
{
    private const string ProfilePath = "scenarios/profiles/h02-consumer.yaml";
    private const string Path = "scenarios/H02/scenario.yaml";
    private const string Experiment = "  configurations:\n    C0: {}\n";
    private const string Declared = "configurations:\n  C0: {}\n\nfault:";

    [Fact]
    public async Task Given_CommittedH02Files_When_Loading_Then_OneBaselineConfigurationWithItsLoadIsDeclared()
    {
        LoadedScenario loaded = await Load(Text(Path));
        ConsumerProcessingDefinition processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(900000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(5, loaded.Definition.Repeats);
        Assert.Equal("C0", Assert.Single(loaded.Definition.Configurations).Key);
        Assert.Empty(loaded.Definition.Configurations["C0"].Overrides);
        Assert.False(processing.EveryMemberSettings);
        Assert.Empty(processing.Configurations);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.Stops);
        Assert.Empty(processing.DebugContexts);
        Assert.Empty(processing.CommitModes);
        Assert.Equal("h02-consumer", loaded.Profile.Id);
        Assert.Equal(1410, loaded.Profile.Seed);
        var stage = Assert.Single(loaded.Profile.Stages);
        Assert.Equal(("steady1", 1, 300), (stage.Id, stage.OfferedAttemptsPerSecond, stage.DurationSeconds));
        Assert.Equal([0, 16], loaded.Profile.TargetPartitions!.Value);
        Assert.Equal(4500, loaded.Profile.Consumer!.ProcessingDelayMs);
    }

    [Theory]
    [InlineData("    C0:\n      commit_mode: auto\n")]
    [InlineData("    C0: 1\n")]
    public async Task Given_AnEntryThatDeclaresAnything_When_Loading_Then_ShapeAtTheEntry(string entry) =>
        await AssertOnly("consumer_processing_shape", "consumer_processing.configurations.C0",
            Replace(Text(Path), Experiment, "  configurations:\n" + entry));

    [Fact]
    public async Task Given_AnotherWindow_When_Loading_Then_LiteralAtTheWindow() =>
        await AssertOnly("consumer_processing_literal", "consumer_processing.window_ms",
            Replace(Text(Path), "  window_ms: 900000\n", "  window_ms: 899999\n"));

    [Theory]
    [InlineData("configurations:\n  C0: {}\n  C1: {}\n\nfault:", "  configurations:\n    C0: {}\n    C1: {}\n")]
    [InlineData("configurations:\n  C1: {}\n\nfault:", "  configurations:\n    C1: {}\n")]
    public async Task Given_AConfigurationOtherThanC0AloneInBothPlaces_When_Loading_Then_TheConfigurationsAreRefused(string declared, string experiment) =>
        await AssertContains("consumer_processing_configurations", Replace(Replace(Text(Path), Declared, declared), Experiment, experiment));

    [Fact]
    public async Task Given_AReplacementInC0_When_Loading_Then_TheFixedExperimentFails() =>
        await AssertContains("consumer_processing_experiment",
            Replace(Text(Path), Declared, "configurations:\n  C0:\n    EnrichmentConsumer:\n      enable.auto.commit: false\n\nfault:"));

    private static async Task AssertOnly(string code, string path, string yaml)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        Assert.NotEmpty(error.Diagnostics);
        Assert.All(error.Diagnostics, diagnostic => Assert.Equal((code, path), (diagnostic.Code, diagnostic.FieldPath)));
    }

    private static async Task AssertContains(string code, string yaml)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        Assert.Contains(error.Diagnostics, diagnostic => diagnostic.Code == code);
    }

    private static string Replace(string text, string from, string to)
    {
        Assert.Equal(1, text.Split(from, StringSplitOptions.None).Length - 1);
        return text.Replace(from, to, StringComparison.Ordinal);
    }

    private static string Text(string path)
    {
        string root = AppContext.BaseDirectory;
        while (!File.Exists(System.IO.Path.Combine(root, "Parchwell.slnx"))) root = System.IO.Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        return File.ReadAllText(System.IO.Path.Combine(root, path));
    }

    private static async Task<LoadedScenario> Load(string yaml)
    {
        var source = new InMemoryScenarioSource((Path, yaml), (ProfilePath, Text(ProfilePath)));
        return await ScenarioTestData.Loader(source).LoadAsync("H02", TestContext.Current.CancellationToken);
    }
}
