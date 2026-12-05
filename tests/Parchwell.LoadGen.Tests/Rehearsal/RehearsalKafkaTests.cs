using System.Text;
using System.Text.Json;
using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalKafkaTests
{
    private const string Bootstrap = "127.0.0.1:19093";
    private const string Pem = "-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n";

    // T must change only the two keys that point a client at the local broker; any other change would test a
    // configuration production does not run.
    [Fact]
    public void Given_RoleBaseline_When_TransformApplied_Then_OnlyBootstrapAndCaChange()
    {
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, options =>
        {
            options.NamespaceName = "rehearsal";
            options.ClientId = "rehearsal-loadgen";
            options.EnrichmentGroupId = "rehearsal-group";
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        ProducerConfig baseline = provider.GetRequiredService<KafkaConfigurationFactory>().CreateLoadGenProducer().Configuration;
        Dictionary<string, string> before = baseline.ToDictionary(setting => setting.Key, setting => setting.Value, StringComparer.Ordinal);
        Assert.Equal("rehearsal.servicebus.windows.net:9093", before["bootstrap.servers"]);
        Assert.DoesNotContain("ssl.ca.pem", before.Keys);

        ProducerConfig transformed = RehearsalKafka.Apply(baseline, Bootstrap, Pem);
        Dictionary<string, string> after = transformed.ToDictionary(setting => setting.Key, setting => setting.Value, StringComparer.Ordinal);

        Assert.Equal(before.Keys.Append("ssl.ca.pem").Order(StringComparer.Ordinal), after.Keys.Order(StringComparer.Ordinal));
        Assert.Equal(Bootstrap, after["bootstrap.servers"]);
        Assert.Equal(Pem, after["ssl.ca.pem"]);
        foreach (KeyValuePair<string, string> setting in before.Where(setting => setting.Key != "bootstrap.servers"))
            Assert.Equal(setting.Value, after[setting.Key]);
        Assert.Equal("sasl_ssl", after["security.protocol"]);
        Assert.Equal("OAUTHBEARER", after["sasl.mechanism"]);
        // The recorded configuration is a different object, still holding the production values.
        Assert.Equal(before, baseline.ToDictionary(setting => setting.Key, setting => setting.Value, StringComparer.Ordinal));
    }

    // The synthetic token is the unsecured JWT form that the local broker's unsecured validator accepts.
    [Fact]
    public void Given_FixedClock_When_TokenRequested_Then_UnsecuredJwtExpiresInThirtyMinutes()
    {
        var clock = new FixedClock(new DateTimeOffset(2026, 12, 5, 8, 0, 0, TimeSpan.Zero));

        Azure.Core.AccessToken token = new RehearsalTokenProvider(clock).GetToken("https://rehearsal.servicebus.windows.net/.default", CancellationToken.None);

        string[] parts = token.Token.Split('.');
        Assert.Equal(3, parts.Length);
        Assert.Equal(string.Empty, parts[2]);
        Assert.Equal("{\"alg\":\"none\"}", Decode(parts[0]));
        using JsonDocument payload = JsonDocument.Parse(Decode(parts[1]));
        Assert.Equal("rehearsal-workload-client", payload.RootElement.GetProperty("sub").GetString());
        long expected = new DateTimeOffset(2026, 12, 5, 8, 30, 0, TimeSpan.Zero).ToUnixTimeSeconds();
        Assert.Equal(expected, payload.RootElement.GetProperty("exp").GetInt64());
        Assert.Equal(expected, token.ExpiresOn.ToUnixTimeSeconds());
        Assert.DoesNotContain('=', token.Token);
        Assert.DoesNotContain('+', token.Token);
        Assert.DoesNotContain('/', token.Token);
    }

    private static string Decode(string value)
    {
        string padded = value.Replace('-', '+').Replace('_', '/');
        padded = padded.PadRight(padded.Length + ((4 - (padded.Length % 4)) % 4), '=');
        return Encoding.UTF8.GetString(Convert.FromBase64String(padded));
    }

    private sealed class FixedClock(DateTimeOffset now) : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => now;
    }
}
#pragma warning restore CA1707
