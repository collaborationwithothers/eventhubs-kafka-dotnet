using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for C14: the committed file, C0's zombie, C1's overlap at 60000 ms with two subject
// instances and static membership, and the one session.timeout.ms replacement of C1.
[Trait("Category", "Unit")]
public sealed class C14ConsumerProcessingDefinitionTests
{
    private const string Profile = "c01-consumer";
    private const string Path = "scenarios/C14/scenario.yaml";

    [Fact]
    public async Task Given_CommittedC14File_When_Loading_Then_ExposesTheZombieTheOverlapTheInstancesAndTheMembership()
    {
        var loaded = await Load(Text(Path));
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(360000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(["C0"], processing.Zombies);
        Assert.Equal(new ConsumerOverlapDeclaration(60000), Assert.Single(processing.Overlaps).Value);
        Assert.Equal("C1", Assert.Single(processing.Overlaps).Key);
        Assert.Equal(2, Assert.Single(processing.SubjectInstances).Value);
        Assert.Equal("C1", Assert.Single(processing.SubjectInstances).Key);
        var membership = Assert.Single(processing.StaticMemberships);
        Assert.Equal(("C1", new ConsumerStaticMembershipDeclaration("c14-subject", "c14-witness")), (membership.Key, membership.Value));
        Assert.Empty(processing.Stops);
        Assert.Empty(processing.DebugContexts);
        Assert.Empty(processing.Configurations);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.Pauses);
        Assert.False(processing.EveryMemberSettings);
        Assert.Empty(loaded.Definition.Configurations["C0"].Overrides);
        var replacement = Assert.Single(Assert.Single(loaded.Definition.Configurations["C1"].Overrides).Value);
        Assert.Equal(("session.timeout.ms", "120000"), (replacement.Key, replacement.Value.Value));
    }

    [Theory]
    [InlineData("C01", "c01-consumer")]
    [InlineData("C02", "c01-consumer")]
    [InlineData("C03", "c03-consumer")]
    [InlineData("C04", "c04-consumer")]
    [InlineData("C06", "c01-consumer")]
    [InlineData("C07", "c07-consumer")]
    [InlineData("C10", "c03-consumer")]
    [InlineData("C18", "c01-consumer")]
    public async Task Given_AnotherConsumerItem_When_Loading_Then_ZombiesAreEmpty(string item, string profile)
    {
        var source = new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", Text($"scenarios/{item}/scenario.yaml")),
            ($"scenarios/profiles/{profile}.yaml", Text($"scenarios/profiles/{profile}.yaml")));
        var loaded = await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
        Assert.Empty(loaded.Definition.ConsumerProcessing!.Zombies);
    }

    [Fact]
    public async Task Given_C14WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text(Path);
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    public static TheoryData<string, string, string, string> BadEntries() => new()
    {
        { "consumer_processing_literal", "consumer_processing.configurations.C0.zombie", "zombie: true", "zombie: false" },
        { "consumer_processing_shape", "consumer_processing.configurations.C0", "      zombie: true\n", "      zombie: true\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "      static_membership: {subject: c14-subject, witness: c14-witness}\n", "" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.static_membership.subject", "subject: c14-subject", "subject: c06-subject" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.static_membership.witness", "witness: c14-witness", "witness: c06-witness" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.overlap.after_start_line_ms", "after_start_line_ms: 60000", "after_start_line_ms: 59999" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.overlap.after_start_line_ms", "after_start_line_ms: 60000", "after_start_line_ms: 60001" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_instances", "subject_instances: 2", "subject_instances: 3" },
        { "consumer_processing_literal", "consumer_processing.configurations.C1.subject_instances", "subject_instances: 2", "subject_instances: 1" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "      subject_instances: 2\n", "      subject_instances: 2\n      debug: cgrp\n" },
        { "consumer_processing_shape", "consumer_processing.configurations.C1", "      overlap: {after_start_line_ms: 60000}\n", "" }
    };

    [Theory]
    [MemberData(nameof(BadEntries))]
    public async Task Given_WrongEntries_When_Loading_Then_ShapeOrLiteralAtThePath(string code, string path, string from, string to)
    {
        await AssertOnly(code, path, Replace(Text(Path), from, to));
    }

    [Theory]
    [InlineData("359999")]
    [InlineData("360001")]
    [InlineData("900000")]
    public async Task Given_WindowOffThe360000Literal_When_Loading_Then_LiteralAtTheWindow(string window)
    {
        await AssertOnly("consumer_processing_literal", "consumer_processing.window_ms", Replace(Text(Path), "window_ms: 360000", "window_ms: " + window));
    }

    public static TheoryData<string, string, string> WrongReplacements() => new()
    {
        { "C1 replaces nothing", "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 120000\n", "  C1: {}\n" },
        { "C0 replaces the session timeout", "  C0: {}\n", "  C0:\n    EnrichmentConsumer:\n      session.timeout.ms: 120000\n" },
        { "C1 replaces with the baseline value", "session.timeout.ms: 120000", "session.timeout.ms: 30000" },
        { "C1 adds the assignment strategy", "      session.timeout.ms: 120000\n", "      session.timeout.ms: 120000\n      partition.assignment.strategy: cooperative-sticky\n" }
    };

    [Theory]
    [MemberData(nameof(WrongReplacements))]
    public async Task Given_WrongReplacements_When_Loading_Then_Experiment(string name, string from, string to)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text(Path), from, to));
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
        return await ScenarioTestData.Loader(source).LoadAsync("C14", TestContext.Current.CancellationToken);
    }
}
