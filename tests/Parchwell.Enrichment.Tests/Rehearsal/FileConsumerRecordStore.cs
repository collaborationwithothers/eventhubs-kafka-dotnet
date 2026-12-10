using System.Globalization;
using Parchwell.Enrichment.ConsumerProcessing;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// The consumer member's record store over the rehearsal file store, with the blob names and the append rules of
/// <c>BlobConsumerRecordStore</c> (src/Parchwell.Enrichment/ConsumerProcessing/BlobConsumerRecordStore.cs).
/// </summary>
/// <remarks>
/// Each instance belongs to one member. The worker serializes all calls, so the position this class tracks is the
/// file's length, and an append at any other position fails as it does against a blob.
/// </remarks>
internal sealed class FileConsumerRecordStore(RehearsalFileStore files, string prefix) : IConsumerRecordStore
{
    internal const string Container = "consumer-record";

    private bool hasCurrent;
    private string currentName = string.Empty;
    private int blobIndex;
    private int rowsInBlob;
    private long position;

    public Task RegisterAsync(byte[] json, CancellationToken cancellationToken) =>
        UploadAsync("registration.json", json, cancellationToken);

    public async Task AppendAsync(byte[] jsonLine, CancellationToken cancellationToken)
    {
        if (jsonLine.Length is 0 or > 65536 || jsonLine[^1] != (byte)'\n')
            throw new InvalidDataException("consumer_record_append_failed");

        if (!hasCurrent || rowsInBlob == 40000)
        {
            string name = prefix + "record/" + blobIndex.ToString("D6", CultureInfo.InvariantCulture) + ".jsonl";
            await files.CreateAppendFileAsync(Container, name, cancellationToken).ConfigureAwait(false);
            currentName = name;
            hasCurrent = true;
            blobIndex++;
            rowsInBlob = 0;
            position = 0;
        }

        await files.AppendAsync(Container, currentName, jsonLine, position, cancellationToken).ConfigureAwait(false);
        position += jsonLine.Length;
        rowsInBlob++;
    }

    public Task CompleteAsync(byte[] json, CancellationToken cancellationToken) =>
        UploadAsync("completion.json", json, cancellationToken);

    public Task WriteStopReceiptAsync(byte[] json, CancellationToken cancellationToken) =>
        UploadAsync("stop-receipt.json", json, cancellationToken);

    public Task WriteFencedReceiptAsync(byte[] json, CancellationToken cancellationToken) =>
        UploadAsync("fenced-receipt.json", json, cancellationToken);

    private async Task UploadAsync(string name, byte[] json, CancellationToken cancellationToken)
    {
        if (json.Length > 65536) throw new InvalidDataException("consumer_record_too_large");
        await files.UploadAsync(Container, prefix + name, json, ifNoneMatch: true, cancellationToken).ConfigureAwait(false);
    }
}
