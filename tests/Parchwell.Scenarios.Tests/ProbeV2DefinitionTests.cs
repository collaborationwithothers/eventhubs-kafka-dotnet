using System.Reflection;
using System.Security.Cryptography;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

[Trait("Category", "Unit")]
public sealed class ProbeV2DefinitionTests
{
    [Theory]
    [InlineData("B08", 2)]
    [InlineData("E01", 2)]
    [InlineData("F06", 12)]
    [InlineData("A05", 3)]
    [InlineData("A06", 2)]
    public async Task Given_ProbeFile_When_LoadingAndResolving_Then_PreservesExactRowsAndBaselineDeltas(string item, int count)
    {
        var loaded = await Load(item);
        var definition = loaded.Definition;
        Assert.Null(definition.SingleAction);
        var probe = Assert.IsType<ProbeV2Definition>(definition.ProbeV2);
        Assert.Equal(count, probe.Configurations.Count);
        Assert.Equal(5, definition.Repeats);
        Assert.Equal([KafkaClientRole.LoadGenProducer, KafkaClientRole.VerifierConsumer], definition.Roles);
        Assert.IsType<NoGate>(definition.Gate);
        Assert.Equal(LiveFaultKind.None, definition.Fault.Live.Kind);
        Assert.Equal(ComponentFaultKind.None, definition.Fault.Component.Kind);
        Assert.Equal(4, definition.Measures.Length);
        foreach (var role in definition.Roles)
            Assert.Equal(["single_action.client_errors", "single_action.outcome"], definition.Measures.Where(m => m.Role == role).Select(m => m.Id).Order(StringComparer.Ordinal));
        using var services = ScenarioTestData.Provider([.. definition.Roles]);
        var factory = services.GetRequiredService<KafkaConfigurationFactory>();
        var resolved = new ScenarioResolver(factory).Resolve(loaded);
        for (int index = 0; index < count; index++)
        {
            var id = "C" + index.ToString(System.Globalization.CultureInfo.InvariantCulture);
            Assert.Equal(Expected(item, index), probe.Configurations[id]);
            foreach (var role in definition.Roles)
            {
                var baseline = role == KafkaClientRole.LoadGenProducer
                    ? factory.CreateLoadGenProducer().Configuration.ToDictionary(x => x.Key, x => x.Value, StringComparer.Ordinal)
                    : factory.CreateVerifierConsumer().Configuration.ToDictionary(x => x.Key, x => x.Value, StringComparer.Ordinal);
                if (item == "B08" && id == "C1" && role == KafkaClientRole.LoadGenProducer) baseline["partitioner"] = "murmur2_random";
                Assert.Equal(baseline.OrderBy(x => x.Key, StringComparer.Ordinal),
                    resolved.Configurations[id].Roles[role].Settings.Select(x => KeyValuePair.Create(x.Key, x.Value.Value)).OrderBy(x => x.Key, StringComparer.Ordinal));
            }
            var changes = definition.Configurations[id].Overrides.SelectMany(role => role.Value.Select(setting => $"{role.Key}:{setting.Key}={setting.Value.Value}"));
            Assert.Equal(item == "B08" && id == "C1" ? ["LoadGenProducer:partitioner=murmur2_random"] : Array.Empty<string>(), changes);
        }
    }

    [Theory]
    [InlineData("action: produce_one", "action: subscribe")]
    [InlineData("role: LoadGenProducer", "role: VerifierConsumer")]
    [InlineData("service_account: loadgen", "service_account: verifier")]
    [InlineData("topic: document-events", "topic: document-state")]
    [InlineData("partition_mode: automatic", "partition_mode: explicit")]
    [InlineData("partition: null", "partition: 0")]
    [InlineData("partition: null", "partition: 'null'")]
    [InlineData("value_kind: marker", "value_kind: empty")]
    [InlineData("window_ms: 330000", "window_ms: 329999")]
    [InlineData("window_ms: 330000", "window_ms: '330000'")]
    [InlineData("window_ms: 330000", "window_ms: 2147483648")]
    [InlineData("key_rule: b08_fixed", "key_rule: e01_unique")]
    [InlineData("read_rule: delivery_location", "read_rule: seeded_location")]
    [InlineData("      read_rule: delivery_location\n", "")]
    [InlineData("      action: produce_one", "      unknown: 1\n      action: produce_one")]
    public async Task Given_ChangedRowField_When_Loading_Then_RejectsLiteral(string before, string after)
    {
        var yaml = Text("B08");
        var position = yaml.IndexOf("probe_v2:", StringComparison.Ordinal);
        var mutated = yaml[..position] + yaml[position..].Replace(before, after, StringComparison.Ordinal);
        Assert.NotEqual(yaml, mutated);
        await Reject("B08", mutated, "probe_v2_literal");
    }

