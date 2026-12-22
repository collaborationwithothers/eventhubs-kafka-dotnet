using System.Collections.Immutable;
using System.Text;
using Parchwell.LoadGen.Run.Contracts;
using Parchwell.LoadGen.Run.Execution;
using Parchwell.LoadGen.Run.Publication;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class LoadGenRehearsalStoresTests : IDisposable
{
    private readonly string _root = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-stores-" + Guid.NewGuid().ToString("N"));
    private readonly string _output = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-output-" + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        if (Directory.Exists(_root)) Directory.Delete(_root, recursive: true);
        if (Directory.Exists(_output)) Directory.Delete(_output, recursive: true);
    }

    private static ProducerRunContext Context() => new(
        new RunIdentity("C01", "C0", "run-1", "pod-1", "pod-1", "pod-1"), "C0", 1, "run-1-c0-r1-loadgen", "pod-1", "uid-1", new string('a', 40));

    private static ProducerLifecycleOptions Options(string output) =>
        new("https://rehearsal.blob.core.windows.net", "ledger", TimeSpan.FromSeconds(3), TimeSpan.FromSeconds(3), 1_000_000, 8_000_000, output);

    // The verifier reads these objects by name, so the file store must hold exactly the Blob form's names and bytes.
    [Fact]
    public async Task Given_Context_When_RegisteredAndCompleted_Then_LedgerHoldsTheBlobFormObjectsCreateOnly()
    {
        var store = new RehearsalFileStore(_root);
        var lifecycle = new RehearsalProducerRunLifecycle(store);
        ProducerRunContext context = Context();

        await lifecycle.RegisterAsync(context, Options(_output), TestContext.Current.CancellationToken);
        await lifecycle.WriteCompletionAsync(context, Options(_output), TestContext.Current.CancellationToken);

        Assert.Equal(BlobProducerRunLifecycle.SerializeRegistration(context),
            await File.ReadAllBytesAsync(Path.Combine(_root, "ledger", "run-1", "C0", "r1", "producer", "pod-1", "registration.json"), TestContext.Current.CancellationToken));
        Assert.Equal(BlobProducerRunLifecycle.SerializeCompletion(context),
            await File.ReadAllBytesAsync(Path.Combine(_root, "ledger", "run-1", "C0", "r1", "producer", "pod-1", "completion.json"), TestContext.Current.CancellationToken));
        await Assert.ThrowsAsync<IOException>(() => lifecycle.RegisterAsync(context, Options(_output), TestContext.Current.CancellationToken));
        await Assert.ThrowsAsync<IOException>(() => lifecycle.WriteCompletionAsync(context, Options(_output), TestContext.Current.CancellationToken));
    }

    // The publisher's uploads are create-only in Azure, so the rehearsal's store must refuse a second one too.
    [Fact]
    public async Task Given_APublishedSubjectObject_When_CreatedAgain_Then_TheLedgerStoreRefuses()
    {
        var store = new RehearsalProducerSubjectStore(new RehearsalFileStore(_root));

        await store.CreateAsync("run-1/C0/r1/producer-subject/pod-1/manifest.json", "{}"u8.ToArray(), TestContext.Current.CancellationToken);

        Assert.True(File.Exists(Path.Combine(_root, "ledger", "run-1", "C0", "r1", "producer-subject", "pod-1", "manifest.json")));
        await Assert.ThrowsAsync<IOException>(() => store.CreateAsync("run-1/C0/r1/producer-subject/pod-1/manifest.json",
            "{}"u8.ToArray(), TestContext.Current.CancellationToken));
    }

    // A second host lists and reads the first host's objects through the predecessor source, as B10's second Job does.
    [Fact]
    public async Task Given_RegisteredProducer_When_PredecessorSourceListsAndReads_Then_SeesTheSameObjectsInOrder()
    {
        var store = new RehearsalFileStore(_root);
        var lifecycle = new RehearsalProducerRunLifecycle(store);
        ProducerRunContext context = Context();
        await lifecycle.WriteCompletionAsync(context, Options(_output), TestContext.Current.CancellationToken);
        await lifecycle.RegisterAsync(context, Options(_output), TestContext.Current.CancellationToken);
        var source = new RehearsalPredecessorEvidenceSource(store);

        IReadOnlyList<string> names = await source.ListAsync("run-1/C0/r1/producer/", TestContext.Current.CancellationToken);

        Assert.Equal(["run-1/C0/r1/producer/pod-1/completion.json", "run-1/C0/r1/producer/pod-1/registration.json"], names);
        Assert.Equal(BlobProducerRunLifecycle.SerializeRegistration(context),
            await source.ReadAsync(names[1], 65536, TestContext.Current.CancellationToken));
        await Assert.ThrowsAsync<InvalidDataException>(() => source.ReadAsync(names[1], 10, TestContext.Current.CancellationToken));
    }

    // Native monitoring objects are create-only, so a repeated name must fail instead of replacing the first object.
    [Fact]
    public async Task Given_NativeMonitoringObject_When_CreatedTwice_Then_SecondFailsAndFirstStays()
    {
        var store = new RehearsalNativeMonitoringStore(new RehearsalFileStore(_root));

        await store.CreateAsync("run/index.json", Encoding.UTF8.GetBytes("first"), TestContext.Current.CancellationToken);
        await Assert.ThrowsAsync<IOException>(() => store.CreateAsync("run/index.json", Encoding.UTF8.GetBytes("second"), TestContext.Current.CancellationToken));

        Assert.Equal("first", await File.ReadAllTextAsync(Path.Combine(_root, "native-monitoring", "run", "index.json"), TestContext.Current.CancellationToken));
    }

    // A failed run still leaves its bounded snapshots and names every snapshot it could not take.
    [Fact]
    public async Task Given_FailedRunWithTwoSnapshots_When_DiagnosticsPublished_Then_SnapshotsStoredAndGapsNamed()
    {
        Directory.CreateDirectory(_output);
        await File.WriteAllTextAsync(Path.Combine(_output, "ledger.jsonl"), "rows", TestContext.Current.CancellationToken);
        await File.WriteAllTextAsync(Path.Combine(_output, "manifest.json"), "{}", TestContext.Current.CancellationToken);
        var lifecycle = new RehearsalProducerRunLifecycle(new RehearsalFileStore(_root));
        ProducerRunContext context = Context();

        BlobProducerRunLifecycle.DiagnosticPublicationException failure = await Assert.ThrowsAsync<BlobProducerRunLifecycle.DiagnosticPublicationException>(
            () => lifecycle.PublishDiagnosticsAsync(context, result: null, Options(_output), TestContext.Current.CancellationToken));

        Assert.Equal(["statistics.jsonl:missing", "request-lifecycle.jsonl:missing", "capabilities.json:missing"], failure.Gaps);
        string diagnostics = Path.Combine(_root, "ledger", "run-1", "C0", "r1", "producer", "pod-1", "diagnostics");
        Assert.Equal("rows", await File.ReadAllTextAsync(Path.Combine(diagnostics, "ledger.jsonl"), TestContext.Current.CancellationToken));
        Assert.Equal("{}", await File.ReadAllTextAsync(Path.Combine(diagnostics, "manifest.json"), TestContext.Current.CancellationToken));
    }

    // Evidence expectations decide what the published payloads must prove, so a result without them is refused, as
    // BlobRunArtifactPublisher does, before anything is written.
    [Fact]
    public async Task Given_ResultWithoutEvidenceExpectations_When_Published_Then_RefusedAndNothingWritten()
    {
        var publisher = new RehearsalRunArtifactPublisher(new RehearsalFileStore(_root));
        var identity = new RunIdentity("C01", "C0", "run-1", "pod-1", "pod-1", "pod-1");
        var manifest = new RunManifest(1, identity, "generator", 0, 0, [], 1, 0, "complete", true, null, [],
            ImmutableDictionary<string, string>.Empty, ImmutableDictionary<string, string>.Empty, []);
        var result = new RunExecutionResult(0, manifest, ImmutableDictionary<string, string>.Empty);

        InvalidDataException failure = await Assert.ThrowsAsync<InvalidDataException>(() => publisher.PublishAsync(result,
            new RunPublicationOptions("https://rehearsal.blob.core.windows.net", "ledger", TimeSpan.FromSeconds(3), 1_000_000, 8_000_000) { Context = Context() },
            TestContext.Current.CancellationToken));

        Assert.Equal("publication_evidence_expectations_missing", failure.Message);
        Assert.False(Directory.Exists(Path.Combine(_root, "ledger")));
    }
}
#pragma warning restore CA1707
