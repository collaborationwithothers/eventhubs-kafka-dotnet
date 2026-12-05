using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalTransformTests
{
    private const string Bootstrap = "127.0.0.1:19093";
    private const string Pem = "-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n";

    // R1.1: the transform may change nothing but the two client-build settings, or the rehearsal would test a different configuration than production builds.
    [Fact]
    public void Given_RoleBaseline_When_TransformApplied_Then_OnlyBootstrapAndCaChange()
    {
        ConsumerConfig baseline = VerifierBaseline();
        Dictionary<string, string> before = baseline.ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal);

        Dictionary<string, string> result = RehearsalTransform.Apply(baseline, Bootstrap, Pem).ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal);

        Assert.Equal(before.Keys.Append("ssl.ca.pem").Order(StringComparer.Ordinal), result.Keys.Order(StringComparer.Ordinal));
        Assert.Equal(Bootstrap, result["bootstrap.servers"]);
        Assert.Equal(Pem, result["ssl.ca.pem"]);
        foreach (var pair in before.Where(pair => pair.Key != "bootstrap.servers"))
            Assert.Equal(pair.Value, result[pair.Key]);
        Assert.Equal("rehearsal.servicebus.windows.net:9093", before["bootstrap.servers"]);
        Assert.Equal("sasl_ssl", result["security.protocol"]);
        Assert.Equal("OAUTHBEARER", result["sasl.mechanism"]);
    }

    // The transform returns a copy: the baseline is also what the verifier records and compares, and that must keep the production bootstrap value.
    [Fact]
    public void Given_ConsumerBaseline_When_TransformApplied_Then_BaselineIsUnchangedAndCopyCarriesBoth()
    {
        ConsumerConfig baseline = VerifierBaseline();

        ConsumerConfig copy = RehearsalTransform.Apply(baseline, Bootstrap, Pem);

        Assert.NotSame(baseline, copy);
        Assert.Equal("rehearsal.servicebus.windows.net:9093", baseline.BootstrapServers);
        Assert.Null(baseline.SslCaPem);
        Assert.Equal(Bootstrap, copy.BootstrapServers);
        Assert.Equal(Pem, copy.SslCaPem);
        Assert.Equal(baseline.GroupId, copy.GroupId);
    }

    private static ConsumerConfig VerifierBaseline()
    {
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.VerifierConsumer, options =>
        {
            options.NamespaceName = "rehearsal";
            options.ClientId = "rehearsal-verifier";
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        return provider.GetRequiredService<KafkaConfigurationFactory>().CreateVerifierConsumer().Configuration;
    }
}
#pragma warning restore CA1707