    [Theory]
    [InlineData("A05", "C0", "bootstrap_port: 9093", "bootstrap_port: 9092")]
    [InlineData("A05", "C2", "bootstrap_port: 9092", "bootstrap_port: 9093")]
    [InlineData("A05", "C2", "bootstrap_port: 9092", "bootstrap_port: '9092'")]
    [InlineData("A05", "C2", "network_path: private", "network_path: blocked")]
    [InlineData("A05", "C1", "network_path: blocked", "network_path: private")]
    [InlineData("A05", "C1", "      bootstrap_port: 9093\n", "")]
    [InlineData("A05", "C1", "      network_path: blocked\n", "")]
    [InlineData("B08", "C0", "      read_rule: delivery_location\n", "      read_rule: delivery_location\n      bootstrap_port: 9093\n")]
    [InlineData("B08", "C0", "      read_rule: delivery_location\n", "      read_rule: delivery_location\n      network_path: private\n")]
    public async Task Given_ChangedNetworkField_When_Loading_Then_RejectsLiteral(string item, string configuration, string before, string after)
    {
        // Change only the named row, so that the same text in another row cannot cause the rejection.
        var yaml = Text(item);
        var row = yaml.IndexOf("    " + configuration + ":\n      action:", StringComparison.Ordinal);
        var position = yaml.IndexOf(before, row, StringComparison.Ordinal);
        var next = yaml.IndexOf("\n    C", row + 1, StringComparison.Ordinal);
        Assert.True(row >= 0 && position >= 0 && (next < 0 || position < next));
        await Reject(item, yaml[..position] + after + yaml[(position + before.Length)..], "probe_v2_literal");
    }

    [Theory]
    [InlineData("A06", "C0", "      reconnect_backoff_ms: 2000\n", "      reconnect_backoff_ms: 1999\n")]
    [InlineData("A06", "C0", "      reconnect_backoff_ms: 2000\n", "      reconnect_backoff_ms: 2001\n")]
    [InlineData("A06", "C0", "      reconnect_backoff_ms: 2000\n", "      reconnect_backoff_ms: '2000'\n")]
    [InlineData("A06", "C0", "      reconnect_backoff_ms: 2000\n", "")]
    [InlineData("A06", "C1", "      reconnect_backoff_ms: 2000\n", "      reconnect_backoff_ms: 1999\n")]
    [InlineData("A06", "C1", "      reconnect_backoff_ms: 2000\n", "      reconnect_backoff_ms: 2001\n")]
    [InlineData("A06", "C1", "      reconnect_backoff_ms: 2000\n", "      reconnect_backoff_ms: '2000'\n")]
    [InlineData("A06", "C1", "      reconnect_backoff_ms: 2000\n", "")]
    [InlineData("A05", "C0", "      network_path: private\n", "      network_path: private\n      reconnect_backoff_ms: 2000\n")]
    [InlineData("B08", "C0", "      read_rule: delivery_location\n", "      read_rule: delivery_location\n      reconnect_backoff_ms: 2000\n")]
    public async Task Given_ReconnectBackoff_When_Changed_Then_RejectsLiteral(string item, string configuration, string before, string after)
    {
        var yaml = Text(item);
        var row = yaml.IndexOf("    " + configuration + ":\n      action:", StringComparison.Ordinal);
        var position = yaml.IndexOf(before, row, StringComparison.Ordinal);
        var next = yaml.IndexOf("\n    C", row + 1, StringComparison.Ordinal);
        Assert.True(row >= 0 && position >= 0 && (next < 0 || position < next));
        await Reject(item, yaml[..position] + after + yaml[(position + before.Length)..], "probe_v2_literal");
    }

