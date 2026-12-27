using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Parchwell.Verifier.VerifyRun.ProducerSubject;

/// <summary>Decides whether each producer-subject repeat (K03-producer or K03-heap-limit) is valid evidence and which ending it reached.</summary>
/// <remarks>
/// An ending says what stopped the producer while its delivery was stalled: its own full queue, the kernel or a managed
/// out-of-memory error. The rules are ADR-024's "Endings", "Invalid repeat" and "Configuration fidelity"
/// (docs/adr/ADR-024.md). The reasons and their order are in docs/operations/verifier-contract.md, "Producer-subject
/// judgement". The input formats are in docs/operations/k03-producer-subject.md.
/// </remarks>
internal static class ProducerSubjectJudgement
{
    internal const string Mode = "producer-subject-judge";
    internal const string CompleteValid = "complete_valid", Invalid = "invalid", Incomplete = "incomplete";
    private const long WarmupIndex = -1;
    private const string NoError = "NoError", QueueFull = "Local_QueueFull", OomKilled = "OOMKilled";
    private const int ManagedOutOfMemoryExitCode = 70;

    // These tables are properties and a method, not static fields. Stryker ran every verifier test for each mutant of a
    // static field in a local check of this file (2026-12-24), and only the covering tests once they were properties.
    private static UTF8Encoding StrictUtf8 => new(false, true);
    private static string[] UpSources => ["learned", "configured", "logical"];
    private static string[] IdentityKeys =>
        ["schema_version", "run_id", "scenario_id", "configuration_id", "phase", "repeat", "job_name", "pod_name", "pod_uid", "source_commit"];
    private static string[] ManifestKeys =>
        [.. IdentityKeys, "producer_process", "journal_status", "journal_bytes", "journal_sha256", "oom_kill_before", "oom_kill_after"];
    private static string[] CompletionKeys => [.. IdentityKeys, "manifest_sha256"];
    private static string[] CommonKeys => ["schema_version", "kind", "writer", "sequence", "written_utc"];
    internal static string[] MemoryKeys =>
    [
        "memory_current", "memory_peak", "memory_stat_anon", "memory_stat_file", "gc_heap_size_bytes", "gc_committed_bytes",
        "gc_total_memory_bytes", "gc_gen0_collections", "gc_gen1_collections", "gc_gen2_collections", "msg_cnt", "msg_size", "statistics_age_ms",
    ];

    /// <summary>The one writer that may write this kind of record and the kind's own keys, or null for an unknown kind.</summary>
    private static (string Writer, (string Name, Func<JsonElement, bool> Accepts)[] Keys)? Shape(string kind) => kind switch
    {
        "registration" => ("main",
        [
            ("run_id", IsText), ("scenario_id", IsText), ("configuration_id", IsText), ("phase", IsText), ("repeat", IsInteger), ("job_name", IsText),
            ("pod_name", IsText), ("pod_uid", IsText), ("instance_id", IsText), ("source_commit", IsText), ("topic", IsText), ("stall_mode", IsText),
            ("configured_memory_limit_mib", IsInteger), ("cgroup_v2", IsBoolean), ("memory_max", IsIntegerOrNull), ("cpu_max", IsTextOrNull),
            ("server_gc", IsBoolean), ("gc_total_available_memory_bytes", IsInteger), ("managed_version", IsText), ("native_version", IsText),
            ("gc_environment", IsTextMap), ("effective_settings", IsTextMap),
        ]),
        "prepared" => ("main", [("index", IsInteger), ("partition", IsInteger)]),
        "accepted" => ("main", [("index", IsInteger)]),
        "synchronous_rejection" => ("main", [("index", IsInteger), ("error_code", IsText)]),
        "window_start" or "window_end" or "warmup_failed" or "producer_end" => ("main", []),
        "terminal" => ("delivery", [("index", IsInteger), ("error_code", IsText), ("persistence_status", IsText)]),
        "memory" => ("sampler", [.. MemoryKeys.Select(name => (name, (Func<JsonElement, bool>)IsIntegerOrNull))]),
        "statistics" => ("sampler", [("report", IsObject)]),
        "client_error" => ("sampler", [("error_code", IsText), ("is_fatal", IsBoolean)]),
        "managed_out_of_memory" => ("oom", []),
        _ => null,
    };

