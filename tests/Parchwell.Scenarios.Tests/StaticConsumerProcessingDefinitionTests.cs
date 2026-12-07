using System.Security.Cryptography;
using Xunit;

namespace Parchwell.Scenarios.Tests;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects scenario-contract.md, "Consumer processing declarations", for C06: the committed file, its stop, subject-instance and
// static-membership entries, checks 1, 6, 7 and 8, and that the other consumer items declare none of them.
[Trait("Category", "Unit")]
public sealed class StaticConsumerProcessingDefinitionTests
{
    private const string Profile = "scenarios/profiles/c01-consumer.yaml";
    private const string ProfileSlug = "c01-consumer";
    private const string C0Entry = "C0:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n      subject_instances: 2\n      debug: cgrp";
    private const string C1Entry = "C1:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n      subject_instances: 2\n      debug: cgrp\n      static_membership: {subject: c06-subject, witness: c06-witness}";

    [Fact]
    public async Task Given_CommittedC06File_When_Loading_Then_ExposesStopsInstancesAndStaticMembership()
    {
        var processing = (await Load(Text("scenarios/C06/scenario.yaml"))).Definition.ConsumerProcessing!;
        Assert.Equal(360000, processing.WindowMs);
        Assert.Equal(30000, processing.CompletionDeadlineMs);
        Assert.Equal(2, processing.Stops.Count);
        Assert.Equal(new ConsumerStopDeclaration(60000, "close"), processing.Stops["C0"]);
        Assert.Equal(new ConsumerStopDeclaration(60000, "close"), processing.Stops["C1"]);
        Assert.Equal(2, processing.SubjectInstances.Count);
        Assert.Equal(2, processing.SubjectInstances["C0"]);
        Assert.Equal(2, processing.SubjectInstances["C1"]);
        Assert.Single(processing.StaticMemberships);
        Assert.Equal(new ConsumerStaticMembershipDeclaration("c06-subject", "c06-witness"), processing.StaticMemberships["C1"]);
        Assert.Equal(2, processing.DebugContexts.Count);
        Assert.Equal("cgrp", processing.DebugContexts["C0"]);
        Assert.Equal("cgrp", processing.DebugContexts["C1"]);
        Assert.Empty(processing.KillCounts);
        Assert.Empty(processing.Configurations);
    }

    [Fact]
    public async Task Given_C06WithoutConsumerProcessing_When_Loading_Then_Required()
    {
        string text = Text("scenarios/C06/scenario.yaml");
        string yaml = text[..text.IndexOf("consumer_processing:", StringComparison.Ordinal)];
        var error = await Assert.ThrowsAsync<ScenarioValidationException>(async () => await Load(yaml));
        var diagnostic = Assert.Single(error.Diagnostics);
        Assert.Equal(("consumer_processing_required", "consumer_processing"), (diagnostic.Code, diagnostic.FieldPath));
    }

    public static TheoryData<string, string, string, string> WrongShapes() => new()
    {
        { "static in C0", C0Entry, C0Entry + "\n      static_membership: {subject: c06-subject, witness: c06-witness}", "consumer_processing.configurations.C0" },
        { "C1 without static", C1Entry, "C1:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n      subject_instances: 2\n      debug: cgrp", "consumer_processing.configurations.C1" },
        { "static extra field", "witness: c06-witness}", "witness: c06-witness, extra: x}", "consumer_processing.configurations.C1" },
        { "C0 without instances", C0Entry, "C0:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n      debug: cgrp", "consumer_processing.configurations.C0" },
        { "C0 without debug", C0Entry, "C0:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n      subject_instances: 2", "consumer_processing.configurations.C0" },
        { "C1 without debug", C1Entry, "C1:\n      stop: {after_start_line_ms: 60000, shutdown_mode: close}\n      subject_instances: 2\n      static_membership: {subject: c06-subject, witness: c06-witness}", "consumer_processing.configurations.C1" },
        { "C0 kill count", C0Entry, C0Entry + "\n      kill_count: 1", "consumer_processing.configurations.C0" }
    };

