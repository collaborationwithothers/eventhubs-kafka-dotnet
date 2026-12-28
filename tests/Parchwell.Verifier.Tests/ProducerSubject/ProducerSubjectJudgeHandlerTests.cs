using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Azure;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Scenario;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.Tests.Support;
using Parchwell.Verifier.VerifyRun.ProducerSubject;
using Xunit;
using static Parchwell.Verifier.Tests.ProducerSubject.ProducerSubjectFixture;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.ProducerSubject;

/// <summary>The judge from its settings and the ledger to its two blobs, against the committed scenario file.</summary>
public sealed class ProducerSubjectJudgeHandlerTests
{
    private static readonly string[] CandidateKeys =
    [
        "schema_version", "mode", "synthetic", "scenario_id", "run_id", "phase", "configuration_id", "source_commit", "image_digests", "status", "gate",
        "memory_limit_mib", "stall_mode", "late_delivery_ms", "managed_version", "native_version", "repeats",
    ];
    private static readonly string[] RepeatKeys =
        ["repeat", "status", "reasons", "ending", "pod", "registration", "produce", "memory", "client_errors", "broker_count"];

    private static string[] Keys(JsonElement value) => [.. value.EnumerateObject().Select(property => property.Name)];

    // The key sets are closed: the archive and the evidence pack read them by name.
    [Theory]
    [InlineData("C0", 4096)]
    [InlineData("C1", 512)]
    public async Task Given_FiveWholeRepeats_When_HostRuns_Then_CandidateAndReceiptHaveExactlyTheContractsShape(string phase, int limitMib)
    {
        var fixture = new Fixture(phase);
        Assert.Equal(0, await fixture.RunAsync());
        Assert.Equal(["candidate", "stop", "dispose", "receipt"], fixture.Events);
        Assert.Equal([$"{Run}/{phase}/candidate.json", $"{Run}/{phase}/judge-completion.json"], fixture.Store.Files.Keys.Order(StringComparer.Ordinal));

        JsonElement candidate = fixture.Candidate;
        Assert.Equal(CandidateKeys, Keys(candidate));
        Assert.Equal((1, "producer-subject-judge", true, "K03-producer", Run), (candidate.GetProperty("schema_version").GetInt32(), candidate.GetProperty("mode").GetString(),
            candidate.GetProperty("synthetic").GetBoolean(), candidate.GetProperty("scenario_id").GetString(), candidate.GetProperty("run_id").GetString()));
        Assert.Equal((phase, phase, Commit, "complete_valid"), (candidate.GetProperty("phase").GetString(), candidate.GetProperty("configuration_id").GetString(),
            candidate.GetProperty("source_commit").GetString(), candidate.GetProperty("status").GetString()));
        Assert.Equal(["loadgen", "verifier"], Keys(candidate.GetProperty("image_digests")));
        Assert.Equal(JsonValueKind.Null, candidate.GetProperty("gate").ValueKind);
        Assert.Equal((limitMib, "after_warmup", 0), (candidate.GetProperty("memory_limit_mib").GetInt32(), candidate.GetProperty("stall_mode").GetString(), candidate.GetProperty("late_delivery_ms").GetInt32()));
        Assert.Equal((Managed, Native), (candidate.GetProperty("managed_version").GetString(), candidate.GetProperty("native_version").GetString()));

        JsonElement[] repeats = [.. candidate.GetProperty("repeats").EnumerateArray()];
        Assert.Equal([1, 2, 3, 4, 5], repeats.Select(repeat => repeat.GetProperty("repeat").GetInt32()));
        foreach (JsonElement repeat in repeats)
        {
            Assert.Equal(RepeatKeys, Keys(repeat));
            Assert.Equal("oom_before_queuefull", repeat.GetProperty("ending").GetString());
            Assert.Equal(["name", "uid", "producer_reason", "producer_exit_code", "publisher_reason", "publisher_exit_code", "policy_late"], Keys(repeat.GetProperty("pod")));
            Assert.Equal(["memory_max", "cpu_max", "server_gc", "gc_total_available_memory_bytes", "gc_environment"], Keys(repeat.GetProperty("registration")));
            Assert.Equal(["prepared", "accepted", "rejections", "first_queue_full_ms", "accepted_before_queue_full", "last_prepared_ms", "outstanding_max", "delivered_in_window", "failed_terminals"],
                Keys(repeat.GetProperty("produce")));
            Assert.Equal(["rows", "last", "maximum"], Keys(repeat.GetProperty("memory")));
            Assert.Equal(MemoryKeys, Keys(repeat.GetProperty("memory").GetProperty("last")));
            Assert.Equal(MemoryKeys, Keys(repeat.GetProperty("memory").GetProperty("maximum")));
            Assert.Equal(1, repeat.GetProperty("client_errors").GetProperty("Local_Transport").GetInt32());
            Assert.Equal(["maximum"], Keys(repeat.GetProperty("broker_count")));
            Assert.Equal(1, repeat.GetProperty("broker_count").GetProperty("maximum").GetInt32());
        }

        JsonElement receipt = fixture.Receipt;
        Assert.Equal(["schema_version", "mode", "run_id", "scenario_id", "phase", "configuration_id", "source_commit", "job_name", "pod_name", "pod_uid", "candidate_sha256", "status"], Keys(receipt));
        string job = $"{Run}-{phase.ToLowerInvariant()}-judge";
        Assert.Equal((1, "producer-subject-judge", Run, "K03-producer"), (receipt.GetProperty("schema_version").GetInt32(), receipt.GetProperty("mode").GetString(), receipt.GetProperty("run_id").GetString(), receipt.GetProperty("scenario_id").GetString()));
        Assert.Equal((phase, phase, Commit), (receipt.GetProperty("phase").GetString(), receipt.GetProperty("configuration_id").GetString(), receipt.GetProperty("source_commit").GetString()));
        Assert.Equal((job, job + "-abcde", "judge-uid"), (receipt.GetProperty("job_name").GetString(), receipt.GetProperty("pod_name").GetString(), receipt.GetProperty("pod_uid").GetString()));
        Assert.Equal((Hash(fixture.Store.Files[$"{Run}/{phase}/candidate.json"]), "complete_valid"), (receipt.GetProperty("candidate_sha256").GetString(), receipt.GetProperty("status").GetString()));
    }