    // The hashes are of the expected outcomes that Hari approved on issue 1103: plan sections 3.2 and 3.3, with the
    // untestable, no_verdict_when and precedence texts of plan check comment 8233425388. The limits and sources of
    // A06 are those of section 3.3 of the a06-steady-path plan, approved in comment 8280850110 on issue 1103. The
    // D01 and D03 hashes are of the texts in sections 3.3 and 3.4 of the d01-d03-batch plan, approved on issue 1104.
    [Theory]
    [InlineData("A05", "783c10027ccb01e36f039f91fe06946d075262079a7ce2661f06d778ab9f8a40")]
    [InlineData("A06", "f539fa55e4d35d055e9b8f7dbba8edea109fe6dcf08bf4dd75fe28a89a104e09")]
    [InlineData("D01", "3406da73070c3c826a0320d69da22a0056a921f6a7056e79edd4217aeb9a1797")]
    [InlineData("D03", "433c8b43e59a8f37357c7a47d649b97e38dd9744b01b9b9e392ce15e76cce9f3")]
    public void Given_NetworkItem_When_ExpectedFileIsRead_Then_BytesMatchTheApprovedText(string item, string sha256) =>
        Assert.Equal(sha256, Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(RepositoryPath("scenarios", item, "expected.yaml")))));

    [Theory]
    [InlineData("Parchwell.LoadGen")]
    [InlineData("Parchwell.Verifier")]
    public void Given_WorkerProjects_When_Packaging_Then_NetworkItemsAreIncluded(string project)
    {
        var text = File.ReadAllText(RepositoryPath("src", project, project + ".csproj"));
        foreach (var item in new[] { "A05", "A06" })
            Assert.Equal(2, text.Split($"<Content Include=\"../../scenarios/{item}/scenario.yaml\"", StringSplitOptions.None).Length);
    }

    [Theory]
    [InlineData("B08")]
    [InlineData("E01")]
    [InlineData("F06")]
    [InlineData("D01")]
    public async Task Given_MissingDeclaration_When_Loading_Then_RequiresProbeV2(string item) =>
        await Reject(item, Text(item).Split("probe_v2:", StringSplitOptions.None)[0], "probe_v2_required");

    [Theory]
    [InlineData("probe_v2:\n  configurations:", "probe_v2: []\nunused:")]
    [InlineData("    C1:\n      action:", "    C2:\n      action:")]
    [InlineData("  C0: {}", "  extra: {}\n  C0: {}")]
    [InlineData("  C0: {}\n", "")]
    public async Task Given_ChangedConfigurationSet_When_Loading_Then_RejectsMatrix(string before, string after)
    {
        var original = Text("B08");
        var mutated = original.Replace(before, after, StringComparison.Ordinal);
        Assert.NotEqual(original, mutated);
        await Reject("B08", mutated, "probe_v2_configurations");
    }

    [Theory]
    [InlineData("repeats: 5", "repeats: 6")]
    [InlineData("single_action.outcome", "ledger.delivery_error_code")]
    [InlineData("  live:\n    kind: none", "  live:\n    kind: throttling\n    configurations: [C0]")]
    [InlineData("  component:\n    kind: none", "  component:\n    kind: toxiproxy_latency\n    configurations: [C0]\n    direction: downstream\n    latency_ms: 1")]
    public async Task Given_ChangedExperimentConstraint_When_Loading_Then_RejectsLiteral(string before, string after) =>
        await Reject("B08", Text("B08").Replace(before, after, StringComparison.Ordinal), "probe_v2_literal");

    [Theory]
    [InlineData("value_kind: 'null'", "value_kind: empty")]
    [InlineData("value_kind: 'null'", "value_kind: null")]
    [InlineData("value_kind: empty", "value_kind: 'null'")]
    [InlineData("partition: 0", "partition: 1")]
    public async Task Given_NullEmptyOrPartitionMutation_When_Loading_Then_RejectsConflation(string before, string after) =>
        await Reject("E01", Text("E01").Replace(before, after, StringComparison.Ordinal), "probe_v2_literal");

    [Fact]
    public async Task Given_ProbeOnLegacyItem_When_Loading_Then_RejectsUnexpectedGeneration() =>
        await Reject("A01", ScenarioTestData.ValidScenario + "\nprobe_v2: {configurations: {}}\n", "probe_v2_unexpected");

    [Fact]
    public async Task Given_MixedProbeGenerations_When_Loading_Then_RejectsUnexpectedGeneration() =>
        await Reject("B08", Text("B08") + "\nsingle_action: {configurations: {}}\n", "probe_v2_unexpected");

    [Theory]
    [InlineData("partitioner: murmur2_random", "partitioner: consistent_random")]
    [InlineData("  C0: {}", "  C0:\n    LoadGenProducer:\n      partitioner: consistent_random")]
    [InlineData("partitioner: murmur2_random", "partitioner: murmur2_random\n      message.max.bytes: 2000000")]
    public async Task Given_ExtraOrMissingDelta_When_Loading_Then_RejectsDelta(string before, string after) =>
        await Reject("B08", Text("B08").Replace(before, after, StringComparison.Ordinal), "probe_v2_deltas");

    [Fact]
    public async Task Given_ProbeGate_When_Loading_Then_RejectsGate()
    {
        var yaml = Text("B08").Replace("gate:\n  kind: none", "gate:\n  kind: probe\n  configuration: C0\n  repeats: 5\n  configurations: [C1]\n  predicate: {id: stats.broker.throttle.max, role: LoadGenProducer, operator: greater_than, threshold_ms: 1}", StringComparison.Ordinal);
        await Reject("B08", yaml, "probe_v2_literal");
    }

    [Fact]
    public async Task Given_D01_When_Loaded_Then_RowsAreExact()
    {
        var definition = (await Load("D01")).Definition;
        var probe = Assert.IsType<ProbeV2Definition>(definition.ProbeV2);
        Assert.Equal([KafkaClientRole.LoadGenProducer], definition.Roles);
        Assert.Equal(["single_action.client_errors", "single_action.outcome"], definition.Measures.Select(m => m.Id).Order(StringComparer.Ordinal));
        Assert.All(definition.Measures, measure => Assert.Equal(KafkaClientRole.LoadGenProducer, measure.Role));
        Assert.Equal(5, definition.Repeats);
        (string Action, string Topic)[] rows = [("create_topics", "d01-create"), ("create_partitions", "d01-partitions"), ("describe_configs", "document-events")];
        Assert.Equal(6, probe.Configurations.Count);
        for (int index = 0; index < rows.Length * 2; index++)
            Assert.Equal(new(rows[index % 3].Action, KafkaClientRole.LoadGenProducer, index < 3 ? "loadgen" : "probe", rows[index % 3].Topic, "none", null, "none", 120000, "none", "azure_listing", 9093, "private"),
                probe.Configurations["C" + index.ToString(System.Globalization.CultureInfo.InvariantCulture)]);
    }

    [Theory]
    [InlineData("window_ms: 120000", "window_ms: 330000", "probe_v2_literal")]
    [InlineData("topic: d01-create", "topic: document-state", "probe_v2_literal")]
    [InlineData("- LoadGenProducer\n", "- LoadGenProducer\n- VerifierConsumer\n", "probe_v2_literal")]
    [InlineData("probe_v2:", "- id: stats.broker.disconnects\n  role: LoadGenProducer\nprobe_v2:", "probe_v2_literal")]
    [InlineData("id: single_action.client_errors", "id: stats.broker.disconnects", "probe_v2_literal")]
    [InlineData("  C2: {}\n", "", "probe_v2_configurations")]
    [InlineData("  C5: {}\n", "", "probe_v2_configurations")]
    [InlineData("service_account: probe", "service_account: loadgen", "probe_v2_literal")]
    public async Task Given_ChangedD01_When_Loading_Then_Rejects(string before, string after, string code)
    {
        var yaml = Text("D01").Replace(before, after, StringComparison.Ordinal);
        Assert.NotEqual(Text("D01"), yaml);
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load("D01", yaml));
        Assert.Contains(error.Diagnostics, diagnostic => diagnostic.Code == code);
    }

    [Fact]
    public async Task Given_F06WithoutItsConsumer_When_Loading_Then_RejectsLiteral()
    {
        var yaml = Text("F06")
            .Replace("- VerifierConsumer\n", "", StringComparison.Ordinal)
            .Replace("- id: single_action.outcome\n  role: VerifierConsumer\n", "", StringComparison.Ordinal)
            .Replace("- id: single_action.client_errors\n  role: VerifierConsumer\n", "", StringComparison.Ordinal);
        Assert.DoesNotContain("\n  role: VerifierConsumer\n", yaml, StringComparison.Ordinal);
        await Reject("F06", yaml, "probe_v2_literal");
    }

    private static ProbeV2Configuration Expected(string item, int index)
    {
        if (item == "B08") return new("produce_one", KafkaClientRole.LoadGenProducer, "loadgen", "document-events", "automatic", null, "marker", 330000, "b08_fixed", "delivery_location", 9093, "private");
        if (item == "E01") return new("produce_one", KafkaClientRole.LoadGenProducer, "probe", "document-state", "explicit", 0, index == 0 ? "empty" : "null", 330000, "e01_unique", "delivery_location", 9093, "private");
        if (item is "A05" or "A06")
        {
            (int Port, string Path) network = (item, index) switch
            {
                ("A05", 1) => (9093, "blocked"),
                ("A05", 2) => (9092, "private"),
                ("A06", 1) => (9093, "public_address"),
                _ => (9093, "private"),
            };
            return new("produce_one", KafkaClientRole.LoadGenProducer, "loadgen", "document-events", "explicit", 0, "marker", 330000, "item_unique", "delivery_location", network.Port, network.Path)
                { ReconnectBackoffMs = item == "A06" ? 2000 : null };
        }
        (string Account, string Topic, bool Produce)[] matrix =
        [
            ("loadgen", "document-events", true), ("probe", "document-events", true),
            ("loadgen", "document-state", true), ("probe", "document-state", true),
            ("loadgen", "document-events-dlq", true), ("probe", "document-events-dlq", true),
            ("probe", "document-events", false), ("probe", "document-state", false), ("probe", "document-events-dlq", false),
            ("enrichment-consumer", "document-events", false), ("enrichment-consumer", "document-state", false), ("enrichment-consumer", "document-events-dlq", false)
        ];
        var row = matrix[index];
        return new(row.Produce ? "produce_one" : "assign_consume", row.Produce ? KafkaClientRole.LoadGenProducer : KafkaClientRole.VerifierConsumer,
            row.Account, row.Topic, "explicit", 0, "marker", row.Produce ? 330000 : 120000,
            row.Produce ? "f06_unique" : "f06_seed", row.Produce ? "delivery_location" : "seeded_location", 9093, "private");
    }

    // A05 and A06 are read from the repository; the older files are embedded in the test assembly.
    internal static string Text(string item) => item is "A05" or "A06"
        ? File.ReadAllText(RepositoryPath("scenarios", item, "scenario.yaml"))
        : Resource("Parchwell.Scenarios.Tests.ProbeV2." + item + ".scenario.yaml");

    private static string RepositoryPath(params string[] parts)
    {
        var root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "Parchwell.slnx"))) root = Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        return Path.Combine([root, .. parts]);
    }

    private static string Resource(string name)
    {
        using var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(name) ?? throw new InvalidOperationException(name);
        using var reader = new StreamReader(stream);
        return reader.ReadToEnd();
    }

    private static async Task<LoadedScenario> Load(string item, string? yaml = null)
    {
        var source = item == "A01" ? ScenarioTestData.Source(yaml!) :
            new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", yaml ?? Text(item)),
                ("scenarios/profiles/saturation-ramp.yaml", Resource("Parchwell.Scenarios.Tests.A01.saturation-ramp.yaml")));
        return await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
    }

    private static async Task Reject(string item, string yaml, string code)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(item, yaml));
        Assert.Contains(error.Diagnostics, diagnostic => diagnostic.Code == code);
    }
}