    [Theory]
    [MemberData(nameof(WrongShapes))]
    public async Task Given_WrongEntryShape_When_Loading_Then_Shape(string name, string from, string to, string path)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_shape", path, Replace(Text("scenarios/C06/scenario.yaml"), from, to));
    }

    public static TheoryData<string, string, string, string> WrongLiterals() => new()
    {
        { "after 59999", C1Entry, C1Entry.Replace("after_start_line_ms: 60000", "after_start_line_ms: 59999", StringComparison.Ordinal), "consumer_processing.configurations.C1.stop.after_start_line_ms" },
        { "C0 dispose", C0Entry, C0Entry.Replace("shutdown_mode: close", "shutdown_mode: dispose", StringComparison.Ordinal), "consumer_processing.configurations.C0.stop.shutdown_mode" },
        { "C1 one instance", C1Entry, C1Entry.Replace("subject_instances: 2", "subject_instances: 1", StringComparison.Ordinal), "consumer_processing.configurations.C1.subject_instances" },
        { "C0 three instances", C0Entry, C0Entry.Replace("subject_instances: 2", "subject_instances: 3", StringComparison.Ordinal), "consumer_processing.configurations.C0.subject_instances" },
        { "subject is witness id", "subject: c06-subject", "subject: c06-witness", "consumer_processing.configurations.C1.static_membership.subject" },
        { "witness is subject id", "witness: c06-witness", "witness: c06-subject", "consumer_processing.configurations.C1.static_membership.witness" },
        { "C0 two contexts", C0Entry, C0Entry.Replace("debug: cgrp", "debug: cgrp,topic", StringComparison.Ordinal), "consumer_processing.configurations.C0.debug" },
        { "C1 debug quoted", C1Entry, C1Entry.Replace("debug: cgrp", "debug: \"cgrp\"", StringComparison.Ordinal), "consumer_processing.configurations.C1.debug" },
        { "subject quoted", "subject: c06-subject", "subject: \"c06-subject\"", "consumer_processing.configurations.C1.static_membership.subject" }
    };

    [Theory]
    [MemberData(nameof(WrongLiterals))]
    public async Task Given_WrongLiteral_When_Loading_Then_Literal(string name, string from, string to, string path)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_literal", path, Replace(Text("scenarios/C06/scenario.yaml"), from, to));
    }

    public static TheoryData<string, string, string> WrongReplacements() => new()
    {
        { "C1 timeout 119999", "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 120000\n", "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 119999\n" },
        { "C0 no replacement", "  C0:\n    EnrichmentConsumer:\n      session.timeout.ms: 120000\n", "  C0: {}\n" },
        { "C1 adds poll interval", "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 120000\n", "  C1:\n    EnrichmentConsumer:\n      session.timeout.ms: 120000\n      max.poll.interval.ms: 300000\n" }
    };

    [Theory]
    [MemberData(nameof(WrongReplacements))]
    public async Task Given_WrongReplacements_When_Loading_Then_Experiment(string name, string from, string to)
    {
        Assert.NotNull(name);
        await AssertOnly("consumer_processing_experiment", "consumer_processing", Replace(Text("scenarios/C06/scenario.yaml"), from, to));
    }

    [Theory]
    [InlineData("C03", "c03-consumer")]
    [InlineData("C10", "c03-consumer")]
    [InlineData("C01", "c01-consumer")]
    [InlineData("C18", "c01-consumer")]
    [InlineData("C02", "c01-consumer")]
    public async Task Given_OtherConsumerItems_When_Loading_Then_NoInstancesOrStaticMembership(string item, string profile)
    {
        var loaded = await Load(item, Text($"scenarios/{item}/scenario.yaml"), Text($"scenarios/profiles/{profile}.yaml"), profile);
        var processing = loaded.Definition.ConsumerProcessing!;
        Assert.Empty(processing.SubjectInstances);
        Assert.Empty(processing.StaticMemberships);
        Assert.Empty(processing.DebugContexts);
    }

    [Fact]
    public void Given_ApprovedExpectedOutcome_When_ReadingTheCommittedFile_Then_BytesEqualTheApprovedText()
    {
        // The hash is of the section 3A.1 block of the approved c06-run plan (revision 2), LF endings and a final newline.
        var bytes = File.ReadAllBytes(Path.Combine(Root(), "scenarios", "C06", "expected.yaml"));
        Assert.DoesNotContain((byte)'\r', bytes);
        Assert.Equal((byte)'\n', bytes[^1]);
        Assert.Equal("c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d", Convert.ToHexStringLower(SHA256.HashData(bytes)));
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

    private static Task<LoadedScenario> Load(string yaml) => Load("C06", yaml, Text(Profile), ProfileSlug);

    private static async Task<LoadedScenario> Load(string item, string yaml, string profile, string profileSlug)
    {
        var source = new InMemoryScenarioSource(($"scenarios/{item}/scenario.yaml", yaml), ($"scenarios/profiles/{profileSlug}.yaml", profile));
        return await ScenarioTestData.Loader(source).LoadAsync(item, TestContext.Current.CancellationToken);
    }
}
