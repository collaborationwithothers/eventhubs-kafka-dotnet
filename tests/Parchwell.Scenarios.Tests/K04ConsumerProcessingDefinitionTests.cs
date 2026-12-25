using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for K04 (plan k04-dns-smoke 3A.1 and 3A.2, tests M1 and M2): the committed file and the closed entry shape.
[Trait("Category", "Unit")]
public sealed class K04ConsumerProcessingDefinitionTests
{
    private const string Profile = "c01-consumer";
    private const string Path = "scenarios/K04/scenario.yaml";
    private const string C0Entry = "    C0:\n      record_connections: true\n";
    private const string C1Entry = "    C1:\n      record_connections: true\n";

    [Fact]
    public async Task Given_CommittedK04File_When_Loading_Then_BothConfigurationsRecordConnectionsAndDeclareNothingElse()
    {
        var loaded = await Load(Text(Path));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(480000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(["C0", "C1"], processing.RecordsConnections.Order(StringComparer.Ordinal));
        Assert.Empty(processing.ResourceIntervalsMs);
        Assert.Empty(processing.CpuBound);
        Assert.Empty(processing.Configurations);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.Stops);
        Assert.Empty(processing.DebugContexts);
        Assert.False(processing.EveryMemberSettings);
        Assert.All(loaded.Definition.Configurations.Values, configuration => Assert.Empty(configuration.Overrides));
        Assert.Equal(Profile, loaded.Profile.Id);
    }

    public static TheoryData<string, string, string, string> BadEntries() => new()
    {
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0: {}\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      record_connections: true\n      resource_interval_ms: 1000\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      record_connections: \"true\"\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      record_connections: 1\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.record_connections", C0Entry, "    C0:\n      record_connections: false\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.record_connections", C1Entry, "    C1:\n      record_connections: false\n" },
        { "consumer_processing_literal", "consumer_processing.window_ms", "  window_ms: 480000\n", "  window_ms: 360000\n" },
    };

    [Theory]
    [MemberData(nameof(BadEntries))]
    public async Task Given_WrongEntries_When_Loading_Then_ShapeOrLiteralAtThePath(string code, string path, string from, string to) =>
        await AssertOnly(code, path, Replace(Text(Path), from, to));

    [Fact]
    public async Task Given_C1RemovedFromTheDeclaration_When_Loading_Then_ConfigurationsMustEqualTheScenarios() =>
        await AssertOnly("consumer_processing_configurations", "consumer_processing.configurations",
            Replace(Text(Path), "      record_connections: true\n" + C1Entry, "      record_connections: true\n"));

    // The smoke's trial settings are options of the worker, never a replacement the scenario declares.
    [Fact]
    public async Task Given_AnAddressTtlOverrideInC1_When_Loading_Then_ItFails()
    {
        string yaml = Replace(Text(Path), "  C1: {}\n", "  C1:\n    EnrichmentConsumer:\n      broker.address.ttl: 0\n");
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        Assert.NotEmpty(error.Diagnostics);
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

    private static string Text(string path)
    {
        string root = AppContext.BaseDirectory;
        while (!File.Exists(System.IO.Path.Combine(root, "Parchwell.slnx"))) root = System.IO.Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        return File.ReadAllText(System.IO.Path.Combine(root, path));
    }

    private static async Task<LoadedScenario> Load(string yaml)
    {
        var source = new InMemoryScenarioSource((Path, yaml), ($"scenarios/profiles/{Profile}.yaml", Text($"scenarios/profiles/{Profile}.yaml")));
        return await ScenarioTestData.Loader(source).LoadAsync("K04", TestContext.Current.CancellationToken);
    }
}
