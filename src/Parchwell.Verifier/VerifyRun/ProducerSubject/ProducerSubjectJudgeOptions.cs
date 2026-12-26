using System.Collections;
using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.SingleAction;

namespace Parchwell.Verifier.VerifyRun.ProducerSubject;

/// <summary>The settings of one producer-subject judge Job (K03-producer or K03-heap-limit), read from <c>ProducerSubjectJudge__</c> environment variables.</summary>
/// <remarks>
/// Every name is required and most have one accepted value, so a chart that drifts from the contract fails the start
/// instead of changing how evidence is judged. The names are listed in docs/operations/verifier-contract.md,
/// "Producer-subject judgement".
/// </remarks>
internal sealed partial class ProducerSubjectJudgeOptions
{
    internal const string Prefix = "ProducerSubjectJudge__";
    private const int MaxRepeatEvidenceCharacters = 16384;

    /// <summary>The harness name of K03's heap-limit experiment, whose candidate and endings differ from K03-producer's.</summary>
    internal const string HeapLimitScenarioId = "K03-heap-limit";

    // Every other worker's prefix: finding one means the pod was rendered for more than one worker.
    private static readonly string[] OtherPrefixes =
    [
        "LoadGen__", "Verifier__", "SingleAction__", "ProbeV2__", "ProbeV2Judge__", "IdleObservation__", "IdleObservationJudge__",
        "SeedF04__", "B10Abrupt__", "ConsumerProcessing__", "ConsumerStorageCheck__", "ProducerSubject__",
    ];

    private static readonly Dictionary<string, string> FixedValues = new(StringComparer.Ordinal)
    {
        ["ServiceAccount"] = "verifier",
        ["LedgerContainer"] = "ledger",
        ["VerifierContainer"] = "verifier",
        ["Limits__ProcessLifetimeSeconds"] = "660",
        ["Limits__BlobIoSeconds"] = "30",
        ["Limits__CleanupSeconds"] = "10",
        ["Limits__MaxJournalBytes"] = "67108864",
        ["Limits__MaxRecordBytes"] = "262144",
        ["Limits__MaxControlBytes"] = "65536",
        ["Limits__MaxCandidateBytes"] = "16777216",
        ["ScenarioLoadOptions__MaxDocumentCharacters"] = "1048576",
        ["ScenarioLoadOptions__MaxNestingDepth"] = "32",
        ["ScenarioLoadOptions__MaxScalarCharacters"] = "65536",
        ["ScenarioLoadOptions__MaxParserEvents"] = "100000",
    };

    private static readonly string[] OtherNames =
    [
        "ScenarioId", "RunId", "Phase", "ConfigurationId", "SourceCommit", "JobName", "PodName", "PodUid", "NamespaceName", "WorkloadIdentityClientId",
        "ScenarioRoot", "BlobServiceUri", "LoadGenImage", "VerifierImage", "RepeatEvidence",
    ];

    private static readonly JsonSerializerOptions EvidenceJson = new(SingleActionWire.JsonOptions) { AllowDuplicateProperties = false };

    private readonly Dictionary<string, string> values;

    private ProducerSubjectJudgeOptions(Dictionary<string, string> values, ProducerSubjectPodEvidence[] repeats)
    {
        this.values = values;
        Repeats = repeats;
        Limits = new(Number("Limits__ProcessLifetimeSeconds"), Number("Limits__BlobIoSeconds"), Number("Limits__CleanupSeconds"),
            Number("Limits__MaxJournalBytes"), Number("Limits__MaxRecordBytes"), Number("Limits__MaxControlBytes"), Number("Limits__MaxCandidateBytes"));
    }

    internal string RunId => values["RunId"];
    internal string ScenarioId => values["ScenarioId"];
    internal string Phase => values["Phase"];
    internal string ConfigurationId => values["ConfigurationId"];
    internal string SourceCommit => values["SourceCommit"];
    internal string JobName => values["JobName"];
    internal string PodName => values["PodName"];
    internal string PodUid => values["PodUid"];
    internal string NamespaceName => values["NamespaceName"];
    internal string ScenarioRoot => values["ScenarioRoot"];
    internal string BlobServiceUri => values["BlobServiceUri"];
    internal string LedgerContainer => values["LedgerContainer"];
    internal string VerifierContainer => values["VerifierContainer"];

