using Parchwell.Kafka.Statistics;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.VerifyRun.Storage;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>Replaces the verifier's Blob artifact store in the verifier container with the rehearsal file store.</summary>
internal sealed class RehearsalVerifierArtifactStore : IVerifierArtifactStore
{
    private readonly RehearsalFileContainer container;
    private readonly long maxInputBytes;
    private readonly long maxOutputBytes;

    internal RehearsalVerifierArtifactStore(string storeRoot, string containerName, long maxInputBytes, long maxOutputBytes)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maxInputBytes);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maxOutputBytes);
        container = new RehearsalFileContainer(storeRoot, containerName);
        this.maxInputBytes = maxInputBytes;
        this.maxOutputBytes = maxOutputBytes;
    }

    public Task<byte[]?> ReadAsync(string name, CancellationToken cancellationToken) => ReadBoundedAsync(name, maxInputBytes, cancellationToken);

    public Task<byte[]?> ReadBoundedAsync(string name, long maximumBytes, CancellationToken cancellationToken) =>
        container.ReadBoundedAsync(name, Math.Min(maxInputBytes, maximumBytes), cancellationToken);

    public Task<byte[]?> ReadStartLineAsync(string name, CancellationToken cancellationToken) => ReadAsync(name, cancellationToken);

    public Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken) => container.ListAsync(prefix, cancellationToken);

    public Task CreateStreamAsync(string name, Stream content, CancellationToken cancellationToken) =>
        container.CreateAsync(name, content, cancellationToken);

    public Task CreateAsync(string name, byte[] content, CancellationToken cancellationToken)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(name);
        ArgumentNullException.ThrowIfNull(content);
        cancellationToken.ThrowIfCancellationRequested();
        if (content.LongLength > maxOutputBytes) throw new InvalidDataException("verifier_output_byte_limit_exceeded");
        return container.CreateAsync(name, content, cancellationToken);
    }
}

/// <summary>Replaces the verifier's Blob reader of producer and consumer evidence (ledger and consumer-record containers).</summary>
internal sealed class RehearsalProducerArtifactStore(string storeRoot, string containerName, long maximumBytes) : IProducerArtifactStore
{
    private readonly RehearsalFileContainer container = new(storeRoot, containerName);

    public Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken) => container.ListAsync(prefix, cancellationToken);

    public Task<byte[]?> ReadAsync(string name, CancellationToken cancellationToken) => ReadBoundedAsync(name, maximumBytes, cancellationToken);

    public Task<byte[]?> ReadBoundedAsync(string name, long maximumArtifactBytes, CancellationToken cancellationToken) =>
        container.ReadBoundedAsync(name, Math.Min(maximumBytes, maximumArtifactBytes), cancellationToken);
}

/// <summary>Replaces the verifier's Blob reader of the fixed producer artifacts under the ledger prefix.</summary>
internal sealed class RehearsalLedgerArtifactSource : ILedgerArtifactSource
{
    private readonly RehearsalFileContainer container;
    private readonly string prefix;
    private readonly long maximumBytes;

    internal RehearsalLedgerArtifactSource(string storeRoot, string containerName, string artifactPrefix, long maximumBytes)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(artifactPrefix);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maximumBytes);
        container = new RehearsalFileContainer(storeRoot, containerName);
        prefix = artifactPrefix.EndsWith('/') ? artifactPrefix : artifactPrefix + "/";
        this.maximumBytes = maximumBytes;
    }

    public Task<byte[]?> ReadAsync(string logicalFixedName, CancellationToken cancellationToken)
    {
        if (logicalFixedName is not ("index.json" or "ledger.jsonl" or "manifest.json" or "statistics.jsonl" or
            "request-lifecycle.jsonl" or "capabilities.json"))
            throw new ArgumentException("verifier_artifact_name_not_fixed", nameof(logicalFixedName));
        return container.ReadBoundedAsync(prefix + logicalFixedName, maximumBytes, cancellationToken);
    }
}

/// <summary>Replaces the native monitoring Blob store; an existing object is an error, as it is for the Blob store.</summary>
internal sealed class RehearsalNativeMonitoringStore(string storeRoot, string containerName) : IKafkaNativeMonitoringStore
{
    private readonly RehearsalFileContainer container = new(storeRoot, containerName);

    public Task CreateAsync(string path, ReadOnlyMemory<byte> content, CancellationToken cancellationToken) =>
        container.CreateAsync(path, content, cancellationToken);
}

/// <summary>Replaces the Blob publisher of the final completion receipt.</summary>
internal sealed class RehearsalCompletionReceiptPublisher(string storeRoot) : ICompletionReceiptPublisher
{
    public Task PublishAsync(VerifierHostOptions options, string container, string name, byte[] bytes, CancellationToken cancellationToken) =>
        new RehearsalVerifierArtifactStore(storeRoot, container, PhaseWireCodec.MaximumBytes, PhaseWireCodec.MaximumBytes)
            .CreateAsync(name, bytes, cancellationToken);
}