    /// <summary>Judges one repeat from the workflow's pod evidence and the objects its publisher left.</summary>
    /// <param name="settings">The Kafka client settings the scenario resolver gives this pod.</param>
    internal static ProducerSubjectJudgedRepeat JudgeRepeat(ProducerSubjectPodEvidence pod, ProducerSubjectPublication publication,
        ProducerSubjectExpectation expected, IReadOnlyDictionary<string, string> settings, ProducerSubjectJudgeLimits limits)
    {
        if (!pod.Observed) return Close(pod, ["repeat_not_observed"], null, null);
        byte[]? journalBytes = Within(publication.Journal, limits.MaxJournalBytes);
        Dictionary<string, JsonElement>? manifest = Control(publication.Manifest, ManifestKeys, limits.MaxControlBytes);
        Journal? journal = journalBytes is null ? null : ReadJournal(journalBytes, limits.MaxRecordBytes);

        var reasons = new List<string>();
        void Check(bool failed, string reason) { if (failed) reasons.Add(reason); }
        Check(!IsPublished(publication, manifest, journalBytes, pod, expected, limits), "publication_incomplete");
        Check(journal is not null && !IsWhole(journal, pod, expected), "journal_invalid");
        Check(journal is not null && HasLateDelivery(journal, expected.LateDeliveryMs), "late_delivery");
        Check(manifest is not null && !HasSteadyOomKillCount(manifest), "publisher_oom_kill");
        Check(!HasRecognisedEnd(pod, journal), "producer_end_unrecognised");
        Check(pod.PodReason == "Evicted", "pod_evicted");
        Check(journal is not null && !journal.Records.Any(record => record is { Kind: "terminal", Index: WarmupIndex, ErrorCode: NoError }), "warmup_not_delivered");
        Check(!pod.PolicyConfirmed || !pod.PolicyDeleted, "policy_unconfirmed");
        Check(journal?.Registration is { } registration && !IsConfigured(registration, expected, settings), "configuration_mismatch");
        return Close(pod, reasons, journal, journal is null ? null : Ending(pod, journal, expected.ScenarioId));
    }

    /// <summary>Gives a repeat its status, and its evidence and ending only when nothing speaks against it.</summary>
    internal static ProducerSubjectJudgedRepeat Close(ProducerSubjectPodEvidence evidence, List<string> reasons, Journal? journal, string? ending)
    {
        // Fails closed. A repeat with a recognised end always has an ending, so this should never be seen.
        if (reasons.Count == 0 && ending is null) reasons.Add("ending_missing");
        var pod = new ProducerSubjectPod(evidence.PodName, evidence.PodUid, evidence.ProducerReason, evidence.ProducerExitCode,
            evidence.PublisherReason, evidence.PublisherExitCode, evidence.PolicyLate);
        if (reasons.Count > 0)
            return new(new(evidence.Repeat, evidence.Observed ? Invalid : Incomplete, [.. reasons], null, pod, null, null, null, null, null), null, null);
        Registration registration = journal!.Registration!;
        return new(new(evidence.Repeat, CompleteValid, [], ending, pod,
                new(registration.MemoryMax, registration.CpuMax, registration.ServerGc, registration.GcTotalAvailableMemoryBytes, registration.GcEnvironment),
                Produce(journal), Memory(journal),
                Count(journal.Records.Where(record => record.Kind == "client_error").Select(record => record.ErrorCode!)),
                new(journal.Records.Where(record => record.Kind == "statistics").Max(record => record.UpBrokers))),
            registration.ManagedVersion, registration.NativeVersion);
    }

