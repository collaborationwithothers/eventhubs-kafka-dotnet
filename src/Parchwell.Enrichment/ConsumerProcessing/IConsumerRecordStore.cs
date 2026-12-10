namespace Parchwell.Enrichment.ConsumerProcessing;

internal interface IConsumerRecordStore
{
    Task RegisterAsync(byte[] json, CancellationToken cancellationToken);
    Task AppendAsync(byte[] jsonLine, CancellationToken cancellationToken);
    Task CompleteAsync(byte[] json, CancellationToken cancellationToken);
    Task WriteStopReceiptAsync(byte[] json, CancellationToken cancellationToken);
    // The receipt of a subject instance that Event Hubs fenced (ADR-022 Amendment 2, "Fenced ending"). It replaces completion.json.
    Task WriteFencedReceiptAsync(byte[] json, CancellationToken cancellationToken);
}
