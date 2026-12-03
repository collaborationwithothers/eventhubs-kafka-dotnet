using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707 // Repository test naming convention.

// Protects the production consumer verification plan source for C06 (plan c06-run 3C.1 to 3C.3, requirement V1): two subject instances, the member window, the debug contexts and,
// in C1, the static group instance IDs, with the chart budgets accepting each plan.
[Collection("VerifierEnvironment")]
public sealed class ScenarioSuccessorVerificationPlanSourceTests
{
    private static VerifierHostOptions Options(string scenario, string phase)
    {
        VerifierHostOptions options = VerifierHostTestOptions.ValidOptions("verify");
        options.Mode = "consumer-verify";
        options.ScenarioId = scenario;
        options.Phase = phase;
        options.ConfigurationId = phase;
        options.ConsumerRecordContainer = "consumer-record";
        options.CleanupTimeout = TimeSpan.FromSeconds(10);
        options.IoTimeout = TimeSpan.FromSeconds(10);
        options.TokenTimeout = TimeSpan.FromSeconds(10);
        options.MetadataTimeout = TimeSpan.FromSeconds(10);
        options.WatermarkTimeout = TimeSpan.FromSeconds(10);
        options.BlobIoTimeout = TimeSpan.FromSeconds(30);
        options.SafetyStop = TimeSpan.FromMinutes(10);
        options.ProcessLifetime = TimeSpan.FromMinutes(12);
        options.ConsumerSubjectProcessEndUtc = "2026-11-28T10:00:02Z";
        options.ConsumerSubjectPodUid = "00000000-0000-0000-0000-000000000006";
        return options;
    }

    private static ScenarioConsumerVerificationPlanSource Source(VerifierHostOptions options) => new(options, new() { MaxDocumentCharacters = 1048576, MaxNestingDepth = 32, MaxScalarCharacters = 65536, MaxParserEvents = 100000 }, AppContext.BaseDirectory);

    [Theory]
    [InlineData("C0", null, null)]
    [InlineData("C1", "c06-subject", "c06-witness")]
    public void Given_C06_When_the_production_source_is_asked_Then_it_returns_the_successor_plan_and_the_chart_budgets_accept_it(string phase, string? subjectId, string? witnessId)
    {
        VerifierHostOptions options = Options("C06", phase);
        Assert.True(Source(options).TryGetPlan("C06", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((2, 360000, "cgrp", "close"), (plan!.SubjectInstances, plan.MemberWindowMs, plan.DebugContexts, plan.ShutdownMode));
        Assert.Equal((subjectId, witnessId), (plan.SubjectInstanceId, plan.WitnessInstanceId));
        Assert.Null(plan.KillCount);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.SlowMessageMode);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0", null, null)]
    [InlineData("C1", "c06-subject", "c06-witness")]
    public void Given_C06_When_the_settings_are_read_Then_every_member_holds_debug_and_the_static_ids_only_in_C1(string phase, string? subjectId, string? witnessId)
    {
        Assert.True(Source(Options("C06", phase)).TryGetPlan("C06", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal("cgrp", plan!.SubjectSettings["debug"]);
        Assert.Equal("cgrp", plan.WitnessSettings["debug"]);
        Assert.Equal(subjectId, plan.SubjectSettings.GetValueOrDefault("group.instance.id"));
        Assert.Equal(witnessId, plan.WitnessSettings.GetValueOrDefault("group.instance.id"));
        // The subject instances run the sized session timeout; the witness runs the baseline.
        Assert.Equal("120000", plan.SubjectSettings["session.timeout.ms"]);
        Assert.Equal("30000", plan.WitnessSettings["session.timeout.ms"]);
        Assert.Equal(plan.SubjectSettings.Where(p => p.Key is not ("session.timeout.ms" or "group.instance.id")).OrderBy(p => p.Key, StringComparer.Ordinal),
            plan.WitnessSettings.Where(p => p.Key is not ("session.timeout.ms" or "group.instance.id")).OrderBy(p => p.Key, StringComparer.Ordinal));
    }

    [Theory]
    [InlineData("C18", "C0")]
    [InlineData("C18", "C1")]
    public void Given_C18_When_the_production_source_is_asked_Then_the_plan_has_one_subject_instance_and_none_of_the_c06_fields(string scenario, string phase)
    {
        Assert.True(Source(Options(scenario, phase)).TryGetPlan(scenario, phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((1, null, null, null, null), (plan!.SubjectInstances, plan.MemberWindowMs, plan.DebugContexts, plan.SubjectInstanceId, plan.WitnessInstanceId));
        Assert.DoesNotContain("debug", plan.SubjectSettings.Keys);
        Assert.DoesNotContain("group.instance.id", plan.SubjectSettings.Keys);
    }

    [Theory]
    [InlineData(1, null, "close", true)]
    [InlineData(2, 360000, "close", true)]
    [InlineData(3, 360000, "close", false)]
    [InlineData(0, null, "close", false)]
    [InlineData(2, null, "close", false)]
    [InlineData(2, 0, "close", false)]
    [InlineData(2, 1, "close", true)]
    [InlineData(1, 360000, "close", false)]
    [InlineData(2, 360000, null, false)]
    public void Given_SubjectInstancesAndMemberWindow_When_Validated_Then_TwoInstancesNeedAShutdownModeAndAWindow(int instances, int? window, string? mode, bool valid)
    {
        VerifierHostOptions options = Options("C06", "C1");
        Assert.True(Source(options).TryGetPlan("C06", "C1", out ConsumerVerificationPlan? plan));
        ConsumerVerificationPlan edited = plan! with { SubjectInstances = instances, MemberWindowMs = window, ShutdownMode = mode };
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(edited, options));
    }

    [Theory]
    [InlineData(null, false)]
    [InlineData("3000", false)]
    [InlineData("not a number", false)]
    [InlineData("3001", true)]
    [InlineData("120000", true)]
    public void Given_TwoSubjectInstances_When_Validated_Then_TheSessionTimeoutMustLeaveRoomForTheHeartbeatInterval(string? sessionTimeout, bool valid)
    {
        VerifierHostOptions options = Options("C06", "C1");
        Assert.True(Source(options).TryGetPlan("C06", "C1", out ConsumerVerificationPlan? plan));
        var settings = plan!.SubjectSettings.Where(p => p.Key != "session.timeout.ms").ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal);
        if (sessionTimeout is not null) settings["session.timeout.ms"] = sessionTimeout;
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan with { SubjectSettings = settings }, options));
    }
}