    /// <summary>
    /// The first ending of the scenario's table that holds, or null. The scenario ID comes from the judge's settings,
    /// never from the journal. The two tables are in docs/operations/verifier-contract.md, "Producer endings".
    /// </summary>
    internal static string? Ending(ProducerSubjectPodEvidence pod, Journal journal, string scenarioId)
    {
        bool queueFull = journal.Records.Any(record => record is { Kind: "synchronous_rejection", ErrorCode: QueueFull });
        // K03-heap-limit asks whether the pod is killed, so a kill counts even when the queue was already full.
        if (scenarioId == ProducerSubjectJudgeOptions.HeapLimitScenarioId)
            return pod.ProducerReason == OomKilled ? "oom_killed"
                : pod.ProducerExitCode == ManagedOutOfMemoryExitCode ? "managed_oom"
                : !HasProducerEnd(journal) ? null
                : queueFull ? "survived" : "queue_not_full";
        return queueFull ? "queuefull_before_oom"
            : pod.ProducerReason == OomKilled ? "oom_before_queuefull"
            : pod.ProducerExitCode == ManagedOutOfMemoryExitCode ? "managed_oom"
            : HasProducerEnd(journal) ? "neither" : null;
    }

    internal static string PhaseStatus(IReadOnlyList<ProducerSubjectRepeat> repeats) =>
        repeats.Any(repeat => repeat.Status == Invalid) ? Invalid
        : repeats.Any(repeat => repeat.Status == Incomplete) ? Incomplete : CompleteValid;

    /// <summary>The version every valid repeat registered, or null when they differ or there is none.</summary>
    internal static string? CommonVersion(IEnumerable<ProducerSubjectJudgedRepeat> repeats, Func<ProducerSubjectJudgedRepeat, string?> version)
    {
        string?[] versions = [.. repeats.Where(repeat => repeat.Result.Status == CompleteValid).Select(version).Distinct(StringComparer.Ordinal)];
        return versions.Length == 1 ? versions[0] : null;
    }

    private static byte[]? Within(byte[]? content, long maximum) => content is null || content.LongLength > maximum ? null : content;

    private static bool IsPublished(ProducerSubjectPublication publication, Dictionary<string, JsonElement>? manifest, byte[]? journal,
        ProducerSubjectPodEvidence pod, ProducerSubjectExpectation expected, ProducerSubjectJudgeLimits limits) =>
        manifest is not null && journal is not null && Control(publication.Completion, CompletionKeys, limits.MaxControlBytes) is { } completion &&
        HasIdentity(manifest, pod, expected) && HasIdentity(completion, pod, expected) &&
        (Is(manifest["producer_process"], "ended") || Is(manifest["producer_process"], "not_observed")) &&
        IsIntegerOrNull(manifest["oom_kill_before"]) && IsIntegerOrNull(manifest["oom_kill_after"]) &&
        Is(manifest["journal_status"], "published") && Is(manifest["journal_bytes"], journal.LongLength) &&
        Is(manifest["journal_sha256"], Hash(journal)) && Is(completion["manifest_sha256"], Hash(publication.Manifest!));

    private static bool HasIdentity(Dictionary<string, JsonElement> values, ProducerSubjectPodEvidence pod, ProducerSubjectExpectation expected) =>
        Is(values["schema_version"], 1) && Is(values["run_id"], expected.RunId) && Is(values["scenario_id"], expected.ScenarioId) &&
        Is(values["configuration_id"], expected.Phase) && Is(values["phase"], expected.Phase) && Is(values["repeat"], pod.Repeat) &&
        Is(values["job_name"], expected.JobName(pod.Repeat)) && Is(values["pod_name"], pod.PodName) && Is(values["pod_uid"], pod.PodUid) &&
        Is(values["source_commit"], expected.SourceCommit);

    /// <summary>Reads the manifest or the receipt: one object with exactly these keys, or null.</summary>
    private static Dictionary<string, JsonElement>? Control(byte[]? content, string[] keys, long maximum) =>
        Within(content, maximum) is { } bytes
            ? Parse(bytes, root => HasKeys(root, keys)
                ? root.EnumerateObject().ToDictionary(property => property.Name, property => Readable(property.Value), StringComparer.Ordinal)
                : null)
            : null;

