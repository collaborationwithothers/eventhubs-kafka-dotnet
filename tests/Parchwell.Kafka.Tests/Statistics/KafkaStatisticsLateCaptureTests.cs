using Parchwell.Kafka.Statistics;
using Xunit;

namespace Parchwell.Kafka.Tests.Statistics;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

[Trait("Category", "Unit")]
public sealed class KafkaStatisticsLateCaptureTests
{
    private static readonly string[] ExpectedBroker = ["broker/1"];

    // A callback that starts after completion closed capture was never going to be written, so it
    // must not fail a run whose accepted reports all drained.
    [Theory]
    [InlineData("capture-only")]
    [InlineData("inventory")]
    public async Task Given_CallbackAfterCaptureClosed_When_CompletionSeals_Then_CompletionStaysComplete(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        bool inventory = mode == "inventory";
        var clock = new PausingClock();
        var sink = new HoldingStatisticsSink(_ => true);
        using var metrics = new KafkaStatisticsMetrics();
        await using KafkaStatisticsSession session = LateCaptureTestSupport.NewSession(clock, sink, metrics);

        clock.Advance(TimeSpan.FromSeconds(1));
        Task<KafkaStatisticsCompletion> completionTask = inventory
            ? session.CompleteAsync(ExpectedBroker, token)
            : session.CompleteAsync(token);
        clock.Advance(TimeSpan.FromMilliseconds(1));

        KafkaStatisticsCompletion completion;
        try
        {
            session.Capture(LateCaptureTestSupport.Report(inventory ? 9_999_999 : 10_000_001));
            await sink.EnteredAsync(1, token);
            session.Capture(LateCaptureTestSupport.Report(inventory ? 10_000_001 : 10_000_002));
            sink.Release(1);
            await sink.EnteredAsync(2, token);
            await SessionProbe.WaitUntilCaptureClosedAsync(session, token);
            session.Capture(LateCaptureTestSupport.Report(10_000_003));
            sink.Release(2);
            completion = await completionTask.WaitAsync(LateCaptureTestSupport.Watchdog, token);
        }
        finally
        {
            sink.ReleaseAll();
        }

        Assert.Equal(string.Empty, string.Join(",", completion.Diagnostics.Select(item => item.Code)));
        Assert.True(completion.IsComplete);
        Assert.Empty(completion.MissingBrokers);
        Assert.Equal(inventory ? new long[] { 9_999_999, 10_000_001 } : [10_000_001, 10_000_002], sink.WrittenTimestamps);
    }

    // A callback admitted before capture closed and refused at the gate after it is a real gap, so
    // the fix must keep reporting it.
    [Fact]
    public async Task Given_CallbackAdmittedBeforeCaptureClosed_When_ItReachesGateAfterClose_Then_LossIsReported()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        var clock = new PausingClock();
        var sink = new HoldingStatisticsSink(_ => true);
        using var metrics = new KafkaStatisticsMetrics();
        await using KafkaStatisticsSession session = LateCaptureTestSupport.NewSession(clock, sink, metrics);

        clock.Advance(TimeSpan.FromSeconds(1));
        Task<KafkaStatisticsCompletion> completionTask = session.CompleteAsync(token);
        clock.Advance(TimeSpan.FromMilliseconds(1));

        KafkaStatisticsCompletion completion;
        Task? pausedCapture = null;
        try
        {
            session.Capture(LateCaptureTestSupport.Report(10_000_001));
            await sink.EnteredAsync(1, token);
            session.Capture(LateCaptureTestSupport.Report(10_000_002));
            clock.PauseNextTimestamp();
            pausedCapture = Task.Run(() => session.Capture(LateCaptureTestSupport.Report(10_000_003)), token);
            await clock.PausedAsync(token);
            sink.Release(1);
            await sink.EnteredAsync(2, token);
            await SessionProbe.WaitUntilCaptureClosedAsync(session, token);
            SessionProbe.WaitUntilGateFree(session);
            clock.Resume();
            await pausedCapture.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            sink.Release(2);
            completion = await completionTask.WaitAsync(LateCaptureTestSupport.Watchdog, token);
        }
        finally
        {
            clock.Resume();
            sink.ReleaseAll();
            if (pausedCapture is not null)
            {
                await pausedCapture.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            }
        }

