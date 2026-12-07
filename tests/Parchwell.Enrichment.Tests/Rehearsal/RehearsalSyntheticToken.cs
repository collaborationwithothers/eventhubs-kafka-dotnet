using System.Text;
using System.Text.Json;
using Azure.Core;
using Parchwell.Kafka.Authentication;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// The rehearsal's token provider: an unsecured JWT that the rehearsal broker's unsecured validator accepts, so the
/// production OAuth factory, refresh handler and token install run unchanged and only token acquisition is replaced.
/// </summary>
/// <remarks>
/// The form is that of tests/Parchwell.Verifier.Tests/Component/VerifierOAuthComponentTests.cs: header {"alg":"none"}, payload
/// with sub and exp (Unix seconds), each base64url without padding, joined as header.payload. with an empty signature.
/// </remarks>
internal sealed class RehearsalSyntheticToken(TimeProvider clock) : IKafkaTokenProvider
{
    internal const string Subject = "rehearsal-workload-client";
    internal static readonly TimeSpan Lifetime = TimeSpan.FromMinutes(30);

    public RehearsalSyntheticToken() : this(TimeProvider.System) { }

    public AccessToken GetToken(string scope, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        DateTimeOffset expiry = clock.GetUtcNow().Add(Lifetime);
        string header = Encode("{\"alg\":\"none\"}");
        string payload = Encode(JsonSerializer.Serialize(new { sub = Subject, exp = expiry.ToUnixTimeSeconds() }));
        return new AccessToken($"{header}.{payload}.", expiry);
    }

    private static string Encode(string value) => Convert.ToBase64String(Encoding.UTF8.GetBytes(value)).TrimEnd('=').Replace('+', '-').Replace('/', '_');
}
