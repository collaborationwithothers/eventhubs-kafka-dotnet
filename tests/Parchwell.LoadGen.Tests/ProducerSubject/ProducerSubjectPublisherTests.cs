using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerSubjectPublisherTests : IDisposable
{
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();
    private readonly ManualClock clock = new();
    private readonly RecordingStore store = new();

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private ProducerSubjectPaths Paths => new(directory, directory);

    private Task PublishAsync(IProducerProcessTable processes) => new ProducerSubjectPublisher(
        ProducerSubjectFixture.Options("publisher"), Paths, new ProducerSubjectCgroup(directory), processes, store, clock,
        (wait, _) => { clock.Advance(wait); return Task.CompletedTask; }).PublishAsync(TestContext.Current.CancellationToken);

    private JsonElement Blob(string name) => JsonDocument.Parse(store.Blobs.Single(blob => blob.Name.EndsWith("/" + name, StringComparison.Ordinal)).Content).RootElement;

    private string[] Names => [.. store.Blobs.Select(blob => blob.Name[(blob.Name.LastIndexOf('/') + 1)..])];

    private void WriteJournal(int bytes)
    {
        using FileStream file = File.Create(Paths.Journal);
        file.SetLength(bytes);
    }

    // The receipt is written last and names the manifest's hash, so a reader knows the publication is whole.
    [Fact]
    public async Task Given_AnEndedProducer_When_Published_Then_JournalManifestAndReceiptInOrder()
    {
        await File.WriteAllTextAsync(Paths.Journal, "{\"kind\":\"registration\"}\n", TestContext.Current.CancellationToken);
        await File.WriteAllTextAsync(Path.Combine(directory, "memory.events"), "oom_kill 0\n", TestContext.Current.CancellationToken);

        await PublishAsync(new ScriptedProcesses(findAfter: 2, new('R', 100), new('S', 100), null));

        Assert.Equal(["registration.json", "journal.jsonl", "manifest.json", "completion.json"], Names);
        Assert.All(store.Blobs, blob => Assert.StartsWith("k03p-1-1/C0/r2/producer-subject/", blob.Name, StringComparison.Ordinal));
        JsonElement manifest = Blob("manifest.json");
        Assert.Equal(["schema_version", "run_id", "scenario_id", "configuration_id", "phase", "repeat", "job_name", "pod_name", "pod_uid",
            "source_commit", "producer_process", "journal_status", "journal_bytes", "journal_sha256", "oom_kill_before", "oom_kill_after"],
            manifest.EnumerateObject().Select(property => property.Name));
        Assert.Equal("ended", manifest.Text("producer_process"));
        Assert.Equal("published", manifest.Text("journal_status"));
        Assert.Equal(24, manifest.Number("journal_bytes"));
        Assert.Equal(Convert.ToHexString(SHA256.HashData(store.Blobs[1].Content)).ToLowerInvariant(), manifest.Text("journal_sha256"));
        Assert.Equal(0, manifest.Number("oom_kill_before"));
        Assert.Equal(Convert.ToHexString(SHA256.HashData(store.Blobs[2].Content)).ToLowerInvariant(), Blob("completion.json").Text("manifest_sha256"));
        Assert.Equal("publisher", Blob("registration.json").Text("role"));
    }

    // A zombie or a reused process ID both mean the producer has ended.
    [Theory]
    [InlineData('Z', 100)]
    [InlineData('R', 101)]
    public async Task Given_ZombieOrReusedId_When_Waiting_Then_TheProducerCountsAsEnded(char state, long start)
    {
        WriteJournal(1);

        await PublishAsync(new ScriptedProcesses(findAfter: 0, new('R', 100), new(state, start)));

        Assert.Equal("ended", Blob("manifest.json").Text("producer_process"));
    }

    // A producer that never appears still leaves evidence.
    [Fact]
    public async Task Given_NoProducerWithinTheLimit_When_Published_Then_NotObservedAndStillPublished()
    {
        WriteJournal(1);

        await PublishAsync(new ScriptedProcesses(findAfter: int.MaxValue));

        Assert.Equal("not_observed", Blob("manifest.json").Text("producer_process"));
        Assert.Equal(TimeSpan.FromSeconds(120), clock.Elapsed);
        Assert.Equal("completion.json", Names[^1]);
    }

    // Enforced check 4: exactly the limit is published, one byte more is named and left out.
    [Theory]
    [InlineData(67108864, "published")]
    [InlineData(67108865, "too_large")]
    [InlineData(null, "missing")]
    public async Task Given_JournalSize_When_Published_Then_ManifestSaysSo(int? bytes, string status)
    {
        if (bytes is { } length) WriteJournal(length);

        await PublishAsync(new ScriptedProcesses(findAfter: 0, (ProducerProcessStatus?)null));

        Assert.Equal(status, Blob("manifest.json").Text("journal_status"));
        Assert.Equal(status == "published", Names.Contains("journal.jsonl"));
        Assert.Equal("completion.json", Names[^1]);
    }

    // Without every upload there is no receipt, so a partial publication cannot pass for a whole one.
    [Theory]
    [InlineData("registration.json")]
    [InlineData("journal.jsonl")]
    [InlineData("manifest.json")]
    [InlineData("completion.json")]
    public async Task Given_AFailingUpload_When_Published_Then_NoReceipt(string failing)
    {
        WriteJournal(1);
        store.Failing = failing;

        await Assert.ThrowsAsync<IOException>(() => PublishAsync(new ScriptedProcesses(findAfter: 0, (ProducerProcessStatus?)null)));

        Assert.DoesNotContain("completion.json", Names);
    }

    // The real /proc reader, against a real child process that exits or is killed. Linux only: there is no /proc elsewhere.
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task Given_ARealProducerProcess_When_ItExitsOrIsKilled_Then_ReceiptIsWritten(bool kill)
    {
        Assert.SkipUnless(OperatingSystem.IsLinux(), "needs /proc");
        WriteJournal(1);
        // A uniquely named link to sleep gives the child a first argument no other process has.
        string executable = Path.Combine(directory, "producer-stand-in");
        File.CreateSymbolicLink(executable, "/bin/sleep");
        using Process child = Process.Start(new ProcessStartInfo(executable, kill ? "60" : "1"))!;
        var publisher = new ProducerSubjectPublisher(ProducerSubjectFixture.Options("publisher"), Paths, new ProducerSubjectCgroup(directory),
            new ProcProducerProcessTable(executable), store, TimeProvider.System, (wait, token) => Task.Delay(wait, token));

        Task publishing = publisher.PublishAsync(TestContext.Current.CancellationToken);
        if (kill)
        {
            await Task.Delay(TimeSpan.FromSeconds(1), TestContext.Current.CancellationToken);
            child.Kill();
        }
        await publishing.WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken);
        await child.WaitForExitAsync(TestContext.Current.CancellationToken);

        Assert.Equal("ended", Blob("manifest.json").Text("producer_process"));
        Assert.Equal("completion.json", Names[^1]);
    }

    // The name in parentheses may itself hold spaces and parentheses, which must not shift the fields.
    [Fact]
    public void Given_AStatLineWithAnAwkwardName_When_Read_Then_StateAndStartTimeAreTaken()
    {
        Directory.CreateDirectory(Path.Combine(directory, "41"));
        File.WriteAllText(Path.Combine(directory, "41", "stat"), "41 (a) b) Z 1 1 1 0 -1 0 0 0 0 0 0 0 0 0 20 0 1 0 987654 0 0\n");
        File.WriteAllText(Path.Combine(directory, "41", "cmdline"), "/app/Parchwell.LoadGen\0--k03-producer\0");
        var table = new ProcProducerProcessTable(ProcProducerProcessTable.ProducerExecutable, directory);

        Assert.Equal(41, table.FindProducer());
        Assert.Equal(new ProducerProcessStatus('Z', 987654), table.Read(41));
        Assert.Null(table.Read(42));
    }

    // Issue #1051 (R1): publication stays pending while the producer is still running, and reads the journal only after it ends.
    [Fact]
    public async Task Given_ARunningProducer_When_Publishing_Then_PublicationWaitsUntilTheProducerEnds()
    {
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;
        var poll1Started = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var releasePoll1 = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var poll2Started = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var releasePoll2 = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        int pollCount = 0;

        var publisher = new ProducerSubjectPublisher(
            ProducerSubjectFixture.Options("publisher"), Paths, new ProducerSubjectCgroup(directory),
            new ScriptedProcesses(findAfter: 0, new('R', 100), new('S', 100), null), store, clock,
            async (wait, token) =>
            {
                clock.Advance(wait);
                int poll = ++pollCount;
                if (poll == 1)
                {
                    poll1Started.SetResult();
                    await releasePoll1.Task.WaitAsync(token).ConfigureAwait(false);
                }
                else if (poll == 2)
                {
                    poll2Started.SetResult();
                    await releasePoll2.Task.WaitAsync(token).ConfigureAwait(false);
                    await File.WriteAllTextAsync(Paths.Journal, "{\"kind\":\"registration\"}\n", token).ConfigureAwait(false);
                }
            });

        Task publishing = publisher.PublishAsync(cancellationToken);

        await poll1Started.Task.WaitAsync(TimeSpan.FromSeconds(30), cancellationToken);
        Assert.False(publishing.IsCompleted);
        Assert.Equal(["registration.json"], Names);
        releasePoll1.SetResult();

        await poll2Started.Task.WaitAsync(TimeSpan.FromSeconds(30), cancellationToken);
        Assert.False(publishing.IsCompleted);
        Assert.Equal(["registration.json"], Names);
        releasePoll2.SetResult();

        await publishing.WaitAsync(TimeSpan.FromSeconds(30), cancellationToken);

        Assert.Equal(2, pollCount);
        Assert.Equal(TimeSpan.FromMilliseconds(500), clock.Elapsed);
        Assert.Equal(["registration.json", "journal.jsonl", "manifest.json", "completion.json"], Names);
        JsonElement manifest = Blob("manifest.json");
        Assert.Equal("ended", manifest.Text("producer_process"));
        Assert.Equal("published", manifest.Text("journal_status"));
        Assert.Equal(24, manifest.Number("journal_bytes"));
    }

    private sealed class RecordingStore : IProducerSubjectStore
    {
        internal List<(string Name, byte[] Content)> Blobs { get; } = [];
        internal string? Failing { get; set; }

        public Task CreateAsync(string name, ReadOnlyMemory<byte> content, CancellationToken cancellationToken)
        {
            if (Failing is not null && name.EndsWith("/" + Failing, StringComparison.Ordinal)) throw new IOException("synthetic_upload_failure");
            Blobs.Add((name, content.ToArray()));
            return Task.CompletedTask;
        }
    }

    /// <summary>Finds process 41 after some empty searches, then reports each scripted status once, the last for ever.</summary>
    private sealed class ScriptedProcesses(int findAfter, params ProducerProcessStatus?[] statuses) : IProducerProcessTable
    {
        private int searches;
        private int reads;

        public int? FindProducer() => searches++ >= findAfter ? 41 : null;

        public ProducerProcessStatus? Read(int pid) =>
            statuses.Length == 0 ? null : statuses[Math.Min(reads++, statuses.Length - 1)];
    }
}
#pragma warning restore CA1707
