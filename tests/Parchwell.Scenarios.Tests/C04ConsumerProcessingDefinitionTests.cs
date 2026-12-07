using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for C04: the committed file, its kill count, subject-instance,
// debug and pause entries, its own window, checks 1, 6, 7 and 8, and that C04 declares no stop or static membership.
[Trait("Category", "Unit")]
public sealed class C04ConsumerProcessingDefinitionTests
{
    private const string Profile = "scenarios/profiles/c04-consumer.yaml";
    private const string ProfileSlug = "c04-consumer";
    private const string C0Entry = "C0:\n      kill_count: 20\n      subject_instances: 3\n      debug: cgrp";
    private const string PauseLine = "pause: {after_start_line_ms: [60000, 150000], duration_ms: 15000}";
    private const string C1Entry = "C1:\n      subject_instances: 1\n      debug: cgrp\n      " + PauseLine;
    private const string C1Replacement = "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 6000\n";

    [Fact]
    public async Task Given_CommittedC04File_When_Loading_Then_ExposesKillCountInstancesDebugAndPause()
    {
        var processing = (await Load(Text("scenarios/C04/scenario.yaml"))).Definition.ConsumerProcessing!;
        Assert.Equal(420000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        KeyValuePair<string, int> kill = Assert.Single(processing.KillCounts);
        Assert.Equal(("C0", 20), (kill.Key, kill.Value));
        Assert.Equal(2, processing.SubjectInstances.Count);
        Assert.Equal(3, processing.SubjectInstances["C0"]);
        Assert.Equal(1, processing.SubjectInstances["C1"]);
        Assert.Equal(2, processing.DebugContexts.Count);
        Assert.Equal("cgrp", processing.DebugContexts["C0"]);
        Assert.Equal("cgrp", processing.DebugContexts["C1"]);
        Assert.Empty(processing.Stops);
        Assert.Empty(processing.StaticMemberships);
        Assert.Empty(processing.Configurations);
        KeyValuePair<string, ConsumerPauseDeclaration> pause = Assert.Single(processing.Pauses);
        Assert.Equal("C1", pause.Key);
        Assert.Equal([60000, 150000], pause.Value.AfterStartLineMs);
        Assert.Equal(15000, pause.Value.DurationMs);
    }

    [Fact]
    public void Given_ThreeImages_When_ReadingTheirProjects_Then_EachShipsTheC04ProfileOnce()
    {
        const string Entry = "<Content Include=\"../../scenarios/profiles/c04-consumer.yaml\" Link=\"scenarios/profiles/c04-consumer.yaml\"";
        foreach (string project in new[] { "Enrichment", "LoadGen", "Verifier" })
        {
            string text = Text($"src/Parchwell.{project}/Parchwell.{project}.csproj");
            Assert.Equal(1, text.Split(Entry, StringSplitOptions.None).Length - 1);
        }
    }

    [Fact]
    public async Task Given_C04WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text("scenarios/C04/scenario.yaml");
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    public static TheoryData<string, string, string, string> WrongShapes() => new()
    {
        { "C0 without instances", C0Entry, "C0:\n      kill_count: 20\n      debug: cgrp", "consumer_processing.configurations.C0" },
        { "C0 without debug", C0Entry, "C0:\n      kill_count: 20\n      subject_instances: 3", "consumer_processing.configurations.C0" },
        { "C0 with a stop", C0Entry, C0Entry + "\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}", "consumer_processing.configurations.C0" },
        { "C1 with a kill count", C1Entry, C1Entry + "\n      kill_count: 20", "consumer_processing.configurations.C1" },
        { "C1 without debug", C1Entry, "C1:\n      subject_instances: 1\n      " + PauseLine, "consumer_processing.configurations.C1" },
        { "C1 without pause", C1Entry, "C1:\n      subject_instances: 1\n      debug: cgrp", "consumer_processing.configurations.C1" },
        { "C0 with a pause", C0Entry, C0Entry + "\n      " + PauseLine, "consumer_processing.configurations.C0" },
        { "C1 pause with an extra field", PauseLine, "pause: {after_start_line_ms: [60000, 150000], duration_ms: 15000, count: 2}", "consumer_processing.configurations.C1.pause" },
        { "C1 pause without a duration", PauseLine, "pause: {after_start_line_ms: [60000, 150000]}", "consumer_processing.configurations.C1.pause" }
    };

    [Theory]
    [MemberData(nameof(WrongShapes))]
    public async Task Given_WrongEntryShape_When_Loading_Then_Shape(string name, string from, string to, string path)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_shape", path, Replace(Text("scenarios/C04/scenario.yaml"), from, to));
    }

