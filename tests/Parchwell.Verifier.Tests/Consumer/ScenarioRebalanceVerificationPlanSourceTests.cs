using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707 // Repository test naming convention.

// Protects the production consumer verification plan source for C04 (plan c04-run 3D.2): three subject instances with the kill count in C0, one in C1, the window that bounds the
// rebalance counts, and the debug contexts every member holds, with the chart budgets accepting each plan.
[Collection("VerifierEnvironment")]
public sealed class ScenarioRebalanceVerificationPlanSourceTests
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
        return options;
    }

    private static ScenarioConsumerVerificationPlanSource Source(VerifierHostOptions options) => new(options, new() { MaxDocumentCharacters = 1048576, MaxNestingDepth = 32, MaxScalarCharacters = 65536, MaxParserEvents = 100000 }, AppContext.BaseDirectory);

    // plan c09-run of issue 1066, 3C.1 and test V1: C18's stop plan, with every member on the configuration's settings.
    [Theory]
    [InlineData("C0", "true")]
    [InlineData("C1", "false")]
    public void Given_C09_When_the_production_source_is_asked_Then_it_returns_the_stop_plan_with_every_member_on_its_settings(string phase, string autoCommit)
    {
        VerifierHostOptions options = Options("C09", phase);
        Assert.True(Source(options).TryGetPlan("C09", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(("close", 1, 30000, "feature"), (plan!.ShutdownMode, plan.SubjectInstances, plan.CompletionDeadlineMs, plan.DebugContexts));
        Assert.Null(plan.KillCount);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.MemberWindowMs);
        foreach (IReadOnlyDictionary<string, string> settings in new[] { plan.SubjectSettings, plan.WitnessSettings })
            Assert.Equal((autoCommit, "feature"), (settings["enable.auto.commit"], settings["debug"]));
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0", 20, 3)]
    [InlineData("C1", null, 1)]
    public void Given_C04_When_the_production_source_is_asked_Then_it_returns_the_rebalance_plan_and_the_chart_budgets_accept_it(string phase, int? killCount, int instances)
    {
        VerifierHostOptions options = Options("C04", phase);
        Assert.True(Source(options).TryGetPlan("C04", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((killCount, instances, 420000, "cgrp"), (plan!.KillCount, plan.SubjectInstances, plan.RebalanceWindowMs, plan.DebugContexts));
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.SlowMessageMode);
        Assert.Null(plan.MemberWindowMs);
        Assert.Null(plan.SubjectInstanceId);
        Assert.Null(plan.WitnessInstanceId);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0", "30000")]
    [InlineData("C1", "6000")]
    public void Given_C04_When_the_settings_are_read_Then_every_member_holds_debug_and_the_witness_keeps_the_baseline_session_timeout(string phase, string subjectSession)
    {
        Assert.True(Source(Options("C04", phase)).TryGetPlan("C04", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal("cgrp", plan!.SubjectSettings["debug"]);
        Assert.Equal("cgrp", plan.WitnessSettings["debug"]);
        Assert.Equal(subjectSession, plan.SubjectSettings["session.timeout.ms"]);
        Assert.Equal("30000", plan.WitnessSettings["session.timeout.ms"]);
        Assert.DoesNotContain("group.instance.id", plan.SubjectSettings.Keys);
    }

    // V3: the C02 witness runs the configuration's replaced setting, the C04 witness keeps the baseline (ADR-022 Amendment 2, "Group settings").
    [Theory]
    [InlineData("C0", "3000")]
    [InlineData("C1", "10000")]
    public void Given_C02_When_the_production_source_is_asked_Then_every_member_expects_the_configurations_heartbeat_interval(string phase, string heartbeat)
    {
        VerifierHostOptions options = Options("C02", phase);
        Assert.True(Source(options).TryGetPlan("C02", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(heartbeat, plan!.SubjectSettings["heartbeat.interval.ms"]);
        Assert.Equal(heartbeat, plan.WitnessSettings["heartbeat.interval.ms"]);
        Assert.Equal("30000", plan.SubjectSettings["session.timeout.ms"]);
        Assert.Equal("30000", plan.WitnessSettings["session.timeout.ms"]);
        Assert.Equal("close", plan.ShutdownMode);
        Assert.Null(plan.KillCount);
        Assert.Equal(1, plan.SubjectInstances);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Fact]
    public void Given_C02_When_the_witness_settings_are_read_Then_they_equal_the_subjects_settings_in_both_configurations()
    {
        foreach (string phase in new[] { "C0", "C1" })
        {
            Assert.True(Source(Options("C02", phase)).TryGetPlan("C02", phase, out ConsumerVerificationPlan? plan));
            Assert.Equal(plan!.SubjectSettings.OrderBy(p => p.Key, StringComparer.Ordinal), plan.WitnessSettings.OrderBy(p => p.Key, StringComparer.Ordinal));
        }
    }

    // c07-run 3D.1 and 3D.2: two subject instances with the stop, the member window, every member on the configuration's settings and the two overlap values of the verify run.
    [Theory]
    [InlineData("C0", "range,roundrobin")]
    [InlineData("C1", "cooperative-sticky")]
    public void Given_C07_When_the_production_source_is_asked_Then_it_returns_the_overlap_plan_with_every_member_on_the_configurations_assignor(string phase, string strategy)
    {
        VerifierHostOptions options = Options("C07", phase);
        options.ConsumerOverlapConfirmed = true; options.ConsumerOverlapStartedUtc = "2026-12-07T10:01:00.1234567Z";
        Assert.True(Source(options).TryGetPlan("C07", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(("close", 2, 900000), (plan!.ShutdownMode, plan.SubjectInstances, plan.MemberWindowMs));
        Assert.Null(plan.KillCount);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.RebalanceWindowMs);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.True(plan.OverlapConfirmed);
        Assert.Equal(new DateTimeOffset(2026, 12, 7, 10, 1, 0, TimeSpan.Zero).AddTicks(1234567), plan.OverlapStartedUtc);
        Assert.Equal(strategy, plan.SubjectSettings["partition.assignment.strategy"]);
        Assert.Equal(plan.SubjectSettings.OrderBy(p => p.Key, StringComparer.Ordinal), plan.WitnessSettings.OrderBy(p => p.Key, StringComparer.Ordinal));
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Fact]
    public void Given_C07_When_the_overlap_values_are_not_given_Then_the_plan_carries_none_and_is_valid_for_the_start_line()
    {
        VerifierHostOptions options = Options("C07", "C1");
        Assert.True(Source(options).TryGetPlan("C07", "C1", out ConsumerVerificationPlan? plan));
        Assert.Null(plan!.OverlapConfirmed);
        Assert.Null(plan.OverlapStartedUtc);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C02")]
    [InlineData("C06")]
    [InlineData("C18")]
    public void Given_a_scenario_other_than_C07_When_overlap_options_are_set_Then_the_plan_ignores_them(string scenario)
    {
        VerifierHostOptions options = Options(scenario, "C0");
        options.ConsumerOverlapConfirmed = true; options.ConsumerOverlapStartedUtc = "2026-12-07T10:01:00Z";
        Assert.True(Source(options).TryGetPlan(scenario, "C0", out ConsumerVerificationPlan? plan));
        Assert.Null(plan!.OverlapConfirmed);
        Assert.Null(plan.OverlapStartedUtc);
    }

    [Theory]
    [InlineData(true, true, 2, "close", null, true)]
    [InlineData(true, false, 2, "close", null, false)]
    [InlineData(false, true, 2, "close", null, false)]
    [InlineData(true, true, 1, "close", null, false)]
    [InlineData(true, true, 2, null, null, false)]
    [InlineData(true, true, 2, "close", 420000, false)]
    public void Given_a_plan_with_overlap_values_When_the_other_fields_vary_Then_both_values_come_together_with_two_instances_and_a_stop_and_no_rebalance_window(bool confirmed, bool started, int instances, string? mode, int? rebalance, bool valid)
    {
        VerifierHostOptions options = Options("C07", "C1");
        Assert.True(Source(options).TryGetPlan("C07", "C1", out ConsumerVerificationPlan? source));
        ConsumerVerificationPlan plan = source! with
        {
            SubjectInstances = instances, ShutdownMode = mode, RebalanceWindowMs = rebalance, MemberWindowMs = instances == 2 ? 900000 : null,
            OverlapConfirmed = confirmed ? true : null, OverlapStartedUtc = started ? new DateTimeOffset(2026, 12, 7, 10, 1, 0, TimeSpan.Zero) : null
        };
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData(3, 20, true)]
    [InlineData(4, 20, false)]
    [InlineData(0, 20, false)]
    [InlineData(2, null, false)]
    [InlineData(1, null, true)]
    public void Given_a_rebalance_plan_When_the_instance_count_and_kill_count_vary_Then_only_one_to_three_instances_with_a_kill_count_when_several_are_valid(int instances, int? killCount, bool valid)
    {
        VerifierHostOptions options = Options("C04", "C0");
        Assert.True(Source(options).TryGetPlan("C04", "C0", out ConsumerVerificationPlan? plan));
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan! with { SubjectInstances = instances, KillCount = killCount }, options));
    }

    [Fact]
    public void Given_a_rebalance_plan_When_a_stop_or_member_window_field_is_added_Then_it_is_invalid()
    {
        VerifierHostOptions options = Options("C04", "C0");
        Assert.True(Source(options).TryGetPlan("C04", "C0", out ConsumerVerificationPlan? plan));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { ShutdownMode = "close" }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { MemberWindowMs = 360000 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { WindowMs = 360000, SlowMessageMode = "inline" }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { RebalanceWindowMs = 0 }, options));
        Assert.True(ConsumerPlanValidation.IsValid(plan with { RebalanceWindowMs = 1 }, options));
    }

    [Fact]
    public void Given_C04_When_a_plan_without_a_rebalance_window_has_three_instances_Then_it_is_invalid()
    {
        VerifierHostOptions options = Options("C04", "C0");
        Assert.True(Source(options).TryGetPlan("C04", "C0", out ConsumerVerificationPlan? plan));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { RebalanceWindowMs = null }, options));
    }

    // c14-run 3D.1: C0 has the zombie's baseline settings and one subject; C1 has two subject instances, the overlap values and a fenced ending, no shutdown mode, and the member window.
    [Fact]
    public void Given_C14C0_When_the_production_source_is_asked_Then_it_returns_the_zombie_plan_with_the_baseline_settings_and_no_group_instance_id()
    {
        VerifierHostOptions options = Options("C14", "C0");
        Assert.True(Source(options).TryGetPlan("C14", "C0", out ConsumerVerificationPlan? plan));
        Assert.Equal((1, null, false), (plan!.SubjectInstances, plan.MemberWindowMs, plan.FencedEnding));
        Assert.Null(plan.KillCount);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.RebalanceWindowMs);
        Assert.Null(plan.OverlapConfirmed);
        Assert.Null(plan.SubjectInstanceId);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.NotNull(plan.ZombieSettings);
        Assert.Equal(plan.WitnessSettings.OrderBy(p => p.Key, StringComparer.Ordinal), plan.ZombieSettings!.OrderBy(p => p.Key, StringComparer.Ordinal));
        Assert.Equal(plan.SubjectSettings.OrderBy(p => p.Key, StringComparer.Ordinal), plan.ZombieSettings!.OrderBy(p => p.Key, StringComparer.Ordinal));
        Assert.DoesNotContain("group.instance.id", plan.ZombieSettings.Keys);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Fact]
    public void Given_C14C1_When_the_production_source_is_asked_Then_it_returns_the_fenced_plan_with_the_static_members_and_the_longer_subject_session_timeout()
    {
        VerifierHostOptions options = Options("C14", "C1");
        options.ConsumerOverlapConfirmed = true; options.ConsumerOverlapStartedUtc = "2026-12-10T10:01:00.1234567Z";
        Assert.True(Source(options).TryGetPlan("C14", "C1", out ConsumerVerificationPlan? plan));
        Assert.Equal((2, 360000, true), (plan!.SubjectInstances, plan.MemberWindowMs, plan.FencedEnding));
        Assert.Equal(("c14-subject", "c14-witness"), (plan.SubjectInstanceId, plan.WitnessInstanceId));
        Assert.Null(plan.ZombieSettings);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.RebalanceWindowMs);
        Assert.True(plan.OverlapConfirmed);
        Assert.Equal(new DateTimeOffset(2026, 12, 10, 10, 1, 0, TimeSpan.Zero).AddTicks(1234567), plan.OverlapStartedUtc);
        Assert.Equal(("120000", "c14-subject"), (plan.SubjectSettings["session.timeout.ms"], plan.SubjectSettings["group.instance.id"]));
        Assert.Equal("c14-witness", plan.WitnessSettings["group.instance.id"]);
        Assert.NotEqual("120000", plan.WitnessSettings["session.timeout.ms"]);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Fact]
    public void Given_C14C1_When_the_overlap_values_are_not_given_Then_the_plan_carries_none_and_is_valid_for_the_start_line()
    {
        VerifierHostOptions options = Options("C14", "C1");
        Assert.True(Source(options).TryGetPlan("C14", "C1", out ConsumerVerificationPlan? plan));
        Assert.Null(plan!.OverlapConfirmed);
        Assert.Null(plan.OverlapStartedUtc);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Fact]
    public void Given_C14C0_When_overlap_options_are_set_Then_the_plan_ignores_them()
    {
        VerifierHostOptions options = Options("C14", "C0");
        options.ConsumerOverlapConfirmed = true; options.ConsumerOverlapStartedUtc = "2026-12-10T10:01:00Z";
        Assert.True(Source(options).TryGetPlan("C14", "C0", out ConsumerVerificationPlan? plan));
        Assert.Null(plan!.OverlapConfirmed);
        Assert.Null(plan.OverlapStartedUtc);
    }

    [Theory]
    [InlineData(2, null, true, true)]
    [InlineData(2, "close", true, false)]
    [InlineData(2, "close", false, true)]
    [InlineData(1, null, true, false)]
    [InlineData(2, null, false, false)]
    public void Given_a_plan_with_two_subject_instances_When_the_fenced_ending_and_the_shutdown_mode_vary_Then_only_a_stop_or_a_fenced_ending_without_a_stop_is_valid(int instances, string? mode, bool fenced, bool valid)
    {
        VerifierHostOptions options = Options("C14", "C1");
        Assert.True(Source(options).TryGetPlan("C14", "C1", out ConsumerVerificationPlan? source));
        ConsumerVerificationPlan plan = source! with
        {
            SubjectInstances = instances, ShutdownMode = mode, FencedEnding = fenced, MemberWindowMs = instances == 2 ? 360000 : null,
            OverlapConfirmed = null, OverlapStartedUtc = null
        };
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData(true, true, true, true)]
    [InlineData(true, false, true, false)]
    [InlineData(false, true, true, false)]
    [InlineData(true, true, false, false)]
    public void Given_a_fenced_plan_with_overlap_values_When_the_values_vary_Then_both_come_together_and_need_the_fenced_ending(bool confirmed, bool started, bool fenced, bool valid)
    {
        VerifierHostOptions options = Options("C14", "C1");
        Assert.True(Source(options).TryGetPlan("C14", "C1", out ConsumerVerificationPlan? source));
        ConsumerVerificationPlan plan = source! with
        {
            FencedEnding = fenced, ShutdownMode = null,
            OverlapConfirmed = confirmed ? true : null, OverlapStartedUtc = started ? new DateTimeOffset(2026, 12, 10, 10, 1, 0, TimeSpan.Zero) : null
        };
        Assert.Equal(valid, ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C14", "C1", true, true, false)]
    [InlineData("C14", "C0", false, false, true)]
    [InlineData("C07", "C0", true, false, false)]
    [InlineData("C07", "C1", true, false, false)]
    [InlineData("C06", "C1", false, false, false)]
    [InlineData("C14", null, false, false, false)]
    public void Given_a_scenario_and_configuration_When_the_predicates_are_asked_Then_each_names_exactly_its_configurations(string scenario, string? configuration, bool overlap, bool fenced, bool zombie)
    {
        Assert.Equal(overlap, ConsumerPlanValidation.IsOverlapScenario(scenario, configuration));
        Assert.Equal(fenced, ConsumerPlanValidation.IsFencedScenario(scenario, configuration));
        Assert.Equal(zombie, ConsumerPlanValidation.IsZombieScenario(scenario, configuration));
    }

    // k02-run of issue 922, 3D.1 and test V1: the K02 plan, held to one subject instance, the definition's window and its CPU limit.
    [Theory]
    [InlineData("C0", 1500)]
    [InlineData("C1", 200)]
    public void Given_K02_When_the_production_source_is_asked_Then_it_returns_the_cpu_plan_and_the_chart_budgets_accept_it(string phase, int limit)
    {
        VerifierHostOptions options = Options("K02", phase);
        Assert.True(Source(options).TryGetPlan("K02", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((limit, 480000, 1), (plan!.SubjectCpuLimitMillicores, plan.WindowMs, plan.SubjectInstances));
        Assert.Null(plan.KillCount);
        Assert.Null(plan.SlowMessageMode);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.RebalanceWindowMs);
        Assert.Null(plan.MemberWindowMs);
        Assert.Null(plan.OverlapConfirmed);
        Assert.Null(plan.ZombieSettings);
        Assert.False(plan.FencedEnding);
        Assert.Equal(30000, plan.CompletionDeadlineMs);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K02_When_the_settings_are_read_Then_both_members_hold_the_baseline_settings(string phase)
    {
        Assert.True(Source(Options("K02", phase)).TryGetPlan("K02", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(plan!.WitnessSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal), plan.SubjectSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.DoesNotContain("debug", plan.SubjectSettings.Keys);
        Assert.DoesNotContain("group.instance.id", plan.SubjectSettings.Keys);
    }

    [Fact]
    public void Given_K02C2_When_the_production_source_is_asked_Then_it_has_no_plan()
    {
        Assert.False(Source(Options("K02", "C2")).TryGetPlan("K02", "C2", out ConsumerVerificationPlan? plan));
        Assert.Null(plan);
    }

    [Fact]
    public void Given_a_valid_cpu_plan_with_the_smallest_limit_When_validated_Then_it_is_accepted()
    {
        VerifierHostOptions options = Options("K02", "C1");
        Assert.True(Source(options).TryGetPlan("K02", "C1", out ConsumerVerificationPlan? plan));
        Assert.True(ConsumerPlanValidation.IsValid(plan! with { SubjectCpuLimitMillicores = 1 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { SubjectCpuLimitMillicores = 0 }, options));
    }

    // Each fault is planted alone, so no other field of the plan can reject it first.
    [Theory]
    [InlineData("slow")]
    [InlineData("instances")]
    [InlineData("member_window")]
    [InlineData("zombie")]
    [InlineData("overlap_started")]
    [InlineData("overlap_confirmed")]
    [InlineData("kill_count")]
    [InlineData("shutdown")]
    [InlineData("rebalance_window")]
    [InlineData("fenced")]
    [InlineData("no_limit")]
    [InlineData("no_window")]
    public void Given_a_cpu_plan_with_one_foreign_field_When_validated_Then_it_is_rejected(string fault)
    {
        VerifierHostOptions options = Options("K02", "C1");
        Assert.True(Source(options).TryGetPlan("K02", "C1", out ConsumerVerificationPlan? plan));
        ConsumerVerificationPlan changed = fault switch
        {
            "slow" => plan! with { SlowMessageMode = "inline" },
            "instances" => plan! with { SubjectInstances = 2 },
            "member_window" => plan! with { MemberWindowMs = 1000 },
            "zombie" => plan! with { ZombieSettings = plan.WitnessSettings },
            "overlap_started" => plan! with { OverlapStartedUtc = DateTimeOffset.UnixEpoch },
            "overlap_confirmed" => plan! with { OverlapConfirmed = true },
            "kill_count" => plan! with { KillCount = 5 },
            "shutdown" => plan! with { ShutdownMode = "close" },
            "rebalance_window" => plan! with { RebalanceWindowMs = 1000 },
            "fenced" => plan! with { FencedEnding = true },
            "no_limit" => plan! with { SubjectCpuLimitMillicores = null },
            _ => plan! with { WindowMs = null }
        };
        Assert.False(ConsumerPlanValidation.IsValid(changed, options));
    }

    private static VerifierHostOptions K03Options(string phase, bool? subjectOom = true, bool? witnessOom = false)
    {
        VerifierHostOptions options = Options("K03", phase);
        options.ConsumerSubjectOomKilled = subjectOom; options.ConsumerWitnessOomKilled = witnessOom;
        return options;
    }

    // k03-run of issue 946, 3D.1 and test V1: the K03 plan, held to one subject instance, the definition's window and its memory limit, and the OOM values of the options.
    [Theory]
    [InlineData("C0", 4096, false, false)]
    [InlineData("C1", 192, true, false)]
    public void Given_K03_When_the_production_source_is_asked_Then_it_returns_the_memory_plan_and_the_chart_budgets_accept_it(string phase, int limit, bool subjectOom, bool witnessOom)
    {
        VerifierHostOptions options = K03Options(phase, subjectOom, witnessOom);
        Assert.True(Source(options).TryGetPlan("K03", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((limit, 480000, 1, subjectOom, witnessOom), (plan!.SubjectMemoryLimitMib, plan.WindowMs, plan.SubjectInstances, plan.SubjectOomKilled, plan.WitnessOomKilled));
        Assert.Null(plan.SubjectCpuLimitMillicores);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.SlowMessageMode);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.RebalanceWindowMs);
        Assert.Null(plan.MemberWindowMs);
        Assert.Null(plan.OverlapConfirmed);
        Assert.Null(plan.ZombieSettings);
        Assert.False(plan.FencedEnding);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_K03_When_the_settings_are_read_Then_both_members_hold_the_baseline_settings(string phase)
    {
        Assert.True(Source(K03Options(phase)).TryGetPlan("K03", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal(plan!.WitnessSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal), plan.SubjectSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.DoesNotContain("debug", plan.SubjectSettings.Keys);
        Assert.DoesNotContain("group.instance.id", plan.SubjectSettings.Keys);
    }

    [Fact]
    public void Given_K03C2_When_the_production_source_is_asked_Then_it_has_no_plan()
    {
        Assert.False(Source(K03Options("C2")).TryGetPlan("K03", "C2", out ConsumerVerificationPlan? plan));
        Assert.Null(plan);
    }

    [Fact]
    public void Given_K03_without_the_oom_values_When_the_plan_is_validated_Then_it_is_rejected_and_the_values_without_a_limit_are_too()
    {
        VerifierHostOptions options = K03Options("C1");
        Assert.True(Source(options).TryGetPlan("K03", "C1", out ConsumerVerificationPlan? plan));
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { SubjectOomKilled = null }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { WitnessOomKilled = null }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { SubjectMemoryLimitMib = null }, options));
        Assert.True(ConsumerPlanValidation.IsValid(plan with { SubjectMemoryLimitMib = 1 }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { SubjectMemoryLimitMib = 0 }, options));
    }

    [Fact]
    public void Given_a_K02_plan_with_an_oom_value_When_validated_Then_it_is_rejected()
    {
        VerifierHostOptions options = Options("K02", "C1");
        Assert.True(Source(options).TryGetPlan("K02", "C1", out ConsumerVerificationPlan? plan));
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan! with { SubjectOomKilled = true }, options));
        Assert.False(ConsumerPlanValidation.IsValid(plan with { WitnessOomKilled = false }, options));
    }

    // Each fault is planted alone, so no other field of the plan can reject it first.
    [Theory]
    [InlineData("slow")]
    [InlineData("instances")]
    [InlineData("member_window")]
    [InlineData("zombie")]
    [InlineData("overlap_started")]
    [InlineData("overlap_confirmed")]
    [InlineData("kill_count")]
    [InlineData("shutdown")]
    [InlineData("rebalance_window")]
    [InlineData("fenced")]
    [InlineData("cpu_limit")]
    [InlineData("no_window")]
    public void Given_a_memory_plan_with_one_foreign_field_When_validated_Then_it_is_rejected(string fault)
    {
        VerifierHostOptions options = K03Options("C1");
        Assert.True(Source(options).TryGetPlan("K03", "C1", out ConsumerVerificationPlan? plan));
        ConsumerVerificationPlan changed = fault switch
        {
            "slow" => plan! with { SlowMessageMode = "inline" },
            "instances" => plan! with { SubjectInstances = 2 },
            "member_window" => plan! with { MemberWindowMs = 1000 },
            "zombie" => plan! with { ZombieSettings = plan.WitnessSettings },
            "overlap_started" => plan! with { OverlapStartedUtc = DateTimeOffset.UnixEpoch },
            "overlap_confirmed" => plan! with { OverlapConfirmed = true },
            "kill_count" => plan! with { KillCount = 5 },
            "shutdown" => plan! with { ShutdownMode = "close" },
            "rebalance_window" => plan! with { RebalanceWindowMs = 1000 },
            "fenced" => plan! with { FencedEnding = true },
            "cpu_limit" => plan! with { SubjectCpuLimitMillicores = 200 },
            _ => plan! with { WindowMs = null }
        };
        Assert.False(ConsumerPlanValidation.IsValid(changed, options));
    }

    [Theory]
    [InlineData("K03", true, false)]
    [InlineData("K02", false, true)]
    [InlineData("C04", false, false)]
    public void Given_a_scenario_When_asked_Then_only_K03_is_a_memory_scenario(string scenario, bool memory, bool cpu)
    {
        Assert.Equal(memory, ConsumerPlanValidation.IsMemoryScenario(scenario));
        Assert.Equal(cpu, ConsumerPlanValidation.IsCpuScenario(scenario));
        Assert.True(ConsumerPlanValidation.IsConsumerScenario(scenario));
    }

    // h02-run of issue 1078, 3B.2 and test W3: no window, slow-message mode, stop or kill count, and both members on the baseline.
    [Fact]
    public void Given_H02_C0_When_the_production_source_is_asked_Then_the_plan_holds_only_the_deadline_and_equal_settings()
    {
        VerifierHostOptions options = Options("H02", "C0");
        Assert.True(Source(options).TryGetPlan("H02", "C0", out ConsumerVerificationPlan? plan));
        Assert.Equal((30000, 1), (plan!.CompletionDeadlineMs, plan.SubjectInstances));
        Assert.Null(plan.WindowMs);
        Assert.Null(plan.SlowMessageMode);
        Assert.Null(plan.ShutdownMode);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.DebugContexts);
        Assert.Null(plan.MemberWindowMs);
        Assert.Equal(plan.SubjectSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal), plan.WitnessSettings.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
        Assert.True(ConsumerPlanValidation.IsConsumerScenario("H02"));
    }

    [Fact]
    public void Given_H02_C1_When_the_production_source_is_asked_Then_it_gives_no_plan()
    {
        Assert.False(Source(Options("H02", "C1")).TryGetPlan("H02", "C1", out ConsumerVerificationPlan? plan));
        Assert.Null(plan);
    }

    // k04-run of issue 1023, 3C.1 and test V1: the K04 plan, whose members' settings come from the packaged scenario file.
    private static VerifierHostOptions K04Options(string phase)
    {
        VerifierHostOptions options = Options("K04", phase);
        options.ConsumerDnsEvidence = """{"schema_version":1,"subject":{"pod_uid":"11111111-1111-1111-1111-111111111111","unparsed":0,"distinct_search_names":0,"rows":[]},"witness":{"pod_uid":"22222222-2222-2222-2222-222222222222","unparsed":0,"distinct_search_names":0,"rows":[]}}""";
        return options;
    }

    [Theory]
    [InlineData("C0", "1000")]
    [InlineData("C1", "0")]
    public void Given_K04_When_the_production_source_is_asked_Then_only_the_subject_has_the_overrides(string phase, string ttl)
    {
        VerifierHostOptions options = K04Options(phase);
        Assert.True(Source(options).TryGetPlan("K04", phase, out ConsumerVerificationPlan? plan));
        Assert.Equal((480000, 30000, 1), (plan!.WindowMs, plan.CompletionDeadlineMs, plan.SubjectInstances));
        Assert.Equal((ttl, "10000"), (plan.SubjectSettings["broker.address.ttl"], plan.SubjectSettings["connections.max.idle.ms"]));
        Assert.Equal(("1000", "0"), (plan.WitnessSettings["broker.address.ttl"], plan.WitnessSettings["connections.max.idle.ms"]));
        Assert.Equal("11111111-1111-1111-1111-111111111111", plan.DnsEvidence!.Subject.PodUid);
        Assert.Null(plan.SubjectCpuLimitMillicores);
        Assert.Null(plan.SubjectMemoryLimitMib);
        Assert.Null(plan.KillCount);
        Assert.Null(plan.ShutdownMode);
        Assert.True(ConsumerPlanValidation.IsValid(plan, options));
    }

    // Each fault is planted alone, so no other field of the plan can reject it first.
    [Theory]
    [InlineData("slow")]
    [InlineData("instances")]
    [InlineData("member_window")]
    [InlineData("zombie")]
    [InlineData("overlap")]
    [InlineData("kill_count")]
    [InlineData("shutdown")]
    [InlineData("rebalance_window")]
    [InlineData("fenced")]
    [InlineData("cpu_limit")]
    [InlineData("memory_limit")]
    [InlineData("no_window")]
    [InlineData("no_evidence")]
    public void Given_a_K04_plan_with_one_foreign_field_When_validated_Then_it_is_rejected(string fault)
    {
        VerifierHostOptions options = K04Options("C1");
        Assert.True(Source(options).TryGetPlan("K04", "C1", out ConsumerVerificationPlan? plan));
        ConsumerVerificationPlan changed = fault switch
        {
            "slow" => plan! with { SlowMessageMode = "inline" },
            "instances" => plan! with { SubjectInstances = 2 },
            "member_window" => plan! with { MemberWindowMs = 1000 },
            "zombie" => plan! with { ZombieSettings = plan.WitnessSettings },
            "overlap" => plan! with { OverlapConfirmed = true, OverlapStartedUtc = DateTimeOffset.UnixEpoch },
            "kill_count" => plan! with { KillCount = 5 },
            "shutdown" => plan! with { ShutdownMode = "close" },
            "rebalance_window" => plan! with { RebalanceWindowMs = 1000 },
            "fenced" => plan! with { FencedEnding = true },
            "cpu_limit" => plan! with { SubjectCpuLimitMillicores = 200 },
            "memory_limit" => plan! with { SubjectMemoryLimitMib = 192, SubjectOomKilled = false, WitnessOomKilled = false },
            "no_window" => plan! with { WindowMs = null },
            _ => plan! with { DnsEvidence = null }
        };
        Assert.False(ConsumerPlanValidation.IsValid(changed, options));
    }
}
