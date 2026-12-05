using System.Text;
using System.Text.Json;
using Azure.Core;
using Parchwell.Kafka.Authentication;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>
/// Supplies the unsecured JWT that the local rehearsal broker accepts, in place of a workload identity token
/// (plan for issue 736, section 5.1). The production OAuth factory, refresh handler and token install run unchanged.
/// </summary>
/// <remarks>
/// The token has the header {"alg":"none"}, the payload {"sub":"rehearsal-workload-client","exp":N} and an empty signature,
/// the form of VerifierOAuthComponentTests. It is accepted only by the broker's unsecured validator and is never evidence.
/// </remarks>
internal sealed class RehearsalTokenProvider(TimeProvider clock) : IKafkaTokenProvider
{
    internal static readonly TimeSpan Lifetime = TimeSpan.FromMinutes(30);

    public AccessToken GetToken(string scope, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        DateTimeOffset expiry = clock.GetUtcNow().Add(Lifetime);
        string header = Encode("{\"alg\":\"none\"}");
        string payload = Encode(JsonSerializer.Serialize(new { sub = "rehearsal-workload-client", exp = expiry.ToUnixTimeSeconds() }));
        return new AccessToken($"{header}.{payload}.", expiry);
    }

    private static string Encode(string value) =>
        Convert.ToBase64String(Encoding.UTF8.GetBytes(value)).TrimEnd('=').Replace('+', '-').Replace('/', '_');
}
