using Confluent.Kafka;

namespace Parchwell.Enrichment.ConsumerProcessing;

internal delegate IConsumer<byte[], byte[]> ConsumerProcessingConsumerFactory(
    ConsumerConfig configuration, ConsumerProcessingHandlers handlers);

internal sealed record ConsumerProcessingHandlers(
    Action<IConsumer<byte[], byte[]>, List<TopicPartition>> Assigned,
    Action<IConsumer<byte[], byte[]>, List<TopicPartition>> Revoked,
    Action<IConsumer<byte[], byte[]>, List<TopicPartition>> Lost,
    Action<IConsumer<byte[], byte[]>, CommittedOffsets> OffsetsCommitted,
    Action<IConsumer<byte[], byte[]>, Error>? ErrorReported = null,
    Action<IConsumer<byte[], byte[]>, string>? StatisticsReported = null);

internal static class ConsumerProcessingBuilderConfiguration
{
    // Sets the handlers the worker needs. The error handler is set only when the worker
    // supplies a callback: Confluent.Kafka invokes none when none is set. The worker's statistics callback (K02 only) runs after
    // the native capture, which receives every statistics text unchanged.
    internal static ConsumerBuilder<byte[], byte[]> SetHandlers(ConsumerBuilder<byte[], byte[]> builder,
        ConsumerProcessingHandlers handlers, Action<IConsumer<byte[], byte[]>, string> statisticsHandler)
    {
        builder.SetStatisticsHandler((consumer, raw) =>
            {
                statisticsHandler(consumer, raw);
                handlers.StatisticsReported?.Invoke(consumer, raw);
            })
            .SetPartitionsAssignedHandler(handlers.Assigned)
            .SetPartitionsRevokedHandler((consumer, partitions) => handlers.Revoked(consumer, partitions.Select(partition => partition.TopicPartition).ToList()))
            .SetPartitionsLostHandler((consumer, partitions) => handlers.Lost(consumer, partitions.Select(partition => partition.TopicPartition).ToList()))
            .SetOffsetsCommittedHandler(handlers.OffsetsCommitted);
        if (handlers.ErrorReported is { } errorReported) builder.SetErrorHandler(errorReported);
        return builder;
    }
}
