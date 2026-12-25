using System.Globalization;
using Microsoft.Extensions.Configuration;

namespace Parchwell.Enrichment.ConsumerProcessing;

internal sealed class ConsumerProcessingOptions
{
    public const string SectionName = "ConsumerProcessing";
    public string RunId { get; set; } = string.Empty;
    public string ScenarioId { get; set; } = string.Empty;
    public string Phase { get; set; } = string.Empty;
    public int RepeatNumber { get; set; }
    public string Role { get; set; } = string.Empty;
    public string JobName { get; set; } = string.Empty;
    public string PodName { get; set; } = string.Empty;
    public string PodUid { get; set; } = string.Empty;
    public string NodeName { get; set; } = string.Empty;
    public string SourceCommit { get; set; } = string.Empty;
    public string NamespaceName { get; set; } = string.Empty;
    public string BlobEndpoint { get; set; } = string.Empty;
    // The K04 smoke's trial settings, all four set or all four absent (plan k04-dns-smoke 3A.3). The K04 scenario plan replaces them with declared configurations.
    public int? BrokerAddressTtlMs { get; set; }
    public int? ConnectionsMaxIdleMs { get; set; }
    public int? PauseCount { get; set; }
    public int? PauseMs { get; set; }
    public string GroupId => $"{RunId}-{Phase.ToLowerInvariant()}-r{RepeatNumber.ToString(CultureInfo.InvariantCulture)}-consumers";
    public string Prefix => $"{RunId}/{Phase}/r{RepeatNumber.ToString(CultureInfo.InvariantCulture)}/consumer/{Uri.EscapeDataString(PodName)}/";

    public void Validate()
    {
        string expectedJob = $"{RunId}-{Phase.ToLowerInvariant()}-r{RepeatNumber.ToString(CultureInfo.InvariantCulture)}-consumer-{Role}";
        // The second subject instance of C07, of C14 C1 and, in C06 C1, of the C14 fencing smoke runs as its own Job, so its Job name ends in "overlap", not in its role (ADR-022 Amendment 2, "Overlap"; plans c14-fencing-smoke 3A.1 and c14-run 3A.4).
        string overlapJob = $"{RunId}-{Phase.ToLowerInvariant()}-r{RepeatNumber.ToString(CultureInfo.InvariantCulture)}-consumer-overlap";
        bool overlapInstance = (ScenarioId == "C07" || (ScenarioId is "C14" or "C06") && Phase == "C1") && Role == "subject" && StringComparer.Ordinal.Equals(JobName, overlapJob);
        if (!DnsLabel(RunId, 29) || ScenarioId is not ("C03" or "C10" or "C01" or "C18" or "C02" or "C07" or "C06" or "C04" or "C14" or "K02" or "K03" or "K04") ||
            !TrialSettingsValid() ||
            Phase is not ("C0" or "C1") || RepeatNumber is < 1 or > 5 || Role is not ("subject" or "witness" or "zombie") ||
            // The zombie exists only in C14 C0 (ADR-022 Amendment 2, "Zombie").
            Role == "zombie" && !(ScenarioId == "C14" && Phase == "C0") ||
            !(overlapInstance || StringComparer.Ordinal.Equals(JobName, expectedJob)) || !DnsLabel(PodName, 63) ||
            !PodName.StartsWith(JobName + "-", StringComparison.Ordinal) || !Guid.TryParseExact(PodUid, "D", out _) ||
            string.IsNullOrEmpty(NodeName) || NodeName.Any(character => char.IsWhiteSpace(character) || char.IsControl(character)) ||
            SourceCommit.Length != 40 || SourceCommit.Any(character => !char.IsAsciiHexDigitLower(character)) ||
            !DnsLabel(NamespaceName, 63) || NamespaceName.Contains("azure", StringComparison.OrdinalIgnoreCase) ||
            !Uri.TryCreate(BlobEndpoint, UriKind.Absolute, out Uri? endpoint) || endpoint.Scheme != Uri.UriSchemeHttps)
            throw new InvalidOperationException("consumer_identity_invalid");
    }

    // Absent on every member but the K04 subject. When present they are one of the smoke's four trials, never another combination (plan k04-dns-smoke 3B.2).
    private bool TrialSettingsValid() => (BrokerAddressTtlMs, ConnectionsMaxIdleMs, PauseCount, PauseMs) is (null, null, null, null) ||
        ScenarioId == "K04" && Role == "subject" &&
        (BrokerAddressTtlMs, ConnectionsMaxIdleMs, PauseCount, PauseMs) is (1000, 0, 0, 0) or (1000, 10000, 5, 20000) or (0, 10000, 5, 20000) or (1000, 0, 1, 300000);

    public void ValidateDeploymentIdentity(IConfiguration configuration)
    {
        Validate();
        if (!StringComparer.Ordinal.Equals(SourceCommit, configuration["PARCHWELL_SOURCE_COMMIT"]) ||
            !StringComparer.Ordinal.Equals(JobName, configuration["PARCHWELL_JOB_NAME"]) ||
            !StringComparer.Ordinal.Equals(PodName, configuration["PARCHWELL_POD_NAME"]) ||
            !StringComparer.Ordinal.Equals(PodUid, configuration["PARCHWELL_POD_UID"]) ||
            !StringComparer.Ordinal.Equals(NodeName, configuration["PARCHWELL_NODE_NAME"]))
            throw new InvalidOperationException("consumer_identity_invalid");
    }

    private static bool DnsLabel(string value, int maximum) => value.Length > 0 && value.Length <= maximum &&
        char.IsAsciiLetterOrDigit(value[0]) && char.IsAsciiLetterOrDigit(value[^1]) &&
        value.All(character => char.IsAsciiDigit(character) || character is >= 'a' and <= 'z' or '-');
}
