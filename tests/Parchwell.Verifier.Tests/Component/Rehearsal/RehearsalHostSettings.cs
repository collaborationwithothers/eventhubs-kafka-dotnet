using System.Text.Json;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>
/// The inputs of a rehearsal host, read from environment variables (plan for issue 736, section 5.3). A rehearsal host runs a
/// production worker as a local process against a local broker; these values say where the broker, its certificate and the
/// file store are.
/// </summary>
internal sealed record RehearsalHostSettings(string Bootstrap, string CaPem, string StoreRoot, string[] Arguments)
{
    internal const string HostVariable = "PARCHWELL_REHEARSAL_HOST";
    internal const string BootstrapVariable = "PARCHWELL_REHEARSAL_BOOTSTRAP";
    internal const string CaVariable = "PARCHWELL_REHEARSAL_CA";
    internal const string StoreVariable = "PARCHWELL_REHEARSAL_STORE";
    internal const string ArgumentsVariable = "PARCHWELL_REHEARSAL_ARGS";
    internal const string TenantId = "rehearsal-tenant";
    internal const string ClientId = "rehearsal-workload-client";
    internal const string TokenFileName = "rehearsal-token-file";

    /// <summary>Returns true when the process was started as a rehearsal host; every other run of the host test returns at once.</summary>
    internal static bool IsRequested() => Environment.GetEnvironmentVariable(HostVariable) == "1";

    /// <summary>Reads and checks the settings. Throws <see cref="InvalidOperationException"/> with the name of the first bad variable.</summary>
    internal static RehearsalHostSettings Read()
    {
        string bootstrap = Required(BootstrapVariable);
        int colon = bootstrap.LastIndexOf(':');
        if (colon <= 0 || !int.TryParse(bootstrap[(colon + 1)..], out int port) || port is < 1 or > 65535)
            throw new InvalidOperationException($"rehearsal_setting_invalid:{BootstrapVariable}");
        string caPath = Required(CaVariable);
        string caPem;
        try { caPem = File.ReadAllText(caPath); }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
        {
            throw new InvalidOperationException($"rehearsal_setting_invalid:{CaVariable}", exception);
        }
        if (string.IsNullOrWhiteSpace(caPem)) throw new InvalidOperationException($"rehearsal_setting_invalid:{CaVariable}");
        string store = Path.GetFullPath(Required(StoreVariable));
        string[] arguments;
        try { arguments = JsonSerializer.Deserialize<string[]>(Required(ArgumentsVariable)) ?? throw new JsonException("null"); }
        catch (JsonException exception) { throw new InvalidOperationException($"rehearsal_setting_invalid:{ArgumentsVariable}", exception); }
        return new RehearsalHostSettings(bootstrap, caPem, store, arguments);
    }

    /// <summary>
    /// Sets the workload identity inputs to synthetic strings and creates the empty token file, so the production validators run
    /// unchanged. No worker reads the file, because the rehearsal replaces the token provider.
    /// </summary>
    internal void PrepareSyntheticIdentity()
    {
        Directory.CreateDirectory(StoreRoot);
        string tokenFile = Path.Combine(StoreRoot, TokenFileName);
        if (!File.Exists(tokenFile)) File.WriteAllBytes(tokenFile, []);
        Environment.SetEnvironmentVariable("AZURE_TENANT_ID", TenantId);
        Environment.SetEnvironmentVariable("AZURE_CLIENT_ID", ClientId);
        Environment.SetEnvironmentVariable("AZURE_FEDERATED_TOKEN_FILE", tokenFile);
    }

    private static string Required(string name)
    {
        string? value = Environment.GetEnvironmentVariable(name);
        if (string.IsNullOrWhiteSpace(value)) throw new InvalidOperationException($"rehearsal_setting_missing:{name}");
        return value;
    }
}
