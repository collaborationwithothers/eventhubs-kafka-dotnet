using Confluent.Kafka;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// The rehearsal transform T: a copy of a librdkafka configuration that points at the local broker and trusts the
/// rehearsal certificate authority, and differs from the original in nothing else.
/// </summary>
/// <remarks>
/// Apply it only where a Kafka client object is built. A recorded setting, a registration or a compared value must keep the
/// production value (plan section 2 and 5.1 of issue 736), so this function never changes its input.
/// </remarks>
internal static class RehearsalTransform
{
    internal const string BootstrapServers = "bootstrap.servers";
    internal const string SslCaPem = "ssl.ca.pem";

    /// <summary>Returns a copy of the settings with bootstrap.servers set to the local address and ssl.ca.pem to the certificate PEM.</summary>
    internal static Dictionary<string, string> Apply(IEnumerable<KeyValuePair<string, string>> settings, string bootstrap, string caPem)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentException.ThrowIfNullOrEmpty(bootstrap);
        ArgumentException.ThrowIfNullOrEmpty(caPem);
        var copy = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (KeyValuePair<string, string> setting in settings) copy[setting.Key] = setting.Value;
        copy[BootstrapServers] = bootstrap;
        copy[SslCaPem] = caPem;
        return copy;
    }

    /// <summary>The same transform for a consumer configuration.</summary>
    internal static ConsumerConfig Apply(ConsumerConfig configuration, string bootstrap, string caPem) =>
        new(Apply((IEnumerable<KeyValuePair<string, string>>)configuration, bootstrap, caPem));
}
