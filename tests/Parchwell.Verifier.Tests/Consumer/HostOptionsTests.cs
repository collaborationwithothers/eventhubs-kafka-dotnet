using System.Globalization;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Kafka;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

[Collection("VerifierEnvironment")]
#pragma warning disable CA1707 // Repository test naming convention.
public sealed class HostOptionsTests
{
    public static TheoryData<string, bool> PlanCases => new()
    {
        { "kill-zero", false }, { "kill-one", true }, { "kill-two", true }, { "kill-below-million", true }, { "kill-million", true }, { "kill-above-million", false },
        { "deadline-below", false }, { "deadline-minimum", true }, { "deadline-above-minimum", true }, { "deadline-below-maximum", true }, { "deadline-maximum", true }, { "deadline-above", false },
        { "reserved-subject-setting", false }, { "reserved-witness-group", false },
        { "reserved-subject-bootstrap", false }, { "reserved-witness-bootstrap", false },
        { "reserved-subject-client", false }, { "reserved-witness-client", false },
        { "subject-missing-isolation", false }, { "witness-missing-isolation", false },
        { "subject-null-settings", false }, { "witness-null-settings", false }, { "different-isolation", false },
        { "no-plan", false }, { "no-source", false },
        { "lifetime-below", false }, { "lifetime-equal", false }, { "lifetime-above", true }
    };

