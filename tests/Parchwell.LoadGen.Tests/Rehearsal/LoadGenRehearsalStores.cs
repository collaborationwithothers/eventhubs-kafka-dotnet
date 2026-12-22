using System.Collections.Immutable;
using System.Globalization;
using System.Reflection;
using System.Security.Cryptography;
using Parchwell.Kafka.Statistics;
using Parchwell.LoadGen.ProducerSubject;
using Parchwell.LoadGen.Run.Contracts;
using Parchwell.LoadGen.Run.Execution;
using Parchwell.LoadGen.Run.Ledger;
using Parchwell.LoadGen.Run.Publication;
using Parchwell.LoadGen.Run.Restart;

namespace Parchwell.LoadGen.Tests.Rehearsal;

// The four classes below are the file-backed forms of the load generator's four store interfaces. Each writes
// the object names that its Blob form writes (BlobRunArtifactPublisher, BlobProducerRunLifecycle,
// BlobPredecessorEvidenceSource, NativeMonitoringBlobStore), so the verifier reads them unchanged. Where a Blob
// class validates a result before it uploads, the same check runs here, with the production helpers where they
// are reachable.

/// <summary>Publishes the accepted run artifacts to <c>ledger/&lt;publication prefix&gt;/</c>, index last.</summary>
internal sealed class RehearsalRunArtifactPublisher(RehearsalFileStore store) : IRunArtifactPublisher
{
    private const string Container = "ledger";
    private static readonly MethodInfo SerializeIndex = typeof(BlobRunArtifactPublisher)
        .GetMethod("SerializeIndex", BindingFlags.Static | BindingFlags.NonPublic)
        ?? throw new MissingMethodException("BlobRunArtifactPublisher.SerializeIndex");

    public bool IsAvailable => true;

