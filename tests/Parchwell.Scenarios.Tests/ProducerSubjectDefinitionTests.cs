using System.Globalization;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Producer subject declaration" (plan k03-producer-run 3A, tests N1 to N4): the committed
// files, the closed declaration, the harness names the loader admits, and the load the worker and chart also fix.
// The K03-heap-limit cases protect plan k03-heap-limit-run 4.1, requirements N1 to N4.
[Trait("Category", "Unit")]
public sealed class ProducerSubjectDefinitionTests
{
    private const string Id = "K03-producer";
    private const string ScenarioPath = "scenarios/K03-producer/scenario.yaml";
    private const string ProfilePath = "scenarios/profiles/k03-producer.yaml";
    private const string C0 = "    C0: {memory_limit_mib: 4096}\n";
    private const string C1 = "    C1: {memory_limit_mib: 512}\n";
    private const string Measure = "  - {id: client.fatal_error, role: LoadGenProducer}\n";
    private const string HeapId = "K03-heap-limit";
    private const string HeapPath = "scenarios/K03-heap-limit/scenario.yaml";
    private const string HeapC0 = "    C0: {memory_limit_mib: 512}\n";
    private const string HeapC1 = "    C1: {memory_limit_mib: 512, heap_limit_percent: 47}\n";
    private const string HeapPayload = "  payload_mode: new_per_message\n";
    private const string Queue = "queue.buffering.max.kbytes";
    private const string QueueOverride = "    LoadGenProducer:\n      queue.buffering.max.kbytes: 217088\n";
    private const string HeapC1Queue = "  C1:\n" + QueueOverride;