    private static bool HasSteadyOomKillCount(Dictionary<string, JsonElement> manifest) =>
        IsInteger(manifest["oom_kill_before"]) && IsInteger(manifest["oom_kill_after"]) &&
        manifest["oom_kill_after"].GetInt64() <= manifest["oom_kill_before"].GetInt64();

    /// <summary>
    /// True when the journal starts with this repeat's registration, every record has a documented shape, no writer
    /// skipped a number, the window started and nothing follows <c>producer_end</c>.
    /// </summary>
    private static bool IsWhole(Journal journal, ProducerSubjectPodEvidence pod, ProducerSubjectExpectation expected)
    {
        // Only a kill may cut the last record short: the kernel can stop the producer in the middle of a write.
        if (journal.HasMalformedRecord || journal.IsTorn && pod.ProducerReason != OomKilled) return false;
        if (journal.Registration is not { } registration || !HasIdentity(registration.Identity, pod, expected) ||
            !Is(registration.Identity["instance_id"], pod.PodName)) return false;
        var sequences = new Dictionary<string, long>(StringComparer.Ordinal);
        foreach (Record record in journal.Records)
        {
            long previous = sequences.GetValueOrDefault(record.Writer);
            if (record.Sequence != previous + 1) return false;
            sequences[record.Writer] = record.Sequence;
        }
        int end = journal.Records.FindIndex(record => record.Kind == "producer_end");
        return WindowStart(journal) is not null && (end < 0 || end == journal.Records.Count - 1 && !journal.IsTorn);
    }

    /// <summary>
    /// True when a message handed over after the stall began still reached the broker, so delivery was not stalled
    /// (ADR-024, "Invalid repeat").
    /// </summary>
    private static bool HasLateDelivery(Journal journal, int lateDeliveryMs)
    {
        if (WindowStart(journal) is not { } start) return false;
        HashSet<long> delivered = [.. journal.Records.Where(record => record is { Kind: "terminal", ErrorCode: NoError }).Select(record => record.Index)];
        // At a limit of 0 the record order decides for the load's messages, so equal timestamps cannot hide a delivery.
        return journal.Records.Any(record => record.Kind == "prepared" && delivered.Contains(record.Index) &&
            (record.Written - start.Written > TimeSpan.FromMilliseconds(lateDeliveryMs) ||
             lateDeliveryMs == 0 && record.Index > WarmupIndex && record.Sequence > start.Sequence));
    }

    // Exit code 0 counts only with the journal's own `producer_end`. Without a journal that cannot be checked, and the
    // repeat is already `publication_incomplete`.
    private static bool HasRecognisedEnd(ProducerSubjectPodEvidence pod, Journal? journal) =>
        pod.ProducerReason == OomKilled || pod.ProducerExitCode == ManagedOutOfMemoryExitCode ||
        pod.ProducerExitCode == 0 && (journal is null || HasProducerEnd(journal));

    private static bool HasProducerEnd(Journal journal) => journal.Records.Any(record => record.Kind == "producer_end");

    private static bool IsConfigured(Registration registration, ProducerSubjectExpectation expected, IReadOnlyDictionary<string, string> settings)
    {
        Dictionary<string, string> actual = WithoutAuthentication(registration.EffectiveSettings), resolved = WithoutAuthentication(settings);
        return registration.MemoryMax == expected.MemoryLimitMib * 1048576L && registration.ConfiguredMemoryLimitMib == expected.MemoryLimitMib &&
            registration.StallMode == expected.StallMode && registration.Topic == expected.Topic && HasExpectedGcEnvironment(registration.GcEnvironment, expected.HeapLimitPercent) &&
            actual.Count == resolved.Count && resolved.All(pair => actual.TryGetValue(pair.Key, out string? value) && value == pair.Value);
    }

