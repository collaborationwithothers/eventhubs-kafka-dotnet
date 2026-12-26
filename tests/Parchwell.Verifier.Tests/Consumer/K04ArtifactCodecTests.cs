using System.Text.Json.Nodes;
using Parchwell.Verifier.Common.Consumer;
using Xunit;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>The records of a K04 repeat: the resolver and limit values of the registration and the <c>pause</c>, <c>connections</c> and <c>window_ended</c> rows (plan k04-run of issue 1023, 3C.2, test V2).</summary>
public sealed class K04ArtifactCodecTests
{
    private static JsonObject Tag(JsonObject value, string scenario = "K04")
    {
        value["scenario_id"] = scenario; value["configuration_id"] = "C1"; value["phase"] = "C1";
        return value;
    }

    /// <summary>The values the DNS smoke's members registered: ndots 5, 4 search domains, 1 name server.</summary>
    private static JsonObject K04Registration(string role)
    {
        JsonObject registration = Tag(ConsumerWireFixture.Registration(role));
        registration["cgroup_v2"] = true; registration["cpu_max"] = "150000 100000"; registration["memory_max"] = "4294967296";
        registration["resolv_ndots"] = 5; registration["resolv_search_count"] = 4; registration["resolv_nameserver_count"] = 1;
        return registration;
    }

    private static JsonObject Row(string kind, long sequence) => new()
    {
        ["schema_version"] = 1, ["kind"] = kind, ["instance_id"] = "subject", ["row_sequence"] = sequence, ["event_utc"] = ConsumerWireFixture.Stamp
    };

    private static JsonObject Pause(long sequence, string name = "started", int number = 1)
    {
        JsonObject row = Row("pause", sequence);
        row["event"] = name; row["pause_number"] = number;
        return row;
    }

    private static JsonObject Broker() => new()
    {
        ["source"] = "learned", ["node_id"] = 1, ["state"] = "UP", ["connects"] = 6, ["disconnects"] = 5, ["txidle_us"] = 12, ["rxidle_us"] = null
    };

    private static JsonObject Connections(long sequence, params JsonObject[] brokers)
    {
        JsonObject row = Row("connections", sequence);
        row["brokers"] = new JsonArray(brokers);
        return row;
    }

    private static ConsumerWireFixture Fixture(string scenario, JsonObject registration, params JsonObject[] rows)
    {
        var fixture = new ConsumerWireFixture();
        fixture.Set("subject", "registration.json", registration);
        JsonObject[] all = [ConsumerWireFixture.Assignment("subject", [0]), .. rows];
        fixture.SetRows("subject", all);
        fixture.Set("subject", "completion.json", Tag(ConsumerWireFixture.Completion("subject", all.Length, 1, 0), scenario));
        fixture.Set("witness", "registration.json", K04Registration("witness"));
        fixture.Set("witness", "completion.json", Tag(ConsumerWireFixture.Completion("witness", 1, 1, 0)));
        return fixture;
    }

    private static async Task<ConsumerMember> Subject(ConsumerWireFixture fixture) =>
        Assert.Single((await fixture.Load()).Members, member => member.Prefix.EndsWith("/subject/", StringComparison.Ordinal));

    private static Task<ConsumerMember> K04Subject(params JsonObject[] rows) => Subject(Fixture("K04", K04Registration("subject"), rows));

    [Fact]
    public async Task Given_TheSmokeRegistrationValues_When_Loaded_Then_TheyRead()
    {
        ConsumerMember subject = await K04Subject();
        Assert.False(subject.RegistrationInvalid);
        Assert.False(subject.RecordInvalid);
        ConsumerRegistration r = subject.Registration!;
        Assert.Equal((true, "150000 100000", "4294967296", 5, 4, 1), (r.CgroupV2, r.CpuMax, r.MemoryMax, r.ResolvNdots, r.ResolvSearchCount, r.ResolvNameserverCount));
        Assert.Null(r.ServerGc);
        Assert.Null(r.ProcessorCount);
    }

