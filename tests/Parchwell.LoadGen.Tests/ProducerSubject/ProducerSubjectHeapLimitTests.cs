using System.Text.Json;
using Confluent.Kafka;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerSubjectHeapLimitTests : IDisposable
{
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();
    private readonly ManualClock clock = new();

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private string Journal => Path.Combine(directory, "journal.jsonl");

    [Fact]
    public void Given_AQueueLimit_When_Registered_Then_OnlyThatSettingDiffersFromTheProducerScenario()
    {
        Dictionary<string, string> expected = EffectiveSettings(ProducerSubjectFixture.Environment());
        Assert.Equal("1048576", expected["queue.buffering.max.kbytes"]);
        expected["queue.buffering.max.kbytes"] = "229376";

        Assert.Equal(expected, EffectiveSettings(ProducerSubjectFixture.HeapLimitEnvironment()));
    }

    // The array is allocated before the message is journaled, so the ending names no message that was never offered.
    [Fact]
    public void Given_APayloadAllocationThatFails_When_Run_Then_OutOfMemoryIsRecordedWithoutAPreparedRecord()
    {
        ProducerSubjectOptions options = ProducerSubjectOptions.Read(ProducerSubjectFixture.HeapLimitEnvironment(), "producer");
        var exits = new List<int>();
        using var journal = new ProducerSubjectJournal(Journal, clock, options.MaxRecordBytes, options.MaxJournalBytes, exits.Add);
        (IProducer<byte[], byte[]> client, _) = FakeProducer.Create(clock);
        var load = new ProducerSubjectLoad(64, 200, TimeSpan.FromMilliseconds(15), TimeSpan.FromSeconds(45), TimeSpan.FromSeconds(150),
            TimeSpan.FromSeconds(1), 32);
        int allocations = 0;
#pragma warning disable CA2201 // The failure under test is exactly this runtime exception.
        var run = new ProducerSubjectRun(options, load, journal, new ProducerSubjectCgroup(directory), clock, clock.Advance,
            content => allocations++ == 1 ? throw new OutOfMemoryException() : content.AsSpan().ToArray());
#pragma warning restore CA2201

        Assert.Equal(70, run.Execute(_ => client, _ => { }, clock.GetTimestamp()));

        Assert.Equal([70], exits);
        // The sampler's records fall anywhere between these, so only the producing thread's and the ending are read.
        Assert.Equal(["registration main", "window_start main", "prepared main 0", "accepted main 0", "managed_out_of_memory oom"],
            ProducerSubjectFixture.Records(Journal).Where(record => record.Text("writer") is "main" or "oom").Select(record =>
                record.Text("kind") + " " + record.Text("writer") +
                (record.TryGetProperty("index", out JsonElement index) ? " " + index.GetInt64() : "")));
    }

    private Dictionary<string, string> EffectiveSettings(Dictionary<string, string> environment)
    {
        ProducerSubjectOptions options = ProducerSubjectOptions.Read(environment, "producer");
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, value =>
        {
            value.NamespaceName = options.NamespaceName;
            value.ClientId = options.PodName;
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        ProducerConfig configuration = ProducerSubjectHost.ClientConfiguration(provider.GetRequiredService<KafkaConfigurationFactory>(), options);
        using var stream = new MemoryStream();
        using (var json = new Utf8JsonWriter(stream))
        {
            json.WriteStartObject();
            ProducerSubjectRun.WriteRegistration(json, options, new ProducerSubjectCgroup(directory), new System.Collections.Hashtable(),
                configuration);
            json.WriteEndObject();
        }

        return JsonDocument.Parse(stream.ToArray()).RootElement.GetProperty("effective_settings").EnumerateObject()
            .ToDictionary(property => property.Name, property => property.Value.GetString()!, StringComparer.Ordinal);
    }
}
#pragma warning restore CA1707
