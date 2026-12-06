using Confluent.Kafka;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>
/// The rehearsal transform T: returns a copy of a librdkafka configuration that points at the local broker B and trusts the
/// rehearsal certificate P, and changes nothing else (plan for issue 736, section 5.1).
/// </summary>
/// <remarks>
/// Apply T only where a client object is built. A recorded setting, a registration or a compared value must keep the
/// production bootstrap value, so that the verifier judges the same settings as in production.
/// </remarks>
internal static class RehearsalTransform
{
    internal const string BootstrapServersKey = "bootstrap.servers";
    internal const string SslCaPemKey = "ssl.ca.pem";

    /// <summary>Copies the settings and replaces bootstrap.servers with <paramref name="bootstrap"/> and ssl.ca.pem with <paramref name="caPem"/>.</summary>
    internal static Dictionary<string, string> Apply(IEnumerable<KeyValuePair<string, string>> baseline, string bootstrap, string caPem)
    {
        ArgumentNullException.ThrowIfNull(baseline);
        ArgumentException.ThrowIfNullOrWhiteSpace(bootstrap);
        ArgumentException.ThrowIfNullOrWhiteSpace(caPem);
        var copy = new Dictionary<string, string>(baseline, StringComparer.Ordinal)
        {
            [BootstrapServersKey] = bootstrap,
            [SslCaPemKey] = caPem
        };
        return copy;
    }

    /// <summary>Applies T to a consumer configuration and returns a new configuration object.</summary>
    internal static ConsumerConfig Apply(ConsumerConfig baseline, string bootstrap, string caPem)
    {
        ArgumentNullException.ThrowIfNull(baseline);
        return new ConsumerConfig(Apply(baseline.ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal), bootstrap, caPem));
    }
}