    /// <summary>The workflow's evidence for repeats 1 to 5, in order.</summary>
    internal ProducerSubjectPodEvidence[] Repeats { get; }
    internal ProducerSubjectJudgeLimits Limits { get; }

    internal Dictionary<string, string> ImageDigests() => new(StringComparer.Ordinal)
    {
        ["loadgen"] = Digest(values["LoadGenImage"]),
        ["verifier"] = Digest(values["VerifierImage"]),
    };

    internal void CopyTo(ScenarioLoadOptions target)
    {
        target.MaxDocumentCharacters = Number("ScenarioLoadOptions__MaxDocumentCharacters");
        target.MaxNestingDepth = Number("ScenarioLoadOptions__MaxNestingDepth");
        target.MaxScalarCharacters = Number("ScenarioLoadOptions__MaxScalarCharacters");
        target.MaxParserEvents = Number("ScenarioLoadOptions__MaxParserEvents");
    }

    /// <summary>Reads and checks the settings.</summary>
    /// <exception cref="InvalidOperationException">
    /// <c>producer_subject_judge_options:&lt;name&gt;</c>, naming the first setting that is missing, unknown or outside
    /// its accepted values. The value itself is never in the message.
    /// </exception>
    internal static ProducerSubjectJudgeOptions Read(IDictionary environment)
    {
        var all = environment.Cast<DictionaryEntry>().ToDictionary(entry => (string)entry.Key, entry => (string?)entry.Value ?? "", StringComparer.Ordinal);
        var values = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach ((string key, string value) in all.OrderBy(pair => pair.Key, StringComparer.Ordinal))
        {
            if (OtherPrefixes.Any(prefix => key.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))) throw Invalid(key);
            if (!key.StartsWith(Prefix, StringComparison.OrdinalIgnoreCase)) continue;
            string name = key[Prefix.Length..];
            if (!key.StartsWith(Prefix, StringComparison.Ordinal) || !FixedValues.ContainsKey(name) && !OtherNames.Contains(name)) throw Invalid(name);
            values.Add(name, value);
        }

        foreach (string name in FixedValues.Keys.Concat(OtherNames))
            if (!values.TryGetValue(name, out string? value) || string.IsNullOrWhiteSpace(value) || value.Any(char.IsControl)) throw Invalid(name);
        foreach ((string name, string expected) in FixedValues)
            if (values[name] != expected) throw Invalid(name);

        void Require(string name, Func<string, bool> accepts) { if (!accepts(values[name])) throw Invalid(name); }
        // The two scenarios this judge knows. The ID chooses the scenario file and the ending table.
        Require("ScenarioId", value => value is "K03-producer" or HeapLimitScenarioId);
        Require("RunId", PhaseIdentity.IsRunId);
        Require("Phase", value => value is "C0" or "C1");
        Require("ConfigurationId", value => value == values["Phase"]);
        Require("SourceCommit", value => CommitPattern().IsMatch(value));
        Require("JobName", value => value == PhaseIdentity.JudgeJobName(values["RunId"], values["Phase"]));
        Require("PodName", value => DnsPattern().IsMatch(value) && value.StartsWith(values["JobName"] + "-", StringComparison.Ordinal));
        Require("NamespaceName", value => DnsPattern().IsMatch(value) && !value.Contains("azure", StringComparison.Ordinal));
        Require("WorkloadIdentityClientId", value => Guid.TryParse(value, out _));
        Require("ScenarioRoot", Path.IsPathFullyQualified);
        Require("BlobServiceUri", value => Uri.TryCreate(value, UriKind.Absolute, out Uri? uri) && uri.Scheme == "https" &&
            uri.AbsolutePath == "/" && uri.UserInfo.Length == 0 && uri.Query.Length == 0 && uri.Fragment.Length == 0);
        Require("LoadGenImage", value => ImagePattern().IsMatch(value));
        Require("VerifierImage", value => ImagePattern().IsMatch(value));
        ProducerSubjectPodEvidence[] repeats = ReadRepeats(values["RepeatEvidence"]) ?? throw Invalid("RepeatEvidence");

