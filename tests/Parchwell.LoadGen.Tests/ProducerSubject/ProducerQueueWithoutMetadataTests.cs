using Confluent.Kafka;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerQueueWithoutMetadataTests
{
    // The from_start stall mode fills the queue only if librdkafka counts a message against the size cap before it
    // has any topic metadata (issue 982 plan, section 9, L1). No broker listens at the address.
    [Fact]
    public void Given_NoTopicMetadata_When_TheSizeCapIsReached_Then_ProduceReportsQueueFull()
    {
        using IProducer<byte[], byte[]> producer = new ProducerBuilder<byte[], byte[]>(new ProducerConfig
        {
            BootstrapServers = "127.0.0.1:1", QueueBufferingMaxKbytes = 1024, QueueBufferingMaxMessages = 100000,
        }).SetLogHandler((_, _) => { }).SetErrorHandler((_, _) => { }).Build();
        var message = new Message<byte[], byte[]> { Value = new byte[65536] };
        var partition = new TopicPartition("k03-producer", new Partition(0));

        for (int index = 0; index < 16; index++) producer.Produce(partition, message);
        ProduceException<byte[], byte[]> failure = Assert.Throws<ProduceException<byte[], byte[]>>(() => producer.Produce(partition, message));

        Assert.Equal(ErrorCode.Local_QueueFull, failure.Error.Code);
    }
}
#pragma warning restore CA1707
