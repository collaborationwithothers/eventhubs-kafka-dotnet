using System.Collections.Immutable;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for K04 (plan k04-run 3A.1 and 3A.2, test M1): the committed file, the closed entry shape and the fixed replacements.
[Trait("Category", "Unit")]
public sealed class K04ConsumerProcessingDefinitionTests
{
    private const string Profile = "c01-consumer";
    private const string Path = "scenarios/K04/scenario.yaml";
    private const string Pauses = "      idle_pauses: {count: 5, every_ms: 60000, duration_ms: 20000}\n";
    private const string C0Entry = "    C0:\n      record_connections: true\n" + Pauses;
    private const string C1Entry = "    C1:\n      record_connections: true\n" + Pauses;
    private const string C0Overrides = "  C0:\n    EnrichmentConsumer:\n      connections.max.idle.ms: 10000\n";
    private const string C1Overrides = "  C1:\n    EnrichmentConsumer:\n      broker.address.ttl: 0\n      connections.max.idle.ms: 10000\n";

    [Fact]
    public async Task Given_CommittedK04File_When_Loading_Then_BothConfigurationsDeclareConnectionsPausesAndReplacements()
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
        Assert.Equal(["C0", "C1"], processing.IdlePauses.Keys.Order(StringComparer.Ordinal));
        Assert.All(processing.IdlePauses.Values, pauses => Assert.Equal(new ConsumerIdlePauseDeclaration(5, 60000, 20000), pauses));
        Assert.Equal(["connections.max.idle.ms=10000"], Replacements(loaded, "C0"));
        Assert.Equal(["broker.address.ttl=0", "connections.max.idle.ms=10000"], Replacements(loaded, "C1"));
        Assert.Equal(Profile, loaded.Profile.Id);
    }

    private static IEnumerable<string> Replacements(LoadedScenario loaded, string configuration) =>
        loaded.Definition.Configurations[configuration].Overrides[KafkaClientRole.EnrichmentConsumer]
            .Select(setting => $"{setting.Key}={setting.Value.Value}").Order(StringComparer.Ordinal);

    public static TheoryData<string, string, string, string> BadEntries()
    {
        const string Path0 = "consumer_processing.configurations.C0";
        const string Path1 = "consumer_processing.configurations.C1";
        static string Entry(string record, string pauses) => $"    C0:\n      record_connections: {record}\n" + pauses;
        static string Declared(string body) => Entry("true", $"      idle_pauses: {{{body}}}\n");
        return new()
        {
            { "consumer_processing_shape", Path0, C0Entry, "    C0: {}\n" },
            { "consumer_processing_shape", Path0, C0Entry, Entry("true", "") },
            { "consumer_processing_shape", Path0, C0Entry, Entry("true", Pauses + "      resource_interval_ms: 1000\n") },
            { "consumer_processing_shape", Path0, C0Entry, Entry("\"true\"", Pauses) },
            { "consumer_processing_shape", Path0, C0Entry, Entry("1", Pauses) },
            { "consumer_processing_shape", Path0, C0Entry, Entry("true", "      idle_pauses: 5\n") },
            { "consumer_processing_shape", Path0, C0Entry, Declared("count: 5, duration_ms: 20000") },
            { "consumer_processing_shape", Path0, C0Entry, Declared("count: 5, every_ms: 60000, duration_ms: 20000, extra: 1") },
            { "consumer_processing_shape", Path0, C0Entry, Declared("count: \"5\", every_ms: 60000, duration_ms: 20000") },
            { "consumer_processing_shape", Path0, C0Entry, Declared("count: 5, every_ms: 60000.0, duration_ms: 20000") },
            { "consumer_processing_shape", Path0, C0Entry, Declared("count: 5, every_ms: 60000, duration_ms: \"20000\"") },
            { "consumer_processing_literal", Path0 + ".idle_pauses.count", C0Entry, Declared("count: 4, every_ms: 60000, duration_ms: 20000") },
            { "consumer_processing_literal", Path0 + ".idle_pauses.count", C0Entry, Declared("count: 6, every_ms: 60000, duration_ms: 20000") },
            { "consumer_processing_literal", Path0 + ".idle_pauses.every_ms", C0Entry, Declared("count: 5, every_ms: 59999, duration_ms: 20000") },
            { "consumer_processing_literal", Path0 + ".idle_pauses.duration_ms", C0Entry, Declared("count: 5, every_ms: 60000, duration_ms: 20001") },
            { "consumer_processing_literal", Path0 + ".record_connections", C0Entry, Entry("false", Pauses) },
            { "consumer_processing_literal", Path1 + ".record_connections", C1Entry, "    C1:\n      record_connections: false\n" + Pauses },
            { "consumer_processing_literal", "consumer_processing.window_ms", "  window_ms: 480000\n", "  window_ms: 360000\n" },
        };
    }

    [Theory]
    [MemberData(nameof(BadEntries))]
    public async Task Given_WrongEntries_When_Loading_Then_ShapeOrLiteralAtThePath(string code, string path, string from, string to) =>
        await AssertOnly(code, path, Replace(Text(Path), from, to));

    [Fact]
    public async Task Given_C1RemovedFromTheDeclaration_When_Loading_Then_ConfigurationsMustEqualTheScenarios() =>
        await AssertOnly("consumer_processing_configurations", "consumer_processing.configurations",
            Replace(Text(Path), C1Entry, ""));

    // Only 3A.1's replacements are the experiment: another value, a missing one or one in the other configuration fails.
    [Theory]
    [InlineData(C1Overrides, "  C1:\n    EnrichmentConsumer:\n      broker.address.ttl: 1\n      connections.max.idle.ms: 10000\n")]
    [InlineData(C0Overrides, "  C0:\n    EnrichmentConsumer:\n      broker.address.ttl: 0\n      connections.max.idle.ms: 10000\n")]
    [InlineData(C1Overrides, "  C1:\n    EnrichmentConsumer:\n      broker.address.ttl: 0\n")]
    [InlineData(C1Overrides, "  C1:\n    EnrichmentConsumer:\n      broker.address.ttl: 86400000\n      connections.max.idle.ms: 10000\n")]
    [InlineData(C0Overrides, "  C0: {}\n")]
    public async Task Given_OtherReplacements_When_Loading_Then_TheFixedExperimentFails(string from, string to) =>
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text(Path), from, to));

    // The override policy is applied when the scenario is resolved, and omission stays A04's alone. The rows take both ranges to their ends, except that
    // connections.max.idle.ms starts at 1: its range starts at 0, the baseline, and a replacement equal to the baseline is refused as no_op_override.
    [Theory]
    [InlineData("broker.address.ttl: -1", "setting_out_of_range")]
    [InlineData("broker.address.ttl: 0", null)]
    [InlineData("broker.address.ttl: 86400000", null)]
    [InlineData("broker.address.ttl: 86400001", "setting_out_of_range")]
    [InlineData("connections.max.idle.ms: -1", "setting_out_of_range")]
    [InlineData("connections.max.idle.ms: 1", null)]
    [InlineData("connections.max.idle.ms: 2147483647", null)]
    [InlineData("connections.max.idle.ms: omit", "setting_out_of_range")]
    public async Task Given_AReplacementOfTheConsumer_When_Resolving_Then_ThePolicyRangeApplies(string replacement, string? code)
    {
        // The reader fixes C1's values, so the other values go to the resolver through the loaded definition.
        LoadedScenario loaded = await Load(Text(Path));
        string[] pair = replacement.Split(": ");
        var error = Resolve(With(loaded, "C1", KafkaClientRole.EnrichmentConsumer, pair[0], pair[1]));
        if (code is null) Assert.Null(error);
        else Assert.Equal(code, Assert.Single(error!.Diagnostics).Code);
    }

    [Fact]
    public async Task Given_TheAddressTtlForTheLoadGenerator_When_Resolving_Then_TheRoleIsRefused()
    {
        LoadedScenario loaded = await Load(Text(Path));
        var error = Resolve(With(loaded, "C0", KafkaClientRole.LoadGenProducer, "broker.address.ttl", "0"));
        Assert.Equal("unsupported_setting", Assert.Single(error!.Diagnostics).Code);
    }

    private static LoadedScenario With(LoadedScenario loaded, string id, KafkaClientRole role, string key, string value)
    {
        ScenarioConfiguration configuration = loaded.Definition.Configurations[id];
        var location = configuration.Overrides[KafkaClientRole.EnrichmentConsumer]["connections.max.idle.ms"].Location;
        var overrides = ImmutableDictionary<KafkaClientRole, ImmutableDictionary<string, SettingOverride>>.Empty
            .Add(role, ImmutableDictionary<string, SettingOverride>.Empty.Add(key, new SettingOverride(value, location)));
        return new LoadedScenario(loaded.Definition with
        {
            Configurations = loaded.Definition.Configurations.SetItem(id, configuration with { Overrides = overrides })
        }, loaded.Profile);
    }

    private static ScenarioValidationException? Resolve(LoadedScenario loaded)
    {
        using var services = ScenarioTestData.Provider(KafkaClientRole.LoadGenProducer, KafkaClientRole.EnrichmentConsumer, KafkaClientRole.VerifierConsumer);
        var resolver = new ScenarioResolver(services.GetRequiredService<KafkaConfigurationFactory>());
        try { resolver.Resolve(loaded); return null; }
        catch (ScenarioValidationException error) { return error; }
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
