using System.Text.Json;
using Confluent.Kafka;
using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ManagedOutOfMemoryTests : IDisposable
{
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();
    private readonly ManualClock clock = new();
    private readonly List<int> exits = [];

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private string Journal => Path.Combine(directory, "journal.jsonl");

    private ProducerSubjectJournal Create(Action<string, long>? beforeLock = null) =>
        new(Journal, clock, 262144, 67108864, exits.Add, beforeLock);

    // A managed out-of-memory ending is told from a kernel kill by this record and exit code 70.
    [Fact]
    public void Given_OutOfMemoryInTheProducingLoop_When_Run_Then_PreparedRecordIsWrittenAndExitIsSeventy()
    {
        using ProducerSubjectJournal journal = Create();
        (IProducer<byte[], byte[]> client, FakeProducer producer) = FakeProducer.Create(clock);
#pragma warning disable CA2201 // The failure under test is exactly this runtime exception.
        producer.OnProduce = _ => throw new OutOfMemoryException();
#pragma warning restore CA2201
        clock.Advance(TimeSpan.FromSeconds(3));
        var run = new ProducerSubjectRun(ProducerSubjectFixture.Options(), new ProducerSubjectLoad(64, 200, TimeSpan.FromMilliseconds(5),
            TimeSpan.FromSeconds(45), TimeSpan.FromSeconds(150), TimeSpan.FromSeconds(1), 32), journal,
            new ProducerSubjectCgroup(directory), clock, clock.Advance);

        int exit = run.Execute(_ => client, _ => { }, clock.GetTimestamp());

        Assert.Equal(70, exit);
        Assert.Equal([70], exits);
        JsonElement record = Assert.Single(ProducerSubjectFixture.Records(Journal), line => line.Text("writer") == "oom");
        Assert.Equal("managed_out_of_memory", record.Text("kind"));
        Assert.Equal(1, record.Number("sequence"));
        Assert.Equal("2026-12-01T00:00:03.0000000Z", record.Text("written_utc"));
    }

    // Two threads can meet the exception; the journal must hold one record, and both exit with 70.
    [Fact]
    public void Given_ASecondThreadMeetsOutOfMemory_When_Recorded_Then_OneRecordStays()
    {
        using ProducerSubjectJournal journal = Create();

        journal.RecordOutOfMemory();
        var other = new Thread(journal.RecordOutOfMemory);
        other.Start();
        other.Join();

        Assert.Single(ProducerSubjectFixture.Records(Journal));
        Assert.Equal([70, 70], exits);
    }

    // A thread that holds the lock may have written half a record, so it adds nothing (ADR-024).
    [Fact]
    public void Given_TheThreadHoldsTheLock_When_Recorded_Then_NothingIsAddedAndExitIsSeventy()
    {
        using ProducerSubjectJournal journal = Create();
        System.Reflection.FieldInfo owner = typeof(ProducerSubjectJournal).GetField("lockOwner",
            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!;
        owner.SetValue(journal, Environment.CurrentManagedThreadId);

        journal.RecordOutOfMemory();

        Assert.Equal(0, new FileInfo(Journal).Length);
        Assert.Equal([70], exits);
    }

    // The write runs when there is no memory left, so it must not allocate.
    [Fact]
    public void Given_APreparedRecord_When_Written_Then_NothingIsAllocated()
    {
        using var journal = new ProducerSubjectJournal(Journal, TimeProvider.System, 262144, 67108864, _ => { });
        using (var warm = new ProducerSubjectJournal(Path.Combine(directory, "warm.jsonl"), TimeProvider.System, 262144, 67108864, _ => { }))
            warm.RecordOutOfMemory();

        long before = GC.GetAllocatedBytesForCurrentThread();
        journal.RecordOutOfMemory();
        long allocated = GC.GetAllocatedBytesForCurrentThread() - before;

        Assert.Equal(0, allocated);
        Assert.Single(ProducerSubjectFixture.Records(Journal));
    }

    private static readonly string[] Writers = ["main", "delivery", "sampler"];

    // Several writers share one file: no interleaved lines and no gap in any writer's numbering.
    [Fact]
    public void Given_ThreeWritersAtOnce_When_EachAppendsAThousand_Then_EveryLineParsesAndNoNumberIsMissing()
    {
        using (ProducerSubjectJournal journal = Create())
        {
            Thread[] threads = [.. Writers.Select(name => new Thread(() =>
            {
                ProducerSubjectJournal.Writer writer = journal.CreateWriter(name);
                for (int index = 0; index < 1000; index++) writer.Append("memory");
            }))];
            foreach (Thread thread in threads) thread.Start();
            foreach (Thread thread in threads) thread.Join();
        }

        List<JsonElement> records = ProducerSubjectFixture.Records(Journal);
        Assert.Equal(3000, records.Count);
        foreach (IGrouping<string, JsonElement> writer in records.GroupBy(record => record.Text("writer")))
            Assert.Equal(Enumerable.Range(1, 1000).Select(number => (long)number), writer.Select(record => record.Number("sequence")));
    }

    // A kill can stop a writer between forming and writing a record: that loses its last record and leaves no gap.
    [Fact]
    public void Given_AWriterStoppedBeforeTheLock_When_OthersKeepWriting_Then_NoWriterHasAGap()
    {
        using var stopped = new ManualResetEventSlim();
        using var release = new ManualResetEventSlim();
        using ProducerSubjectJournal journal = Create((writer, sequence) =>
        {
            if (writer != "delivery" || sequence != 11) return;
            stopped.Set();
            release.Wait(TimeSpan.FromSeconds(30));
        });
        ProducerSubjectJournal.Writer main = journal.CreateWriter("main");
        var delivery = new Thread(() =>
        {
            ProducerSubjectJournal.Writer writer = journal.CreateWriter("delivery");
            for (int index = 0; index < 11; index++) writer.Append("memory");
        });
        for (int index = 0; index < 5; index++) main.Append("memory");
        delivery.Start();
        Assert.True(stopped.Wait(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken));
        for (int index = 0; index < 10; index++) main.Append("memory");

        List<JsonElement> atTheKill = ProducerSubjectFixture.Records(Journal);
        release.Set();
        delivery.Join();

        Assert.Equal(Enumerable.Range(1, 15).Select(number => (long)number),
            atTheKill.Where(record => record.Text("writer") == "main").Select(record => record.Number("sequence")));
        Assert.Equal(Enumerable.Range(1, 10).Select(number => (long)number),
            atTheKill.Where(record => record.Text("writer") == "delivery").Select(record => record.Number("sequence")));
    }

    // A journal past its limit ends the run rather than dropping records silently.
    [Theory]
    [InlineData(10, 1000)]
    [InlineData(1000, 10)]
    public void Given_ARecordOverALimit_When_Appended_Then_ItThrowsAndIsNotWritten(int maxRecord, int maxJournal)
    {
        using (var journal = new ProducerSubjectJournal(Journal, clock, maxRecord, maxJournal, exits.Add))
            Assert.Throws<InvalidDataException>(() => journal.CreateWriter("main").Append("window_start"));

        Assert.Equal(0, new FileInfo(Journal).Length);
    }
}
#pragma warning restore CA1707
