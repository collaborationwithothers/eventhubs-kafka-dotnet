using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerSubjectOptionsTests
{
    private const string Failure = "k03_producer_subject_configuration_invalid:";

    // Both containers are rendered from one template, so each role's own set must pass the check.
    [Theory]
    [InlineData("producer", 600)]
    [InlineData("publisher", 840)]
    public void Given_ValidSettings_When_Read_Then_Accepted(string role, int lifetime)
    {
        ProducerSubjectOptions options = ProducerSubjectFixture.Options(role);

        Assert.Equal(role, options.Role);
        Assert.Equal(lifetime, options.ProcessLifetimeSeconds);
        Assert.Equal("k03p-1-1/C0/r2/producer-subject/k03p-1-1-c0-r2-producer-subject-abcde/", options.BlobPrefix);
        Assert.Equal(24000, ProducerSubjectLoad.From(options).MessageCount);
    }

    // Every setting is required: a default would let a trial run a load nobody rendered.
    [Fact]
    public void Given_AnyMissingSetting_When_Read_Then_RefusedByName()
    {
        foreach (string role in new[] { "producer", "publisher" })
            foreach (string key in ProducerSubjectFixture.Environment(role).Keys)
            {
                Dictionary<string, string> environment = ProducerSubjectFixture.Environment(role);
                environment.Remove(key);

                InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, role));

                Assert.Equal(Failure + key[ProducerSubjectOptions.Prefix.Length..], failure.Message);
            }
    }

    [Theory]
    [InlineData("producer")]
    [InlineData("publisher")]
    public void Given_HeapLimitSettings_When_Read_Then_Accepted(string role)
    {
        ProducerSubjectOptions options = ProducerSubjectOptions.Read(ProducerSubjectFixture.HeapLimitEnvironment(role), role);

        Assert.Equal("K03-heap-limit", options.ScenarioId);
        Assert.Equal(229376, options.QueueLimitKbytes);
        Assert.True(options.NewPayloadPerMessage);
    }

    [Fact]
    public void Given_AnyMissingHeapLimitSetting_When_Read_Then_RefusedByName()
    {
        foreach (string role in new[] { "producer", "publisher" })
            foreach (string key in ProducerSubjectFixture.HeapLimitEnvironment(role).Keys)
            {
                Dictionary<string, string> environment = ProducerSubjectFixture.HeapLimitEnvironment(role);
                environment.Remove(key);

                InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, role));

                Assert.Equal(Failure + key[ProducerSubjectOptions.Prefix.Length..], failure.Message);
            }
    }

    [Theory]
    [InlineData("65536")]
    [InlineData("1048576")]
    public void Given_AQueueLimitAtABound_When_Read_Then_Accepted(string value)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.HeapLimitEnvironment();
        environment[ProducerSubjectOptions.Prefix + "QueueLimitKbytes"] = value;

        Assert.Equal(int.Parse(value, System.Globalization.CultureInfo.InvariantCulture),
            ProducerSubjectOptions.Read(environment, "producer").QueueLimitKbytes);
    }

    [Theory]
    [InlineData("QueueLimitKbytes", "65535")]
    [InlineData("QueueLimitKbytes", "1048577")]
    [InlineData("QueueLimitKbytes", "0x10000")]
    [InlineData("QueueLimitKbytes", "")]
    [InlineData("PayloadMode", "reused")]
    [InlineData("ScenarioId", "K03-heap")]
    public void Given_AnUnacceptedHeapLimitValue_When_Read_Then_RefusedByName(string name, string value)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.HeapLimitEnvironment();
        environment[ProducerSubjectOptions.Prefix + name] = value;

        InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, "producer"));

        Assert.Equal(Failure + name, failure.Message);
    }

    [Theory]
    [InlineData("QueueLimitKbytes", "229376")]
    [InlineData("PayloadMode", "new_per_message")]
    public void Given_AHeapLimitSettingForTheProducerScenario_When_Read_Then_RefusedByName(string name, string value)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.Environment();
        environment[ProducerSubjectOptions.Prefix + name] = value;

        InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, "producer"));

        Assert.Equal(Failure + name, failure.Message);
    }

    // A misspelled or foreign name means the pod was not rendered for this worker.
    [Theory]
    [InlineData("ProducerSubject__OutputRoot", "OutputRoot")]
    [InlineData("producersubject__RunId", "RunId")]
    [InlineData("LoadGen__RunId", "LoadGen__RunId")]
    [InlineData("B10Abrupt__Enabled", "B10Abrupt__Enabled")]
    public void Given_UnknownName_When_Read_Then_Refused(string key, string name)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.Environment();
        environment[key] = "x";

        InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, "producer"));

        Assert.Equal(Failure + name, failure.Message);
    }

    // The topic, item and container keep a trial away from document-events and from the published K03 paths.
    [Theory]
    [InlineData("Topic", "document-events")]
    [InlineData("ScenarioId", "K03")]
    [InlineData("BlobContainer", "verifier")]
    [InlineData("RatePerSecond", "199")]
    [InlineData("RatePerSecond", "201")]
    [InlineData("StallMode", "none")]
    [InlineData("Role", "publisher")]
    [InlineData("ProcessLifetimeSeconds", "840")]
    [InlineData("ConfigurationId", "C1")]
    [InlineData("PodName", "a/b")]
    [InlineData("MemoryLimitMib", "0")]
    [InlineData("BlobEndpoint", "http://storage.example.invalid")]
    public void Given_ValueOutsideTheContract_When_ReadAsProducer_Then_Refused(string name, string value)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.Environment();
        environment[ProducerSubjectOptions.Prefix + name] = value;

        InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, "producer"));

        Assert.StartsWith(Failure, failure.Message, StringComparison.Ordinal);
    }

    // Every worker's settings prefix that the chart or the source uses, so a pod rendered for two workers stops.
    [Theory]
    [InlineData("LoadGen__")]
    [InlineData("Verifier__")]
    [InlineData("SingleAction__")]
    [InlineData("ProbeV2__")]
    [InlineData("ProbeV2Judge__")]
    [InlineData("IdleObservation__")]
    [InlineData("IdleObservationJudge__")]
    [InlineData("SeedF04__")]
    [InlineData("B10Abrupt__")]
    [InlineData("ConsumerProcessing__")]
    [InlineData("ConsumerStorageCheck__")]
    public void Given_AnotherWorkersSetting_When_Read_Then_RefusedByName(string prefix)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.Environment();
        environment[prefix + "Anything"] = "x";

        var failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, "producer"));

        Assert.Equal("k03_producer_subject_configuration_invalid:" + prefix + "Anything", failure.Message);
    }

    // Issue #1051 (R4): a valid environment for the other role is refused specifically as Role.
    [Theory]
    [InlineData("publisher", "producer")]
    [InlineData("producer", "publisher")]
    public void Given_ValidSettingsForTheOtherRole_When_Read_Then_RefusedAsRole(string environmentRole, string commandRole)
    {
        Dictionary<string, string> environment = ProducerSubjectFixture.Environment(environmentRole);

        InvalidOperationException failure = Assert.Throws<InvalidOperationException>(() => ProducerSubjectOptions.Read(environment, commandRole));

        Assert.Equal(Failure + "Role", failure.Message);
    }
}
#pragma warning restore CA1707
