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
}
#pragma warning restore CA1707
