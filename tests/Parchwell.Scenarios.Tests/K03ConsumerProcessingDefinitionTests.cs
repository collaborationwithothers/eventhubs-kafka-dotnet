using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for K03 (plan k03-memory-smoke 3A.3 and 6.1, tests M1 and M2): the committed file, the resource interval of C0 and C1, and the closed entry shape.
[Trait("Category", "Unit")]
public sealed class K03ConsumerProcessingDefinitionTests
{
    private const string Profile = "k03-consumer";
    private const string Path = "scenarios/K03/scenario.yaml";
    private const string Both = "  configurations:\n    C0:\n      resource_interval_ms: 1000\n    C1:\n      resource_interval_ms: 1000\n";

    [Fact]
    public async Task Given_CommittedK03File_When_Loading_Then_ExposesTheResourceIntervalsAndNoCpuDeclarations()
    {
        var loaded = await Load(Text(Path));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(480000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 1000, ["C1"] = 1000 }, processing.ResourceIntervalsMs);
        Assert.Empty(processing.CpuBound);
        Assert.Empty(processing.SubjectCpuLimitsMillicores);
        Assert.False(processing.EveryMemberSettings);
        Assert.Empty(processing.Zombies);
        Assert.Empty(processing.Stops);
        Assert.Empty(processing.Overlaps);
        Assert.Empty(processing.SubjectInstances);
        Assert.Empty(processing.StaticMemberships);
        Assert.Empty(processing.DebugContexts);
        Assert.Empty(processing.Configurations);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.Pauses);
        Assert.All(loaded.Definition.Configurations.Values, configuration => Assert.Empty(configuration.Overrides));
        Assert.Equal("k03-consumer", loaded.Profile.Id);
        Assert.Equal(200, loaded.Profile.Consumer!.ProcessingDelayMs);
    }

    [Fact]
    public async Task Given_K03WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text(Path);
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    public static TheoryData<string, string, string, string> BadEntries() => new()
    {
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "    C0:\n      resource_interval_ms: 1000\n", "    C0: {}\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: 1000\n      processing: cpu_bound\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: \"1000\"\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: abc\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: 1000.5\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: true\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.resource_interval_ms", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: 999\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.resource_interval_ms", "    C0:\n      resource_interval_ms: 1000\n", "    C0:\n      resource_interval_ms: 1001\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "    C1:\n      resource_interval_ms: 1000\n", "    C1: {}\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "    C1:\n      resource_interval_ms: 1000\n", "    C1:\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 200\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.resource_interval_ms", "    C1:\n      resource_interval_ms: 1000\n", "    C1:\n      resource_interval_ms: 1001\n" },
        { "consumer_processing_literal", "consumer_processing.window_ms", "  window_ms: 480000\n", "  window_ms: 360000\n" },
        { "consumer_processing_literal", "consumer_processing.completion_deadline_ms", "  completion_deadline_ms: 30000\n", "  completion_deadline_ms: 30001\n" }
    };

    [Theory]
    [MemberData(nameof(BadEntries))]
    public async Task Given_WrongEntries_When_Loading_Then_ShapeOrLiteralAtThePath(string code, string path, string from, string to)
    {
        await AssertOnly(code, path, Replace(Text(Path), from, to));
    }

    [Fact]
    public async Task Given_C1RemovedFromTheDeclaration_When_Loading_Then_ConfigurationsMustEqualTheScenarios()
    {
        string yaml = Replace(Text(Path), "    C1:\n      resource_interval_ms: 1000\n", "");
        await AssertOnly("consumer_processing_configurations", "consumer_processing.configurations", yaml);
    }

    [Fact]
    public async Task Given_AKafkaOverrideInC1_When_Loading_Then_TheFixedExperimentFails()
    {
        string yaml = Replace(Text(Path), "  C1: {}\n", "  C1:\n    EnrichmentConsumer:\n      queued.max.messages.kbytes: 32768\n");
        await AssertOnly("consumer_processing_experiment", "consumer_processing", yaml);
    }

    [Fact]
    public void Given_TheDeclarationText_When_Checking_Then_TheSharedBlockIsThePinnedOne()
    {
        // Guards the replacement strings above against a change of the committed layout.
        Assert.Contains(Both, Text(Path), StringComparison.Ordinal);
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
        while (!File.Exists(System.IO.Path.Combine(root, "Parchwell.slnx"))) root = System.IO.Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        return root;
    }

    private static string Text(string path) => File.ReadAllText(System.IO.Path.Combine(Root(), path));

    private static async Task<LoadedScenario> Load(string yaml)
    {
        var source = new InMemoryScenarioSource((Path, yaml), ($"scenarios/profiles/{Profile}.yaml", Text($"scenarios/profiles/{Profile}.yaml")));
        return await ScenarioTestData.Loader(source).LoadAsync("K03", TestContext.Current.CancellationToken);
    }
}
