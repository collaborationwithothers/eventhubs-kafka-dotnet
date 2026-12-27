using System.Collections;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Parchwell.Verifier.VerifyRun.ProducerSubject;

namespace Parchwell.Verifier.Tests.ProducerSubject;

/// <summary>Synthetic producer-subject evidence (K03-producer and K03-heap-limit). Every value is invented for the judge tests; none is a measurement.</summary>
internal static class ProducerSubjectFixture
{
    internal const string Run = "k03-producer-1-1", Commit = "1111111111111111111111111111111111111111", Managed = "2.16.0.0", Native = "2.16.0";
    internal const string Namespace = "synthetic-ns";
    internal static readonly DateTime WindowStart = new(2026, 1, 1, 0, 0, 0, DateTimeKind.Utc);
    internal static readonly Dictionary<string, string> Settings = new(StringComparer.Ordinal)
    {
        ["client.id"] = "synthetic", ["queue.buffering.max.kbytes"] = "1048576",
    };

    /// <summary>The keys the producer writes in a memory record, spelled out here so a renamed key in the judge fails.</summary>
    internal static readonly string[] MemoryKeys =
    [
        "memory_current", "memory_peak", "memory_stat_anon", "memory_stat_file", "gc_heap_size_bytes", "gc_committed_bytes",
        "gc_total_memory_bytes", "gc_gen0_collections", "gc_gen1_collections", "gc_gen2_collections", "msg_cnt", "msg_size", "statistics_age_ms",
    ];

