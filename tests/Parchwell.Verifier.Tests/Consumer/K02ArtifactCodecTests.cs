using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The records of a K02 repeat: the six runtime values of the registration and the <c>resource</c>, <c>statistics</c> and <c>consumer_error</c> rows (plan k02-run of issue 922, 3D.2, tests V2 and V3).</summary>
public sealed class K02ArtifactCodecTests
{
    private static JsonObject Tag(JsonObject value, string scenario, string configuration)
    {
        value["scenario_id"] = scenario; value["configuration_id"] = configuration; value["phase"] = configuration;
        return value;
    }

    /// <summary>The six values the CPU smoke's third trial wrote for its subject (plan section 1): the limit 200 millicores, the chart's 4 GiB memory limit.</summary>
    internal static JsonObject K02Registration(string role, string cpuMax, string configuration = "C1")
    {
        JsonObject registration = Tag(ConsumerWireFixture.Registration(role), "K02", configuration);
        registration["cgroup_v2"] = true; registration["cpu_max"] = cpuMax; registration["memory_max"] = "4294967296";
        registration["processor_count"] = 1; registration["thread_pool_min_worker_threads"] = 1; registration["thread_pool_max_worker_threads"] = 32767;
        return registration;
    }

    internal static JsonObject Resource(long sequence, object? usage, object? periods, object? throttled, object? throttledUsec, string role = "subject") => new()
    {
        ["schema_version"] = 1, ["kind"] = "resource", ["instance_id"] = role, ["row_sequence"] = sequence,
        ["usage_usec"] = JsonValue.Create(usage), ["nr_periods"] = JsonValue.Create(periods), ["nr_throttled"] = JsonValue.Create(throttled),
        ["throttled_usec"] = JsonValue.Create(throttledUsec), ["event_utc"] = ConsumerWireFixture.Stamp
    };

    internal static JsonObject Statistics(long sequence, long? count, string? reason, string role = "subject") => new()
    {
        ["schema_version"] = 1, ["kind"] = "statistics", ["instance_id"] = role, ["row_sequence"] = sequence,
        ["cgrp_state"] = "up", ["cgrp_join_state"] = "steady", ["cgrp_stateage_ms"] = 1200, ["cgrp_rebalance_cnt"] = count,
        ["cgrp_rebalance_age_ms"] = 900, ["cgrp_rebalance_reason"] = reason, ["cgrp_assignment_size"] = 16, ["event_utc"] = ConsumerWireFixture.Stamp
    };

    internal static JsonObject ErrorRow(long sequence, string role = "subject") => new()
    {
        ["schema_version"] = 1, ["kind"] = "consumer_error", ["instance_id"] = role, ["row_sequence"] = sequence, ["source"] = "error_handler",
        ["error_code"] = -185, ["is_fatal"] = false, ["reason"] = "timed out", ["event_utc"] = ConsumerWireFixture.Stamp
    };

    private static ConsumerWireFixture Fixture(Action<ConsumerWireFixture>? change = null)
    {
        var fixture = new ConsumerWireFixture();
        foreach (string role in new[] { "subject", "witness" })
        {
            fixture.Set(role, "registration.json", K02Registration(role, role == "subject" ? "20000 100000" : "150000 100000"));
            fixture.Set(role, "completion.json", Tag(ConsumerWireFixture.Completion(role, 1, 1, 0), "K02", "C1"));
        }
        change?.Invoke(fixture);
        return fixture;
    }

    /// <summary>Sets the subject's rows and a completion receipt that counts them, so that a record is invalid only for the fault a test plants.</summary>
    private static void Rows(ConsumerWireFixture fixture, JsonObject[] rows, string scenario = "K02")
    {
        fixture.SetRows("subject", rows);
        fixture.Set("subject", "completion.json", Tag(ConsumerWireFixture.Completion("subject", rows.Length, 1, 0), scenario, "C1"));
    }

