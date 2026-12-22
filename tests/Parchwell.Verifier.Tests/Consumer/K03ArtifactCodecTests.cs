using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The records of a K03 repeat: the five runtime values of the registration and the memory <c>resource</c> and <c>consumer_error</c> rows (plan k03-run of issue 946, 3D.2, tests V2 and V3).</summary>
public sealed class K03ArtifactCodecTests
{
    private static JsonObject Tag(JsonObject value, string scenario, string configuration)
    {
        value["scenario_id"] = scenario; value["configuration_id"] = configuration; value["phase"] = configuration;
        return value;
    }

    /// <summary>The five values the memory smoke's fourth trial wrote for its subject (plan section 1, run 50638086005): 256 MiB, the garbage collector's 75 percent of it, workstation GC.</summary>
    internal static JsonObject K03Registration(string role, string memoryMax = "268435456", string configuration = "C1")
    {
        JsonObject registration = Tag(ConsumerWireFixture.Registration(role), "K03", configuration);
        registration["cgroup_v2"] = true; registration["cpu_max"] = "150000 100000"; registration["memory_max"] = memoryMax;
        registration["server_gc"] = false; registration["gc_total_available_memory_bytes"] = 201326592L;
        return registration;
    }

    /// <summary>The last resource row of the smoke's fourth trial (plan V3).</summary>
    internal static JsonObject Resource(long sequence, string role = "subject") => new()
    {
        ["schema_version"] = 1, ["kind"] = "resource", ["instance_id"] = role, ["row_sequence"] = sequence,
        ["memory_current"] = 253202432L, ["memory_peak"] = 253927424L, ["memory_events_max"] = 0, ["memory_events_oom"] = 0, ["memory_events_oom_kill"] = 0,
        ["gc_total_memory_bytes"] = 133375720L, ["gc_heap_size_bytes"] = 108617608L, ["gc_committed_bytes"] = 133222400L, ["event_utc"] = ConsumerWireFixture.Stamp
    };

    private static ConsumerWireFixture Fixture(Action<ConsumerWireFixture>? change = null)
    {
        var fixture = new ConsumerWireFixture();
        foreach (string role in new[] { "subject", "witness" })
        {
            fixture.Set(role, "registration.json", K03Registration(role, role == "subject" ? "268435456" : "4294967296"));
            fixture.Set(role, "completion.json", Tag(ConsumerWireFixture.Completion(role, 1, 1, 0), "K03", "C1"));
        }
        change?.Invoke(fixture);
        return fixture;
    }

    /// <summary>Sets the subject's rows and a completion receipt that counts them, so that a record is invalid only for the fault a test plants.</summary>
    private static void Rows(ConsumerWireFixture fixture, JsonObject[] rows, string scenario = "K03")
    {
        fixture.SetRows("subject", rows);
        fixture.Set("subject", "completion.json", Tag(ConsumerWireFixture.Completion("subject", rows.Length, 1, 0), scenario, "C1"));
    }

    private static async Task<ConsumerMember> Member(ConsumerWireFixture fixture, string role) =>
        Assert.Single((await fixture.Load()).Members, member => member.Prefix.EndsWith("/" + role + "/", StringComparison.Ordinal));

    // V2
    [Fact]
    public async Task Given_TheSmokeSubjectRegistrationKeys_When_Loaded_Then_TheFiveValuesRead()
    {
        ConsumerMember subject = await Member(Fixture(), "subject");
        Assert.False(subject.RegistrationInvalid);
        Assert.Equal((true, "150000 100000", "268435456", false, 201326592L),
            (subject.Registration!.CgroupV2, subject.Registration.CpuMax, subject.Registration.MemoryMax, subject.Registration.ServerGc, subject.Registration.GcTotalAvailableMemoryBytes));
        Assert.Null(subject.Registration.ProcessorCount);
    }

    [Fact]
    public async Task Given_NullCpuAndMemoryLimits_When_Loaded_Then_TheRegistrationReadsThemAsNull()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K03Registration("subject");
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
    [InlineData("server_gc")]
    [InlineData("gc_total_available_memory_bytes")]
    public async Task Given_AK03RegistrationWithoutOneOfTheFiveKeys_When_Loaded_Then_TheRegistrationIsInvalid(string key)
    {
        ConsumerWireFixture fixture = Fixture(f =>
        {
            JsonObject registration = K03Registration("subject");
            registration.Remove(key);
            f.Set("subject", "registration.json", registration);
        });
        ConsumerArtifacts artifacts = await fixture.Load();
        Assert.Contains(artifacts.Diagnostics, d => d.Reason == "consumer_registration_invalid");
        Assert.True(Assert.Single(artifacts.Members, m => m.Prefix.EndsWith("/subject/", StringComparison.Ordinal)).RegistrationInvalid);
    }