    public async Task PublishAsync(RunExecutionResult result, RunPublicationOptions options,
        CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(result);
        ArgumentNullException.ThrowIfNull(options);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(options.MaxArtifactBytes);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(options.MaxAggregateArtifactBytes);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(options.MaxArtifactBytes, (long)int.MaxValue);
        if (!StringComparer.Ordinal.Equals(options.Container, Container))
            throw new ArgumentException("publication_container_must_be_ledger", nameof(options));
        ValidateSuccessfulResult(result);
        ProducerRunContext context = options.Context
            ?? throw new InvalidOperationException("rehearsal_publication_requires_producer_context");
        context.Validate();
        if (context.Identity != result.Manifest.Identity) throw new InvalidDataException("publication_context_identity_mismatch");
        ValidateRestartRole(context, result.Manifest);

        ImmutableArray<BlobRunArtifactPublisher.ArtifactSource> sources =
            await BlobRunArtifactPublisher.OpenAndHashSourcesAsync(result, options, cancellationToken).ConfigureAwait(false);
        try
        {
            var payloads = new Dictionary<string, byte[]>(StringComparer.Ordinal);
            foreach (BlobRunArtifactPublisher.ArtifactSource source in sources)
            {
                byte[] bytes = await File.ReadAllBytesAsync(source.Path, cancellationToken).ConfigureAwait(false);
                string hash = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
                if (bytes.LongLength != source.Length || !StringComparer.Ordinal.Equals(hash, source.Sha256))
                    throw new InvalidDataException("publication_artifact_mutated_during_validation:" + source.Name);
                payloads.Add(source.Name, bytes);
            }
            RunManifest persisted = RunArtifactIndexReader.ValidatePayloadSemantics(result.Manifest.Identity,
                result.EvidenceExpectations!, payloads, options.MaxArtifactBytes, cancellationToken);
            ValidatePersistedManifest(result, payloads["manifest.json"], persisted, options);

            string localIndexPath = Path.Combine(Path.GetDirectoryName(sources[0].Path)!, "index.json");
            if (File.Exists(localIndexPath)) throw new IOException("publication_local_index_already_exists");
            byte[] indexBytes = (byte[])SerializeIndex.Invoke(null, [result, sources])!;
            if (indexBytes.LongLength > options.MaxArtifactBytes)
                throw new InvalidDataException("publication_index_exceeds_artifact_byte_limit");
            long aggregate = sources.Sum(source => source.Length) + indexBytes.LongLength;
            if (aggregate > options.MaxAggregateArtifactBytes)
                throw new InvalidDataException("publication_aggregate_byte_limit_exceeded");

            string prefix = context.PublicationPrefix.TrimEnd('/');
            foreach (BlobRunArtifactPublisher.ArtifactSource source in sources)
                await store.UploadAsync(Container, prefix + "/" + source.Name, payloads[source.Name], ifNoneMatch: true, cancellationToken).ConfigureAwait(false);
            await using (var localIndex = new FileStream(localIndexPath, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                await localIndex.WriteAsync(indexBytes, cancellationToken).ConfigureAwait(false);
            await store.UploadAsync(Container, prefix + "/index.json", indexBytes, ifNoneMatch: true, cancellationToken).ConfigureAwait(false);
        }
        finally
        {
            foreach (BlobRunArtifactPublisher.ArtifactSource source in sources) await source.Stream.DisposeAsync().ConfigureAwait(false);
        }
    }

    // ADR-021: only B10's second load generator Job publishes a restart manifest, naming the predecessor it read.
    private static void ValidateRestartRole(ProducerRunContext context, RunManifest manifest)
    {
        bool restartJob = context.IsRestartInstance;
        if (restartJob != (manifest.Restart is not null) || (restartJob &&
                !StringComparer.Ordinal.Equals(context.PredecessorInstanceId, manifest.Restart!.PredecessorInstanceId)))
            throw new InvalidDataException("publication_restart_role_mismatch");
    }

    private static void ValidateSuccessfulResult(RunExecutionResult result)
    {
        ArgumentNullException.ThrowIfNull(result.Manifest);
        ArgumentNullException.ThrowIfNull(result.ArtifactPaths);
        if (result.EvidenceExpectations is null) throw new InvalidDataException("publication_evidence_expectations_missing");
        result.Manifest.Identity.Validate();
        if (result.ExitCode != 0 || result.Manifest.WorkerStatus != "complete" || !result.Manifest.BookkeepingComplete)
            throw new InvalidDataException("publication_requires_complete_worker_and_bookkeeping");
        LedgerValidator.ValidateManifest(result.Manifest);
    }

    private static void ValidatePersistedManifest(RunExecutionResult result, byte[] actual, RunManifest manifest,
        RunPublicationOptions options)
    {
        byte[] expected = LedgerValidator.SerializeManifest(result.Manifest, (int)options.MaxArtifactBytes);
        if (actual.LongLength != expected.LongLength + 1 || actual[^1] != (byte)'\n' ||
            !expected.AsSpan().SequenceEqual(actual.AsSpan(0, actual.Length - 1)) ||
            manifest.Identity != result.Manifest.Identity || manifest.WorkerStatus != "complete" || !manifest.BookkeepingComplete)
            throw new InvalidDataException("publication_persisted_manifest_mismatch");
    }
}

/// <summary>Writes the registration and completion records and the bounded failure diagnostics under <c>ledger/</c>.</summary>
internal sealed class RehearsalProducerRunLifecycle(RehearsalFileStore store) : IProducerRunLifecycle
{
    private const string Container = "ledger";
    private const int MaximumRecordBytes = 65536;
    private static readonly string[] PayloadNames = ["ledger.jsonl", "manifest.json", "statistics.jsonl", "request-lifecycle.jsonl", "capabilities.json"];

    public Task RegisterAsync(ProducerRunContext context, ProducerLifecycleOptions options, CancellationToken cancellationToken)
    {
        ValidateOptions(options);
        ArgumentNullException.ThrowIfNull(context);
        // ADR-021: the second B10 instance's marker names the first instance; no other marker names one.
        if (context.IsRestartInstance != (context.PredecessorInstanceId is not null))
            throw new InvalidDataException("producer_registration_predecessor_mismatch");
        context.Validate();
        return CreateRecordAsync(context.RegistrationPath, BlobProducerRunLifecycle.SerializeRegistration(context), cancellationToken);
    }

    public Task WriteCompletionAsync(ProducerRunContext context, ProducerLifecycleOptions options, CancellationToken cancellationToken)
    {
        ValidateOptions(options);
        ArgumentNullException.ThrowIfNull(context);
        context.Validate();
        return CreateRecordAsync(context.CompletionPath, BlobProducerRunLifecycle.SerializeCompletion(context), cancellationToken);
    }

    public async Task PublishDiagnosticsAsync(ProducerRunContext context, RunExecutionResult? result,
        ProducerLifecycleOptions options, CancellationToken cancellationToken)
    {
        ValidateOptions(options);
        ArgumentNullException.ThrowIfNull(context);
        var snapshots = new List<(string Name, byte[] Bytes)>();
        var gaps = new List<string>();
        long aggregate = 0;
        bool aggregateLimitReached = false;
        foreach (string name in PayloadNames)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (aggregateLimitReached)
            {
                gaps.Add($"{name}:aggregate_limit");
                continue;
            }
            string path = Path.Combine(options.OutputRoot, name);
            if (result is not null)
            {
                if (!result.ArtifactPaths.TryGetValue(name, out string? artifactPath) &&
                    !result.ArtifactPaths.TryGetValue(Path.GetFileNameWithoutExtension(name), out artifactPath))
                {
                    gaps.Add($"{name}:missing");
                    continue;
                }
                if (artifactPath is null)
                {
                    gaps.Add($"{name}:missing");
                    continue;
                }
                path = artifactPath;
            }
            try
            {
                byte[] bytes = await File.ReadAllBytesAsync(path, cancellationToken).ConfigureAwait(false);
                if (bytes.LongLength > options.MaxArtifactBytes)
                {
                    gaps.Add($"{name}:oversized");
                    continue;
                }
                aggregate = checked(aggregate + bytes.LongLength);
                if (aggregate > options.MaxAggregateArtifactBytes)
                {
                    gaps.Add($"{name}:aggregate_limit");
                    aggregateLimitReached = true;
                    continue;
                }
                snapshots.Add((name, bytes));
            }
            catch (FileNotFoundException) { gaps.Add($"{name}:missing"); }
            catch (DirectoryNotFoundException) { gaps.Add($"{name}:missing"); }
            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException) { gaps.Add($"{name}:snapshot_failed"); }
        }
        foreach ((string name, byte[] bytes) in snapshots)
        {
            cancellationToken.ThrowIfCancellationRequested();
            try { await store.UploadAsync(Container, context.DiagnosticsPrefix + name, bytes, ifNoneMatch: true, cancellationToken).ConfigureAwait(false); }
            catch (IOException) { gaps.Add($"{name}:upload_failed"); }
        }
        if (gaps.Count > 0) throw new BlobProducerRunLifecycle.DiagnosticPublicationException(gaps);
    }