    private static readonly JsonSerializerOptions SnakeCase = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower };

    internal static ProducerSubjectJudgeLimits Limits { get; } = new(660, 30, 10, 67108864, 262144, 65536, 16777216);

    internal static ProducerSubjectExpectation Expected(string phase = "C1", string scenario = "K03-producer") =>
        scenario == "K03-producer"
            ? new(Run, scenario, phase, Commit, "k03-producer", "after_warmup", 0, phase == "C0" ? 4096 : 512)
            : new(Run, scenario, phase, Commit, "k03-producer", "after_warmup", 0, 512, phase == "C0" ? null : 47);

    internal static string Job(int repeat = 1, string phase = "C1") =>
        string.Create(CultureInfo.InvariantCulture, $"{Run}-{phase.ToLowerInvariant()}-r{repeat}-producer-subject");
    internal static string PodName(int repeat = 1, string phase = "C1") => Job(repeat, phase) + "-abcde";
    internal static string PodUid(int repeat = 1) => string.Create(CultureInfo.InvariantCulture, $"uid-{repeat}");

    /// <summary>A pod whose producer the kernel killed for memory, with its policy applied and deleted.</summary>
    internal static ProducerSubjectPodEvidence Pod(int repeat = 1, string? reason = "OOMKilled", int? exitCode = 137, string phase = "C1") =>
        new(repeat, true, PodName(repeat, phase), PodUid(repeat), null, reason, exitCode, "Completed", 0, true, true, false);

    internal static ProducerSubjectPodEvidence NotObserved(int repeat) =>
        new(repeat, false, null, null, null, null, null, null, null, false, false, null);

    internal static string EvidenceJson(IEnumerable<ProducerSubjectPodEvidence> pods) => JsonSerializer.Serialize(pods, SnakeCase);

    internal static JsonObject Identity(int repeat = 1, string phase = "C1", string scenario = "K03-producer") => new()
    {
        ["schema_version"] = 1, ["run_id"] = Run, ["scenario_id"] = scenario, ["configuration_id"] = phase, ["phase"] = phase, ["repeat"] = repeat,
        ["job_name"] = Job(repeat, phase), ["pod_name"] = PodName(repeat, phase), ["pod_uid"] = PodUid(repeat), ["source_commit"] = Commit,
    };

    /// <summary>The manifest and receipt a publisher writes for this journal. The changes run before the receipt binds the manifest.</summary>
    internal static ProducerSubjectPublication Publish(byte[] journal, int repeat = 1, string phase = "C1",
        Action<JsonObject>? manifest = null, Action<JsonObject>? completion = null, string scenario = "K03-producer")
    {
        JsonObject manifestObject = Identity(repeat, phase, scenario);
        manifestObject["producer_process"] = "ended";
        manifestObject["journal_status"] = "published";
        manifestObject["journal_bytes"] = journal.Length;
        manifestObject["journal_sha256"] = Hash(journal);
        manifestObject["oom_kill_before"] = 0;
        manifestObject["oom_kill_after"] = 0;
        manifest?.Invoke(manifestObject);
        byte[] manifestBytes = Bytes(manifestObject);
        JsonObject receipt = Identity(repeat, phase, scenario);
        receipt["manifest_sha256"] = Hash(manifestBytes);
        completion?.Invoke(receipt);
        return new(manifestBytes, Bytes(receipt), journal);
    }

    internal static byte[] Bytes(JsonObject value) => Encoding.UTF8.GetBytes(value.ToJsonString());
    internal static string Hash(byte[] value) => Convert.ToHexStringLower(SHA256.HashData(value));

    /// <summary>The settings of a valid judge Job.</summary>
    internal static Hashtable Environment(string phase = "C1", IEnumerable<ProducerSubjectPodEvidence>? pods = null, string scenario = "K03-producer")
    {
        string job = $"{Run}-{phase.ToLowerInvariant()}-judge";
        return new(StringComparer.Ordinal)
        {
            ["ProducerSubjectJudge__RunId"] = Run,
            ["ProducerSubjectJudge__Phase"] = phase,
            ["ProducerSubjectJudge__ConfigurationId"] = phase,
            ["ProducerSubjectJudge__SourceCommit"] = Commit,
            ["ProducerSubjectJudge__JobName"] = job,
            ["ProducerSubjectJudge__PodName"] = job + "-abcde",
            ["ProducerSubjectJudge__PodUid"] = "judge-uid",
            ["ProducerSubjectJudge__NamespaceName"] = Namespace,
            ["ProducerSubjectJudge__ServiceAccount"] = "verifier",
            ["ProducerSubjectJudge__WorkloadIdentityClientId"] = "44444444-4444-4444-4444-444444444444",
            ["ProducerSubjectJudge__ScenarioId"] = scenario,
            ["ProducerSubjectJudge__ScenarioRoot"] = "/app",
            ["ProducerSubjectJudge__BlobServiceUri"] = "https://syntheticstore.blob.core.windows.net/",
            ["ProducerSubjectJudge__LedgerContainer"] = "ledger",
            ["ProducerSubjectJudge__VerifierContainer"] = "verifier",
            ["ProducerSubjectJudge__LoadGenImage"] = "registry.test/parchwell/loadgen@sha256:" + new string('a', 64),
            ["ProducerSubjectJudge__VerifierImage"] = "registry.test/parchwell/verifier@sha256:" + new string('b', 64),
            ["ProducerSubjectJudge__RepeatEvidence"] = EvidenceJson(pods ?? Enumerable.Range(1, 5).Select(repeat => Pod(repeat, phase: phase))),
            ["ProducerSubjectJudge__Limits__ProcessLifetimeSeconds"] = "660",
            ["ProducerSubjectJudge__Limits__BlobIoSeconds"] = "30",
            ["ProducerSubjectJudge__Limits__CleanupSeconds"] = "10",
            ["ProducerSubjectJudge__Limits__MaxJournalBytes"] = "67108864",
            ["ProducerSubjectJudge__Limits__MaxRecordBytes"] = "262144",
            ["ProducerSubjectJudge__Limits__MaxControlBytes"] = "65536",
            ["ProducerSubjectJudge__Limits__MaxCandidateBytes"] = "16777216",
            ["ProducerSubjectJudge__ScenarioLoadOptions__MaxDocumentCharacters"] = "1048576",
            ["ProducerSubjectJudge__ScenarioLoadOptions__MaxNestingDepth"] = "32",
            ["ProducerSubjectJudge__ScenarioLoadOptions__MaxScalarCharacters"] = "65536",
            ["ProducerSubjectJudge__ScenarioLoadOptions__MaxParserEvents"] = "100000",
            ["AZURE_CLIENT_ID"] = "44444444-4444-4444-4444-444444444444",
            ["AZURE_TENANT_ID"] = "55555555-5555-5555-5555-555555555555",
            ["AZURE_FEDERATED_TOKEN_FILE"] = "/var/run/secrets/token",
            ["PARCHWELL_SOURCE_COMMIT"] = Commit,
            ["PARCHWELL_JOB_NAME"] = job,
            ["PARCHWELL_POD_NAME"] = job + "-abcde",
            ["PARCHWELL_POD_UID"] = "judge-uid",
        };
    }
}

/// <summary>Builds a journal as the producer writes it: one sequence for each writer and one line for each record.</summary>
internal sealed class JournalBuilder
{
    private readonly Dictionary<string, long> sequences = new(StringComparer.Ordinal);

    internal List<JsonObject> Records { get; } = [];
    internal string Torn { get; set; } = "";