    // K03-heap-limit's candidate has one key more, after the memory limit. The values come from the packaged scenario.
    [Theory]
    [InlineData("C0", "{\"queue_limit_kbytes\":217088,\"percent\":null}")]
    [InlineData("C1", "{\"queue_limit_kbytes\":217088,\"percent\":47}")]
    public async Task Given_TheHeapLimitScenario_When_HostRuns_Then_TheCandidateStatesItsLimits(string phase, string heapLimit)
    {
        var fixture = new Fixture(phase, scenario: "K03-heap-limit");
        Assert.Equal(0, await fixture.RunAsync());
        JsonElement candidate = fixture.Candidate;
        Assert.Equal([.. CandidateKeys[..12], "heap_limit", .. CandidateKeys[12..]], Keys(candidate));
        Assert.Equal(("K03-heap-limit", 512, heapLimit), (candidate.GetProperty("scenario_id").GetString(),
            candidate.GetProperty("memory_limit_mib").GetInt32(), candidate.GetProperty("heap_limit").GetRawText()));
        Assert.Equal("K03-heap-limit", fixture.Receipt.GetProperty("scenario_id").GetString());
        Assert.All(candidate.GetProperty("repeats").EnumerateArray(), repeat => Assert.Equal("oom_killed", repeat.GetProperty("ending").GetString()));
    }

    // The queue limit of the trial is part of the configuration: K03-producer's would be a mismatch here.
    [Theory]
    [InlineData("217087")]
    [InlineData("1048576")]
    public async Task Given_AnotherQueueLimit_When_TheHeapLimitScenarioRuns_Then_TheRepeatIsAMismatch(string queueLimit)
    {
        var fixture = new Fixture(scenario: "K03-heap-limit", queueLimit: queueLimit);
        Assert.Equal(1, await fixture.RunAsync());
        Assert.All(fixture.Candidate.GetProperty("repeats").EnumerateArray(), repeat =>
            Assert.Equal(["configuration_mismatch"], repeat.GetProperty("reasons").EnumerateArray().Select(reason => reason.GetString())));
    }

