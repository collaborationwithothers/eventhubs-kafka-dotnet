using System.Text.Json;
using Confluent.Kafka;
using Parchwell.Verifier.Common.SingleAction;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.Tests.SingleAction;
using Parchwell.Verifier.Tests.Support;
using Parchwell.Verifier.Tests.Window;
using Parchwell.Verifier.VerifyRun.SingleAction;
using Parchwell.Verifier.VerifyRun.Window;
using System.Reflection;
using Xunit;

namespace Parchwell.Verifier.Tests.Component;

#pragma warning disable CA1707

// The test clocks below create timers that never fire. Each test here keeps its clock still while real time passes
// beyond the budget that the code under test arms on it, so only the clock's own elapsed time can decide the outcome.
[Collection("VerifierEnvironment")]
public sealed class TestClockTimerTests
{
    [Fact]
    public async Task Given_ListingRealDelayBeyondIoBudget_When_IoClockBelowBudget_Then_CandidateIsCompleteValid()
    {
        var clock = new SingleActionHandlerTests.IoClock();
        var fixture = await SingleActionHandlerTests.HandlerFixture.CreateAsync(clock);
        fixture.Store.OnList = () => { clock.Timestamp += 9999; WaitRealTime(10200); };
        Assert.Equal(0, await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var result = SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix + "candidate.json"]);
        Assert.Equal("complete_valid", result.Status);
    }

    [Theory]
    [InlineData(99)]
    [InlineData(100)]
    [InlineData(101)]
    public async Task Given_InputCleanupRealDelayBeyondBudget_When_GateClockAtBelowOrAboveBudget_Then_OnlyClockDecides(int elapsedMilliseconds)
    {
        using var fixture = new ProbeGateEvidenceBuilder();
        fixture.Options.CleanupTimeout = TimeSpan.FromMilliseconds(100);
        fixture.InputStream = path => new ProbeGateEvidenceBuilder.FaultStream(fixture.Inputs[path], cleanup: () =>
        {
            fixture.Clock.Advance(TimeSpan.FromMilliseconds(elapsedMilliseconds));
            WaitRealTime(200);
        });
        if (elapsedMilliseconds < 100) Assert.Equal(0, await fixture.Handler().ExecuteAsync(TestContext.Current.CancellationToken));
        else await Assert.ThrowsAsync<TimeoutException>(() => fixture.Handler().ExecuteAsync(TestContext.Current.CancellationToken));
        Assert.Equal(elapsedMilliseconds < 100 ? 1 : 0, fixture.Creates);
    }

    [Fact]
    public void Given_StoreSlowerThanBlobTimeoutInRealTime_When_SyntheticClockStill_Then_CaptureIsComplete()
    {
        var consumer = DispatchProxy.Create<IConsumer<byte[], byte[]>, WindowConsumerTests.ConsumerProxy>();
        var fake = (WindowConsumerTests.ConsumerProxy)(object)consumer;
        var window = RunWindowTests.Create([new(0, 5)], new Dictionary<int, long> { [0] = 6 });
        var record = MessageIdentityReaderTests.Record(offset: 5); record.Partition = new Partition(0);
        fake.Polls.Enqueue(new(record, 6, 1));
        var options = VerifierHostTestOptions.ValidOptions("verify"); options.BlobIoTimeout = TimeSpan.FromMilliseconds(100);
        var store = new RealTimeSlowStore();
        var capture = ConsumedMetadataCapture.TryStart(options, store, window, 0, "ordinary", 1)!;
        WindowConsumer.Drain(consumer, window, fake.Clock, 0, TimeSpan.FromMilliseconds(1000),
            TimeSpan.FromMilliseconds(1000), new(10, 1000), null, capture, CancellationToken.None, default);
        using var manifest = JsonDocument.Parse(store.Objects.Single(p => p.Key.EndsWith("capture.json", StringComparison.Ordinal)).Value);
        var root = manifest.RootElement;
        Assert.True(root.GetProperty("complete").GetBoolean());
        Assert.Equal(1, root.GetProperty("observed_rows").GetInt64());
        Assert.Equal(1, root.GetProperty("captured_rows").GetInt64());
        Assert.Equal(0, root.GetProperty("gaps").GetArrayLength());
        Assert.Single(root.GetProperty("chunks").EnumerateArray());
    }

    [Fact]
    public async Task Given_IoClockTimers_When_RealTimeAndClockPassDueTime_Then_NoTimerFires()
    {
        var clock = new SingleActionHandlerTests.IoClock();
        await AssertNoTimerFiresAsync(clock, () => clock.Timestamp = 101);
    }

    [Fact]
    public async Task Given_GateClockTimers_When_RealTimeAndClockPassDueTime_Then_NoTimerFires()
    {
        var clock = new ProbeGateEvidenceBuilder.GateClock();
        await AssertNoTimerFiresAsync(clock, () => clock.Advance(TimeSpan.FromMilliseconds(101)));
    }

    [Fact]
    public async Task Given_SyntheticClockTimers_When_RealTimeAndClockPassDueTime_Then_NoTimerFires()
    {
        var clock = new WindowConsumerTests.SyntheticClock();
        await AssertNoTimerFiresAsync(clock, () => clock.Milliseconds = 101);
    }

    private static async Task AssertNoTimerFiresAsync(TimeProvider clock, Action moveClock)
    {
        int fired = 0;
        using var cancellation = new CancellationTokenSource(TimeSpan.FromMilliseconds(100), clock);
        ITimer timer = clock.CreateTimer(_ => Interlocked.Increment(ref fired), null, TimeSpan.FromMilliseconds(100), Timeout.InfiniteTimeSpan);
        moveClock();
        WaitRealTime(200);
        Assert.False(cancellation.IsCancellationRequested);
        Assert.Equal(0, Volatile.Read(ref fired));
        Assert.True(timer.Change(TimeSpan.Zero, TimeSpan.FromMilliseconds(1)));
        WaitRealTime(200);
        Assert.Equal(0, Volatile.Read(ref fired));
        timer.Dispose();
        await timer.DisposeAsync();
        Assert.Throws<ArgumentNullException>(() => clock.CreateTimer(null!, null, TimeSpan.FromMilliseconds(100), Timeout.InfiniteTimeSpan));
    }

    // Spends real time with the fake clock held still, so a timer built on real time would be due during the wait.
    private static void WaitRealTime(int milliseconds)
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        while (watch.ElapsedMilliseconds < milliseconds) Thread.Sleep(10);
    }

    private sealed class RealTimeSlowStore : IVerifierArtifactStore
    {
        internal Dictionary<string, byte[]> Objects { get; } = new(StringComparer.Ordinal);
        public Task<byte[]?> ReadAsync(string name, CancellationToken cancellationToken) => Task.FromResult(Objects.GetValueOrDefault(name));
        public Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken) => Task.FromResult(new BlobListing([], 0, true));
        public Task CreateAsync(string name, byte[] content, CancellationToken cancellationToken)
        {
            WaitRealTime(200); cancellationToken.ThrowIfCancellationRequested(); Objects.Add(name, content); return Task.CompletedTask;
        }
        public async Task CreateStreamAsync(string name, Stream content, CancellationToken cancellationToken)
        {
            WaitRealTime(200); cancellationToken.ThrowIfCancellationRequested();
            using var buffer = new MemoryStream(); await content.CopyToAsync(buffer, cancellationToken); Objects.Add(name, buffer.ToArray());
        }
    }
}