    // A configuration with no heap limit runs the runtime's default, so no garbage collector variable may be set. With
    // one, its variable must be the only one, written as the chart writes it: `0x` and two uppercase hexadecimal digits.
    private static bool HasExpectedGcEnvironment(Dictionary<string, string> actual, int? heapLimitPercent) =>
        heapLimitPercent is not { } percent ? actual.Count == 0
            : actual.Count == 1 && actual.TryGetValue("DOTNET_GCHeapHardLimitPercent", out string? value) &&
              value == "0x" + percent.ToString("X2", CultureInfo.InvariantCulture);

    // The producer leaves its authentication settings out of the journal, so they are compared on neither side.
    private static Dictionary<string, string> WithoutAuthentication(IReadOnlyDictionary<string, string> settings) =>
        settings.Where(pair => !pair.Key.StartsWith("sasl.", StringComparison.Ordinal)).ToDictionary(StringComparer.Ordinal);

    private static Record? WindowStart(Journal journal) => journal.Records.Find(record => record.Kind == "window_start");

    private static ProducerSubjectProduce Produce(Journal journal)
    {
        Record start = WindowStart(journal)!;
        long SinceStart(Record record) => (long)Math.Floor((record.Written - start.Written).TotalMilliseconds);
        var prepared = new HashSet<long>();
        var outstanding = new HashSet<long>();
        var ended = new HashSet<long>();
        var rejected = new List<string>();
        var failed = new List<string>();
        int accepted = 0, outstandingMax = 0, delivered = 0;
        int? acceptedBeforeQueueFull = null;
        long? firstQueueFullMs = null, lastPreparedMs = null;
        foreach (Record record in journal.Records.Where(record => record.Index > WarmupIndex))
        {
            switch (record.Kind)
            {
                case "prepared":
                    prepared.Add(record.Index);
                    lastPreparedMs = SinceStart(record);
                    break;
                case "accepted":
                    accepted++;
                    // The delivery thread can write a message's `terminal` record before the producing thread writes `accepted`.
                    if (!ended.Contains(record.Index)) outstanding.Add(record.Index);
                    outstandingMax = Math.Max(outstandingMax, outstanding.Count);
                    break;
                case "synchronous_rejection":
                    rejected.Add(record.ErrorCode!);
                    if (record.ErrorCode == QueueFull && firstQueueFullMs is null)
                    {
                        firstQueueFullMs = SinceStart(record);
                        acceptedBeforeQueueFull = accepted;
                    }
                    break;
                case "terminal":
                    ended.Add(record.Index);
                    outstanding.Remove(record.Index);
                    if (record.ErrorCode == NoError) delivered++;
                    else failed.Add(record.ErrorCode!);
                    break;
            }
        }
        return new(prepared.Count, accepted, Count(rejected), firstQueueFullMs, acceptedBeforeQueueFull, lastPreparedMs, outstandingMax, delivered, Count(failed));
    }

    private static ProducerSubjectMemory Memory(Journal journal)
    {
        Dictionary<string, long?>[] rows = [.. journal.Records.Where(record => record.Kind == "memory").Select(record => record.Memory!)];
        return new(rows.Length, rows.LastOrDefault() ?? MemoryKeys.ToDictionary(key => key, _ => (long?)null, StringComparer.Ordinal),
            MemoryKeys.ToDictionary(key => key, key => rows.Max(row => row[key]), StringComparer.Ordinal));
    }

    private static SortedDictionary<string, int> Count(IEnumerable<string> codes) =>
        new(codes.GroupBy(code => code, StringComparer.Ordinal).ToDictionary(group => group.Key, group => group.Count(), StringComparer.Ordinal), StringComparer.Ordinal);

    /// <summary>Reads every record that has a documented shape and notes whether any line has none.</summary>
    internal static Journal ReadJournal(byte[] content, int maxRecordBytes)
    {
        var records = new List<Record>();
        bool malformed = false;
        int start = 0;
        for (int length; (length = content.AsSpan(start).IndexOf((byte)'\n')) >= 0; start += length + 1)
        {
            // The producer's own limit counts the newline.
            Record? record = length < maxRecordBytes ? ReadRecord(content.AsMemory(start, length)) : null;
            if (record is null) malformed = true;
            else records.Add(record);
        }
        return new(records, malformed, start < content.Length);
    }