    // Every repeat is still reported when some are invalid or missing.
    [Fact]
    public async Task Given_OneInvalidAndOneMissingRepeat_When_HostRuns_Then_BothAreReportedAndTheJobFails()
    {
        var fixture = new Fixture(pods: [Pod(1), Pod(2) with { PodReason = "Evicted" }, Pod(3), Pod(4), NotObserved(5)]);
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal("invalid", fixture.Candidate.GetProperty("status").GetString());
        Assert.Equal("invalid", fixture.Receipt.GetProperty("status").GetString());
        Assert.Equal(["complete_valid", "invalid", "complete_valid", "complete_valid", "incomplete"], fixture.Statuses);
        JsonElement evicted = fixture.Candidate.GetProperty("repeats")[1];
        Assert.Equal(["pod_evicted"], evicted.GetProperty("reasons").EnumerateArray().Select(reason => reason.GetString()));
        Assert.All(RepeatKeys[5..].Append("ending"), key => Assert.Equal(JsonValueKind.Null, evicted.GetProperty(key).ValueKind));
        Assert.DoesNotContain(fixture.Ledger.Reads, path => path.Contains("/r5/", StringComparison.Ordinal));
    }

    // ADR-017: a phase that did not complete fails its Job, but only after its status is recorded.
    [Fact]
    public async Task Given_OnlyAMissingRepeat_When_HostRuns_Then_TheReceiptSaysIncompleteAndTheJobFails()
    {
        var fixture = new Fixture(pods: [Pod(1), Pod(2), Pod(3), Pod(4), NotObserved(5)]);
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal(["candidate", "stop", "dispose", "receipt"], fixture.Events);
        Assert.Equal("incomplete", fixture.Receipt.GetProperty("status").GetString());
    }

    [Fact]
    public async Task Given_ValidRepeatsWithDifferentVersions_When_HostRuns_Then_OnlyTheSharedVersionIsReported()
    {
        var fixture = new Fixture(native: repeat => repeat == 4 ? "2.17.0" : Native);
        Assert.Equal(0, await fixture.RunAsync());
        Assert.Equal(Managed, fixture.Candidate.GetProperty("managed_version").GetString());
        Assert.Equal(JsonValueKind.Null, fixture.Candidate.GetProperty("native_version").ValueKind);
    }

    public static TheoryData<string, string> LedgerFaults()
    {
        var cases = new TheoryData<string, string>();
        foreach (string name in new[] { "manifest.json", "completion.json", "journal.jsonl" })
            foreach (string fault in new[] { "missing", "throws", "never_returns", "over_limit" }) cases.Add(name, fault);
        return cases;
    }

    // One pod's lost blob costs that repeat only.
    [Theory, MemberData(nameof(LedgerFaults))]
    public async Task Given_AReadThatFailsForOneRepeat_When_HostRuns_Then_TheOthersAreStillJudged(string name, string fault)
    {
        var fixture = new Fixture();
        fixture.Ledger.Faults[$"{Run}/C1/r2/producer-subject/{PodName(2)}/{name}"] = fault;
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal("invalid", fixture.Receipt.GetProperty("status").GetString());
        Assert.Equal(["complete_valid", "invalid", "complete_valid", "complete_valid", "complete_valid"], fixture.Statuses);
        Assert.Equal(["publication_incomplete"], fixture.Candidate.GetProperty("repeats")[1].GetProperty("reasons").EnumerateArray().Select(reason => reason.GetString()));
    }

    // A read that never returns is cancelled at 30 seconds; observations are recorded outside ReadAsync's catch block.
    [Theory]
    [InlineData("manifest.json")]
    [InlineData("completion.json")]
    [InlineData("journal.jsonl")]
    public async Task Given_AReadThatNeverReturns_When_HostRuns_Then_TheReadIsCancelledAtThirtySeconds(string name)
    {
        var fixture = new Fixture();
        var observations = new List<StalledReadObservation>();
        Assert.Equal(1, await fixture.RunWithStallingReadAsync($"{Run}/C1/r2/producer-subject/{PodName(2)}/{name}", observations));
        Assert.Equal("invalid", fixture.Receipt.GetProperty("status").GetString());
        Assert.Equal(["complete_valid", "invalid", "complete_valid", "complete_valid", "complete_valid"], fixture.Statuses);
        Assert.Equal(["publication_incomplete"], fixture.Candidate.GetProperty("repeats")[1].GetProperty("reasons").EnumerateArray().Select(reason => reason.GetString()));
        StalledReadObservation observation = Assert.Single(observations);
        Assert.False(observation.CancelledBeforeDeadline);
        Assert.True(observation.CancelledAtDeadline);
    }