    [Fact]
    public async Task Given_NullResolverValues_When_Loaded_Then_TheyReadAsNull()
    {
        JsonObject registration = K04Registration("subject");
        registration["resolv_ndots"] = null; registration["resolv_search_count"] = null; registration["resolv_nameserver_count"] = null;
        ConsumerMember subject = await Subject(Fixture("K04", registration));
        Assert.False(subject.RegistrationInvalid);
        Assert.Equal((null, null, null), (subject.Registration!.ResolvNdots, subject.Registration.ResolvSearchCount, subject.Registration.ResolvNameserverCount));
    }

    [Theory]
    [InlineData("cgroup_v2")]
    [InlineData("cpu_max")]
    [InlineData("memory_max")]
    [InlineData("resolv_ndots")]
    [InlineData("resolv_search_count")]
    [InlineData("resolv_nameserver_count")]
    public async Task Given_AK04RegistrationWithoutOneKey_When_Loaded_Then_TheRegistrationIsInvalid(string key)
    {
        JsonObject registration = K04Registration("subject");
        registration.Remove(key);
        Assert.True((await Subject(Fixture("K04", registration))).RegistrationInvalid);
    }

    [Theory]
    [InlineData("server_gc")]
    [InlineData("processor_count")]
    public async Task Given_AK04RegistrationWithAKeyOfAnotherScenario_When_Loaded_Then_TheRegistrationIsInvalid(string key)
    {
        JsonObject registration = K04Registration("subject");
        registration[key] = 1;
        Assert.True((await Subject(Fixture("K04", registration))).RegistrationInvalid);
    }

    [Fact]
    public async Task Given_ZeroResolverValuesAndTheFirstPause_When_Loaded_Then_TheyRead()
    {
        JsonObject registration = K04Registration("subject");
        registration["resolv_ndots"] = 0; registration["resolv_search_count"] = 0; registration["resolv_nameserver_count"] = 0;
        ConsumerMember subject = await Subject(Fixture("K04", registration, Pause(1, "started", 1)));
        Assert.False(subject.RegistrationInvalid);
        Assert.False(subject.RecordInvalid);
        Assert.Equal((0, 0, 0, 1), (subject.Registration!.ResolvNdots, subject.Registration.ResolvSearchCount, subject.Registration.ResolvNameserverCount, subject.Rows[1].PauseNumber));
    }

    [Theory]
    [InlineData("resolv_ndots")]
    [InlineData("resolv_nameserver_count")]
    public async Task Given_ANegativeValueOfEachOtherResolverKey_When_Loaded_Then_TheRegistrationIsInvalid(string key)
    {
        JsonObject registration = K04Registration("subject");
        registration[key] = -1;
        Assert.True((await Subject(Fixture("K04", registration))).RegistrationInvalid);
    }

    [Fact]
    public async Task Given_ANegativeResolverValue_When_Loaded_Then_TheRegistrationIsInvalid()
    {
        JsonObject registration = K04Registration("subject");
        registration["resolv_search_count"] = -1;
        Assert.True((await Subject(Fixture("K04", registration))).RegistrationInvalid);
    }

    [Fact]
    public async Task Given_AK03RegistrationWithResolvNdots_When_Loaded_Then_TheRegistrationIsInvalid()
    {
        JsonObject registration = K03ArtifactCodecTests.K03Registration("subject");
        registration["resolv_ndots"] = 5;
        Assert.True((await Subject(Fixture("K03", registration))).RegistrationInvalid);
    }

    [Fact]
    public async Task Given_EachNewRow_When_Loaded_Then_ItReads()
    {
        JsonObject error = Row("consumer_error", 4);
        error["source"] = "error_handler"; error["error_code"] = -195; error["is_fatal"] = false; error["reason"] = "synthetic";
        ConsumerMember subject = await K04Subject(Pause(1, "ended", 5), Connections(2, Broker()), Row("window_ended", 3), error);
        Assert.False(subject.RecordInvalid);
        Assert.Equal(("pause", "ended", 5), (subject.Rows[1].Kind, subject.Rows[1].Event, subject.Rows[1].PauseNumber));
        Assert.Equal(new ConsumerBrokerStats("learned", 1, "UP", 6, 5, 12, null), Assert.Single(subject.Rows[2].Brokers!));
        Assert.Equal("window_ended", subject.Rows[3].Kind);
        Assert.Equal("consumer_error", subject.Rows[4].Kind);
    }