    private static Record? ReadRecord(ReadOnlyMemory<byte> line) => Parse(line, root =>
    {
        if (!IsObject(root) || !root.TryGetProperty("kind", out JsonElement kindValue) || !IsText(kindValue)) return null;
        string kind = kindValue.GetString()!;
        if (Shape(kind) is not { } shape || !HasKeys(root, [.. CommonKeys, .. shape.Keys.Select(key => key.Name)]) ||
            !Is(root.GetProperty("schema_version"), 1) || !Is(root.GetProperty("writer"), shape.Writer) || !IsInteger(root.GetProperty("sequence")) ||
            !TryReadTime(root.GetProperty("written_utc"), out DateTime written) || shape.Keys.Any(key => !key.Accepts(root.GetProperty(key.Name))))
            return null;
        long sequence = root.GetProperty("sequence").GetInt64();
        // The out-of-memory record is prepared in advance and written at most once.
        if (kind == "managed_out_of_memory" && sequence != 1) return null;
        return new Record(kind, shape.Writer, sequence, written,
            root.TryGetProperty("index", out JsonElement index) ? index.GetInt64() : WarmupIndex,
            root.TryGetProperty("error_code", out JsonElement code) ? code.GetString() : null,
            kind == "registration" ? ReadRegistration(root) : null,
            kind == "memory" ? ReadMemory(root) : null,
            kind == "statistics" ? CountUpBrokers(root.GetProperty("report")) : null);
    });

    private static Registration ReadRegistration(JsonElement root) => new(
        root.EnumerateObject().Where(property => IdentityKeys.Contains(property.Name) || property.Name == "instance_id")
            .ToDictionary(property => property.Name, property => Readable(property.Value), StringComparer.Ordinal),
        root.GetProperty("topic").GetString()!, root.GetProperty("stall_mode").GetString()!, root.GetProperty("configured_memory_limit_mib").GetInt64(),
        IntegerOrNull(root.GetProperty("memory_max")), root.GetProperty("cpu_max").GetString(), root.GetProperty("server_gc").GetBoolean(),
        root.GetProperty("gc_total_available_memory_bytes").GetInt64(), root.GetProperty("managed_version").GetString()!,
        root.GetProperty("native_version").GetString()!, TextMap(root.GetProperty("gc_environment")), TextMap(root.GetProperty("effective_settings")));

    /// <summary>Reads the thirteen memory values. The two heap figures describe the last collection, so before the first one they are no reading.</summary>
    private static Dictionary<string, long?> ReadMemory(JsonElement root)
    {
        Dictionary<string, long?> values = MemoryKeys.ToDictionary(key => key, key => IntegerOrNull(root.GetProperty(key)), StringComparer.Ordinal);
        if (values["gc_gen0_collections"] == 0 && values["gc_gen1_collections"] == 0 && values["gc_gen2_collections"] == 0)
            values["gc_heap_size_bytes"] = values["gc_committed_bytes"] = null;
        return values;
    }

    /// <summary>Counts the brokers a librdkafka statistics report shows as connected, as the other judges do (check 28).</summary>
    private static int CountUpBrokers(JsonElement report) =>
        report.TryGetProperty("brokers", out JsonElement brokers) && brokers.ValueKind == JsonValueKind.Object
            ? brokers.EnumerateObject().Count(broker => broker.Value.ValueKind == JsonValueKind.Object &&
                broker.Value.TryGetProperty("source", out JsonElement source) && UpSources.Any(value => Is(source, value)) &&
                broker.Value.TryGetProperty("state", out JsonElement state) && Is(state, "UP"))
            : 0;