    [Fact]
    public async Task Given_AnObservedRepeatWithoutAPodName_When_HostRuns_Then_ItsPublicationIsIncomplete()
    {
        var fixture = new Fixture(pods: [Pod(1) with { PodName = null }, Pod(2), Pod(3), Pod(4), Pod(5)]);
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal("invalid", fixture.Receipt.GetProperty("status").GetString());
        Assert.Equal(["publication_incomplete"], fixture.Candidate.GetProperty("repeats")[0].GetProperty("reasons").EnumerateArray().Select(reason => reason.GetString()));
    }

    // Half of a surrogate pair is valid JSON syntax, but reading it as text throws.
    [Theory]
    [InlineData("manifest", "pod_uid", "publication_incomplete")]
    [InlineData("manifest", "journal_status", "publication_incomplete")]
    [InlineData("completion", "run_id", "publication_incomplete")]
    [InlineData("registration", "pod_uid", "journal_invalid")]
    [InlineData("registration", "instance_id", "journal_invalid")]
    public async Task Given_TextThatCannotBeRead_When_HostRuns_Then_OnlyItsRepeatIsInvalid(string source, string key, string reason)
    {
        var fixture = new Fixture();
        fixture.BreakText(2, source, key);
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal("invalid", fixture.Receipt.GetProperty("status").GetString());
        Assert.Equal(["complete_valid", "invalid", "complete_valid", "complete_valid", "complete_valid"], fixture.Statuses);
        Assert.Contains(reason, fixture.Candidate.GetProperty("repeats")[1].GetProperty("reasons").EnumerateArray().Select(value => value.GetString()));
    }

    // The receipt says that the judge finished, so none may follow a failed write.
    [Theory]
    [InlineData("candidate.json", 0)]
    [InlineData("judge-completion.json", 1)]
    public async Task Given_AFailedWrite_When_HostRuns_Then_TheJobFailsWithoutAReceipt(string name, int written)
    {
        var fixture = new Fixture();
        fixture.Store.Failing = name;
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal(written, fixture.Store.Files.Count);
        Assert.Contains("dispose", fixture.Events);
    }

    [Fact]
    public async Task Given_AHostThatDoesNotStop_When_HostRuns_Then_TheJobFailsWithoutAReceipt()
    {
        var fixture = new Fixture(failStop: true);
        Assert.Equal(1, await fixture.RunAsync());
        Assert.Equal(["candidate", "stop", "dispose"], fixture.Events);
    }

    [Fact]
    public async Task Given_RefusedSettings_When_HostRuns_Then_TheJobFailsAndWritesNothing()
    {
        // The test process has none of the required settings.
        Assert.Equal(1, await ProducerSubjectJudgeHost.RunAsync());
        Assert.Equal(2, ProducerSubjectJudgeHost.ValidateConfiguration());
    }