    private Task CreateRecordAsync(string path, byte[] bytes, CancellationToken cancellationToken) =>
        bytes.Length > MaximumRecordBytes
            ? throw new InvalidDataException("producer_lifecycle_record_too_large")
            : store.UploadAsync(Container, path, bytes, ifNoneMatch: true, cancellationToken);

    private static void ValidateOptions(ProducerLifecycleOptions options)
    {
        ArgumentNullException.ThrowIfNull(options);
        if (!StringComparer.Ordinal.Equals(options.Container, Container))
            throw new ArgumentException("producer_lifecycle_container_invalid", nameof(options));
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(options.MaxArtifactBytes);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(options.MaxAggregateArtifactBytes);
        ArgumentException.ThrowIfNullOrWhiteSpace(options.OutputRoot);
    }
}

/// <summary>Lists and reads the predecessor's objects under <c>ledger/</c>, with the Blob form's bounds.</summary>
internal sealed class RehearsalPredecessorEvidenceSource(RehearsalFileStore store) : IPredecessorEvidenceSource
{
    private const string Container = "ledger";

    public Task<IReadOnlyList<string>> ListAsync(string prefix, CancellationToken cancellationToken)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(prefix);
        IReadOnlyList<string> names = store.List(Container, prefix);
        // A longer listing is rejected rather than truncated, as BlobPredecessorEvidenceSource does.
        return names.Count > BlobPredecessorEvidenceSource.MaximumEntries
            ? throw new InvalidDataException("predecessor_listing_incomplete")
            : Task.FromResult(names);
    }

    public Task<byte[]> ReadAsync(string name, long maximumBytes, CancellationToken cancellationToken)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(name);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maximumBytes);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(maximumBytes, (long)int.MaxValue);
        return store.ReadAsync(Container, name, maximumBytes, cancellationToken);
    }
}

/// <summary>Creates native-monitoring objects under <c>native-monitoring/</c>, failing when one exists.</summary>
internal sealed class RehearsalNativeMonitoringStore(RehearsalFileStore store) : IKafkaNativeMonitoringStore
{
    public Task CreateAsync(string path, ReadOnlyMemory<byte> content, CancellationToken cancellationToken) =>
        store.UploadAsync("native-monitoring", path, content, ifNoneMatch: true, cancellationToken);
}

/// <summary>Creates the producer subject's objects under <c>ledger/</c>, failing when one exists.</summary>
internal sealed class RehearsalProducerSubjectStore(RehearsalFileStore store) : IProducerSubjectStore
{
    public Task CreateAsync(string name, ReadOnlyMemory<byte> content, CancellationToken cancellationToken) =>
        store.UploadAsync("ledger", name, content, ifNoneMatch: true, cancellationToken);
}

/// <summary>
/// Stands in for the pod's shared process namespace: the producer's process ID is read from a file that the
/// rehearsal writes, and its state from the machine's own <c>/proc</c>.
/// </summary>
internal sealed class RehearsalProducerProcessTable(string pidFile) : IProducerProcessTable
{
    private readonly ProcProducerProcessTable processes = new(ProcProducerProcessTable.ProducerExecutable);

    public int? FindProducer() => File.Exists(pidFile) &&
        int.TryParse(File.ReadAllText(pidFile).Trim(), NumberStyles.None, CultureInfo.InvariantCulture, out int pid) ? pid : null;

    public ProducerProcessStatus? Read(int pid) => processes.Read(pid);
}