        Assert.Equal("capture_loss,late_capture", string.Join(",", completion.Diagnostics.Select(item => item.Code)));
        Assert.False(completion.IsComplete);
        Assert.Equal(new long[] { 10_000_001, 10_000_002 }, sink.WrittenTimestamps);
    }

    // The report is queued but its callback thread has not returned. Completion must not count that
    // callback as in flight.
    [Theory]
    [InlineData("capture-only")]
    [InlineData("inventory")]
    public async Task Given_CallbackPausedAfterAcceptance_When_CompletionSeals_Then_CompletionStaysComplete(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        var clock = new PausingClock();
        var sink = new HoldingStatisticsSink(_ => false);
        using var metrics = new KafkaStatisticsMetrics();
        var accepted = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        await using KafkaStatisticsSession session = NewObservedSession(clock, sink, metrics, () =>
        {
            accepted.TrySetResult();
            if (!release.Task.Wait(LateCaptureTestSupport.Watchdog))
            {
                throw new TimeoutException("The paused callback was not released within 5 seconds.");
            }
        });

        clock.Advance(TimeSpan.FromSeconds(1));
        Task<KafkaStatisticsCompletion> completionTask = mode == "inventory"
            ? session.CompleteAsync(ExpectedBroker, token)
            : session.CompleteAsync(token);
        clock.Advance(TimeSpan.FromMilliseconds(1));

        Task<bool> callback = Task.Run(() => session.TryCapture(LateCaptureTestSupport.Report(10_000_001)), token);
        try
        {
            await accepted.Task.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            KafkaStatisticsCompletion completion = await completionTask.WaitAsync(LateCaptureTestSupport.Watchdog, token);

            Assert.False(callback.IsCompleted);
            Assert.Equal(string.Empty, string.Join(",", completion.Diagnostics.Select(item => item.Code)));
            Assert.True(completion.IsComplete);
            Assert.Empty(completion.MissingBrokers);
            Assert.Equal(new long[] { 10_000_001 }, sink.WrittenTimestamps);
        }
        finally
        {
            release.TrySetResult();
        }

        Assert.True(await callback.WaitAsync(LateCaptureTestSupport.Watchdog, token));
    }

    [Fact]
    public async Task Given_RefusedReport_When_CallbackReturns_Then_AcceptedCaptureObserverDoesNotRun()
    {
        var clock = new PausingClock();
        var sink = new HoldingStatisticsSink(_ => false);
        using var metrics = new KafkaStatisticsMetrics();
        int observed = 0;
        await using KafkaStatisticsSession session = NewObservedSession(clock, sink, metrics, () => observed++);

        clock.Advance(TimeSpan.FromSeconds(1));
        clock.Advance(TimeSpan.FromMilliseconds(1));

        Assert.False(session.TryCapture(new string('x', 16_385)));
        Assert.Equal(0, observed);
        Assert.True(session.TryCapture(LateCaptureTestSupport.Report(10_000_001)));
        Assert.Equal(1, observed);
    }

    private static KafkaStatisticsSession NewObservedSession(
        TimeProvider clock,
        IKafkaStatisticsEvidenceSink sink,
        KafkaStatisticsMetrics metrics,
        Action acceptedCaptureObserver) =>
        new(
            StatisticsTestSupport.ProducerIdentity(),
            StatisticsTestSupport.Options(),
            clock,
            sink,
            metrics,
            nativeClockCompatible: true,
            acceptedCaptureObserver: acceptedCaptureObserver);

    // Disposal is not the close that makes a later callback ignorable (R6): a call after disposal
    // without completion keeps recording loss, so a mutant that closes admission in DisposeAsync fails.
    [Fact]
    public async Task Given_SessionDisposedWithoutCompletion_When_CaptureFollows_Then_LateCaptureAndLossAreReported()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        var clock = new PausingClock();
        var sink = new HoldingStatisticsSink(_ => false);
        using var metrics = new KafkaStatisticsMetrics();
        await using KafkaStatisticsSession session = LateCaptureTestSupport.NewSession(clock, sink, metrics);

        await session.DisposeAsync();
        session.Capture(StatisticsTestSupport.Report("test-client", 10_000_001, 1_000_001));
        KafkaStatisticsCompletion completion = await session.CompleteAsync(token);

        Assert.Equal(
            "abandoned_without_completion,capture_loss,disposed_before_completion,late_capture",
            string.Join(",", completion.Diagnostics.Select(item => item.Code)));
        Assert.False(completion.IsComplete);
        Assert.Empty(completion.MissingBrokers);
        Assert.Empty(sink.WrittenTimestamps);
    }

    [Fact]
    public async Task Given_FirstWriteHeld_When_SecondReportFailsPredicate_Then_SecondWriteStillHoldsAndTracksSeenCount()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        var sink = new HoldingStatisticsSink(report => report.Snapshot?.TimestampMicroseconds == 10_000_002);

        Assert.Throws<ArgumentOutOfRangeException>(() => sink.SeenCountAtHold(0));
        Assert.Throws<ArgumentOutOfRangeException>(() => sink.SeenCountAtHold(3));

        Task? write2 = null;
        Task? write3 = null;
        try
        {
            await sink.WriteAsync(ReportWithTimestamp(10_000_001), token);

            write2 = sink.WriteAsync(ReportWithTimestamp(10_000_002), token).AsTask();
            await sink.EnteredAsync(1, token);
            Assert.Equal(2, sink.SeenCountAtHold(1));
            Assert.Throws<InvalidOperationException>(() => sink.SeenCountAtHold(2));

            write3 = sink.WriteAsync(ReportWithTimestamp(10_000_003), token).AsTask();
            await sink.EnteredAsync(2, token);
            Assert.Equal(3, sink.SeenCountAtHold(2));

            await sink.WriteAsync(ReportWithTimestamp(10_000_004), token);

            sink.Release(1);
            await write2.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            sink.Release(2);
            await write3.WaitAsync(LateCaptureTestSupport.Watchdog, token);
        }
        finally
        {
            sink.ReleaseAll();
            if (write2 is not null)
            {
                await write2.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            }

            if (write3 is not null)
            {
                await write3.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            }
        }

        Assert.Equal([10_000_001, 10_000_004, 10_000_002, 10_000_003], sink.WrittenTimestamps);
    }

    [Fact]
    public async Task Given_SinkEvaluationPaused_When_CompleteAsyncSetsBoundary_Then_ProbeReadsExactBoundaryAndWriteEvaluatesAfterResume()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        var clock = new PausingClock();
        var sink = new HoldingStatisticsSink(_ => false);
        using var metrics = new KafkaStatisticsMetrics();
        await using KafkaStatisticsSession session = LateCaptureTestSupport.NewSession(clock, sink, metrics);

        clock.Advance(TimeSpan.FromSeconds(1));
        Assert.Throws<InvalidOperationException>(() => SessionProbe.GetCompletionBoundaryMicroseconds(session));

        Task<KafkaStatisticsCompletion>? completionTask = null;
        try
        {
            sink.PauseEvaluation();
            completionTask = session.CompleteAsync(token);
            Assert.Equal(10_000_000, SessionProbe.GetCompletionBoundaryMicroseconds(session));

            clock.Advance(TimeSpan.FromMilliseconds(1));
            session.Capture(LateCaptureTestSupport.Report(10_000_001));
            await Task.Delay(25, token);
            Assert.Empty(sink.WrittenTimestamps);
            Assert.False(completionTask.IsCompleted);

            sink.ResumeEvaluation();
            KafkaStatisticsCompletion completion = await completionTask.WaitAsync(LateCaptureTestSupport.Watchdog, token);
            Assert.Equal([10_000_001], sink.WrittenTimestamps);
            Assert.True(completion.IsComplete);
        }
        finally
        {
            sink.ResumeEvaluation();
            sink.ReleaseAll();
        }
    }

    [Fact]
    public async Task Given_HoldingSinkWatchdogExpires_When_EntryReleaseOrResumeTimesOut_Then_TimeoutMessageNamesWait()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        Assert.Throws<ArgumentOutOfRangeException>(() => new HoldingStatisticsSink(_ => true, TimeSpan.Zero));
        Assert.Throws<ArgumentOutOfRangeException>(() => new HoldingStatisticsSink(_ => true, TimeSpan.FromMilliseconds(-1)));

        var watchdog = TimeSpan.FromMilliseconds(50);

        var entry1Sink = new HoldingStatisticsSink(_ => true, watchdog);
        await Assert.ThrowsAsync<ArgumentOutOfRangeException>(() => entry1Sink.EnteredAsync(0, token));
        await Assert.ThrowsAsync<ArgumentOutOfRangeException>(() => entry1Sink.EnteredAsync(3, token));
        TimeoutException entry1Timeout = await Assert.ThrowsAsync<TimeoutException>(() => entry1Sink.EnteredAsync(1, token));
        Assert.Equal("Did not observe within 0.05 seconds: held write 1 entry.", entry1Timeout.Message);

        var entry2Sink = new HoldingStatisticsSink(_ => true, watchdog);
        Task? heldWrite1 = null;
        try
        {
            heldWrite1 = entry2Sink.WriteAsync(ReportWithTimestamp(10_000_001), token).AsTask();
            await entry2Sink.EnteredAsync(1, token);
            TimeoutException entry2Timeout = await Assert.ThrowsAsync<TimeoutException>(() => entry2Sink.EnteredAsync(2, token));
            Assert.Equal("Did not observe within 0.05 seconds: held write 2 entry.", entry2Timeout.Message);
        }
        finally
        {
            entry2Sink.ReleaseAll();
            if (heldWrite1 is not null)
            {
                try
                {
                    await heldWrite1;
                }
                catch (TimeoutException)
                {
                }
            }
        }

        var releaseSink = new HoldingStatisticsSink(_ => true, watchdog);
        TimeoutException releaseTimeout = await Assert.ThrowsAsync<TimeoutException>(
            () => releaseSink.WriteAsync(ReportWithTimestamp(10_000_001), token).AsTask());
        Assert.Equal("Did not observe within 0.05 seconds: held write 1 release.", releaseTimeout.Message);

        var resumeSink = new HoldingStatisticsSink(_ => true, watchdog);
        try
        {
            resumeSink.PauseEvaluation();
            TimeoutException resumeTimeout = await Assert.ThrowsAsync<TimeoutException>(
                () => resumeSink.WriteAsync(ReportWithTimestamp(10_000_001), token).AsTask());
            Assert.Equal("Did not observe within 0.05 seconds: sink evaluation resume.", resumeTimeout.Message);
        }
        finally
        {
            resumeSink.ResumeEvaluation();
        }
    }

    private static KafkaStatisticsReport ReportWithTimestamp(long timestampMicroseconds) => new(
        StatisticsTestSupport.ProducerIdentity(),
        "session-1",
        DateTimeOffset.UnixEpoch.AddSeconds(10),
        "{}",
        new KafkaStatisticsSnapshot(
            "test-client-native",
            "test-client",
            "producer",
            timestampMicroseconds,
            1_791_999_600,
            timestampMicroseconds - 9_000_000,
            []),
        []);
}