    // The producer records the settings its client factory gives it. If the resolver gave others, every repeat of a
    // real run would be `configuration_mismatch`.
    [Fact]
    public async Task Given_TheProducersOwnClientFactory_When_SettingsAreResolved_Then_TheyAreTheSame()
    {
        ProducerSubjectJudgeOptions options = ProducerSubjectJudgeOptions.Read(ProducerSubjectFixture.Environment());
        LoadedScenario scenario = await Fixture.Loader(options).LoadAsync("K03-producer", TestContext.Current.CancellationToken);
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, value => { value.NamespaceName = Namespace; value.ClientId = PodName(); });
        using ServiceProvider provider = services.BuildServiceProvider();
        var produced = provider.GetRequiredService<KafkaConfigurationFactory>().CreateLoadGenProducer().Configuration.ToDictionary(StringComparer.Ordinal);
        var resolved = new ProducerSubjectSettingsResolver(options).Resolve(scenario, PodName());
        Assert.Equal(produced.OrderBy(pair => pair.Key, StringComparer.Ordinal), resolved.OrderBy(pair => pair.Key, StringComparer.Ordinal));
        Assert.Equal("1048576", resolved["queue.buffering.max.kbytes"]);
    }

    internal sealed class Fixture
    {
        private readonly ProducerSubjectJudgeOptions options;
        private readonly ManualKafkaTimeProvider clock = new();
        private readonly bool failStop;

        internal Fixture(string phase = "C1", IEnumerable<ProducerSubjectPodEvidence>? pods = null, Func<int, string>? native = null, bool failStop = false,
            string scenario = "K03-producer", string? queueLimit = null)
        {
            options = ProducerSubjectJudgeOptions.Read(ProducerSubjectFixture.Environment(phase, pods, scenario));
            this.failStop = failStop;
            Ledger = new(clock);
            Store = new(Events);
            LoadedScenario loaded = Loader(options).LoadAsync(scenario, TestContext.Current.CancellationToken).AsTask().GetAwaiter().GetResult();
            for (int repeat = 1; repeat <= 5; repeat++)
            {
                string pod = PodName(repeat, phase), root = $"{Run}/{phase}/r{repeat}/producer-subject/{pod}/";
                var settings = new Dictionary<string, string>(new ProducerSubjectSettingsResolver(options).Resolve(loaded, pod), StringComparer.Ordinal);
                if (queueLimit is not null) settings["queue.buffering.max.kbytes"] = queueLimit;
                JournalBuilder journal = JournalBuilder.Started(repeat, phase, settings, native: native?.Invoke(repeat) ?? Native, scenario: scenario)
                    .Memory(("memory_current", 1)).Statistics(("learned", "UP")).ClientError("Local_Transport");
                ProducerSubjectPublication publication = Publish(journal.Build(), repeat, phase, scenario: scenario);
                Ledger.Files[root + "manifest.json"] = publication.Manifest!;
                Ledger.Files[root + "completion.json"] = publication.Completion!;
                Ledger.Files[root + "journal.jsonl"] = publication.Journal!;
            }
        }

        internal List<string> Events { get; } = [];
        internal Ledger Ledger { get; }
        internal Store Store { get; }
        internal JsonElement Candidate => Read("candidate.json");
        internal JsonElement Receipt => Read("judge-completion.json");
        internal IEnumerable<string?> Statuses => Candidate.GetProperty("repeats").EnumerateArray().Select(repeat => repeat.GetProperty("status").GetString());

        internal static ScenarioLoader Loader(ProducerSubjectJudgeOptions options)
        {
            var load = new ScenarioLoadOptions();
            options.CopyTo(load);
            return new(new FileSystemScenarioSource(AppContext.BaseDirectory), Microsoft.Extensions.Options.Options.Create(load));
        }

        /// <summary>Replaces one text value with half of a surrogate pair and binds the changed bytes, so nothing else is wrong.</summary>
        internal void BreakText(int repeat, string source, string key)
        {
            string root = $"{Run}/{options.Phase}/r{repeat}/producer-subject/{PodName(repeat, options.Phase)}/";
            // Three times the old length: a comparison returns false without reading a value too short or too long to match.
            byte[] Break(byte[] content) => Encoding.UTF8.GetBytes(new Regex($"\"{key}\":\"([^\"]*)\"").Replace(Encoding.UTF8.GetString(content),
                match => $"\"{key}\":\"{string.Concat(Enumerable.Repeat("\\ud800", match.Groups[1].Length / 2))}\"", 1));
            byte[] journal = Ledger.Files[root + "journal.jsonl"];
            if (source == "registration") journal = Break(journal);
            ProducerSubjectPublication publication = Publish(journal, repeat, options.Phase);
            byte[] manifest = publication.Manifest!, completion = publication.Completion!;
            if (source == "manifest")
            {
                manifest = Break(manifest);
                completion = Publish(journal, repeat, options.Phase, completion: value => value["manifest_sha256"] = Hash(manifest)).Completion!;
            }
            if (source == "completion") completion = Break(completion);
            Ledger.Files[root + "manifest.json"] = manifest;
            Ledger.Files[root + "completion.json"] = completion;
            Ledger.Files[root + "journal.jsonl"] = journal;
        }

        internal Task<int> RunAsync() => ProducerSubjectJudgeHost.RunAsync(() =>
        {
            var handler = new ProducerSubjectJudgeHandler(options, Ledger, Store, Loader(options), new(options), clock);
            return new TestHost(new ServiceCollection().AddSingleton(options).AddSingleton<TimeProvider>(clock).AddSingleton<IVerifierArtifactStore>(Store)
                .AddSingleton<IHostApplicationLifetime>(new Lifetime()).AddSingleton(handler).BuildServiceProvider(), Events, failStop);
        });

        internal Task<int> RunWithStallingReadAsync(string targetPath, List<StalledReadObservation> observations) => ProducerSubjectJudgeHost.RunAsync(() =>
        {
            var handler = new ProducerSubjectJudgeHandler(options, new StallingLedger(Ledger, clock, targetPath, observations), Store, Loader(options), new(options), clock);
            return new TestHost(new ServiceCollection().AddSingleton(options).AddSingleton<TimeProvider>(clock).AddSingleton<IVerifierArtifactStore>(Store)
                .AddSingleton<IHostApplicationLifetime>(new Lifetime()).AddSingleton(handler).BuildServiceProvider(), Events, failStop);
        });

        private JsonElement Read(string name)
        {
            using JsonDocument document = JsonDocument.Parse(Store.Files[$"{Run}/{options.Phase}/{name}"]);
            return document.RootElement.Clone();
        }
    }

    internal sealed class Ledger(ManualKafkaTimeProvider clock) : IProducerSubjectLedger
    {
        internal Dictionary<string, byte[]> Files { get; } = new(StringComparer.Ordinal);
        internal Dictionary<string, string> Faults { get; } = new(StringComparer.Ordinal);
        internal List<string> Reads { get; } = [];

        public Task<byte[]?> ReadAsync(string path, long maximum, CancellationToken token)
        {
            Reads.Add(path);
            Assert.Equal(path.EndsWith("journal.jsonl", StringComparison.Ordinal) ? 67108864 : 65536, maximum);
            switch (Faults.GetValueOrDefault(path))
            {
                case "missing": return Task.FromResult<byte[]?>(null);
                case "throws": throw new RequestFailedException(503, "synthetic");
                case "over_limit": throw new InvalidDataException("verifier_input_byte_limit_exceeded");
                case "never_returns":
                    clock.Advance(29999);
                    Assert.False(token.IsCancellationRequested);
                    clock.Advance(1);
                    Assert.True(token.IsCancellationRequested);
                    return new TaskCompletionSource<byte[]?>().Task;
                default: return Task.FromResult(Files.GetValueOrDefault(path));
            }
        }
    }

    internal sealed record StalledReadObservation(bool CancelledBeforeDeadline, bool CancelledAtDeadline);

    private sealed class StallingLedger(IProducerSubjectLedger inner, ManualKafkaTimeProvider clock, string targetPath, List<StalledReadObservation> observations) : IProducerSubjectLedger
    {
        public Task<byte[]?> ReadAsync(string path, long maximum, CancellationToken token)
        {
            if (!string.Equals(path, targetPath, StringComparison.Ordinal)) return inner.ReadAsync(path, maximum, token);
            clock.Advance(29999);
            bool cancelledBeforeDeadline = token.IsCancellationRequested;
            clock.Advance(1);
            bool cancelledAtDeadline = token.IsCancellationRequested;
            observations.Add(new(cancelledBeforeDeadline, cancelledAtDeadline));
            return cancelledAtDeadline ? new TaskCompletionSource<byte[]?>().Task : Task.FromResult<byte[]?>(null);
        }
    }

    internal sealed class Store(List<string> events) : IVerifierArtifactStore
    {
        internal Dictionary<string, byte[]> Files { get; } = new(StringComparer.Ordinal);
        internal string? Failing { get; set; }
        public Task<byte[]?> ReadAsync(string name, CancellationToken cancellationToken) => throw new InvalidOperationException("The judge must not read its own container");
        public Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken) => throw new InvalidOperationException("The judge must not list blobs");

        public Task CreateAsync(string name, byte[] content, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (Failing is not null && name.EndsWith(Failing, StringComparison.Ordinal)) throw new IOException("synthetic_failure");
            if (!Files.TryAdd(name, content)) throw new IOException("synthetic_duplicate_blob");
            events.Add(name.EndsWith("judge-completion.json", StringComparison.Ordinal) ? "receipt" : "candidate");
            return Task.CompletedTask;
        }
    }

    private sealed class Lifetime : IHostApplicationLifetime
    {
        public CancellationToken ApplicationStarted => CancellationToken.None;
        public CancellationToken ApplicationStopping => CancellationToken.None;
        public CancellationToken ApplicationStopped => CancellationToken.None;
        public void StopApplication() { }
    }

    private sealed class TestHost(ServiceProvider provider, List<string> events, bool failStop) : IHost
    {
        public IServiceProvider Services => provider;
        public Task StartAsync(CancellationToken cancellationToken = default) => Task.CompletedTask;
        public Task StopAsync(CancellationToken cancellationToken = default)
        {
            events.Add("stop");
            return failStop ? Task.FromException(new IOException("synthetic_failure")) : Task.CompletedTask;
        }
        public void Dispose() { events.Add("dispose"); provider.Dispose(); }
    }
}
