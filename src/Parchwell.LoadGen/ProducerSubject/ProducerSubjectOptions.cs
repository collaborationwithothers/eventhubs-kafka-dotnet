using System.Globalization;
using System.Text.RegularExpressions;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>
/// The settings of one producer subject pod, read from <c>ProducerSubject__</c> environment variables.
/// </summary>
/// <remarks>
/// The producer subject is the producer whose memory K03 studies while its delivery is stalled; it runs beside a
/// publisher container that keeps its journal (docs/adr/ADR-024.md). Both containers take these settings and differ
/// only in <c>Role</c> and <c>ProcessLifetimeSeconds</c>. The settings and their accepted values are listed in
/// docs/operations/k03-producer-subject.md.
/// </remarks>
internal sealed partial class ProducerSubjectOptions
{
    internal const string Prefix = "ProducerSubject__";
    internal const string ProducerRole = "producer";
    internal const string PublisherRole = "publisher";
    private const string ProducerScenario = "K03-producer";
    private const string HeapLimitScenario = "K03-heap-limit";

    // Required for the heap-limit scenario and refused for the other, so neither runs with half of each.
    private static readonly string[] HeapLimitNames = ["QueueLimitKbytes", "PayloadMode"];

    // Every other worker's prefix: finding one means the pod was rendered for more than one worker.
    private static readonly string[] OtherPrefixes =
    [
        "LoadGen__", "Verifier__", "SingleAction__", "ProbeV2__", "ProbeV2Judge__", "IdleObservation__",
        "IdleObservationJudge__", "SeedF04__", "B10Abrupt__", "ConsumerProcessing__", "ConsumerStorageCheck__",
    ];

    private static readonly string[] IdentityNames =
        ["RunId", "Phase", "ConfigurationId", "RepeatNumber", "JobName", "PodName", "PodUid", "SourceCommit", "NamespaceName"];

    private static readonly Dictionary<string, string> FixedValues = new(StringComparer.Ordinal)
    {
        ["Topic"] = "k03-producer",
        ["BlobContainer"] = "ledger",
        ["PayloadBytes"] = "65536",
        ["RatePerSecond"] = "200",
        ["WindowSeconds"] = "120",
        ["WarmupCapSeconds"] = "45",
        ["WindowDelaySeconds"] = "150",
        ["MemoryIntervalMs"] = "1000",
        ["PartitionCount"] = "32",
        ["MaxJournalBytes"] = "67108864",
        ["MaxRecordBytes"] = "262144",
    };

    private readonly Dictionary<string, string> values;

    private ProducerSubjectOptions(Dictionary<string, string> values) => this.values = values;

    internal string Role => values["Role"];
    internal string RunId => values["RunId"];
    internal string ScenarioId => values["ScenarioId"];
    internal string ConfigurationId => values["ConfigurationId"];
    internal string Phase => values["Phase"];
    internal int Repeat => Number("RepeatNumber");
    /// <summary>The client's queue limit for the heap-limit scenario, or null to keep the baseline's.</summary>
    internal int? QueueLimitKbytes => values.ContainsKey("QueueLimitKbytes") ? Number("QueueLimitKbytes") : null;
    /// <summary>Whether each message gets an array of its own, which gives the garbage collector real work.</summary>
    internal bool NewPayloadPerMessage => values.ContainsKey("PayloadMode");
    internal string JobName => values["JobName"];
    internal string PodName => values["PodName"];
    internal string PodUid => values["PodUid"];
    internal string SourceCommit => values["SourceCommit"];
    internal string NamespaceName => values["NamespaceName"];
    internal string Topic => values["Topic"];
    internal string BlobEndpoint => values["BlobEndpoint"];
    internal string BlobContainer => values["BlobContainer"];
    internal string StallMode => values["StallMode"];
    internal bool StartsAfterWarmup => StallMode == "after_warmup";
    internal int MemoryLimitMib => Number("MemoryLimitMib");
    internal int PayloadBytes => Number("PayloadBytes");
    internal int RatePerSecond => Number("RatePerSecond");
    internal int WindowSeconds => Number("WindowSeconds");
    internal int WarmupCapSeconds => Number("WarmupCapSeconds");
    internal int WindowDelaySeconds => Number("WindowDelaySeconds");
    internal int MemoryIntervalMs => Number("MemoryIntervalMs");
    internal int PartitionCount => Number("PartitionCount");
    internal int MaxJournalBytes => Number("MaxJournalBytes");
    internal int MaxRecordBytes => Number("MaxRecordBytes");
    internal int ProcessLifetimeSeconds => Number("ProcessLifetimeSeconds");

    /// <summary>The blob name prefix that holds everything this pod publishes.</summary>
    internal string BlobPrefix => string.Create(CultureInfo.InvariantCulture, $"{RunId}/{Phase}/r{Repeat}/producer-subject/{PodName}/");