    [Theory]
    [InlineData("pause_zero")]
    [InlineData("pause_paused")]
    [InlineData("broker_without_rxidle")]
    [InlineData("connects_string")]
    [InlineData("brokers_object")]
    [InlineData("resource")]
    [InlineData("statistics")]
    [InlineData("pause_extra_key")]
    [InlineData("connections_extra_key")]
    [InlineData("window_ended_extra_key")]
    [InlineData("broker_extra_key")]
    public async Task Given_ARowOutsideTheK04Shape_When_Loaded_Then_TheRecordIsInvalid(string fault)
    {
        JsonObject broker = Broker();
        JsonObject row = fault switch
        {
            "pause_zero" => Pause(1, number: 0),
            "pause_paused" => Pause(1, "paused"),
            "broker_without_rxidle" => Connections(1, broker),
            "connects_string" => Connections(1, broker),
            "brokers_object" => Connections(1),
            "resource" => K03ArtifactCodecTests.Resource(1),
            "pause_extra_key" => Pause(1),
            "connections_extra_key" or "broker_extra_key" => Connections(1, broker),
            "window_ended_extra_key" => Row("window_ended", 1),
            _ => K02Statistics()
        };
        if (fault == "broker_without_rxidle") row["brokers"]![0]!.AsObject().Remove("rxidle_us");
        if (fault == "connects_string") row["brokers"]![0]!["connects"] = "1";
        if (fault == "brokers_object") row["brokers"] = new JsonObject();
        if (fault is "pause_extra_key" or "connections_extra_key" or "window_ended_extra_key") row["extra"] = 1;
        if (fault == "broker_extra_key") row["brokers"]![0]!["extra"] = 1;
        Assert.True((await K04Subject(row)).RecordInvalid);
    }

    [Fact]
    public async Task Given_AConnectionsRowWithNoBrokerOrOnlyNullBrokerFields_When_Read_Then_TheRecordIsValid()
    {
        JsonObject broker = Broker();
        foreach (string key in new[] { "source", "node_id", "state", "connects", "disconnects", "txidle_us", "rxidle_us" }) broker[key] = null;
        ConsumerMember subject = await K04Subject(Connections(1), Connections(2, broker));
        Assert.False(subject.RecordInvalid);
        Assert.Empty(subject.Rows[1].Brokers!);
        Assert.Equal(new ConsumerBrokerStats(null, null, null, null, null, null, null), Assert.Single(subject.Rows[2].Brokers!));
    }

    private static JsonObject K02Statistics()
    {
        JsonObject row = Row("statistics", 1);
        foreach (string name in new[] { "cgrp_state", "cgrp_join_state", "cgrp_stateage_ms", "cgrp_rebalance_cnt", "cgrp_rebalance_age_ms", "cgrp_rebalance_reason", "cgrp_assignment_size" }) row[name] = null;
        return row;
    }

    [Theory]
    [InlineData("pause")]
    [InlineData("connections")]
    [InlineData("window_ended")]
    public async Task Given_ANewRowInAK03Record_When_Loaded_Then_TheRecordIsInvalid(string kind)
    {
        JsonObject row = kind switch { "pause" => Pause(1), "connections" => Connections(1, Broker()), _ => Row(kind, 1) };
        Assert.True((await Subject(Fixture("K03", K03ArtifactCodecTests.K03Registration("subject"), row))).RecordInvalid);
    }

    [Fact]
    public async Task Given_AShutdownModeInAK04Registration_When_Loaded_Then_TheRecordIsInvalid()
    {
        JsonObject registration = K04Registration("subject");
        registration["shutdown_mode"] = "close";
        ConsumerMember subject = await Subject(Fixture("K04", registration));
        Assert.False(subject.RegistrationInvalid);
        Assert.True(subject.RecordInvalid);
    }

    [Fact]
    public async Task Given_AStopReceiptInAK04Record_When_Loaded_Then_TheRecordIsInvalid()
    {
        ConsumerWireFixture fixture = Fixture("K04", K04Registration("subject"));
        fixture.Set("subject", "stop-receipt.json", new JsonObject());
        Assert.True((await Subject(fixture)).RecordInvalid);
    }
}
#pragma warning restore CA1707