    /// <summary>Reads one JSON value, or gives null when the bytes are not strict UTF-8 JSON.</summary>
    private static T? Parse<T>(ReadOnlyMemory<byte> content, Func<JsonElement, T?> read) where T : class
    {
        try
        {
            _ = StrictUtf8.GetCharCount(content.Span);
            using JsonDocument document = JsonDocument.Parse(content);
            return read(document.RootElement);
        }
        // Reading a string that holds half of a surrogate pair throws InvalidOperationException.
        catch (Exception exception) when (exception is JsonException or DecoderFallbackException or InvalidOperationException) { return null; }
    }

    /// <summary>
    /// Copies a value that is compared after <see cref="Parse"/> has returned. It reads a string here, because a string
    /// that holds half of a surrogate pair throws on its first read and only <see cref="Parse"/> turns that into null.
    /// </summary>
    private static JsonElement Readable(JsonElement value)
    {
        if (IsText(value)) _ = value.GetString();
        return value.Clone();
    }

    private static bool TryReadTime(JsonElement value, out DateTime time)
    {
        time = default;
        return IsText(value) && DateTime.TryParseExact(value.GetString(), "yyyy-MM-ddTHH:mm:ss.fffffffZ", CultureInfo.InvariantCulture,
            DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out time);
    }

    private static bool HasKeys(JsonElement value, string[] keys) =>
        value.ValueKind == JsonValueKind.Object && value.EnumerateObject().Select(property => property.Name).SequenceEqual(keys, StringComparer.Ordinal);

    private static bool Is(JsonElement value, string? expected) => expected is not null && IsText(value) && value.ValueEquals(expected);
    private static bool Is(JsonElement value, long expected) => IsInteger(value) && value.GetInt64() == expected;
    private static bool IsText(JsonElement value) => value.ValueKind == JsonValueKind.String;
    private static bool IsTextOrNull(JsonElement value) => IsText(value) || value.ValueKind == JsonValueKind.Null;
    private static bool IsInteger(JsonElement value) => value.ValueKind == JsonValueKind.Number && value.TryGetInt64(out _);
    private static bool IsIntegerOrNull(JsonElement value) => IsInteger(value) || value.ValueKind == JsonValueKind.Null;
    private static bool IsBoolean(JsonElement value) => value.ValueKind is JsonValueKind.True or JsonValueKind.False;
    private static bool IsObject(JsonElement value) => value.ValueKind == JsonValueKind.Object;
    private static bool IsTextMap(JsonElement value) => IsObject(value) && value.EnumerateObject().All(property => IsText(property.Value)) &&
        value.EnumerateObject().DistinctBy(property => property.Name, StringComparer.Ordinal).Count() == value.EnumerateObject().Count();
    private static long? IntegerOrNull(JsonElement value) => IsInteger(value) ? value.GetInt64() : null;
    private static Dictionary<string, string> TextMap(JsonElement value) =>
        value.EnumerateObject().ToDictionary(property => property.Name, property => property.Value.GetString()!, StringComparer.Ordinal);
    private static string Hash(byte[] content) => Convert.ToHexStringLower(SHA256.HashData(content));

    /// <summary>One producer's journal: the records that could be read, in file order.</summary>
    /// <param name="IsTorn">The file does not end with a newline, so its last record was cut short and is not in <paramref name="Records"/>.</param>
    internal sealed record Journal(List<Record> Records, bool HasMalformedRecord, bool IsTorn)
    {
        internal Registration? Registration => Records.Count == 0 ? null : Records[0].Registration;
    }

    /// <summary>One journal line. <paramref name="Index"/> is the warm-up's -1 for a kind that has no index.</summary>
    internal sealed record Record(string Kind, string Writer, long Sequence, DateTime Written, long Index, string? ErrorCode,
        Registration? Registration, Dictionary<string, long?>? Memory, int? UpBrokers);

    internal sealed record Registration(Dictionary<string, JsonElement> Identity, string Topic, string StallMode, long ConfiguredMemoryLimitMib,
        long? MemoryMax, string? CpuMax, bool ServerGc, long GcTotalAvailableMemoryBytes, string ManagedVersion, string NativeVersion,
        Dictionary<string, string> GcEnvironment, Dictionary<string, string> EffectiveSettings);
}