    private int Number(string name) => int.Parse(values[name], NumberStyles.None, CultureInfo.InvariantCulture);

    /// <summary>Reads and checks the settings. A null role accepts either role, for the configuration check mode.</summary>
    /// <exception cref="InvalidOperationException">
    /// <c>k03_producer_subject_configuration_invalid:&lt;name&gt;</c>, naming the first setting that is missing, unknown
    /// or outside its accepted values.
    /// </exception>
    internal static ProducerSubjectOptions Read(IEnumerable<KeyValuePair<string, string>> environment, string? role)
    {
        ArgumentNullException.ThrowIfNull(environment);
        var values = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach ((string key, string value) in environment.OrderBy(pair => pair.Key, StringComparer.Ordinal))
        {
            if (OtherPrefixes.Any(prefix => key.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))) throw Invalid(key);
            if (!key.StartsWith(Prefix, StringComparison.OrdinalIgnoreCase)) continue;
            string name = key[Prefix.Length..];
            bool known = key.StartsWith(Prefix, StringComparison.Ordinal) && (FixedValues.ContainsKey(name) || IdentityNames.Contains(name, StringComparer.Ordinal) ||
                name is "Role" or "ScenarioId" or "BlobEndpoint" or "StallMode" or "MemoryLimitMib" or "ProcessLifetimeSeconds" ||
                HeapLimitNames.Contains(name, StringComparer.Ordinal));
            if (!known || !values.TryAdd(name, value)) throw Invalid(name);
        }

        foreach (string name in FixedValues.Keys.Concat(IdentityNames).Concat(["Role", "ScenarioId", "BlobEndpoint", "StallMode", "MemoryLimitMib", "ProcessLifetimeSeconds"]))
            if (!values.TryGetValue(name, out string? value) || string.IsNullOrWhiteSpace(value) || value.Any(char.IsControl)) throw Invalid(name);

        foreach ((string name, string expected) in FixedValues)
            if (values[name] != expected) throw Invalid(name);

        Require(values, "Role", value => value is ProducerRole or PublisherRole && (role is null || value == role));
        Require(values, "ScenarioId", value => value is ProducerScenario or HeapLimitScenario);
        bool heapLimit = values["ScenarioId"] == HeapLimitScenario;
        foreach (string name in HeapLimitNames)
            if (values.ContainsKey(name) != heapLimit) throw Invalid(name);
        if (heapLimit)
        {
            Require(values, "QueueLimitKbytes", value =>
                int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out int kbytes) && kbytes is >= 65536 and <= 1048576);
            Require(values, "PayloadMode", value => value == "new_per_message");
        }

        Require(values, "ProcessLifetimeSeconds", value => value == (values["Role"] == ProducerRole ? "600" : "840"));
        Require(values, "StallMode", value => value is "after_warmup" or "from_start");
        Require(values, "MemoryLimitMib", IsPositiveInteger);
        Require(values, "RepeatNumber", IsPositiveInteger);
        Require(values, "RunId", value => RunPattern().IsMatch(value));
        Require(values, "Phase", value => value is "C0" or "C1");
        Require(values, "ConfigurationId", value => value == values["Phase"]);
        Require(values, "SourceCommit", value => CommitPattern().IsMatch(value));
        // These become blob name segments or a DNS name, so none may hold a separator.
        foreach (string name in new[] { "JobName", "PodName", "NamespaceName" })
            Require(values, name, value => DnsPattern().IsMatch(value));
        Require(values, "BlobEndpoint", value => Uri.TryCreate(value, UriKind.Absolute, out Uri? endpoint) && endpoint.Scheme == "https" &&
            endpoint.AbsolutePath == "/" && endpoint.UserInfo.Length == 0 && endpoint.Query.Length == 0 && endpoint.Fragment.Length == 0);
        return new ProducerSubjectOptions(values);
    }

    private static bool IsPositiveInteger(string value) =>
        int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out int number) && number > 0;

    private static void Require(Dictionary<string, string> values, string name, Func<string, bool> accept)
    {
        if (!accept(values[name])) throw Invalid(name);
    }

    private static InvalidOperationException Invalid(string name) => new("k03_producer_subject_configuration_invalid:" + name);

    [GeneratedRegex(@"\A[a-z0-9](?:[a-z0-9-]{0,27}[a-z0-9])?\z", RegexOptions.CultureInvariant)]
    private static partial Regex RunPattern();
    [GeneratedRegex(@"\A[a-f0-9]{40}\z", RegexOptions.CultureInvariant)]
    private static partial Regex CommitPattern();
    [GeneratedRegex(@"\A[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\z", RegexOptions.CultureInvariant)]
    private static partial Regex DnsPattern();
}
