using System.Text;
using System.Text.Json;
using Azure.Core;
using Confluent.Kafka;
using Parchwell.Kafka.Authentication;

namespace Parchwell.LoadGen.Tests.Rehearsal;

/// <summary>
/// The variables that tell a rehearsal host where its local broker, certificate and file store are.
/// </summary>
/// <remarks>
/// A rehearsal host is a test class that starts the production load generator as a local process, so a
/// scenario's design can be run against a local SASL_SSL broker before an Azure dispatch. Its only
/// replacements are the transform and token of <see cref="RehearsalKafka"/> and the file store of
/// <see cref="RehearsalFileStore"/>. The rehearsal never reaches Azure and its result is never evidence
/// (issue 736 plan, section 5.3).
/// </remarks>
internal static class RehearsalEnvironment
{
    internal const string HostVariable = "PARCHWELL_REHEARSAL_HOST";
    internal const string BootstrapVariable = "PARCHWELL_REHEARSAL_BOOTSTRAP";
    internal const string CaVariable = "PARCHWELL_REHEARSAL_CA";
    internal const string StoreVariable = "PARCHWELL_REHEARSAL_STORE";
    internal const string ArgumentsVariable = "PARCHWELL_REHEARSAL_ARGS";

    // The producer subject's two roles also need these: the directory in place of /work/producer-subject, the
    // directory in place of /sys/fs/cgroup, and, for the publisher, a file holding the producer's process ID.
    internal const string OutputRootVariable = "PARCHWELL_REHEARSAL_OUTPUT_ROOT";
    internal const string CgroupVariable = "PARCHWELL_REHEARSAL_CGROUP";
    internal const string ProducerPidFileVariable = "PARCHWELL_REHEARSAL_PRODUCER_PID_FILE";

    /// <summary>Gets whether the host is asked to start the role. Any other value makes the host test return at once.</summary>
    internal static bool IsHostEnabled => string.Equals(Environment.GetEnvironmentVariable(HostVariable), "1", StringComparison.Ordinal);

    internal static string Required(string name)
    {
        string? value = Environment.GetEnvironmentVariable(name);
        return string.IsNullOrWhiteSpace(value) ? throw new InvalidOperationException("rehearsal_variable_missing:" + name) : value;
    }

    /// <summary>Reads the rendered container's args, a JSON array of strings; an unset variable means no args.</summary>
    internal static string[] ReadArguments()
    {
        string? raw = Environment.GetEnvironmentVariable(ArgumentsVariable);
        if (string.IsNullOrWhiteSpace(raw)) return [];
        string?[]? parsed;
        try { parsed = JsonSerializer.Deserialize<string?[]>(raw); }
        catch (JsonException) { throw new InvalidOperationException("rehearsal_arguments_must_be_json_string_array"); }
        if (parsed is null || parsed.Any(value => value is null))
            throw new InvalidOperationException("rehearsal_arguments_must_be_json_string_array");
        return parsed.Select(value => value!).ToArray();
    }

    /// <summary>
    /// Sets the synthetic workload identity inputs, so the production validators run unchanged. Nothing reads the
    /// empty token file, because the token provider is replaced (plan section 5.3, item 5).
    /// </summary>
    internal static void ApplySyntheticWorkloadIdentity(string storeRoot)
    {
        Directory.CreateDirectory(storeRoot);
        string tokenFile = Path.Combine(storeRoot, "rehearsal-token-file");
        using (File.Open(tokenFile, FileMode.OpenOrCreate, FileAccess.Write, FileShare.ReadWrite)) { }
        Environment.SetEnvironmentVariable("AZURE_TENANT_ID", "rehearsal-tenant");
        Environment.SetEnvironmentVariable("AZURE_CLIENT_ID", RehearsalKafka.WorkloadClientId);
        Environment.SetEnvironmentVariable("AZURE_FEDERATED_TOKEN_FILE", tokenFile);
    }
}

/// <summary>Ends the host process with the exit code its role returned.</summary>
internal static class RehearsalProcess
{
    /// <summary>Runs the role and ends the process with its exit code, as the production entry point does.</summary>
    internal static async Task RunAndExitAsync(Func<Task<int>> role)
    {
        ArgumentNullException.ThrowIfNull(role);
        int code;
        try { code = await role().ConfigureAwait(false); }
        catch (Exception exception)
        {
            await Console.Error.WriteLineAsync("rehearsal_host_role_failed:" + exception.GetType().Name + ":" + exception.Message).ConfigureAwait(false);
            code = 1;
        }
        await Console.Out.FlushAsync().ConfigureAwait(false);
        await Console.Error.FlushAsync().ConfigureAwait(false);
        Environment.Exit(code);
    }
}

/// <summary>The transform T and the synthetic token of plan section 5.1.</summary>
internal static class RehearsalKafka
{
    internal const string WorkloadClientId = "rehearsal-workload-client";

    /// <summary>
    /// Returns a copy of the configuration with <c>bootstrap.servers</c> and <c>ssl.ca.pem</c> replaced and every
    /// other key unchanged. Apply it only where a client object is built, never to a recorded or compared setting.
    /// </summary>
    internal static Dictionary<string, string> Apply(IEnumerable<KeyValuePair<string, string>> configuration,
        string bootstrapServers, string caPem)
    {
        ArgumentNullException.ThrowIfNull(configuration);
        ArgumentException.ThrowIfNullOrWhiteSpace(bootstrapServers);
        ArgumentException.ThrowIfNullOrWhiteSpace(caPem);
        var copy = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (KeyValuePair<string, string> setting in configuration) copy[setting.Key] = setting.Value;
        copy["bootstrap.servers"] = bootstrapServers;
        copy["ssl.ca.pem"] = caPem;
        return copy;
    }

    /// <summary>The producer form of T: the same copy, as a new producer configuration.</summary>
    internal static ProducerConfig Apply(ProducerConfig configuration, string bootstrapServers, string caPem) =>
        new(Apply((IEnumerable<KeyValuePair<string, string>>)configuration, bootstrapServers, caPem));
}

/// <summary>
/// Returns an unsecured token that the local broker's unsecured validator accepts: header <c>{"alg":"none"}</c>,
/// payload <c>sub</c> and <c>exp</c>, each base64url without padding, joined as <c>header.payload.</c>.
/// </summary>
/// <remarks>The form is the one of tests/Parchwell.Verifier.Tests/Component/VerifierOAuthComponentTests.cs (SyntheticTokenProvider).</remarks>
internal sealed class RehearsalTokenProvider(TimeProvider clock) : IKafkaTokenProvider
{
    public AccessToken GetToken(string scope, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        DateTimeOffset expiry = clock.GetUtcNow().AddMinutes(30);
        string header = Encode("{\"alg\":\"none\"}");
        string payload = Encode(JsonSerializer.Serialize(new { sub = RehearsalKafka.WorkloadClientId, exp = expiry.ToUnixTimeSeconds() }));
        return new AccessToken($"{header}.{payload}.", expiry);
    }

    private static string Encode(string value) =>
        Convert.ToBase64String(Encoding.UTF8.GetBytes(value)).TrimEnd('=').Replace('+', '-').Replace('/', '_');
}