    [Fact]
    public async Task Given_TheCommittedFile_When_Loading_Then_ItHoldsTheApprovedDeclarationAndExperiment()
    {
        var definition = (await Load(Text(ScenarioPath))).Definition;
        var subject = definition.ProducerSubject!;
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 4096, ["C1"] = 512 }, subject.MemoryLimitsMib);
        Assert.Equal(("k03-producer", "after_warmup", 0), (subject.Topic, subject.StallMode, subject.LateDeliveryMs));
        Assert.Equal(["C0", "C1"], definition.Configurations.Keys.Order(StringComparer.Ordinal));
        Assert.All(definition.Configurations.Values, configuration => Assert.Empty(configuration.Overrides));
        Assert.Equal(5, definition.Repeats);
        Assert.Equal([KafkaClientRole.LoadGenProducer], definition.Roles);
    }

    // The declaration must not leak into another item: each other committed scenario still loads, without one.
    [Fact]
    public async Task Given_EveryOtherCommittedScenario_When_Loading_Then_ItHasNoProducerSubject()
    {
        var ids = Directory.EnumerateFiles(Path.Combine(Root(), "scenarios"), "scenario.yaml", SearchOption.AllDirectories)
            .Select(file => Path.GetFileName(Path.GetDirectoryName(file)!)).Where(id => id != Id && id != HeapId).ToArray();
        Assert.Contains("K03", ids);
        foreach (string id in ids)
        {
            string scenario = $"scenarios/{id}/scenario.yaml";
            string text = Text(scenario);
            string profile = "scenarios/" + Regex.Match(text, @"^profile: (\S+)", RegexOptions.Multiline).Groups[1].Value;
            var source = new InMemoryScenarioSource((scenario, text), (profile, Text(profile)));
            var loaded = await ScenarioTestData.Loader(source).LoadAsync(id, TestContext.Current.CancellationToken);
            Assert.Null(loaded.Definition.ProducerSubject);
        }
    }

    [Fact]
    public async Task Given_TheCommittedHeapLimitFile_When_Loading_Then_ItHoldsTheApprovedDeclarationAndExperiment()
    {
        var definition = (await LoadHeap(Text(HeapPath))).Definition;
        var subject = definition.ProducerSubject!;
        Assert.Equal(new Dictionary<string, int> { ["C0"] = 512, ["C1"] = 512 }, subject.MemoryLimitsMib);
        Assert.Equal(new Dictionary<string, int> { ["C1"] = 47 }, subject.HeapLimitPercents);
        Assert.Equal(("k03-producer", "after_warmup", 0, "new_per_message"),
            (subject.Topic, subject.StallMode, subject.LateDeliveryMs, subject.PayloadMode));
        Assert.Equal(["C0", "C1"], definition.Configurations.Keys.Order(StringComparer.Ordinal));
        Assert.Equal(5, definition.Repeats);
        Assert.Equal([KafkaClientRole.LoadGenProducer], definition.Roles);
    }

    // K03-producer's declaration is as before: no payload mode and no heap percent.
    [Fact]
    public async Task Given_TheCommittedFile_When_Loading_Then_ItSetsNoPayloadModeAndNoHeapPercent()
    {
        var subject = (await Load(Text(ScenarioPath))).Definition.ProducerSubject!;
        Assert.Null(subject.PayloadMode);
        Assert.Empty(subject.HeapLimitPercents);
    }

    [Fact]
    public async Task Given_TheCommittedHeapLimitFile_When_Resolving_Then_OnlyTheQueueLimitDiffersFromTheBaseline()
    {
        var loaded = await LoadHeap(Text(HeapPath));
        using var services = ScenarioTestData.Provider(KafkaClientRole.LoadGenProducer);
        var resolved = new ScenarioResolver(services.GetRequiredService<KafkaConfigurationFactory>()).Resolve(loaded);
        var c0 = resolved.Configurations["C0"].Roles[KafkaClientRole.LoadGenProducer].Settings;
        var c1 = resolved.Configurations["C1"].Roles[KafkaClientRole.LoadGenProducer].Settings;

        Assert.Equal(c0.ToDictionary(pair => pair.Key, pair => pair.Value.Value), c1.ToDictionary(pair => pair.Key, pair => pair.Value.Value));
        foreach (var settings in new[] { c0, c1 })
        {
            var replaced = Assert.Single(settings, pair => pair.Value.Override is not null);
            Assert.Equal((Queue, "217088", "1048576"), (replaced.Key, replaced.Value.Value, replaced.Value.Baseline.Value));
        }
    }

    public static TheoryData<string, string, string, string> BadHeapDeclarations() => new()
    {
        { "producer_subject_literal", "producer_subject.configurations.C0.memory_limit_mib", HeapC0, "    C0: {memory_limit_mib: 511}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C0.memory_limit_mib", HeapC0, "    C0: {memory_limit_mib: 513}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C1.memory_limit_mib", HeapC1, "    C1: {memory_limit_mib: 511, heap_limit_percent: 47}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C1.heap_limit_percent", HeapC1, "    C1: {memory_limit_mib: 512, heap_limit_percent: 46}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C1.heap_limit_percent", HeapC1, "    C1: {memory_limit_mib: 512, heap_limit_percent: 48}\n" },
        { "producer_subject_literal", "producer_subject.payload_mode", HeapPayload, "  payload_mode: reused\n" },
        { "producer_subject_literal", "producer_subject.late_delivery_ms", "  late_delivery_ms: 0\n", "  late_delivery_ms: 1\n" },
        { "producer_subject_shape", "producer_subject.configurations.C0", HeapC0, "    C0: {memory_limit_mib: 512, heap_limit_percent: 47}\n" },
        { "producer_subject_shape", "producer_subject.configurations.C1", HeapC1, "    C1: {memory_limit_mib: 512}\n" },
        { "producer_subject_shape", "producer_subject", HeapPayload, "" },
        { "producer_subject_shape", "producer_subject.configurations.C1.heap_limit_percent", HeapC1, "    C1: {memory_limit_mib: 512, heap_limit_percent: \"47\"}\n" },
        { "producer_subject_experiment", "configurations.C1", HeapC1Queue, HeapC1Queue.Replace("217088", "217087", StringComparison.Ordinal) },
        { "producer_subject_experiment", "configurations.C1", HeapC1Queue, HeapC1Queue.Replace("217088", "217089", StringComparison.Ordinal) },
        { "producer_subject_experiment", "configurations.C1", HeapC1Queue, HeapC1Queue.Replace("217088", "1048576", StringComparison.Ordinal) },
        { "producer_subject_experiment", "configurations.C1", HeapC1Queue, "  C1: {}\n" },
        { "producer_subject_experiment", "configurations.C1", HeapC1Queue, "  C1:\n    LoadGenProducer: {}\n" },
        { "producer_subject_experiment", "configurations.C1", HeapC1Queue, HeapC1Queue + "      linger.ms: 6\n" },
        { "producer_subject_experiment", "repeats", "repeats: 5\n", "repeats: 6\n" },
    };

    [Theory]
    [MemberData(nameof(BadHeapDeclarations))]
    public async Task Given_OneWrongNode_When_LoadingK03HeapLimit_Then_OnlyItsCodeIsRaisedAtItsPath(string code, string path, string from, string to)
    {
        Assert.Equal([(code, path)], await HeapErrors(Replace(Text(HeapPath), from, to)));
    }

    // Only the heap-limit scenario may declare a payload mode, a heap percent or a queue override.
    public static TheoryData<string, string, string, string> OnlyHeapLimitMayDeclare() => new()
    {
        { "producer_subject_shape", "producer_subject", "  late_delivery_ms: 0\n", "  late_delivery_ms: 0\n" + HeapPayload },
        { "producer_subject_shape", "producer_subject.configurations.C1", C1, "    C1: {memory_limit_mib: 512, heap_limit_percent: 47}\n" },
        { "producer_subject_experiment", "configurations.C1", "  C1: {}\n", HeapC1Queue },
    };

    [Theory]
    [MemberData(nameof(OnlyHeapLimitMayDeclare))]
    public async Task Given_AHeapLimitDeclaration_When_LoadingK03Producer_Then_ItIsRefused(string code, string path, string from, string to)
    {
        Assert.Equal([(code, path)], await Errors(Replace(Text(ScenarioPath), from, to)));
    }

    public static TheoryData<string, string, string, string> BadDeclarations() => new()
    {
        { "producer_subject_literal", "producer_subject.configurations.C0.memory_limit_mib", C0, "    C0: {memory_limit_mib: 4095}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C0.memory_limit_mib", C0, "    C0: {memory_limit_mib: 4097}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C1.memory_limit_mib", C1, "    C1: {memory_limit_mib: 511}\n" },
        { "producer_subject_literal", "producer_subject.configurations.C1.memory_limit_mib", C1, "    C1: {memory_limit_mib: 513}\n" },
        // Larger than Int32: a wrong value, not a wrong type.
        { "producer_subject_literal", "producer_subject.configurations.C1.memory_limit_mib", C1, "    C1: {memory_limit_mib: 99999999999}\n" },
        { "producer_subject_literal", "producer_subject.late_delivery_ms", "  late_delivery_ms: 0\n", "  late_delivery_ms: 1\n" },
        { "producer_subject_literal", "producer_subject.late_delivery_ms", "  late_delivery_ms: 0\n", "  late_delivery_ms: -1\n" },
        { "producer_subject_literal", "producer_subject.stall_mode", "  stall_mode: after_warmup\n", "  stall_mode: from_start\n" },
        { "producer_subject_literal", "producer_subject.topic", "  topic: k03-producer\n", "  topic: document-events\n" },
        { "producer_subject_shape", "producer_subject", "  late_delivery_ms: 0\n", "" },
        { "producer_subject_shape", "producer_subject", "  late_delivery_ms: 0\n", "  late_delivery_ms: 0\n  extra: 1\n" },
        { "producer_subject_shape", "producer_subject", "  late_delivery_ms: 0\n", "  late_delivery: 0\n" },
        { "producer_subject_shape", "producer_subject.configurations", C1, "" },
        { "producer_subject_shape", "producer_subject.configurations", C1, C1 + "    C2: {memory_limit_mib: 512}\n" },
        { "producer_subject_shape", "producer_subject.configurations.C1", C1, "    C1: {}\n" },
        { "producer_subject_shape", "producer_subject.configurations.C1", C1, "    C1: 512\n" },
        { "producer_subject_shape", "producer_subject.configurations.C1", C1, "    C1: {memory_limit_mib: 512, extra: 1}\n" },
        { "producer_subject_shape", "producer_subject.configurations.C1.memory_limit_mib", C1, "    C1: {memory_limit_mib: \"512\"}\n" },
        { "producer_subject_shape", "producer_subject.configurations.C1.memory_limit_mib", C1, "    C1: {memory_limit_mib: 512.0}\n" },
        { "producer_subject_shape", "producer_subject.late_delivery_ms", "  late_delivery_ms: 0\n", "  late_delivery_ms:\n" },
        { "producer_subject_shape", "producer_subject.topic", "  topic: k03-producer\n", "  topic: [k03-producer]\n" },
        { "producer_subject_shape", "producer_subject.stall_mode", "  stall_mode: after_warmup\n", "  stall_mode: {mode: after_warmup}\n" },
        { "producer_subject_experiment", "repeats", "repeats: 5\n", "repeats: 6\n" },
        { "producer_subject_experiment", "roles", "  - LoadGenProducer\n", "  - LoadGenProducer\n  - VerifierConsumer\n" },
        { "producer_subject_experiment", "measures", Measure, Measure + "  - {id: ledger.delivery_error_code, role: LoadGenProducer}\n" },
        { "producer_subject_experiment", "measures", Measure, "  - {id: ledger.delivery_error_code, role: LoadGenProducer}\n" },
        { "producer_subject_experiment", "fault", "  live: {kind: none}\n", "  live: {kind: throttling, configurations: [C1]}\n" },
        { "producer_subject_experiment", "fault", "  component: {kind: none}\n", "  component: {kind: toxiproxy_latency, configurations: [C1], direction: downstream, latency_ms: 1}\n" },
        { "producer_subject_experiment", "configurations.C1", "  C1: {}\n", "  C1:\n    LoadGenProducer:\n      metadata.max.age.ms: 900000\n" },
    };

    [Theory]
    [MemberData(nameof(BadDeclarations))]
    public async Task Given_OneWrongNode_When_Loading_Then_OnlyItsCodeIsRaisedAtItsPath(string code, string path, string from, string to)
    {
        Assert.Equal([(code, path)], await Errors(Replace(Text(ScenarioPath), from, to)));
    }

    public static TheoryData<string> PlainNonStrings() =>
    [
        "", "~", "null", "Null", "NULL", "true", "True", "TRUE", "false", "False", "FALSE",
        "5", "-5", "+5", "5.", "5.5", ".5", "5e3", "5E3", "5e-3", "5e+3", "0o17", "0x1f", "0xAB", "0x19",
        ".inf", ".Inf", ".INF", "-.inf", "+.inf", ".nan", ".NaN", ".NAN"
    ];

    // Unquoted, these are not strings, so the value has the wrong type.
    [Theory]
    [MemberData(nameof(PlainNonStrings))]
    public async Task Given_APlainNonString_When_LoadingAStringField_Then_ItIsAShapeError(string scalar)
    {
        await AssertStringFields("producer_subject_shape", scalar);
    }

    // Quoted, the same text is a string with a wrong value. So is plain text that only resembles a null, a boolean or a number.
    [Theory]
    [MemberData(nameof(PlainNonStrings))]
    [InlineData("nulls", true)]
    [InlineData("truE", true)]
    [InlineData("5a", true)]
    [InlineData("0x", true)]
    [InlineData("0o8", true)]
    [InlineData("5e", true)]
    [InlineData(".", true)]
    [InlineData("-.nan", true)]
    public async Task Given_AWrongString_When_LoadingAStringField_Then_ItIsALiteralError(string scalar, bool plain = false)
    {
        await AssertStringFields("producer_subject_literal", plain ? scalar : $"\"{scalar}\"");
    }

    private static async Task AssertStringFields(string code, string yamlScalar)
    {
        foreach (var (field, committed) in new[] { ("topic", "k03-producer"), ("stall_mode", "after_warmup") })
            Assert.Equal([(code, "producer_subject." + field)],
                await Errors(Replace(Text(ScenarioPath), $"  {field}: {committed}\n", $"  {field}: {yamlScalar}\n")));
    }

    // Each limit is judged by its configuration ID, so two valid limits under the wrong IDs fail.
    [Fact]
    public async Task Given_TheLimitsSwapped_When_Loading_Then_BothAreWrongLiterals()
    {
        string yaml = Replace(Text(ScenarioPath), C0 + C1, "    C0: {memory_limit_mib: 512}\n    C1: {memory_limit_mib: 4096}\n");
        Assert.Equal([("producer_subject_literal", "producer_subject.configurations.C0.memory_limit_mib"),
            ("producer_subject_literal", "producer_subject.configurations.C1.memory_limit_mib")], await Errors(yaml));
    }

    // A probe gate needs its throttle measure as well, so this case also breaks the fixed measures.
    [Fact]
    public async Task Given_AProbeGate_When_Loading_Then_TheGateIsNotTheFixedExperiment()
    {
        string yaml = Replace(Text(ScenarioPath), Measure, Measure + "  - {id: stats.broker.throttle.max, role: LoadGenProducer}\n");
        yaml = Replace(yaml, "gate: {kind: none}\n", "gate:\n  kind: probe\n  configuration: C0\n  repeats: 5\n  configurations: [C1]\n" +
            "  predicate: {id: stats.broker.throttle.max, role: LoadGenProducer, operator: greater_than, threshold_ms: 1}\n");
        Assert.Equal([("producer_subject_experiment", "gate"), ("producer_subject_experiment", "measures")], await Errors(yaml));
    }

    [Fact]
    public async Task Given_NoDeclaration_When_LoadingK03Producer_Then_ItIsRequired()
    {
        string text = Text(ScenarioPath);
        string yaml = text[..text.IndexOf("producer_subject:", StringComparison.Ordinal)];
        Assert.Equal([("producer_subject_required", "producer_subject")], await Errors(yaml));
    }

    [Theory]
    [InlineData("single_action")]
    [InlineData("probe_v2")]
    [InlineData("idle_observation")]
    [InlineData("consumer_processing")]
    public async Task Given_AnotherExperimentDeclaration_When_LoadingK03Producer_Then_ItCannotBeCombined(string other)
    {
        // The other declaration's own reader also rejects the scenario; only this field's code is asserted.
        var errors = await Errors(Text(ScenarioPath) + other + ": {}\n");
        Assert.Equal([("producer_subject_combined", "producer_subject")], errors.Where(error => error.Code.StartsWith("producer_subject", StringComparison.Ordinal)));
    }

    // K03 is the published consumer half. The declaration there is both unexpected and combined with consumer_processing.
    [Fact]
    public async Task Given_TheDeclaration_When_LoadingK03_Then_ItIsUnexpected()
    {
        string producer = Text(ScenarioPath);
        string yaml = Text("scenarios/K03/scenario.yaml") + producer[producer.IndexOf("producer_subject:", StringComparison.Ordinal)..];
        var source = new InMemoryScenarioSource(("scenarios/K03/scenario.yaml", yaml));
        Assert.Equal([("producer_subject_combined", "producer_subject"), ("producer_subject_unexpected", "producer_subject")], await Errors(source, "K03"));
    }

    [Fact]
    public async Task Given_TheDeclaration_When_LoadingAnItemWithNoOtherDeclaration_Then_ItIsOnlyUnexpected()
    {
        var source = ScenarioTestData.Source(ScenarioTestData.ValidScenario + "\nproducer_subject: {}\n");
        Assert.Equal([("producer_subject_unexpected", "producer_subject")], await Errors(source, "A01"));
    }

    // Only the exact harness name is admitted. Its later siblings and other spellings must fail before any file is opened.
    [Theory]
    [InlineData("K03-heap")]
    [InlineData("k03-producer")]
    [InlineData("K03-Producer")]
    [InlineData("K03-producer ")]
    [InlineData("k03-heap-limit")]
    [InlineData("K03-Heap-Limit")]
    [InlineData("K03-heap-limit ")]
    public async Task Given_ANameNearK03Producer_When_Loading_Then_NoFileIsOpened(string id)
    {
        var source = new InMemoryScenarioSource((ScenarioPath, Text(ScenarioPath)));
        Assert.Equal([("unknown_inventory_id", "id")], await Errors(source, id));
        Assert.Empty(source.RequestedPaths);
    }

    // The profile records the load, but the worker takes it from its own fixed settings, which the chart renders.
    // A difference would publish a load that did not run.
    [Fact]
    public async Task Given_TheProfileTheChartAndTheWorker_When_Comparing_Then_PayloadRateAndWindowAgree()
    {
        var profile = (await Load(Text(ScenarioPath))).Profile;
        Assert.Equal(5, profile.Payloads.Count);
        Assert.All(profile.Payloads.Values, buckets => Assert.Equal(65536, Assert.Single(buckets).SizeBytes));
        var stage = Assert.Single(profile.Stages);
        Assert.Equal((200, 120), (stage.OfferedAttemptsPerSecond, stage.DurationSeconds));

        string values = Text("charts/parchwell/values.yaml");
        string chart = Regex.Match(values, @"^    producer_subject:\n((?:      .*\n)+)", RegexOptions.Multiline).Groups[1].Value;
        string worker = Text("src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs");
        foreach (var (name, expected) in new[] { ("PayloadBytes", 65536), ("RatePerSecond", 200), ("WindowSeconds", 120) })
        {
            Assert.Equal(expected, Number(chart, $@"^      {name}: ([0-9]+)$"));
            Assert.Equal(expected, Number(worker, $@"^        \[""{name}""\] = ""([0-9]+)"",$"));
        }
    }

    [Fact]
    public void Given_TheApprovedExpectedOutcome_When_ReadingTheCommittedFile_Then_BytesEqualTheApprovedText()
    {
        // The hash is of the section 3A.3 block of the k03-producer-run plan (revision 2, commit ad5b12c0), which approval 8022289826 names.
        var bytes = File.ReadAllBytes(Path.Combine(Root(), "scenarios", Id, "expected.yaml"));
        Assert.Equal("8b60e07899a23e420d66ab0306fec599b3628fc436614c0cef1b7ea0400bb5c1", Convert.ToHexStringLower(SHA256.HashData(bytes)));
    }

    [Fact]
    public void Given_TheApprovedHeapLimitOutcome_When_ReadingTheCommittedFile_Then_BytesEqualTheApprovedText()
    {
        // The hash is of the section 4.2 block of the k03-heap-limit-run plan (commit 1b452da2) with text correction 1, which
        // approval 8090357179 adopts and whose hash it states.
        var bytes = File.ReadAllBytes(Path.Combine(Root(), "scenarios", HeapId, "expected.yaml"));
        Assert.Equal("f3dc95891ff10460a7cd72c28431a28d5d3b53aacb5920186848fdcbdd28de22", Convert.ToHexStringLower(SHA256.HashData(bytes)));
    }

    private static Task<(string Code, string Path)[]> HeapErrors(string yaml) =>
        Errors(new InMemoryScenarioSource((HeapPath, yaml), (ProfilePath, Text(ProfilePath))), HeapId);

    private static async Task<LoadedScenario> LoadHeap(string yaml)
    {
        var source = new InMemoryScenarioSource((HeapPath, yaml), (ProfilePath, Text(ProfilePath)));
        return await ScenarioTestData.Loader(source).LoadAsync(HeapId, TestContext.Current.CancellationToken);
    }

    private static int Number(string text, string pattern) =>
        int.Parse(Assert.Single(Regex.Matches(text, pattern, RegexOptions.Multiline)).Groups[1].Value, CultureInfo.InvariantCulture);

    private static Task<(string Code, string Path)[]> Errors(string yaml) =>
        Errors(new InMemoryScenarioSource((ScenarioPath, yaml), (ProfilePath, Text(ProfilePath))), Id);

    private static async Task<(string Code, string Path)[]> Errors(InMemoryScenarioSource source, string id)
    {
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () =>
            await ScenarioTestData.Loader(source).LoadAsync(id, TestContext.Current.CancellationToken));
        return [.. error.Diagnostics.Select(diagnostic => (diagnostic.Code, diagnostic.FieldPath)).Order()];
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
        var source = new InMemoryScenarioSource((ScenarioPath, yaml), (ProfilePath, Text(ProfilePath)));
        return await ScenarioTestData.Loader(source).LoadAsync(Id, TestContext.Current.CancellationToken);
    }
}