    [Theory]
    [InlineData("processor_count", 2)]
    [InlineData("thread_pool_min_worker_threads", 1)]
    [InlineData("thread_pool_max_worker_threads", 32767)]
    public async Task Given_AK03RegistrationWithAKeyOfK02_When_Loaded_Then_TheRegistrationIsInvalid(string key, int value)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K03Registration("subject");
            registration[key] = value;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RegistrationInvalid);
    }

    [Theory]
    [InlineData("K02")]
    [InlineData("C02")]
    [InlineData("C03")]
    public async Task Given_AnotherScenariosRegistrationWithServerGc_When_Loaded_Then_TheRegistrationIsInvalid(string scenario)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = scenario == "K02" ? K02ArtifactCodecTests.K02Registration("subject", "20000 100000") : Tag(ConsumerWireFixture.Registration("subject"), scenario, "C1");
            registration["server_gc"] = false;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RegistrationInvalid);
    }

    [Theory]
    [InlineData(0L, false)]
    [InlineData(9223372036854775807L, false)]
    [InlineData(-1L, true)]
    public async Task Given_AGcAvailableMemoryAroundTheLongRange_When_Loaded_Then_OnlyANegativeValueIsInvalid(long value, bool invalid)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K03Registration("subject");
            registration["gc_total_available_memory_bytes"] = value;
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.Equal(invalid, subject.RegistrationInvalid);
    }

    [Fact]
    public async Task Given_AK03RegistrationWithAStringServerGcFlag_When_Loaded_Then_TheRegistrationIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K03Registration("subject");
            registration["server_gc"] = "false";
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.True(subject.RegistrationInvalid);
    }

    // V3
    [Fact]
    public async Task Given_TheSmokesLastResourceRow_When_Loaded_Then_ItsEightValuesRead()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Resource(1)])), "subject");
        Assert.False(subject.RecordInvalid);
        ConsumerRow row = subject.Rows[1];
        Assert.Equal("resource", row.Kind);
        Assert.Equal((253202432L, 253927424L, 0L, 0L, 0L), (row.MemoryCurrent, row.MemoryPeak, row.MemoryEventsMax, row.MemoryEventsOom, row.MemoryEventsOomKill));
        Assert.Equal((133375720L, 108617608L, 133222400L), (row.GcTotalMemoryBytes, row.GcHeapSizeBytes, row.GcCommittedBytes));
    }

    [Fact]
    public async Task Given_ACgroupValueThatIsNull_When_Loaded_Then_ItReadsAsNull()
    {
        JsonObject row = Resource(1);
        row["memory_peak"] = null; row["memory_events_oom_kill"] = null;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.False(subject.RecordInvalid);
        Assert.Null(subject.Rows[1].MemoryPeak);
        Assert.Null(subject.Rows[1].MemoryEventsOomKill);
    }

    [Fact]
    public async Task Given_AMemoryCurrentThatIsAString_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject row = Resource(1);
        row["memory_current"] = "1";
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_ANegativeMemoryCurrent_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject row = Resource(1);
        row["memory_current"] = -1;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("gc_committed_bytes")]
    [InlineData("gc_heap_size_bytes")]
    [InlineData("gc_total_memory_bytes")]
    public async Task Given_ACollectorValueThatIsNegative_When_Loaded_Then_TheRecordIsInvalid(string key)
    {
        JsonObject row = Resource(1);
        row[key] = -1L;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("gc_committed_bytes")]
    [InlineData("gc_heap_size_bytes")]
    [InlineData("gc_total_memory_bytes")]
    public async Task Given_ACollectorValueThatIsNull_When_Loaded_Then_TheRecordIsInvalid(string key)
    {
        JsonObject row = Resource(1);
        row[key] = null;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("memory_current")]
    [InlineData("gc_committed_bytes")]
    public async Task Given_AMemoryResourceRowWithoutAKey_When_Loaded_Then_TheRecordIsInvalid(string key)
    {
        JsonObject row = Resource(1);
        row.Remove(key);
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AMemoryResourceRowWithAnExtraKey_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject row = Resource(1);
        row["extra"] = 1;
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), row])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK03RecordWithAConsumerErrorRow_When_Loaded_Then_ItReads()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), K02ArtifactCodecTests.ErrorRow(1)])), "subject");
        Assert.False(subject.RecordInvalid);
        Assert.Equal(-185, subject.Rows[1].ErrorCode);
    }

    [Fact]
    public async Task Given_AK03RecordWithAStatisticsRow_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), K02ArtifactCodecTests.Statistics(1, 1, "reason")])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK03RecordWithACpuResourceRow_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), K02ArtifactCodecTests.Resource(1, 1000, 0, 0, 0)])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK02RecordWithAMemoryResourceRow_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            f.Set("subject", "registration.json", K02ArtifactCodecTests.K02Registration("subject", "20000 100000"));
            Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Resource(1)], "K02");
        }), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Theory]
    [InlineData("C04")]
    [InlineData("C14")]
    [InlineData("C02")]
    [InlineData("C03")]
    public async Task Given_AMemoryResourceRowInAnotherScenariosRecord_When_Loaded_Then_TheRecordIsInvalid(string scenario)
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            f.Set("subject", "registration.json", Tag(ConsumerWireFixture.Registration("subject"), scenario, "C1"));
            Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), Resource(1)], scenario);
        }), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK03RecordWithAStopObservedRow_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject stop = new()
        {
            ["schema_version"] = 1, ["kind"] = "stop_observed", ["instance_id"] = "subject", ["row_sequence"] = 1, ["event_utc"] = ConsumerWireFixture.Stamp
        };
        ConsumerMember subject = await Member(Fixture(f => Rows(f, [ConsumerWireFixture.Assignment("subject", [0]), stop])), "subject");
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK03RegistrationWithAShutdownMode_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f =>
        {
            JsonObject registration = K03Registration("subject");
            registration["shutdown_mode"] = "close";
            f.Set("subject", "registration.json", registration);
        }), "subject");
        Assert.False(subject.RegistrationInvalid);
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AK03RecordWithAStopReceipt_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerMember subject = await Member(Fixture(f => f.Blobs[ConsumerWireFixture.Name("subject", "stop-receipt.json")] = [(byte)'{', (byte)'}']), "subject");
        Assert.True(subject.RecordInvalid);
    }
}