        // The workload identity webhook sets these. A judge with another identity could read or write another store.
        if (all.GetValueOrDefault("AZURE_CLIENT_ID") != values["WorkloadIdentityClientId"]) throw Invalid("AZURE_CLIENT_ID");
        if (!Guid.TryParse(all.GetValueOrDefault("AZURE_TENANT_ID"), out _)) throw Invalid("AZURE_TENANT_ID");
        if (!Path.IsPathFullyQualified(all.GetValueOrDefault("AZURE_FEDERATED_TOKEN_FILE", ""))) throw Invalid("AZURE_FEDERATED_TOKEN_FILE");
        foreach ((string name, string expected) in new[] { ("SOURCE_COMMIT", "SourceCommit"), ("JOB_NAME", "JobName"), ("POD_NAME", "PodName"), ("POD_UID", "PodUid") })
            if (all.TryGetValue("PARCHWELL_" + name, out string? actual) && actual != values[expected]) throw Invalid("PARCHWELL_" + name);
        return new(values, repeats);
    }

    private static ProducerSubjectPodEvidence[]? ReadRepeats(string text)
    {
        if (text.Length > MaxRepeatEvidenceCharacters) return null;
        try
        {
            // The type does not rule out a null element, so IsRepeat does.
            ProducerSubjectPodEvidence[]? repeats = JsonSerializer.Deserialize<ProducerSubjectPodEvidence[]>(text, EvidenceJson);
            return repeats is { Length: 5 } && repeats.Select((repeat, index) => IsRepeat(repeat, index + 1)).All(valid => valid) ? repeats : null;
        }
        catch (JsonException) { return null; }
    }

    // The pod name becomes a blob name segment, so it must not hold a separator.
    private static bool IsRepeat(ProducerSubjectPodEvidence? evidence, int repeat) =>
        evidence is not null && evidence.Repeat == repeat && (evidence.PodName is null || DnsPattern().IsMatch(evidence.PodName)) &&
        new[] { evidence.PodUid, evidence.PodReason, evidence.ProducerReason, evidence.PublisherReason }.All(value => value is null || !string.IsNullOrWhiteSpace(value));

    private int Number(string name) => int.Parse(values[name], NumberStyles.None, CultureInfo.InvariantCulture);
    private static string Digest(string image) => image[(image.LastIndexOf('@') + 1)..];
    private static InvalidOperationException Invalid(string name) => new("producer_subject_judge_options:" + name);

    [GeneratedRegex(@"\A[a-f0-9]{40}\z", RegexOptions.CultureInvariant)]
    private static partial Regex CommitPattern();
    [GeneratedRegex(@"\A[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\z", RegexOptions.CultureInvariant)]
    private static partial Regex DnsPattern();
    [GeneratedRegex(@"\A[a-z0-9.-]+(?::[0-9]+)?/[a-z0-9._/-]+@sha256:[0-9a-f]{64}\z", RegexOptions.CultureInvariant)]
    private static partial Regex ImagePattern();
}

/// <summary>The judge's fixed time and size limits.</summary>
/// <param name="MaxJournalBytes">The producer's own journal limit, so a longer file was not written by it.</param>
/// <param name="MaxRecordBytes">The producer's own limit for one record, newline included.</param>
/// <param name="MaxControlBytes">The limit for a manifest, for a receipt read and for the receipt this judge writes.</param>
internal sealed record ProducerSubjectJudgeLimits(int ProcessLifetimeSeconds, int BlobIoSeconds, int CleanupSeconds, int MaxJournalBytes,
    int MaxRecordBytes, int MaxControlBytes, int MaxCandidateBytes);
