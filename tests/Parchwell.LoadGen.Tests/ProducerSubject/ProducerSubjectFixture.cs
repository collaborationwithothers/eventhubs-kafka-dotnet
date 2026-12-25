using System.Reflection;
using System.Text.Json;
using Confluent.Kafka;
using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

/// <summary>Settings, clock, producer and journal reader shared by the producer subject tests.</summary>
internal static class ProducerSubjectFixture
{
    /// <summary>The environment one container is given (the values of the chart's render).</summary>
    internal static Dictionary<string, string> Environment(string role = "producer", string stallMode = "from_start")
    {
        var values = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["Role"] = role, ["RunId"] = "k03p-1-1", ["Phase"] = "C0", ["ConfigurationId"] = "C0", ["RepeatNumber"] = "2",
            ["JobName"] = "k03p-1-1-c0-r2-producer-subject", ["PodName"] = "k03p-1-1-c0-r2-producer-subject-abcde",
            ["PodUid"] = "00000000-0000-4000-8000-000000000001", ["SourceCommit"] = new string('a', 40),
            ["NamespaceName"] = "synthetic-ns", ["ScenarioId"] = "K03-producer", ["Topic"] = "k03-producer",
            ["BlobEndpoint"] = "https://storage.example.invalid", ["BlobContainer"] = "ledger", ["StallMode"] = stallMode,
            ["MemoryLimitMib"] = "512", ["PayloadBytes"] = "65536", ["RatePerSecond"] = "200", ["WindowSeconds"] = "120",
            ["WarmupCapSeconds"] = "45", ["WindowDelaySeconds"] = "150", ["MemoryIntervalMs"] = "1000",
            ["PartitionCount"] = "32", ["MaxJournalBytes"] = "67108864", ["MaxRecordBytes"] = "262144",
            ["ProcessLifetimeSeconds"] = role == "producer" ? "600" : "840",
        };
        return values.ToDictionary(pair => ProducerSubjectOptions.Prefix + pair.Key, pair => pair.Value, StringComparer.Ordinal);
    }

    /// <summary>The environment of the heap-limit scenario.</summary>
    internal static Dictionary<string, string> HeapLimitEnvironment(string role = "producer", string stallMode = "from_start")
    {
        Dictionary<string, string> values = Environment(role, stallMode);
        values[ProducerSubjectOptions.Prefix + "ScenarioId"] = "K03-heap-limit";
        values[ProducerSubjectOptions.Prefix + "QueueLimitKbytes"] = "229376";
        values[ProducerSubjectOptions.Prefix + "PayloadMode"] = "new_per_message";
        return values;
    }

    internal static ProducerSubjectOptions Options(string role = "producer", string stallMode = "from_start") =>
        ProducerSubjectOptions.Read(Environment(role, stallMode), role);

    internal static string TemporaryDirectory() => Directory.CreateTempSubdirectory("k03-producer-subject-").FullName;

    internal static List<JsonElement> Records(string journal) =>
        [.. File.ReadAllLines(journal).Select(line => JsonDocument.Parse(line).RootElement.Clone())];

    internal static string Text(this JsonElement record, string name) => record.GetProperty(name).GetString()!;

    internal static long Number(this JsonElement record, string name) => record.GetProperty(name).GetInt64();
}

/// <summary>A clock that moves only when a test or a waiting producer moves it.</summary>
internal sealed class ManualClock : TimeProvider
{
    private long ticks;

    public override long TimestampFrequency => TimeSpan.TicksPerSecond;

    public override long GetTimestamp() => Interlocked.Read(ref ticks);

    public override DateTimeOffset GetUtcNow() => new DateTimeOffset(2026, 12, 1, 0, 0, 0, TimeSpan.Zero).AddTicks(GetTimestamp());

    internal TimeSpan Elapsed => TimeSpan.FromTicks(GetTimestamp());

    internal void Advance(TimeSpan by) => Interlocked.Add(ref ticks, by.Ticks);
}

/// <summary>A producer that records each call and lets a test decide what the call does.</summary>
public class FakeProducer : DispatchProxy
{
    internal List<(TimeSpan At, int Partition, Action<DeliveryReport<byte[], byte[]>> Handler)> Calls { get; } = [];
    internal List<byte[]> Values { get; } = [];
    internal Action<int> OnProduce { get; set; } = _ => { };
    internal Action OnDispose { get; set; } = () => { };
    internal bool Disposed { get; private set; }
    private Func<TimeSpan> now = null!;

    internal static (IProducer<byte[], byte[]> Client, FakeProducer State) Create(ManualClock clock)
    {
        IProducer<byte[], byte[]> client = Create<IProducer<byte[], byte[]>, FakeProducer>();
        var state = (FakeProducer)(object)client;
        state.now = () => clock.Elapsed;
        return (client, state);
    }

    /// <summary>Reports the delivery of one earlier call, as the client's polling thread would.</summary>
    internal void Deliver(int call, ErrorCode error = ErrorCode.NoError) => Calls[call].Handler(new DeliveryReport<byte[], byte[]>
    {
        Error = new Error(error),
        Status = error == ErrorCode.NoError ? PersistenceStatus.Persisted : PersistenceStatus.NotPersisted,
    });

    protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
    {
        ArgumentNullException.ThrowIfNull(targetMethod);
        switch (targetMethod.Name)
        {
            case nameof(IProducer<byte[], byte[]>.Produce):
                Assert.NotNull(args);
                Values.Add(((Message<byte[], byte[]>)args[1]!).Value);
                Calls.Add((now(), ((TopicPartition)args[0]!).Partition.Value, (Action<DeliveryReport<byte[], byte[]>>)args[2]!));
                OnProduce(Calls.Count - 1);
                return null;
            case nameof(IDisposable.Dispose):
                Disposed = true;
                OnDispose();
                return null;
            default:
                throw new NotSupportedException(targetMethod.Name);
        }
    }
}