    [Theory]
    [MemberData(nameof(PlanCases))]
    public async Task Given_ConsumerPlanBoundary_U15_When_Starting_Then_RejectsInvalidPlanBeforeClients(string input, bool valid)
    {
        VerifierHostOptions options = ConsumerOptions();
        ConsumerVerificationPlan plan = Plan();
        switch (input)
        {
            case "kill-zero": plan = plan with { KillCount = 0 }; break;
            case "kill-one": plan = plan with { KillCount = 1 }; break;
            case "kill-two": plan = plan with { KillCount = 2 }; break;
            case "kill-below-million": plan = plan with { KillCount = 999999 }; break;
            case "kill-million": plan = plan with { KillCount = 1000000 }; break;
            case "kill-above-million": plan = plan with { KillCount = 1000001 }; break;
            case "deadline-below": plan = plan with { CompletionDeadlineMs = 999 }; break;
            case "deadline-minimum": plan = plan with { CompletionDeadlineMs = 1000 }; break;
            case "deadline-above-minimum": plan = plan with { CompletionDeadlineMs = 1001 }; break;
            case "deadline-below-maximum": plan = plan with { CompletionDeadlineMs = 3599999 }; break;
            case "deadline-maximum": plan = plan with { CompletionDeadlineMs = 3600000 }; break;
            case "deadline-above": plan = plan with { CompletionDeadlineMs = 3600001 }; break;
            case "reserved-subject-setting": plan = plan with { SubjectSettings = new Dictionary<string, string> { ["group.id"] = "synthetic-group", ["isolation.level"] = "read_committed" } }; break;
            case "reserved-witness-group": plan = plan with { WitnessSettings = new Dictionary<string, string> { ["group.id"] = "synthetic-group", ["isolation.level"] = "read_committed" } }; break;
            case "reserved-subject-bootstrap": plan = plan with { SubjectSettings = new Dictionary<string, string> { ["bootstrap.servers"] = "synthetic:9092", ["isolation.level"] = "read_committed" } }; break;
            case "reserved-witness-bootstrap": plan = plan with { WitnessSettings = new Dictionary<string, string> { ["bootstrap.servers"] = "synthetic:9092", ["isolation.level"] = "read_committed" } }; break;
            case "reserved-subject-client": plan = plan with { SubjectSettings = new Dictionary<string, string> { ["client.id"] = "synthetic-member", ["isolation.level"] = "read_committed" } }; break;
            case "reserved-witness-client": plan = plan with { WitnessSettings = new Dictionary<string, string> { ["client.id"] = "synthetic-member", ["isolation.level"] = "read_committed" } }; break;
            case "subject-missing-isolation": plan = plan with { SubjectSettings = new Dictionary<string, string>() }; break;
            case "witness-missing-isolation": plan = plan with { WitnessSettings = new Dictionary<string, string>() }; break;
            case "subject-null-settings": plan = plan with { SubjectSettings = null! }; break;
            case "witness-null-settings": plan = plan with { WitnessSettings = null! }; break;
            case "different-isolation": plan = plan with { WitnessSettings = new Dictionary<string, string> { ["isolation.level"] = "read_uncommitted" } }; break;
            case "lifetime-below": options.ProcessLifetime = RequiredBudget(options) + TimeSpan.FromMilliseconds(600000) - TimeSpan.FromTicks(1); break;
            case "lifetime-equal": options.ProcessLifetime = RequiredBudget(options) + TimeSpan.FromMilliseconds(600000); break;
            case "lifetime-above": options.ProcessLifetime = RequiredBudget(options) + TimeSpan.FromMilliseconds(600000) + TimeSpan.FromTicks(1); break;
        }
        bool absent = input is "no-source" or "no-plan";
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(absent ? null : plan, options));
        var constructed = 0;
        void Configure(IServiceCollection services)
        {
            services.RemoveAll<IConsumerVerificationPlanSource>();
            if (input == "no-source") services.AddSingleton<IConsumerVerificationPlanSource>(_ => null!);
            else services.AddSingleton<IConsumerVerificationPlanSource>(new TestPlanSource(input == "no-plan" ? null : plan));
            GuardClients(services, () => constructed++);
        }
        string[] args = Arguments(options);
        if (valid)
        {
            using IHost host = Program.BuildHost(args, Configure);
            Assert.Equal(plan, host.Services.GetRequiredService<ConsumerVerificationPlan>());
            Assert.Equal(0, constructed);
            return;
        }
        OptionsValidationException failure = Assert.Throws<OptionsValidationException>(() => Program.BuildHost(args, Configure));
        Assert.Contains("consumer_plan_invalid", failure.Failures);
        using var errors = new StringWriter(CultureInfo.InvariantCulture);
        TextWriter previous = Console.Error;
        try
        {
            Console.SetError(errors);
            Assert.Equal(1, await Program.RunAsync(args, Configure));
        }
        finally { Console.SetError(previous); }
        Assert.Contains("consumer_plan_invalid", errors.ToString().Split(Environment.NewLine, StringSplitOptions.RemoveEmptyEntries));
        Assert.Equal(0, constructed);
    }

    public static TheoryData<string, string, string, string, string, bool> ModeCases => new()
    {
        { "consumer-verify", "B10", "C0", "C0", "consumer-record", false },
        { "consumer-verify", "C03", "C3", "C3", "consumer-record", false },
        { "consumer-verify", "C03", "C2", "C2", "consumer-record", false },
        { "consumer-verify", "C03", "probe", "probe", "consumer-record", false },
        { "consumer-verify", "C03", "c1", "c1", "consumer-record", false },
        { "consumer-verify", "C03", "C1", "C0", "consumer-record", false },
        { "consumer-verify", "C03", "C0", "C0", "ledger", false },
        { "verify", "C03", "C0", "C0", "consumer-record", false },
        { "consumer-verify", "C03", "C0", "C0", "consumer-record", true },
        { "consumer-verify", "C03", "C1", "C1", "consumer-record", true },
        { "consumer-verify", "C01", "C0", "C0", "consumer-record", true },
        { "consumer-verify", "C01", "C1", "C1", "consumer-record", true },
        { "consumer-verify", "C10", "C0", "C0", "consumer-record", true },
        { "consumer-verify", "C10", "C1", "C1", "consumer-record", true }
    };

    [Theory]
    [MemberData(nameof(ModeCases))]
    public async Task Given_ConsumerModeIdentity_U16_When_Starting_Then_OnlyTheApprovedPairPasses(string mode, string scenario,
        string phase, string configuration, string container, bool valid)
    {
        VerifierHostOptions options = ConsumerOptions();
        options.Mode = mode; options.ScenarioId = scenario; options.Phase = phase;
        options.ConfigurationId = configuration; options.ConsumerRecordContainer = container;
        string lower = phase.ToLowerInvariant();
        options.JobName = $"run-1-{lower}-r1-verify";
        options.ExpectedInstanceId = $"run-1-{lower}-r1-loadgen";
        options.RepeatPrefix = $"run-1/{phase}/r1/";
        options.PhasePrefix = $"run-1/{phase}/";
        options.ArtifactPrefix = $"run-1/{phase}/r1/producer/";
        options.StartLineInputName = $"run-1/{phase}/r1/start-line.json";
        options.ResultOutputName = $"run-1/{phase}/r1/result.json";
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.Equal(valid, result.Succeeded);
        if (!valid)
        {
            string expectedFailure = mode == "verify" || scenario == "B10"
                ? mode == "verify" ? "Verifier:ScenarioId" : "Consumer verify requires"
                : container != "consumer-record" ? "Verifier:ConsumerRecordContainer" : "Verifier:ConfigurationId";
            Assert.Contains(result.Failures ?? [], failure => failure.Contains(expectedFailure, StringComparison.Ordinal));
        }
        var constructed = 0;
        void Configure(IServiceCollection services)
        {
            services.AddSingleton<IConsumerVerificationPlanSource>(new TestPlanSource(Plan()));
            GuardClients(services, () => constructed++);
        }
        if (valid)
        {
            using IHost host = Program.BuildHost(Arguments(options), Configure);
            Assert.NotNull(host.Services.GetRequiredService<ConsumerVerificationPlan>());
        }
        else Assert.Equal(1, await Program.RunAsync(Arguments(options), Configure));
        Assert.Equal(0, constructed);
    }

    [Theory]
    [InlineData("C10", "C0", 110)]
    [InlineData("C01", "C1", 1)]
    public void Given_C10_or_C01_with_no_test_plan_source_When_building_the_host_Then_the_production_source_supplies_the_plan(string scenario, string phase, int killCount)
    {
        VerifierHostOptions options = ConsumerOptions();
        options.ScenarioId = scenario; options.Phase = phase; options.ConfigurationId = phase;
        string lower = phase.ToLowerInvariant();
        options.JobName = $"run-1-{lower}-r1-verify";
        options.ExpectedInstanceId = $"run-1-{lower}-r1-loadgen";
        options.RepeatPrefix = $"run-1/{phase}/r1/";
        options.PhasePrefix = $"run-1/{phase}/";
        options.ArtifactPrefix = $"run-1/{phase}/r1/producer/";
        options.StartLineInputName = $"run-1/{phase}/r1/start-line.json";
        options.ResultOutputName = $"run-1/{phase}/r1/result.json";
        var constructed = 0;
        void Configure(IServiceCollection services) => GuardClients(services, () => constructed++);
        using IHost host = Program.BuildHost(Arguments(options), Configure);
        ConsumerVerificationPlan plan = host.Services.GetRequiredService<ConsumerVerificationPlan>();
        Assert.Equal(killCount, plan.KillCount);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.Equal(0, constructed);
    }

    private static VerifierHostOptions StopOptions(string mode, string scenario = "C18", string? end = "2026-11-28T10:00:02Z", string? uid = "00000000-0000-0000-0000-000000000018")
    {
        VerifierHostOptions options = ConsumerOptions();
        options.Mode = mode; options.ScenarioId = scenario; options.Phase = "C0"; options.ConfigurationId = "C0";
        options.JobName = "run-1-c0-r1-verify"; options.ExpectedInstanceId = "run-1-c0-r1-loadgen";
        options.RepeatPrefix = "run-1/C0/r1/"; options.PhasePrefix = "run-1/C0/"; options.ArtifactPrefix = "run-1/C0/r1/producer/";
        options.StartLineInputName = "run-1/C0/r1/start-line.json"; options.ResultOutputName = "run-1/C0/r1/result.json";
        options.ConsumerSubjectProcessEndUtc = end; options.ConsumerSubjectPodUid = uid;
        return options;
    }

    [Fact]
    public void Given_C18ConsumerVerifyWithBothSubjectOptions_When_Validated_Then_Valid() =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify")).Succeeded);

    [Theory]
    [InlineData("consumer-verify", "C0", true)]
    [InlineData("consumer-verify", "C1", false)]
    [InlineData("start-line", "C0", true)]
    [InlineData("start-line", "C1", false)]
    [InlineData("judge", "C0", true)]
    [InlineData("judge", "C1", false)]
    public void Given_H02InAConsumerMode_When_Validated_Then_OnlyC0MatchesThePhase(string mode, string configuration, bool valid)
    {
        VerifierHostOptions options = StopOptions(mode, "H02", null, null);
        options.Phase = configuration; options.ConfigurationId = configuration;
        options.JobName = $"run-1-{configuration.ToLowerInvariant()}-r1-verify"; options.ExpectedInstanceId = $"run-1-{configuration.ToLowerInvariant()}-r1-loadgen";
        options.RepeatPrefix = $"run-1/{configuration}/r1/"; options.PhasePrefix = $"run-1/{configuration}/"; options.ArtifactPrefix = $"run-1/{configuration}/r1/producer/";
        options.StartLineInputName = $"run-1/{configuration}/r1/start-line.json"; options.ResultOutputName = $"run-1/{configuration}/r1/result.json";
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        // StopOptions carries consumer-verify's options, so the other two modes are judged by this one failure alone.
        Assert.Equal(!valid, (result.Failures ?? []).Contains("Verifier:ConfigurationId does not match Verifier:Phase."));
        if (mode == "consumer-verify") Assert.True(result.Succeeded == valid, string.Join(" | ", result.Failures ?? []));
    }

    [Theory]
    [InlineData("C0", true)]
    [InlineData("C1", true)]
    [InlineData("C2", false)]
    public void Given_C09ConsumerVerifyWithBothSubjectOptions_When_Validated_Then_OnlyItsTwoConfigurationsPass(string phase, bool valid)
    {
        VerifierHostOptions options = StopOptions("consumer-verify", "C09");
        options.Phase = phase; options.ConfigurationId = phase;
        options.JobName = $"run-1-{phase.ToLowerInvariant()}-r1-verify"; options.ExpectedInstanceId = $"run-1-{phase.ToLowerInvariant()}-r1-loadgen";
        options.RepeatPrefix = $"run-1/{phase}/r1/"; options.PhasePrefix = $"run-1/{phase}/"; options.ArtifactPrefix = $"run-1/{phase}/r1/producer/";
        options.StartLineInputName = $"run-1/{phase}/r1/start-line.json"; options.ResultOutputName = $"run-1/{phase}/r1/result.json";
        Assert.Equal(valid, new VerifierHostOptionsValidator().Validate(null, options).Succeeded);
    }

    [Fact]
    public void Given_C18ConsumerVerifyWithFractionalEnd_When_Validated_Then_Valid() =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", end: "2026-11-28T10:00:02.5000000Z")).Succeeded);

    [Theory]
    [InlineData(null, "00000000-0000-0000-0000-000000000018")]
    [InlineData("2026-11-28T10:00:02Z", null)]
    [InlineData("2026-11-28T10:00:02+01:00", "00000000-0000-0000-0000-000000000018")]
    [InlineData("2026-11-28 10:00:02", "00000000-0000-0000-0000-000000000018")]
    [InlineData("2026-11-28T10:00:02Z", "not-a-guid")]
    public void Given_C18ConsumerVerifyWithMissingOrMalformedSubjectOption_When_Validated_Then_Rejected(string? end, string? uid) =>
        Assert.False(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", end: end, uid: uid)).Succeeded);

    [Theory]
    [InlineData("consumer-verify", "C01")]
    [InlineData("consumer-verify", "C03")]
    [InlineData("start-line", "C18")]
    [InlineData("judge", "C18")]
    public void Given_SubjectOptionsOutsideConsumerVerifyForC18_When_Validated_Then_Rejected(string mode, string scenario)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, StopOptions(mode, scenario));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C18", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_C06JudgeForAPhase_When_Validated_Then_Valid(string phase)
    {
        VerifierHostOptions options = VerifierHostTestOptions.ValidOptions("judge");
        options.ScenarioId = "C06"; options.RunId = "synthetic-c5"; options.Phase = phase; options.ConfigurationId = phase;
        options.Repeat = null; options.RepeatPrefix = null; options.ExpectedInstanceId = null;
        options.CandidateOutputName = $"synthetic-c5/{phase}/candidate.json";
        options.LoadGenImage = "loadgen:tag@sha256:" + new string('b', 64); options.VerifierImage = "verifier:tag@sha256:" + new string('c', 64);
        options.JobName = PhaseIdentity.JudgeJobName("synthetic-c5", phase);
        var result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.True(result.Succeeded, string.Join("; ", result.Failures ?? []));
    }

    [Fact]
    public void Given_C02ConsumerVerifyWithBothSubjectOptions_When_Validated_Then_Valid() =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", "C02")).Succeeded);

    [Theory]
    [InlineData(null, "00000000-0000-0000-0000-000000000002")]
    [InlineData("2026-11-28T10:00:02Z", null)]
    [InlineData("2026-11-28T10:00:02+01:00", "00000000-0000-0000-0000-000000000002")]
    [InlineData("2026-11-28T10:00:02Z", "not-a-guid")]
    public void Given_C02ConsumerVerifyWithMissingOrMalformedSubjectOption_When_Validated_Then_Rejected(string? end, string? uid) =>
        Assert.False(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", "C02", end, uid)).Succeeded);

    [Theory]
    [InlineData("start-line")]
    [InlineData("judge")]
    public void Given_SubjectOptionsOutsideConsumerVerifyForC02_When_Validated_Then_RejectedNamingTheScenarios(string mode)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, StopOptions(mode, "C02"));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C18, C02, C06, C07 or C09", StringComparison.Ordinal));
    }

    // c07-run V1: the two subject options and the two overlap options are required together for C07 consumer-verify, and rejected everywhere else.
    private static VerifierHostOptions OverlapOptions(string mode, string scenario = "C07", bool? confirmed = true, string? started = "2026-12-07T10:01:00.1234567Z")
    {
        VerifierHostOptions options = StopOptions(mode, scenario, uid: "00000000-0000-0000-0000-000000000007");
        options.ConsumerOverlapConfirmed = confirmed; options.ConsumerOverlapStartedUtc = started;
        return options;
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Given_C07ConsumerVerifyWithAllFourOptions_When_Validated_Then_Valid(bool confirmed) =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, OverlapOptions("consumer-verify", confirmed: confirmed)).Succeeded);

    [Theory]
    [InlineData(null, "2026-12-07T10:01:00Z")]
    [InlineData(true, null)]
    [InlineData(true, "2026-12-07T10:01:00+01:00")]
    [InlineData(true, "yesterday")]
    public void Given_C07ConsumerVerifyWithMissingOrMalformedOverlapOption_When_Validated_Then_Rejected(bool? confirmed, string? started)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, OverlapOptions("consumer-verify", confirmed: confirmed, started: started));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("Verifier:ConsumerOverlap", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("consumer-verify", "C18")]
    [InlineData("consumer-verify", "C02")]
    [InlineData("consumer-verify", "C06")]
    [InlineData("start-line", "C07")]
    [InlineData("judge", "C07")]
    public void Given_OverlapOptionsOutsideC07ConsumerVerify_When_Validated_Then_RejectedNamingC07(string mode, string scenario)
    {
        VerifierHostOptions options = OverlapOptions(mode, scenario);
        // Without the subject options the overlap values are the only ones the mode can reject.
        if (mode != "consumer-verify") { options.ConsumerSubjectProcessEndUtc = null; options.ConsumerSubjectPodUid = null; }
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("The consumer overlap values are only accepted by consumer-verify mode for C07 and for C14 C1.", StringComparison.Ordinal));
    }

    // c14-run V3 (3D.1): C14 C1 consumer-verify takes the two overlap options and no subject options; C14 C0 takes none of them.
    private static VerifierHostOptions C14Options(string mode, string configuration, bool? confirmed = null, string? started = null)
    {
        VerifierHostOptions options = StopOptions(mode, "C14", null, null);
        options.Phase = configuration; options.ConfigurationId = configuration;
        options.RepeatPrefix = $"run-1/{configuration}/r1/"; options.PhasePrefix = $"run-1/{configuration}/"; options.ArtifactPrefix = $"run-1/{configuration}/r1/producer/";
        options.StartLineInputName = $"run-1/{configuration}/r1/start-line.json"; options.ResultOutputName = $"run-1/{configuration}/r1/result.json";
        options.JobName = $"run-1-{configuration.ToLowerInvariant()}-r1-verify"; options.ExpectedInstanceId = $"run-1-{configuration.ToLowerInvariant()}-r1-loadgen";
        options.ConsumerOverlapConfirmed = confirmed; options.ConsumerOverlapStartedUtc = started;
        return options;
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Given_C14C1ConsumerVerifyWithTheTwoOverlapOptions_When_Validated_Then_Valid(bool confirmed) =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, C14Options("consumer-verify", "C1", confirmed, "2026-12-10T10:01:00.1234567Z")).Succeeded);

    [Theory]
    [InlineData(null, "2026-12-10T10:01:00Z")]
    [InlineData(true, null)]
    [InlineData(true, "yesterday")]
    public void Given_C14C1ConsumerVerifyWithMissingOrMalformedOverlapOption_When_Validated_Then_Rejected(bool? confirmed, string? started)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, C14Options("consumer-verify", "C1", confirmed, started));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("Verifier:ConsumerOverlap", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_C14C0ConsumerVerifyWithNoOptions_When_Validated_Then_Valid() =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, C14Options("consumer-verify", "C0")).Succeeded);

    [Fact]
    public void Given_C14C0ConsumerVerifyWithOverlapOptions_When_Validated_Then_RejectedNamingC07AndC14C1()
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, C14Options("consumer-verify", "C0", true, "2026-12-10T10:01:00Z"));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C07 and for C14 C1.", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("start-line")]
    [InlineData("judge")]
    public void Given_C14C1OverlapOptionsOutsideConsumerVerify_When_Validated_Then_Rejected(string mode)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, C14Options(mode, "C1", true, "2026-12-10T10:01:00Z"));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C07 and for C14 C1.", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_C14ConsumerVerifyWithTheSubjectOptions_When_Validated_Then_RejectedAsForAScenarioWithoutAStop()
    {
        VerifierHostOptions options = C14Options("consumer-verify", "C1", true, "2026-12-10T10:01:00Z");
        options.ConsumerSubjectProcessEndUtc = "2026-11-28T10:00:02Z"; options.ConsumerSubjectPodUid = "00000000-0000-0000-0000-000000000014";
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C18, C02, C06, C07 or C09", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_C14JudgeForAPhase_When_Validated_Then_Valid(string phase)
    {
        VerifierHostOptions options = VerifierHostTestOptions.ValidOptions("judge");
        options.ScenarioId = "C14"; options.RunId = "synthetic-c5"; options.Phase = phase; options.ConfigurationId = phase;
        options.Repeat = null; options.RepeatPrefix = null; options.ExpectedInstanceId = null;
        options.CandidateOutputName = $"synthetic-c5/{phase}/candidate.json";
        options.LoadGenImage = "loadgen:tag@sha256:" + new string('b', 64); options.VerifierImage = "verifier:tag@sha256:" + new string('c', 64);
        options.JobName = PhaseIdentity.JudgeJobName("synthetic-c5", phase);
        var result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.True(result.Succeeded, string.Join("; ", result.Failures ?? []));
    }

    [Fact]
    public void Given_C07ConsumerVerifyWithOnlyTheSubjectOptions_When_Validated_Then_RejectedForTheMissingOverlapOptions()
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, OverlapOptions("consumer-verify", confirmed: null, started: null));
        Assert.False(result.Succeeded);
        Assert.Equal(2, (result.Failures ?? []).Count(failure => failure.Contains("Verifier:ConsumerOverlap", StringComparison.Ordinal)));
    }

    [Theory]
    [InlineData("start-line")]
    [InlineData("judge")]
    public void Given_SubjectOptionsOutsideConsumerVerifyForC07_When_Validated_Then_RejectedNamingTheScenarios(string mode)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, StopOptions(mode, "C07"));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C18, C02, C06, C07 or C09", StringComparison.Ordinal));
    }

    // V13
    [Fact]
    public void Given_C06ConsumerVerifyWithBothSubjectOptions_When_Validated_Then_Valid() =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", "C06")).Succeeded);

    [Theory]
    [InlineData(null, "00000000-0000-0000-0000-000000000006")]
    [InlineData("2026-11-28T10:00:02Z", null)]
    [InlineData("2026-11-28T10:00:02+01:00", "00000000-0000-0000-0000-000000000006")]
    [InlineData("2026-11-28T10:00:02Z", "not-a-guid")]
    public void Given_C06ConsumerVerifyWithMissingOrMalformedSubjectOption_When_Validated_Then_Rejected(string? end, string? uid) =>
        Assert.False(new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", "C06", end, uid)).Succeeded);

    [Theory]
    [InlineData("start-line", "C06")]
    [InlineData("judge", "C06")]
    public void Given_SubjectOptionsOutsideConsumerVerifyForC06_When_Validated_Then_RejectedNamingBothScenarios(string mode, string scenario)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, StopOptions(mode, scenario));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C18, C02, C06, C07 or C09", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_ConsumerVerifyOfC04_When_ItCarriesTheSubjectProcessEnd_Then_RejectedAsForAScenarioWithoutAStop()
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", "C04"));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C18, C02, C06, C07 or C09", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_ConsumerVerifyOfAScenarioWithoutAConsumerPlan_When_Validated_Then_TheMessageNamesC04AndC06()
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, StopOptions("consumer-verify", "C19", null, null));
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("Consumer verify requires C01, C02, C03, C04, C06, C07, C09, C10, C14, C18, H02, K02, K03 or K04.", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_C06_with_no_test_plan_source_When_building_the_host_Then_the_production_source_supplies_the_successor_plan(string phase)
    {
        VerifierHostOptions options = StopOptions("consumer-verify", "C06", "2026-11-28T10:00:02Z", "00000000-0000-0000-0000-000000000006");
        string lower = phase.ToLowerInvariant();
        options.Phase = phase; options.ConfigurationId = phase; options.JobName = $"run-1-{lower}-r1-verify";
        options.ExpectedInstanceId = $"run-1-{lower}-r1-loadgen"; options.RepeatPrefix = $"run-1/{phase}/r1/"; options.PhasePrefix = $"run-1/{phase}/";
        options.ArtifactPrefix = $"run-1/{phase}/r1/producer/"; options.StartLineInputName = $"run-1/{phase}/r1/start-line.json"; options.ResultOutputName = $"run-1/{phase}/r1/result.json";
        var constructed = 0;
        using IHost host = Program.BuildHost([.. Arguments(options), $"--Verifier:ConsumerSubjectProcessEndUtc={options.ConsumerSubjectProcessEndUtc}", $"--Verifier:ConsumerSubjectPodUid={options.ConsumerSubjectPodUid}"],
            services => GuardClients(services, () => constructed++));
        ConsumerVerificationPlan plan = host.Services.GetRequiredService<ConsumerVerificationPlan>();
        Assert.Equal(("close", 2, 360000, "cgrp"), (plan.ShutdownMode, plan.SubjectInstances, plan.MemberWindowMs, plan.DebugContexts));
        Assert.Null(plan.KillCount);
        Assert.Equal(0, constructed);
    }

    [Theory]
    [InlineData("C0", "close")]
    [InlineData("C1", "dispose")]
    public void Given_C18_with_no_test_plan_source_When_building_the_host_Then_the_production_source_supplies_the_stop_plan(string phase, string mode)
    {
        VerifierHostOptions options = StopOptions("consumer-verify");
        string lower = phase.ToLowerInvariant();
        options.Phase = phase; options.ConfigurationId = phase; options.JobName = $"run-1-{lower}-r1-verify";
        options.ExpectedInstanceId = $"run-1-{lower}-r1-loadgen"; options.RepeatPrefix = $"run-1/{phase}/r1/"; options.PhasePrefix = $"run-1/{phase}/";
        options.ArtifactPrefix = $"run-1/{phase}/r1/producer/"; options.StartLineInputName = $"run-1/{phase}/r1/start-line.json"; options.ResultOutputName = $"run-1/{phase}/r1/result.json";
        var constructed = 0;
        using IHost host = Program.BuildHost([.. Arguments(options), $"--Verifier:ConsumerSubjectProcessEndUtc={options.ConsumerSubjectProcessEndUtc}", $"--Verifier:ConsumerSubjectPodUid={options.ConsumerSubjectPodUid}"],
            services => GuardClients(services, () => constructed++));
        ConsumerVerificationPlan plan = host.Services.GetRequiredService<ConsumerVerificationPlan>();
        Assert.Equal(mode, plan.ShutdownMode);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.WindowMs);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.Equal(0, constructed);
    }

    [Theory]
    [InlineData("close", null, null, true)]
    [InlineData("dispose", null, null, true)]
    [InlineData("abort", null, null, false)]
    [InlineData("close", 1, null, false)]
    [InlineData("close", null, 1000, false)]
    public void Given_ShutdownModePlan_When_Validated_Then_OnlyTheTwoModesWithoutKillOrWindowPass(string mode, int? kill, int? window, bool valid)
    {
        ConsumerVerificationPlan plan = Plan() with { ShutdownMode = mode, KillCount = kill, WindowMs = window, SlowMessageMode = window is null ? null : "inline" };
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan, StopOptions("consumer-verify")));
    }

    private static ConsumerVerificationPlan Plan() => new(null, 600000,
        new Dictionary<string, string> { ["isolation.level"] = "read_committed" },
        new Dictionary<string, string> { ["isolation.level"] = "read_committed" });

    private static VerifierHostOptions ConsumerOptions()
    {
        VerifierHostOptions options = VerifierHostTestOptions.ValidOptions("verify");
        options.Mode = "consumer-verify"; options.ScenarioId = "C03";
        options.ConsumerRecordContainer = "consumer-record";
        options.ProcessLifetime = RequiredBudget(options) + TimeSpan.FromMilliseconds(3600000) + TimeSpan.FromTicks(1);
        return options;
    }

    private static TimeSpan RequiredBudget(VerifierHostOptions options) => options.CleanupTimeout!.Value + options.IoTimeout!.Value +
        options.TokenTimeout!.Value + options.MetadataTimeout!.Value + options.WatermarkTimeout!.Value +
        options.BlobIoTimeout!.Value + options.SafetyStop!.Value;

    private static string[] Arguments(VerifierHostOptions options) => VerifierHostTestOptions.ArgumentsFor("verify", "unused.json").Concat(
    [
        $"--Verifier:Mode={options.Mode}", $"--Verifier:ScenarioId={options.ScenarioId}",
        $"--Telemetry:ScenarioId={options.ScenarioId}", $"--Verifier:Phase={options.Phase}",
        $"--Verifier:ConfigurationId={options.ConfigurationId}", $"--Verifier:JobName={options.JobName}",
        $"--Verifier:ExpectedInstanceId={options.ExpectedInstanceId}", $"--Verifier:RepeatPrefix={options.RepeatPrefix}",
        $"--Verifier:PhasePrefix={options.PhasePrefix}", $"--Verifier:ArtifactPrefix={options.ArtifactPrefix}",
        $"--Verifier:StartLineInputName={options.StartLineInputName}", $"--Verifier:ResultOutputName={options.ResultOutputName}",
        $"--Verifier:ConsumerRecordContainer={options.ConsumerRecordContainer}",
        $"--Verifier:ProcessLifetime={options.ProcessLifetime!.Value.ToString("c", CultureInfo.InvariantCulture)}"
    ]).ToArray();

    private static void GuardClients(IServiceCollection services, Action constructed)
    {
        services.AddSingleton<VerifierKafkaSessionFactory>(_ => { constructed(); throw new InvalidOperationException("Unexpected Kafka construction."); });
        services.AddSingleton<IVerifierArtifactStore>(_ => { constructed(); throw new InvalidOperationException("Unexpected verifier Blob construction."); });
        services.AddSingleton<IProducerArtifactStore>(_ => { constructed(); throw new InvalidOperationException("Unexpected producer Blob construction."); });
        services.AddSingleton<ConsumerArtifactReader>(_ => { constructed(); throw new InvalidOperationException("Unexpected consumer Blob construction."); });
    }

    private sealed class TestPlanSource(ConsumerVerificationPlan? plan) : IConsumerVerificationPlanSource
    {
        public bool TryGetPlan(string scenarioId, string configurationId, out ConsumerVerificationPlan? found)
        { found = scenarioId is "C01" or "C03" or "C10" && configurationId is "C0" or "C1" ? plan : null; return found is not null; }
    }
    // k02-run V1 (3D.1): K02 is a consumer scenario with the two configurations C0 and C1, and no stop, overlap or subject-end options.
    private static VerifierHostOptions K02Options(string mode, string configuration)
    {
        VerifierHostOptions options = StopOptions(mode, "K02", null, null);
        options.Phase = configuration; options.ConfigurationId = configuration;
        options.RepeatPrefix = $"run-1/{configuration}/r1/"; options.PhasePrefix = $"run-1/{configuration}/"; options.ArtifactPrefix = $"run-1/{configuration}/r1/producer/";
        options.StartLineInputName = $"run-1/{configuration}/r1/start-line.json"; options.ResultOutputName = $"run-1/{configuration}/r1/result.json";
        options.JobName = $"run-1-{configuration.ToLowerInvariant()}-r1-verify"; options.ExpectedInstanceId = $"run-1-{configuration.ToLowerInvariant()}-r1-loadgen";
        return options;
    }

    [Theory]
    [InlineData("consumer-verify", "C0")]
    [InlineData("consumer-verify", "C1")]
    public void Given_K02ConsumerVerifyForAConfiguration_When_Validated_Then_Valid(string mode, string configuration) =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, K02Options(mode, configuration)).Succeeded);

    [Fact]
    public void Given_K02ConsumerVerifyForC2_When_Validated_Then_RejectedAsForEveryConsumerItem()
    {
        VerifierHostOptions options = K02Options("consumer-verify", "C2");
        Assert.False(new VerifierHostOptionsValidator().Validate(null, options).Succeeded);
    }

    [Fact]
    public void Given_K02ConsumerVerifyWithTheOverlapOptions_When_Validated_Then_RejectedNamingC07AndC14C1()
    {
        VerifierHostOptions options = K02Options("consumer-verify", "C1");
        options.ConsumerOverlapConfirmed = true; options.ConsumerOverlapStartedUtc = "2026-12-10T10:01:00Z";
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C07 and for C14 C1.", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_K02ConsumerVerifyWithTheSubjectOptions_When_Validated_Then_RejectedAsForAScenarioWithoutAStop()
    {
        VerifierHostOptions options = K02Options("consumer-verify", "C1");
        options.ConsumerSubjectProcessEndUtc = "2026-11-28T10:00:02Z"; options.ConsumerSubjectPodUid = "00000000-0000-0000-0000-000000000018";
        Assert.False(new VerifierHostOptionsValidator().Validate(null, options).Succeeded);
    }

    // k03-run V1 (3D.1): K03 is a consumer scenario with the two configurations C0 and C1 and the two OOM values of its verify run, and no stop, overlap or subject-end options.
    private static VerifierHostOptions K03Options(string mode, string configuration, bool? subjectOom = true, bool? witnessOom = false)
    {
        VerifierHostOptions options = StopOptions(mode, "K03", null, null);
        options.Phase = configuration; options.ConfigurationId = configuration;
        options.RepeatPrefix = $"run-1/{configuration}/r1/"; options.PhasePrefix = $"run-1/{configuration}/"; options.ArtifactPrefix = $"run-1/{configuration}/r1/producer/";
        options.StartLineInputName = $"run-1/{configuration}/r1/start-line.json"; options.ResultOutputName = $"run-1/{configuration}/r1/result.json";
        options.JobName = $"run-1-{configuration.ToLowerInvariant()}-r1-verify"; options.ExpectedInstanceId = $"run-1-{configuration.ToLowerInvariant()}-r1-loadgen";
        if (mode == "consumer-verify") { options.ConsumerSubjectOomKilled = subjectOom; options.ConsumerWitnessOomKilled = witnessOom; }
        return options;
    }

    [Theory]
    [InlineData("C0", false, false)]
    [InlineData("C1", true, false)]
    public void Given_K03ConsumerVerifyWithBothOomValues_When_Validated_Then_Valid(string configuration, bool subjectOom, bool witnessOom) =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, K03Options("consumer-verify", configuration, subjectOom, witnessOom)).Succeeded);

    [Fact]
    public void Given_K03ConsumerVerifyWithoutTheSubjectOomValue_When_Validated_Then_RejectedNamingIt()
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, K03Options("consumer-verify", "C1", subjectOom: null));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("Verifier:ConsumerSubjectOomKilled must be true or false.", StringComparison.Ordinal));
        Assert.DoesNotContain(result.Failures ?? [], failure => failure.Contains("ConsumerWitnessOomKilled", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_K03ConsumerVerifyWithoutTheWitnessOomValue_When_Validated_Then_RejectedNamingIt()
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, K03Options("consumer-verify", "C1", witnessOom: null));
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("Verifier:ConsumerWitnessOomKilled must be true or false.", StringComparison.Ordinal));
        Assert.DoesNotContain(result.Failures ?? [], failure => failure.Contains("ConsumerSubjectOomKilled", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_K03ConsumerVerifyForC2_When_Validated_Then_RejectedAsForEveryConsumerItem() =>
        Assert.False(new VerifierHostOptionsValidator().Validate(null, K03Options("consumer-verify", "C2")).Succeeded);

    [Theory]
    [InlineData("start-line")]
    [InlineData("judge")]
    public void Given_K03InAnotherModeWithAnOomValue_When_Validated_Then_RejectedNamingK03(string mode)
    {
        VerifierHostOptions options = K03Options(mode, "C1");
        options.ConsumerSubjectOomKilled = true;
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("are for a K03 consumer verify only.", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("K02")]
    [InlineData("C03")]
    [InlineData("C10")]
    public void Given_AnotherScenariosConsumerVerifyWithAnOomValue_When_Validated_Then_RejectedNamingK03(string scenario)
    {
        VerifierHostOptions options = scenario == "K02" ? K02Options("consumer-verify", "C1") : StopOptions("consumer-verify", scenario, null, null);
        options.ConsumerWitnessOomKilled = false;
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("Verifier:ConsumerSubjectOomKilled and Verifier:ConsumerWitnessOomKilled are for a K03 consumer verify only.", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_K03ConsumerVerifyWithTheOverlapOptions_When_Validated_Then_RejectedNamingC07AndC14C1()
    {
        VerifierHostOptions options = K03Options("consumer-verify", "C1");
        options.ConsumerOverlapConfirmed = true; options.ConsumerOverlapStartedUtc = "2026-12-10T10:01:00Z";
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains(result.Failures ?? [], failure => failure.Contains("only accepted by consumer-verify mode for C07 and for C14 C1.", StringComparison.Ordinal));
    }

    [Fact]
    public void Given_K03ConsumerVerifyWithTheSubjectOptions_When_Validated_Then_RejectedAsForAScenarioWithoutAStop()
    {
        VerifierHostOptions options = K03Options("consumer-verify", "C1");
        options.ConsumerSubjectProcessEndUtc = "2026-11-28T10:00:02Z"; options.ConsumerSubjectPodUid = "00000000-0000-0000-0000-000000000018";
        Assert.False(new VerifierHostOptionsValidator().Validate(null, options).Succeeded);
    }

    // k04-run V1 (3C.1): K04 is a consumer scenario whose verify run is given the DNS evidence document.
    private const string K04Evidence = """{"schema_version":1,"subject":{"pod_uid":"11111111-1111-1111-1111-111111111111","unparsed":0,"distinct_search_names":0,"rows":[]},"witness":{"pod_uid":"22222222-2222-2222-2222-222222222222","unparsed":0,"distinct_search_names":0,"rows":[]}}""";

    private static VerifierHostOptions K04Options(string mode, string configuration, string? evidence = K04Evidence)
    {
        VerifierHostOptions options = K03Options(mode, configuration, null, null);
        options.ScenarioId = "K04";
        options.ConsumerDnsEvidence = evidence;
        return options;
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K04ConsumerVerifyWithItsEvidence_When_Validated_Then_Valid(string configuration) =>
        Assert.True(new VerifierHostOptionsValidator().Validate(null, K04Options("consumer-verify", configuration)).Succeeded);

    [Fact]
    public void Given_K04ConsumerVerifyForC2_When_Validated_Then_Rejected() =>
        Assert.False(new VerifierHostOptionsValidator().Validate(null, K04Options("consumer-verify", "C2")).Succeeded);

    [Theory]
    [InlineData(null)]
    [InlineData("{}")]
    public void Given_K04ConsumerVerifyWithoutAValidDocument_When_Validated_Then_RejectedNamingIt(string? evidence)
    {
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, K04Options("consumer-verify", "C1", evidence));
        Assert.False(result.Succeeded);
        Assert.Contains("Verifier:ConsumerDnsEvidence must be the K04 DNS evidence document.", result.Failures ?? []);
    }

    [Theory]
    [InlineData("consumer-verify", "K03")]
    [InlineData("start-line", "K04")]
    [InlineData("judge", "K04")]
    public void Given_TheEvidenceOutsideAK04ConsumerVerify_When_Validated_Then_RejectedNamingIt(string mode, string scenario)
    {
        VerifierHostOptions options = K04Options(mode, "C1");
        options.ScenarioId = scenario;
        if (scenario == "K03") { options.ConsumerSubjectOomKilled = true; options.ConsumerWitnessOomKilled = false; }
        ValidateOptionsResult result = new VerifierHostOptionsValidator().Validate(null, options);
        Assert.False(result.Succeeded);
        Assert.Contains("Verifier:ConsumerDnsEvidence is for a K04 consumer verify only.", result.Failures ?? []);
    }
}
#pragma warning restore CA1707