    /// <summary>Appends a record written this long after <c>window_start</c>.</summary>
    internal JournalBuilder Add(string kind, double milliseconds = 0, params (string Name, JsonNode? Value)[] keys)
    {
        string writer = kind switch
        {
            "terminal" => "delivery",
            "memory" or "statistics" or "client_error" => "sampler",
            "managed_out_of_memory" => "oom",
            _ => "main",
        };
        long sequence = sequences[writer] = sequences.GetValueOrDefault(writer) + 1;
        var record = new JsonObject
        {
            ["schema_version"] = 1, ["kind"] = kind, ["writer"] = writer, ["sequence"] = sequence,
            ["written_utc"] = ProducerSubjectFixture.WindowStart.AddTicks((long)Math.Round(milliseconds * TimeSpan.TicksPerMillisecond)).ToString("yyyy-MM-ddTHH:mm:ss.fffffffZ", CultureInfo.InvariantCulture),
        };
        foreach ((string name, JsonNode? value) in keys) record[name] = value;
        Records.Add(record);
        return this;
    }

    internal JournalBuilder Register(int repeat = 1, string phase = "C1", IReadOnlyDictionary<string, string>? settings = null,
        string managed = ProducerSubjectFixture.Managed, string native = ProducerSubjectFixture.Native, string scenario = "K03-producer")
    {
        bool heapLimit = scenario != "K03-producer";
        int limit = !heapLimit && phase == "C0" ? 4096 : 512;
        var gcEnvironment = new JsonObject();
        if (heapLimit && phase == "C1") gcEnvironment["DOTNET_GCHeapHardLimitPercent"] = "0x2F";
        string pod = ProducerSubjectFixture.PodName(repeat, phase);
        var effective = new JsonObject();
        foreach ((string key, string value) in settings ?? ProducerSubjectFixture.Settings) effective[key] = value;
        return Add("registration", -200000, ("run_id", ProducerSubjectFixture.Run), ("scenario_id", scenario), ("configuration_id", phase), ("phase", phase),
            ("repeat", repeat), ("job_name", ProducerSubjectFixture.Job(repeat, phase)), ("pod_name", pod), ("pod_uid", ProducerSubjectFixture.PodUid(repeat)),
            ("instance_id", pod), ("source_commit", ProducerSubjectFixture.Commit), ("topic", "k03-producer"), ("stall_mode", "after_warmup"),
            ("configured_memory_limit_mib", limit), ("cgroup_v2", true), ("memory_max", limit * 1048576L), ("cpu_max", "200000 100000"), ("server_gc", true),
            ("gc_total_available_memory_bytes", 402653184L), ("managed_version", managed), ("native_version", native),
            ("gc_environment", gcEnvironment), ("effective_settings", effective));
    }

    internal JournalBuilder Prepared(long index, double milliseconds = 0) => Add("prepared", milliseconds, ("index", index), ("partition", Math.Max(index, 0) % 32));
    internal JournalBuilder Accepted(long index, double milliseconds = 0) => Add("accepted", milliseconds, ("index", index));
    internal JournalBuilder Rejected(long index, string code = "Local_QueueFull", double milliseconds = 0) =>
        Add("synchronous_rejection", milliseconds, ("index", index), ("error_code", code));
    internal JournalBuilder Terminal(long index, string code = "NoError", double milliseconds = 0) =>
        Add("terminal", milliseconds, ("index", index), ("error_code", code), ("persistence_status", code == "NoError" ? "Persisted" : "NotPersisted"));
    internal JournalBuilder ClientError(string code) => Add("client_error", 0, ("error_code", code), ("is_fatal", false));

    /// <summary>A memory record. Values not given are null.</summary>
    internal JournalBuilder Memory(params (string Name, long Value)[] values) => Add("memory", 0,
        [.. ProducerSubjectFixture.MemoryKeys.Select(key => (key, values.Any(value => value.Name == key) ? (JsonNode?)values.First(value => value.Name == key).Value : null))]);

    internal JournalBuilder Statistics(params (string Source, string State)[] brokers)
    {
        var value = new JsonObject();
        for (int index = 0; index < brokers.Length; index++)
            value["broker-" + index.ToString(CultureInfo.InvariantCulture)] = new JsonObject { ["source"] = brokers[index].Source, ["state"] = brokers[index].State };
        return Add("statistics", 0, ("report", new JsonObject { ["brokers"] = value }));
    }

    internal JsonObject Find(string kind) => Records.First(record => (string?)record["kind"] == kind);

    internal byte[] Build() => Encoding.UTF8.GetBytes(string.Concat(Records.Select(record => record.ToJsonString() + "\n")) + Torn);

    /// <summary>A registration, a delivered warm-up and <c>window_start</c>: the least a valid journal holds.</summary>
    internal static JournalBuilder Started(int repeat = 1, string phase = "C1", IReadOnlyDictionary<string, string>? settings = null,
        string managed = ProducerSubjectFixture.Managed, string native = ProducerSubjectFixture.Native, string scenario = "K03-producer") =>
        new JournalBuilder().Register(repeat, phase, settings, managed, native, scenario).Prepared(-1, -160000).Accepted(-1, -160000).Terminal(-1, "NoError", -150000).Add("window_start");
}
