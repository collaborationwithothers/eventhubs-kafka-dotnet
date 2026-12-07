using Parchwell.Kafka.Statistics;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// Native monitoring objects in the rehearsal file store, under the container <c>native-monitoring</c>, so that statistics
/// capture runs as it does in production. An existing object fails the call, as the Blob store's conditional create does.
/// </summary>
internal sealed class FileNativeMonitoringStore(RehearsalFileStore files) : IKafkaNativeMonitoringStore
{
    internal const string Container = "native-monitoring";

    public Task CreateAsync(string path, ReadOnlyMemory<byte> content, CancellationToken cancellationToken) =>
        files.UploadAsync(Container, path, content, ifNoneMatch: true, cancellationToken);
}