    private static async Task<ConsumerMember> Member(ConsumerWireFixture fixture, string role) =>
        Assert.Single((await fixture.Load()).Members, member => member.Prefix.EndsWith("/" + role + "/", StringComparison.Ordinal));

    // V2
    [Fact]
    public async Task Given_TheSmokeSubjectRegistrationKeys_When_Loaded_Then_TheSixValuesRead()
    {
        ConsumerMember subject = await Member(Fixture(), "subject");
        Assert.False(subject.RegistrationInvalid);
        Assert.Equal((true, "20000 100000", "4294967296", 1, 1, 32767),
            (subject.Registration!.CgroupV2, subject.Registration.CpuMax, subject.Registration.MemoryMax, subject.Registration.ProcessorCount,
                subject.Registration.ThreadPoolMinWorkerThreads, subject.Registration.ThreadPoolMaxWorkerThreads));
    }

    [Fact]
    public async Task Given_NullCpuAndMemoryLimits_When_Loaded_Then_TheRegistrationReadsThemAsNull()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K02Registration("subject", "x");
            registration["cpu_max"] = null; registration["memory_max"] = null;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.False(subject.RegistrationInvalid);
        Assert.Null(subject.Registration!.CpuMax);
        Assert.Null(subject.Registration.MemoryMax);
    }

    [Theory]
    [InlineData("cgroup_v2")]
    [InlineData("cpu_max")]
    [InlineData("memory_max")]
    [InlineData("processor_count")]
    [InlineData("thread_pool_min_worker_threads")]
    [InlineData("thread_pool_max_worker_threads")]
    public async Task Given_AK02RegistrationWithoutOneOfTheSixKeys_When_Loaded_Then_TheRegistrationIsInvalid(string key)
    {
        ConsumerWireFixture fixture = Fixture(f =>
        {
            JsonObject registration = K02Registration("subject", "20000 100000");
            registration.Remove(key);
            f.Set("subject", "registration.json", registration);
        });
        ConsumerArtifacts artifacts = await fixture.Load();
        Assert.Contains(artifacts.Diagnostics, d => d.Reason == "consumer_registration_invalid");
        Assert.True(Assert.Single(artifacts.Members, m => m.Prefix.EndsWith("/subject/", StringComparison.Ordinal)).RegistrationInvalid);
    }

    [Theory]
    [InlineData(2147483647L, false)]
    [InlineData(2147483648L, true)]
    public async Task Given_AProcessorCountAroundTheInt32Limit_When_Loaded_Then_OnlyTheLargerIsInvalid(long value, bool invalid)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K02Registration("subject", "20000 100000");
            registration["processor_count"] = value;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.Equal(invalid, subject.RegistrationInvalid);
    }

    [Theory]
    [InlineData("processor_count", 0)]
    [InlineData("thread_pool_min_worker_threads", -1)]
    [InlineData("thread_pool_max_worker_threads", 0)]
    public async Task Given_AK02RegistrationWithARuntimeIntegerBelowOne_When_Loaded_Then_TheRegistrationIsInvalid(string key, int value)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K02Registration("subject", "20000 100000");
            registration[key] = value;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RegistrationInvalid);
    }

    [Fact]
    public async Task Given_AK02RegistrationWithAStringCgroupFlag_When_Loaded_Then_TheRegistrationIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K02Registration("subject", "20000 100000");
            registration["cgroup_v2"] = "true";
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RegistrationInvalid);
    }

    [Fact]
    public async Task Given_AC02RegistrationWithACgroupKey_When_Loaded_Then_TheRegistrationIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = Tag(ConsumerWireFixture.Registration("subject"), "C02", "C0");
            registration["cgroup_v2"] = true;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RegistrationInvalid);
    }

    // V3
    [Fact]
    public async Task Given_K02ResourceStatisticsAndErrorRows_When_Loaded_Then_EachReads()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f,
        [
            ConsumerWireFixture.Assignment("subject", [0]), Resource(1, 1000, 0, 0, 0), Statistics(2, 3, "group is rebalancing"), ErrorRow(3)
        ])), "subject");
        Assert.False(subject.RecordInvalid);
        Assert.Equal(["partition_event", "resource", "statistics", "consumer_error"], subject.Rows.Select(r => r.Kind));
        Assert.Equal((1000L, 0L, 0L, 0L), (subject.Rows[1].UsageUsec, subject.Rows[1].NrPeriods, subject.Rows[1].NrThrottled, subject.Rows[1].ThrottledUsec));
        Assert.Equal((3L, "group is rebalancing"), (subject.Rows[2].RebalanceCount, subject.Rows[2].RebalanceReason));
        Assert.Equal(-185, subject.Rows[3].ErrorCode);
    }

    [Fact]
    public async Task Given_ResourceAndStatisticsRowsWithNullFields_When_Loaded_Then_TheyReadAsNull()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f,
        [
            ConsumerWireFixture.Assignment("subject", [0]), Resource(1, null, null, null, null), Statistics(2, null, null)
        ])), "subject");
        Assert.False(subject.RecordInvalid);
        Assert.Null(subject.Rows[1].UsageUsec);
        Assert.Null(subject.Rows[2].RebalanceCount);
        Assert.Null(subject.Rows[2].RebalanceReason);
    }

    [Fact]
    public async Task Given_AResourceRowWithAStringCounter_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f,
            [ConsumerWireFixture.Assignment("subject", [0]), Resource(1, 1000, 0, "4", 0)])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AResourceRowWithANegativeCounter_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f,
            [ConsumerWireFixture.Assignment("subject", [0]), Resource(1, 1000, 0, -1, 0)])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AResourceRowWithAnExtraKey_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject row = Resource(1, 1000, 0, 0, 0);
        row["extra"] = 1;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AStatisticsRowWithANumericState_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject row = Statistics(1, 1, "reason");
        row["cgrp_state"] = 5;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AStatisticsRowWithAMissingKey_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject row = Statistics(1, 1, "reason");
        row.Remove("cgrp_assignment_size");
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_ARebalanceReasonOf1025Units_When_Loaded_Then_TheRecordIsInvalidAndOf1024IsValid()
    {
        ConsumerMember valid = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Statistics(1, 1, new string('r', 1024))])), "subject");
        ConsumerMember invalid = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Statistics(1, 1, new string('r', 1025))])), "subject");
        Assert.False(valid.RecordInvalid);
        Assert.True(invalid.RecordInvalid);
    }

    [Theory]
    [InlineData("C04")]
    [InlineData("C14")]
    [InlineData("C02")]
    [InlineData("C03")]
    public async Task Given_AResourceRowInAnotherScenariosRecord_When_Loaded_Then_TheRecordIsInvalid(string scenario)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            f.Set("subject", "registration.json", Tag(ConsumerWireFixture.Registration("subject"), scenario, "C1"));
            Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Resource(1, 1000, 0, 0, 0)], scenario);
        }), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AStatisticsRowInAC04Record_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            f.Set("subject", "registration.json", Tag(ConsumerWireFixture.Registration("subject"), "C04", "C1"));
            Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Statistics(1, 1, "reason")], "C04");
        }), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK02RecordWithAStopObservedRow_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject stop = new()
        {
            ["schema_version"] = 1, ["kind"] = "stop_observed", ["instance_id"] = "subject", ["row_sequence"] = 1, ["event_utc"] = ConsumerWireFixture.Stamp
        };
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), stop])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK02RegistrationWithAShutdownMode_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K02Registration("subject", "20000 100000");
            registration["shutdown_mode"] = "close";
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK02RecordWithAStopReceipt_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f => f.Blobs[ConsumerWireFixture.Name("subject", "stop-receipt.json")] = [(byte)'{', (byte)'}']), "subject");
        Assert.True(subject.RecordInvalid);
    }
}
