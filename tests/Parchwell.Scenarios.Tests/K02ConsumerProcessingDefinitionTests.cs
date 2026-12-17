using System.Security.Cryptography;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for K02: the committed file, the CPU-bound set and the resource interval of C0 and C1, and the closed entry shape.
[Trait("Category", "Unit")]
public sealed class K02ConsumerProcessingDefinitionTests
{
    private const string Profile = "c01-consumer";
    private const string Path = "scenarios/K02/scenario.yaml";

    [Fact]
    public async Task Given_CommittedK02File_When_Loading_Then_ExposesTheCpuBoundSetAndTheResourceIntervals()
    {
        var loaded = await Load(Text(Path));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(480000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(["C0", "C1"], processing.CpuBound.Order(StringComparer.Ordinal));
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 1000, ["C1"] = 1000 }, processing.ResourceIntervalsMs);
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 1500, ["C1"] = 200 }, processing.SubjectCpuLimitsMillicores);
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
    }

    [Theory]
    [InlineData("C01", "c01-consumer")]
    [InlineData("C02", "c01-consumer")]
    [InlineData("C03", "c03-consumer")]
    [InlineData("C04", "c04-consumer")]
    [InlineData("C06", "c01-consumer")]
    [InlineData("C07", "c07-consumer")]
    [InlineData("C10", "c03-consumer")]
    [InlineData("C14", "c01-consumer")]
    [InlineData("C18", "c01-consumer")]
    public async Task Given_AnotherConsumerItem_When_Loading_Then_TheCpuPropertiesAreEmpty(string item, string profile)
    {
        var source = new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", Text($"scenarios/{item}/scenario.yaml")),
            ($"scenarios/profiles/{profile}.yaml", Text($"scenarios/profiles/{profile}.yaml")));
        var loaded = await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
        Assert.Empty(loaded.Definition.ConsumerProcessing!.CpuBound);
        Assert.Empty(loaded.Definition.ConsumerProcessing.ResourceIntervalsMs);
        Assert.Empty(loaded.Definition.ConsumerProcessing.SubjectCpuLimitsMillicores);
    }

    [Fact]
    public async Task Given_K02WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text(Path);
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    public static TheoryData<string, string, string, string> BadEntries() => new()
    {
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "    C1:\n      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 200\n", "    C1:\n      processing: cpu_bound\n      subject_cpu_limit_millicores: 200\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      zombie: true\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: \"1000\"\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: [cpu_bound]\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: 5\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: true\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: ~\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: abc\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: 1000.5\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: true\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.processing", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: wait\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.resource_interval_ms", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: 999\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.resource_interval_ms", "      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 1500\n    C1", "      processing: cpu_bound\n      resource_interval_ms: 1001\n      subject_cpu_limit_millicores: 1500\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      subject_cpu_limit_millicores: 1500\n    C1", "    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      subject_cpu_limit_millicores: 1500\n    C1", "      subject_cpu_limit_millicores: \"1500\"\n    C1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      subject_cpu_limit_millicores: 1500\n    C1", "      subject_cpu_limit_millicores: 1500.5\n    C1" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.subject_cpu_limit_millicores", "      subject_cpu_limit_millicores: 1500\n    C1", "      subject_cpu_limit_millicores: 1499\n    C1" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.subject_cpu_limit_millicores", "      subject_cpu_limit_millicores: 1500\n    C1", "      subject_cpu_limit_millicores: 200\n    C1" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_cpu_limit_millicores", "      subject_cpu_limit_millicores: 200\n", "      subject_cpu_limit_millicores: 199\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_cpu_limit_millicores", "      subject_cpu_limit_millicores: 200\n", "      subject_cpu_limit_millicores: 201\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "      subject_cpu_limit_millicores: 200\n", "" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "      subject_cpu_limit_millicores: 200\n", "      subject_cpu_limit_millicores: \"200\"\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "      subject_cpu_limit_millicores: 200\n", "      subject_cpu_limit_millicores: 200\n      zombie: true\n" },
        { "consumer_processing_literal", "consumer_processing.window_ms", "  window_ms: 480000\n", "  window_ms: 360000\n" }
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
        string text = Text(Path);
        string yaml = Replace(text, "    C1:\n      processing: cpu_bound\n      resource_interval_ms: 1000\n      subject_cpu_limit_millicores: 200\n", "");
        await AssertOnly("consumer_processing_configurations", "consumer_processing.configurations", yaml);
    }

    [Fact]
    public async Task Given_AKafkaOverrideInC1_When_Loading_Then_TheFixedExperimentFails()
    {
        string yaml = Replace(Text(Path), "  C1: {}\n", "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 45000\n");
        await AssertOnly("consumer_processing_experiment", "consumer_processing", yaml);
    }

    [Fact]
    public void Given_ApprovedExpectedOutcome_When_ReadingTheCommittedFile_Then_BytesEqualTheApprovedText()
    {
        // The hash is of the section 3B.1 block of the approved k02-run plan (revision 5), LF endings and a final newline.
        var bytes = File.ReadAllBytes(System.IO.Path.Combine(Root(), "scenarios", "K02", "expected.yaml"));
        Assert.DoesNotContain((byte)'\r', bytes);
        Assert.Equal((byte)'\n', bytes[^1]);
        Assert.Equal("c2fc103f87f3992b0645d1137ce67fe97a94c46fee555bbd2c2c415858e29eb3", Convert.ToHexStringLower(SHA256.HashData(bytes)));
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
        return await ScenarioTestData.Loader(source).LoadAsync("K02", TestContext.Current.CancellationToken);
    }
}
