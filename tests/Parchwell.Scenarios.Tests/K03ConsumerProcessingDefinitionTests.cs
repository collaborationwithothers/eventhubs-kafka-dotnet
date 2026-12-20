using System.Security.Cryptography;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for K03 (plans k03-memory-smoke 3A.3 and k03-run 3A.3 and 6.1, tests M1 to M4): the committed file, the resource interval and subject memory limit of C0 and C1, the closed entry shape, and the committed profile.
[Trait("Category", "Unit")]
public sealed class K03ConsumerProcessingDefinitionTests
{
    private const string Profile = "k03-consumer";
    private const string Path = "scenarios/K03/scenario.yaml";
    private const string Both = "  configurations:\n    C0:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 4096\n    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 192\n";
    private const string C0Entry = "    C0:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 4096\n";
    private const string C1Entry = "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 192\n";

    [Fact]
    public async Task Given_CommittedK03File_When_Loading_Then_ExposesTheResourceIntervalsAndSubjectMemoryLimitsAndNoCpuDeclarations()
    {
        var loaded = await Load(Text(Path));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(480000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 1000, ["C1"] = 1000 }, processing.ResourceIntervalsMs);
        Assert.Empty(processing.CpuBound);
        Assert.Empty(processing.SubjectCpuLimitsMillicores);
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 4096, ["C1"] = 192 }, processing.SubjectMemoryLimitsMib);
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
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0: {}\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 4096\n      processing: cpu_bound\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      resource_interval_ms: \"1000\"\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      resource_interval_ms: abc\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      resource_interval_ms: 1000.5\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      resource_interval_ms: true\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.resource_interval_ms", C0Entry, "    C0:\n      resource_interval_ms: 999\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.resource_interval_ms", C0Entry, "    C0:\n      resource_interval_ms: 1001\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", C1Entry, "    C1: {}\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", C1Entry, "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 192\n      subject_cpu_limit_millicores: 200\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.resource_interval_ms", C1Entry, "    C1:\n      resource_interval_ms: 1001\n      subject_memory_limit_mib: 192\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", C1Entry, "    C1:\n      resource_interval_ms: 1000\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", C0Entry, "    C0:\n      resource_interval_ms: 1000\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", C1Entry, "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: \"192\"\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", C1Entry, "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 192.5\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_memory_limit_mib", C1Entry, "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 191\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_memory_limit_mib", C1Entry, "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 193\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_memory_limit_mib", C1Entry, "    C1:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 4096\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.subject_memory_limit_mib", C0Entry, "    C0:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 4095\n" },
        { "consumer_processing_literal", "consumer_processing.configurations.C0.subject_memory_limit_mib", C0Entry, "    C0:\n      resource_interval_ms: 1000\n      subject_memory_limit_mib: 192\n" },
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
    public async Task Given_CommittedK03Profile_When_Loading_Then_OffersTwentyPerSecondForNinetySecondsOfThreeHundredKilobytePayloads()
    {
        var loaded = await Load(Text(Path));
        var stage = Assert.Single(loaded.Profile.Stages);
        Assert.Equal(("backlog20", 20, 90), (stage.Id, stage.OfferedAttemptsPerSecond, stage.DurationSeconds));
        Assert.Equal(5, loaded.Profile.Payloads.Count);
        Assert.All(loaded.Profile.Payloads.Values, buckets =>
        {
            var bucket = Assert.Single(buckets);
            Assert.Equal((300000, 1), (bucket.SizeBytes, bucket.Weight));
        });
        Assert.Equal(200, loaded.Profile.Consumer!.ProcessingDelayMs);
    }

    [Theory]
    [InlineData("docs/operations/scenario-contract.md", "| `subject_memory_limit_mib`, K03, C0 | `4096` |")]
    [InlineData("docs/operations/scenario-contract.md", "| `subject_memory_limit_mib`, K03, C1 | `192` |")]
    [InlineData("docs/operations/k03-memory-smoke.md", "(the profile as of run 50638086005; from pull request 1 of plan k03-run the profile offers 20 attempts per second for 90 s with 300000-byte payloads).")]
    [InlineData("docs/operations/k03-memory-smoke.md", "From pull request 1 of plan k03-run the profile offers about 6.0 MB per second (estimate, 2026-12-20, from the profile's configured values; not measured).")]
    public void Given_TheDocumentationSentence_When_Searching_Then_ExactlyOneLineHoldsIt(string file, string sentence)
    {
        Assert.Equal(1, Text(file).Split('\n').Count(line => line.Contains(sentence, StringComparison.Ordinal)));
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
    [InlineData("K02", "c01-consumer")]
    public async Task Given_AnotherConsumerItem_When_Loading_Then_TheSubjectMemoryLimitsAreEmpty(string item, string profile)
    {
        var source = new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", Text($"scenarios/{item}/scenario.yaml")),
            ($"scenarios/profiles/{profile}.yaml", Text($"scenarios/profiles/{profile}.yaml")));
        var loaded = await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
        Assert.Empty(loaded.Definition.ConsumerProcessing!.SubjectMemoryLimitsMib);
    }

    [Fact]
    public async Task Given_C1RemovedFromTheDeclaration_When_Loading_Then_ConfigurationsMustEqualTheScenarios()
    {
        string yaml = Replace(Text(Path), C1Entry, "");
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

    [Fact]
    public void Given_ApprovedExpectedOutcome_When_ReadingTheCommittedFile_Then_BytesEqualTheApprovedText()
    {
        // The hash is of the section 3B.1 block of the approved k03-run plan (revision 3), with C1 192 as approval 7895222114 sets it, LF endings and a final newline.
        var bytes = File.ReadAllBytes(System.IO.Path.Combine(Root(), "scenarios", "K03", "expected.yaml"));
        Assert.DoesNotContain((byte)'\r', bytes);
        Assert.Equal((byte)'\n', bytes[^1]);
        Assert.Equal("403f66ad1b7658c701aea748650473c137f9860e65cf2d1af24ff29e14f68eb0", Convert.ToHexStringLower(SHA256.HashData(bytes)));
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
