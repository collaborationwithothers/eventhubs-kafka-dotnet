using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", and "Profile schema" for C09 (plan c09-commit-smoke 3A.1, 3A.2 and 3A.4, tests M1 and M2; plan c09-run 3A.1 and 3A.2, test M1).
[Trait("Category", "Unit")]
public sealed class C09ConsumerProcessingDefinitionTests
{
    private const string Profile = "c09-consumer";
    private const string ProfilePath = "scenarios/profiles/c09-consumer.yaml";
    private const string Path = "scenarios/C09/scenario.yaml";
    private const string Stop = "      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n";
    private const string C0Entry = "    C0:\n      commit_mode: auto\n      record_commit_statistics: true\n      debug: feature\n" + Stop;
    private const string C1Entry = "    C1:\n      commit_mode: explicit\n      record_commit_statistics: true\n      debug: feature\n" + Stop;
    private const string C1Override = "  C1:\n    EnrichmentConsumer:\n      enable.auto.commit: false\n";
    private const string Targets = "target_partitions: [0, 16]\n";

    [Fact]
    public async Task Given_CommittedC09Files_When_Loading_Then_ModesDebugOverrideAndTargetPartitionsAreDeclared()
    {
        LoadedScenario loaded = await Load(Text(Path));
        ConsumerProcessingDefinition processing = loaded.Definition.ConsumerProcessing!;
        Assert.Equal(900000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(("auto", "explicit"), (processing.CommitModes["C0"], processing.CommitModes["C1"]));
        Assert.Equal(["C0", "C1"], processing.RecordsCommitStatistics.Order(StringComparer.Ordinal));
        Assert.All(["C0", "C1"], id => Assert.Equal("feature", processing.DebugContexts[id]));
        Assert.True(processing.EveryMemberSettings);
        Assert.Empty(loaded.Definition.Configurations["C0"].Overrides);
        var setting = Assert.Single(loaded.Definition.Configurations["C1"].Overrides[KafkaClientRole.EnrichmentConsumer]);
        Assert.Equal(("enable.auto.commit", "false"), (setting.Key, setting.Value.Value));
        Assert.All(["C0", "C1"], id => Assert.Equal((60000, "close"), (processing.Stops[id].AfterStartLineMs, processing.Stops[id].ShutdownMode)));
        Assert.Equal(Profile, loaded.Profile.Id);
        var stage = Assert.Single(loaded.Profile.Stages);
        Assert.Equal(("backlog44", 44, 30), (stage.Id, stage.OfferedAttemptsPerSecond, stage.DurationSeconds));
        Assert.Equal(1409, loaded.Profile.Seed);
        Assert.Equal([0, 16], loaded.Profile.TargetPartitions!.Value);
        Assert.Equal(100, loaded.Profile.Consumer!.ProcessingDelayMs);
    }

    public static TheoryData<string, string, string, string> BadEntries()
    {
        const string Path0 = "consumer_processing.configurations.C0";
        const string Path1 = "consumer_processing.configurations.C1";
        static string Entry(string mode, string record, string debug) => $"    C0:\n      commit_mode: {mode}\n      record_commit_statistics: {record}\n      debug: {debug}\n" + Stop;
        static string WithStop(string entry, string stop) => entry.Replace(Stop, stop, StringComparison.Ordinal);
        return new()
        {
            { "consumer_processing_shape", Path0, C0Entry, "    C0:\n      commit_mode: auto\n      record_commit_statistics: true\n" + Stop },
            { "consumer_processing_shape", Path0, C0Entry, C0Entry + "      extra: 1\n" },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000, shutdown_mode: close, extra: 1}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: \"60000\", shutdown_mode: close}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: true, shutdown_mode: close}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000.0, shutdown_mode: close}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000, shutdown_mode: 1}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000, shutdown_mode: [close]}\n") },
            { "consumer_processing_literal", Path0 + ".stop.shutdown_mode", C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000, shutdown_mode: \"close\"}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: [60000], shutdown_mode: close}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {other: 60000, shutdown_mode: close}\n") },
            { "consumer_processing_shape", Path0, C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000, other: close}\n") },
            { "consumer_processing_literal", Path0 + ".stop.after_start_line_ms", C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 59999, shutdown_mode: close}\n") },
            { "consumer_processing_literal", Path0 + ".stop.shutdown_mode", C0Entry, WithStop(C0Entry, "      stop: {after_start_line_ms: 60000, shutdown_mode: dispose}\n") },
            { "consumer_processing_literal", Path1 + ".stop.shutdown_mode", C1Entry, WithStop(C1Entry, "      stop: {after_start_line_ms: 60000, shutdown_mode: dispose}\n") },
            { "consumer_processing_shape", Path0, C0Entry, Entry("auto", "\"true\"", "feature") },
            { "consumer_processing_shape", Path0, C0Entry, Entry("1", "true", "feature") },
            { "consumer_processing_shape", Path0, C0Entry, Entry("auto", "true", "1") },
            { "consumer_processing_literal", Path0 + ".record_commit_statistics", C0Entry, Entry("auto", "false", "feature") },
            { "consumer_processing_literal", Path0 + ".commit_mode", C0Entry, Entry("explicit", "true", "feature") },
            { "consumer_processing_literal", Path1 + ".commit_mode", C1Entry, "    C1:\n      commit_mode: auto\n      record_commit_statistics: true\n      debug: feature\n" + Stop },
            { "consumer_processing_literal", Path0 + ".debug", C0Entry, Entry("auto", "true", "cgrp") },
            { "consumer_processing_literal", "consumer_processing.window_ms", "  window_ms: 900000\n", "  window_ms: 480000\n" },
        };
    }

    [Theory]
    [MemberData(nameof(BadEntries))]
    public async Task Given_WrongEntries_When_Loading_Then_ShapeOrLiteralAtThePath(string code, string path, string from, string to) =>
        await AssertOnly(code, path, Replace(Text(Path), from, to));

    [Theory]
    [InlineData(C1Override, "  C1: {}\n")]
    [InlineData("  C0: {}\n", "  C0:\n    EnrichmentConsumer:\n      enable.auto.commit: false\n")]
    public async Task Given_OtherReplacements_When_Loading_Then_TheFixedExperimentFails(string from, string to) =>
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text(Path), from, to));

    [Theory]
    [InlineData("target_partitions: [31]\n", new[] { 31 })]
    [InlineData("target_partitions: [16, 0]\n", new[] { 16, 0 })]
    [InlineData("", null)]
    public async Task Given_ValidTargetPartitions_When_Loading_Then_TheProfileExposesThemInFileOrder(string line, int[]? expected)
    {
        LoadedScenario loaded = await Load(Text(Path), Replace(Text(ProfilePath), Targets, line));
        if (expected is null) Assert.Null(loaded.Profile.TargetPartitions);
        else Assert.Equal(expected, loaded.Profile.TargetPartitions!.Value);
    }

    [Theory]
    [InlineData("[]")]
    [InlineData("[0, 0]")]
    [InlineData("[32]")]
    [InlineData("[-1]")]
    [InlineData("[\"0\"]")]
    [InlineData("0")]
    [InlineData("[0, 1.5]")]
    [InlineData("[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 0]")]
    public async Task Given_MalformedTargetPartitions_When_Loading_Then_TheProfileIsRefused(string value) =>
        await AssertOnly("profile_target_partitions", "target_partitions", Text(Path), Replace(Text(ProfilePath), Targets, $"target_partitions: {value}\n"));

    private static async Task AssertOnly(string code, string path, string yaml, string? profile = null)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml, profile));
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

    private static async Task<LoadedScenario> Load(string yaml, string? profile = null)
    {
        var source = new InMemoryScenarioSource((Path, yaml), (ProfilePath, profile ?? Text(ProfilePath)));
        return await ScenarioTestData.Loader(source).LoadAsync("C09", TestContext.Current.CancellationToken);
    }
}