    public static TheoryData<string, string, string, string> WrongLiterals() => new()
    {
        { "C0 kill count 21", C0Entry, C0Entry.Replace("kill_count: 20", "kill_count: 21", StringComparison.Ordinal), "consumer_processing.configurations.C0.kill_count" },
        { "C0 two instances", C0Entry, C0Entry.Replace("subject_instances: 3", "subject_instances: 2", StringComparison.Ordinal), "consumer_processing.configurations.C0.subject_instances" },
        { "C1 two instances", C1Entry, C1Entry.Replace("subject_instances: 1", "subject_instances: 2", StringComparison.Ordinal), "consumer_processing.configurations.C1.subject_instances" },
        { "C0 kill count quoted", C0Entry, C0Entry.Replace("kill_count: 20", "kill_count: \"20\"", StringComparison.Ordinal), "consumer_processing.configurations.C0.kill_count" },
        { "C0 debug consumer", C0Entry, C0Entry.Replace("debug: cgrp", "debug: consumer", StringComparison.Ordinal), "consumer_processing.configurations.C0.debug" },
        { "C1 debug consumer", C1Entry, C1Entry.Replace("debug: cgrp", "debug: consumer", StringComparison.Ordinal), "consumer_processing.configurations.C1.debug" }
    };

    [Theory]
    [MemberData(nameof(WrongLiterals))]
    public async Task Given_WrongLiteral_When_Loading_Then_Literal(string name, string from, string to, string path)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_literal", path, Replace(Text("scenarios/C04/scenario.yaml"), from, to));
    }

    public static TheoryData<string, string, string, string> WrongPauseLiterals() => new()
    {
        { "one start", "after_start_line_ms: [60000, 150000]", "after_start_line_ms: [60000]", "consumer_processing.configurations.C1.pause.after_start_line_ms" },
        { "three starts", "after_start_line_ms: [60000, 150000]", "after_start_line_ms: [60000, 150000, 240000]", "consumer_processing.configurations.C1.pause.after_start_line_ms" },
        { "first start 59999", "after_start_line_ms: [60000, 150000]", "after_start_line_ms: [59999, 150000]", "consumer_processing.configurations.C1.pause.after_start_line_ms" },
        { "second start 150001", "after_start_line_ms: [60000, 150000]", "after_start_line_ms: [60000, 150001]", "consumer_processing.configurations.C1.pause.after_start_line_ms" },
        { "starts as a scalar", "after_start_line_ms: [60000, 150000]", "after_start_line_ms: 60000", "consumer_processing.configurations.C1.pause.after_start_line_ms" },
        { "start quoted", "after_start_line_ms: [60000, 150000]", "after_start_line_ms: [\"60000\", 150000]", "consumer_processing.configurations.C1.pause.after_start_line_ms" },
        { "duration 14999", "duration_ms: 15000", "duration_ms: 14999", "consumer_processing.configurations.C1.pause.duration_ms" },
        { "duration 15001", "duration_ms: 15000", "duration_ms: 15001", "consumer_processing.configurations.C1.pause.duration_ms" },
        { "duration quoted", "duration_ms: 15000", "duration_ms: \"15000\"", "consumer_processing.configurations.C1.pause.duration_ms" }
    };

    [Theory]
    [MemberData(nameof(WrongPauseLiterals))]
    public async Task Given_WrongPauseLiteral_When_Loading_Then_Literal(string name, string from, string to, string path)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_literal", path, Replace(Text("scenarios/C04/scenario.yaml"), from, to));
    }

    [Theory]
    [InlineData("window_ms: 419999")]
    [InlineData("window_ms: 420001")]
    [InlineData("window_ms: 360000")]
    [InlineData("window_ms: \"420000\"")]
    public async Task Given_WrongC04Window_When_Loading_Then_LiteralNamingTheItemsValue(string window)
    {
        var yaml = Replace(Text("scenarios/C04/scenario.yaml"), "window_ms: 420000", window);
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_literal", "consumer_processing.window_ms"), (diagnostic.Code, diagnostic.FieldPath));
        Assert.Equal("The window must be 420000 milliseconds.", diagnostic.Message);
    }

    public static TheoryData<string, string, string> WrongReplacements() => new()
    {
        { "C1 replaces nothing", C1Replacement, "  C1: {}\n" },
        { "C0 replaces the session timeout", "  C0: {}\n", "  C0:\n    EnrichmentConsumer:\n      session.timeout.ms: 6000\n" },
        { "C1 timeout 6001", C1Replacement, "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 6001\n" }
    };

    [Theory]
    [MemberData(nameof(WrongReplacements))]
    public async Task Given_WrongReplacements_When_Loading_Then_Experiment(string name, string from, string to)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text("scenarios/C04/scenario.yaml"), from, to));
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
        var source = new InMemoryScenarioSource(("scenarios/C04/scenario.yaml", yaml), ($"scenarios/profiles/{ProfileSlug}.yaml", Text(Profile)));
        return await ScenarioTestData.Loader(source).LoadAsync("C04", TestContext.Current.CancellationToken);
    }
}
