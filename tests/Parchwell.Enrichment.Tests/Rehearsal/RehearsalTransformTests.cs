using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.Enrichment.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalTransformTests
{
    private const string Bootstrap = "127.0.0.1:19093";
    private const string CaPem = "-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n";

    // T must change exactly the two keys that point a client at the local broker. Any other change would make the rehearsal test a
    // different client from the production one, and it must not touch the baseline it copies, which the registration records.
    [Fact]
    public void Given_RoleBaseline_When_TransformApplied_Then_OnlyBootstrapAndCaChange()
    {
        ServiceCollection services = new();
        services.AddParchwellKafka(KafkaClientRole.EnrichmentConsumer, options =>
        {
            options.NamespaceName = "rehearsal";
            options.ClientId = "c01-rehearsal-1-c0-r1-consumer-subject-abcde";
            options.EnrichmentGroupId = "c01-rehearsal-1-c0-r1-consumers";
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        ConsumerConfig baseline = provider.GetRequiredService<KafkaConfigurationFactory>().CreateEnrichmentConsumer().Configuration;
        Dictionary<string, string> before = baseline.ToDictionary(setting => setting.Key, setting => setting.Value, StringComparer.Ordinal);
        Assert.Equal("rehearsal.servicebus.windows.net:9093", before["bootstrap.servers"]);
        Assert.DoesNotContain("ssl.ca.pem", before.Keys);

        Dictionary<string, string> transformed = RehearsalTransform.Apply(baseline, Bootstrap, CaPem).ToDictionary(
            setting => setting.Key, setting => setting.Value, StringComparer.Ordinal);

        Assert.Equal(before.Keys.Append("ssl.ca.pem").Order(StringComparer.Ordinal), transformed.Keys.Order(StringComparer.Ordinal));
        Assert.Equal(Bootstrap, transformed["bootstrap.servers"]);
        Assert.Equal(CaPem, transformed["ssl.ca.pem"]);
        foreach (KeyValuePair<string, string> setting in before.Where(setting => setting.Key != "bootstrap.servers"))
            Assert.Equal(setting.Value, transformed[setting.Key]);
        Assert.Equal("sasl_ssl", transformed["security.protocol"]);
        Assert.Equal("OAUTHBEARER", transformed["sasl.mechanism"]);
        Assert.Equal("true", transformed["enable.ssl.certificate.verification"]);
        Assert.Equal("https", transformed["ssl.endpoint.identification.algorithm"]);
        // The input stays as the production configuration.
        Assert.Equal("rehearsal.servicebus.windows.net:9093", baseline.BootstrapServers);
        Assert.Null(baseline.SslCaPem);
    }
}
#pragma warning restore CA1707
