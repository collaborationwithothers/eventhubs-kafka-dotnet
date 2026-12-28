using Confluent.Kafka;
using Microsoft.Extensions.Options;
using Parchwell.Enrichment.Common.NativeMonitoring;

namespace Parchwell.Enrichment.ConsumerProcessing;

internal sealed class ConsumerProcessingWorker(IOptions<ConsumerProcessingOptions> options,
    IConsumerProcessingPlanSource? planSource, Func<ConsumerConfig> baselineFactory,
    Func<IConsumerRecordStore> storeFactory, ConsumerProcessingConsumerFactory consumerFactory,
    TimeProvider clock, Action<int> exitProcess, ConsumerSignalSender signal, TextWriter? error = null, NativeClientCapture? monitoring = null,
    ICgroupReader? cgroupReader = null, IProcessRuntime? processRuntime = null,
    ICgroupMemoryReader? memoryReader = null, IGcMemoryRuntime? gcRuntime = null, IResolvConfReader? resolvReader = null)
{
    // How long a K04 member waits for a statistics report after its window has elapsed; a policy value (plan k04-run 3A.4).
    private const int FinalReportWaitMs = 20000;

    public async Task<int> ExecuteAsync(CancellationToken cancellationToken)
    {
        ConsumerProcessingOptions? identity = null;
        ConsumerProcessingPlan? plan = null;
        ConsumerConfig? configuration = null;
        IConsumerRecordStore? store = null;
        IConsumer<byte[], byte[]>? consumer = null;
        string? failure = null;
        Exception? cause = null;
        bool appendFailed = false;
        bool watchdogFired = false;
        bool killFailed = false;
        bool recordOpen = true;
        var fatal = new FatalObservation();
        bool fenced = false;
        long rows = 0;
        long processed = 0;
        long ordinal = 0;
        ITimer? watchdog = null;
        ITimer? resourceTimer = null;
        int resourceTicking = 0;
        // Set once Close has returned: a statistics callback after that appends no row (plan k02-run of issue 922, 3A.3).
        bool closeReturned = false;
        // K04 only: the window_ended row is written, and a connections row has followed it (plan k04-run 3A.4).
        bool windowEnded = false;
        bool reportedAfterWindow = false;
        ICgroupReader cgroup = cgroupReader ?? new CgroupReader(CgroupReader.DefaultRoot);
        IProcessRuntime runtime = processRuntime ?? new ProcessRuntime();
        // The memory reads follow an injected cgroup reader that has them, so a caller that points the cgroup reader at another directory points the memory reads there too (decision 7884381404).
        ICgroupMemoryReader memoryCgroup = memoryReader ?? cgroup as ICgroupMemoryReader ?? new CgroupReader(CgroupReader.DefaultRoot);
        IGcMemoryRuntime gc = gcRuntime ?? new GcMemoryRuntime();
        IResolvConfReader resolv = resolvReader ?? new ResolvConfReader(ResolvConfReader.DefaultPath);
        var stop = new StopObservation();
        CancellationTokenRegistration stopRegistration = default;
        bool stopArmed = false;
        bool stopShutdown = false;
        string shutdownOutcome = "ok";
        DateTimeOffset shutdownStarted = default;
        DateTimeOffset shutdownEnded = default;
        var gate = new object();
        var held = new HashSet<TopicPartition>();
        var buffered = new Queue<(ConsumeResult<byte[], byte[]> Message, long Ordinal)>();
        try
        {
            try { identity = options.Value; identity.Validate(); }
            catch (Exception) { throw new InvalidOperationException("consumer_identity_invalid"); }
            failure = "consumer_plan_invalid";
            plan = planSource?.GetPlan(identity.ScenarioId, identity.Phase)
                ?? throw new InvalidOperationException("consumer_plan_invalid");
            configuration = baselineFactory();
            plan.ApplyAndValidate(identity, configuration);
            if (plan.KillCount is not null)
            {
                failure = "consumer_self_kill_unavailable";
                if (signal(0).ReturnValue != 0) throw new InvalidOperationException(failure);
            }
            failure = "consumer_registration_failed";
            store = storeFactory();
            // K02 records what the member reads from its own cgroup and runtime. All six values are read before the marker is written, so before the consumer exists.
            RuntimeFacts? facts = null;
            if (identity.ScenarioId == "K02")
            {
                CgroupLimits limits = cgroup.ReadLimits();
                facts = new RuntimeFacts(limits.CgroupV2, limits.CpuMax, limits.MemoryMax, runtime.ProcessorCount, runtime.MinWorkerThreads, runtime.MaxWorkerThreads);
            }
            // K03 records five values the same way: the cgroup limits and the garbage collector's mode and total available memory, all read before the marker is written.
            MemoryRuntimeFacts? memoryFacts = null;
            if (identity.ScenarioId == "K03")
            {
                CgroupLimits limits = cgroup.ReadLimits();
                GcMemoryFigures figures = gc.Read();
                memoryFacts = new MemoryRuntimeFacts(limits.CgroupV2, limits.CpuMax, limits.MemoryMax, figures.ServerGc, figures.TotalAvailableMemoryBytes);
            }
            // K04 records the cgroup limits and three counts from resolv.conf, never a search domain or an address (plan k04-dns-smoke 3A.5).
            ResolverFacts? resolverFacts = null;
            if (identity.ScenarioId == "K04")
            {
                CgroupLimits limits = cgroup.ReadLimits();
                ResolvConfFacts conf = resolv.Read();
                resolverFacts = new ResolverFacts(limits.CgroupV2, limits.CpuMax, limits.MemoryMax, conf.Ndots, conf.SearchCount, conf.NameserverCount);
            }
            await store.RegisterAsync(ConsumerRecordCodec.Registration(identity, plan, configuration, clock.GetUtcNow(), facts, memoryFacts, resolverFacts), cancellationToken).ConfigureAwait(false);
            if (plan.ResourceIntervalMs is not null) AppendResource();
            failure = "consumer_fatal_error";
            var handlers = new ConsumerProcessingHandlers(
                (_, partitions) => PartitionEvent("assigned", partitions),
                (_, partitions) => PartitionEvent("revoked", partitions),
                (_, partitions) => PartitionEvent("lost", partitions),
                (_, committed) => Append(() => ConsumerRecordCodec.Commit(identity.PodName, rows, committed, clock.GetUtcNow())),
                plan.RecordsConsumerErrors ? (_, error) => RecordConsumerError("error_handler", error) : null,
                // Only K02 records statistics rows and only K04 connections rows; K03's resource rows read the cgroup and the garbage collector on the timer.
                plan.RecordsCommitStatistics ? (_, raw) => RecordCommitStatistics(raw)
                    : plan.RecordsConnections ? (_, raw) => RecordConnections(raw)
                    : plan.ResourceIntervalMs is not null && identity.ScenarioId == "K02" ? (_, raw) => RecordStatistics(raw) : null);
            consumer = consumerFactory(configuration, handlers);
            consumer.Subscribe("document-events");
            if (plan.ResourceIntervalMs is { } resourceInterval)
            {
                // A tick that finds the earlier tick's append still running is skipped, and a failed append is seen by the consume loop before its next message (R1-10).
                var interval = TimeSpan.FromMilliseconds(resourceInterval);
                resourceTimer = clock.CreateTimer(_ =>
                {
                    if (Interlocked.Exchange(ref resourceTicking, 1) == 1) return;
                    try { AppendResource(); }
                    catch (Exception) { }
                    finally { Volatile.Write(ref resourceTicking, 0); }
                }, null, interval, interval);
            }
            // A stop counts only if it arrives after Subscribe has returned. An earlier one takes the existing failure path.
            if (plan.StopConfigured && !cancellationToken.IsCancellationRequested)
            {
                stopArmed = true;
                stopRegistration = cancellationToken.Register(() => stop.Observe(clock.GetUtcNow()));
            }
            long windowStart = clock.GetTimestamp();
            watchdog = clock.CreateTimer(_ =>
            {
                watchdogFired = true;
                exitProcess(124);
            }, null, TimeSpan.FromMilliseconds(plan.WindowMs + 120000), Timeout.InfiniteTimeSpan);
            (int Count, int EveryMs, int DurationMs) pauses = plan.IdlePauses is { } declared ? (declared.Count, declared.EveryMs, declared.DurationMs) : default;
            int pauseNumber = 1;
            while (true)
            {
                TimeSpan elapsed = clock.GetElapsedTime(windowStart);
                if (elapsed >= TimeSpan.FromMilliseconds(plan.WindowMs))
                {
                    // Only K04 stays past its window: until a statistics report follows window_ended, or the wait ends.
                    if (!plan.RecordsConnections) break;
                    if (!windowEnded)
                    {
                        Append(() => ConsumerRecordCodec.WindowEnded(identity.PodName, rows, clock.GetUtcNow()));
                        ThrowIfAppendFailed();
                        windowEnded = true;
                    }
                    if (reportedAfterWindow || elapsed >= TimeSpan.FromMilliseconds(plan.WindowMs + FinalReportWaitMs)) break;
                }
                if (stopArmed)
                {
                    if (stop.Observed is not null) break;
                }
                else cancellationToken.ThrowIfCancellationRequested();
                if (!windowEnded && pauseNumber <= pauses.Count && clock.GetElapsedTime(windowStart) >= TimeSpan.FromMilliseconds((double)pauseNumber * pauses.EveryMs))
                {
                    await PauseScheduledAsync(pauseNumber++, pauses.DurationMs).ConfigureAwait(false);
                    continue;
                }
                ConsumeResult<byte[], byte[]>? message = Poll();
                ThrowIfAppendFailed();
                // A fenced instance stops at once and does not process the message Poll returned, if any (ADR-022 Amendment 2, "Fenced ending").
                if (plan.FencedEnding && fatal.Observed is not null)
                {
                    fenced = true;
                    break;
                }
                if (message is null) continue;
                if (plan.Zombie) ZombieConsume(message);
                else await ProcessAsync(message, ++ordinal).ConfigureAwait(false);
            }
            if (stopArmed && stop.Observed is { } observed)
            {
                Append(() => ConsumerRecordCodec.StopObserved(identity.PodName, rows, observed));
                ThrowIfAppendFailed();
                stopShutdown = true;
            }
            failure = plan.KillCount is null ? null : "consumer_kill_count_not_reached";
        }
        catch (Exception exception)
        {
            cause = exception;
            failure = appendFailed ? "consumer_record_append_failed" : exception.Message is
                "consumer_identity_invalid" or "consumer_plan_invalid" or "consumer_setting_not_supported"
                    ? exception.Message : failure ?? "consumer_fatal_error";
        }
        finally
        {
            if (consumer is not null && !killFailed && !fenced && plan?.FencedEnding == true && fatal.Observed is not null)
                fenced = true;
            if (consumer is not null && !killFailed && fenced)
            {
                // The consumer is destroyed without Close (S57): the group already replaced this instance. The record closes first, so no later callback appends.
                lock (gate) recordOpen = false;
                try { consumer.Dispose(); }
                catch (Exception exception)
                {
                    cause ??= exception;
                    failure = appendFailed ? "consumer_record_append_failed" : failure ?? "consumer_close_failed";
                }
                monitoring?.Complete(failure is null);
            }
            else if (consumer is not null && !killFailed && stopShutdown)
            {
                shutdownStarted = clock.GetUtcNow();
                try
                {
                    if (plan!.ShutdownMode == "close")
                    {
                        await Task.Run(consumer.Close, CancellationToken.None)
                            .WaitAsync(TimeSpan.FromSeconds(30), clock, CancellationToken.None).ConfigureAwait(false);
                        Volatile.Write(ref closeReturned, true);
                        ThrowIfAppendFailed();
                        consumer.Dispose();
                    }
                    else consumer.Dispose();
                }
                catch (TimeoutException) { shutdownOutcome = "timed_out"; }
                catch (Exception exception)
                {
                    cause ??= exception;
                    shutdownOutcome = "failed";
                }
                // Close the record before the end time is taken, so a callback that a timed-out Close raises later
                // appends nothing and the receipt counts every appended row.
                lock (gate) recordOpen = false;
                shutdownEnded = clock.GetUtcNow();
                if (appendFailed) failure = "consumer_record_append_failed";
                monitoring?.Complete(shutdownOutcome == "ok");
            }
            else if (consumer is not null && !killFailed)
            {
                try
                {
                    try
                    {
                        await Task.Run(consumer.Close, CancellationToken.None)
                            .WaitAsync(TimeSpan.FromSeconds(30), clock, CancellationToken.None).ConfigureAwait(false);
                        Volatile.Write(ref closeReturned, true);
                    }
                    catch (KafkaException exception) when (plan!.FencedEnding && exception.Error.IsFatal && fatal.Observed is not null && !appendFailed && failure is null)
                    {
                        // Close threw a fatal error after error_handler already recorded the fatal row; still dispose without marking close failed.
                    }
                    ThrowIfAppendFailed();
                    // The timer stops before the last resource row, which follows the close and precedes the completion receipt.
                    if (resourceTimer is not null) { await resourceTimer.DisposeAsync().ConfigureAwait(false); resourceTimer = null; }
                    if (plan!.ResourceIntervalMs is not null && failure is null) { AppendResource(); ThrowIfAppendFailed(); }
                    if (plan!.FencedEnding && !appendFailed && failure is null && fatal.Observed is not null)
                        lock (gate) recordOpen = false;
                    consumer.Dispose();
                }
                catch (Exception exception)
                {
                    cause ??= exception;
                    failure = appendFailed ? "consumer_record_append_failed" : failure ?? "consumer_close_failed";
                }
                lock (gate) recordOpen = false;
                if (appendFailed) failure = "consumer_record_append_failed";
                if (plan!.FencedEnding && !appendFailed && failure is null && fatal.Observed is not null)
                    fenced = true;
                monitoring?.Complete(failure is null);
            }
        }
        try
        {
            if (failure is null && !watchdogFired && stopShutdown)
            {
                try
                {
                    // Not a completion: the stop receipt replaces completion.json. The token cannot fail the upload.
                    await store!.WriteStopReceiptAsync(ConsumerRecordCodec.StopReceipt(identity!, plan!, rows, processed,
                        stop.Observed!.Value, shutdownStarted, shutdownEnded, shutdownOutcome, clock.GetUtcNow()), CancellationToken.None).ConfigureAwait(false);
                }
                catch (Exception exception)
                {
                    cause ??= exception;
                    failure = "consumer_stop_receipt_failed";
                }
            }
            else if (failure is null && !watchdogFired && fenced)
            {
                try
                {
                    // Not a completion: the fenced receipt replaces completion.json. The token cannot fail the upload.
                    FatalObservation.Record first = fatal.Observed!;
                    await store!.WriteFencedReceiptAsync(ConsumerRecordCodec.FencedReceipt(identity!, plan!, rows, processed,
                        first.Error, first.Time, clock.GetUtcNow()), CancellationToken.None).ConfigureAwait(false);
                }
                catch (Exception exception)
                {
                    cause ??= exception;
                    failure = "consumer_fenced_receipt_failed";
                }
            }
            else if (failure is null && !watchdogFired)
            {
                try
                {
                    await store!.CompleteAsync(ConsumerRecordCodec.Completion(identity!, plan!, rows, processed, clock.GetUtcNow()), cancellationToken).ConfigureAwait(false);
                }
                catch (Exception exception)
                {
                    cause ??= exception;
                    failure = "consumer_completion_failed";
                }
            }
        }
        finally
        {
            watchdog?.Dispose();
            if (resourceTimer is not null) await resourceTimer.DisposeAsync().ConfigureAwait(false);
            await stopRegistration.DisposeAsync().ConfigureAwait(false);
        }
        if (watchdogFired) return 124;
        if (failure is null) return 0;
        await (error ?? Console.Error).WriteLineAsync($"consumer_processing_failed reason={failure} scenario_id={Display(identity?.ScenarioId)} run_id={Display(identity?.RunId)} role={Display(identity?.Role)}{CauseSuffix(cause)}").ConfigureAwait(false);
        if (killFailed) exitProcess(1);
        return 1;

        void ThrowIfAppendFailed()
        {
            if (appendFailed) throw new InvalidOperationException("consumer_record_append_failed");
        }

        // With a stop configured, every append and processing wait ignores the stop token for the whole run, so the
        // token cancelled by a stop cannot fail the work that finishes the message in progress or records the shutdown.
        CancellationToken WorkToken() => plan?.StopConfigured == true ? CancellationToken.None : cancellationToken;

        void Append(Func<byte[]> serialize)
        {
            // The lock lets a stop shutdown close the record while a callback of a timed-out Close may still run.
            lock (gate)
            {
                if (!recordOpen || appendFailed) return;
                try
                {
                    store!.AppendAsync(serialize(), WorkToken()).GetAwaiter().GetResult();
                    rows++;
                }
                catch (Exception)
                {
                    appendFailed = true;
                    throw;
                }
            }
        }

        // One statistics row per callback before Close returns (plan k02-run of issue 922, 3A.3). The callback runs on the consume thread; an append failure is seen by the consume loop through appendFailed, so none reaches Consume.
        void RecordStatistics(string raw)
        {
            if (Volatile.Read(ref closeReturned)) return;
            try { Append(() => ConsumerRecordCodec.Statistics(identity!.PodName, rows, raw, clock.GetUtcNow())); }
            catch (Exception) { }
        }

        // One commit_statistics row per callback before Close returns (ADR-022 Amendment 4, "Commit-statistics rows"). No failure reaches Consume.
        void RecordCommitStatistics(string raw)
        {
            if (Volatile.Read(ref closeReturned)) return;
            try { Append(() => ConsumerRecordCodec.CommitStatistics(identity!.PodName, rows, raw, clock.GetUtcNow())); }
            catch (Exception) { }
        }

        // C09's explicit commit: one synchronous Commit of the processed message, then one row, before the next Consume (ADR-022 Amendment 4, "Explicit commit" and "Failed commit").
        void CommitExplicitly(ConsumeResult<byte[], byte[]> message)
        {
            TopicPartitionOffset submitted = new(message.TopicPartition, message.Offset + 1);
            KafkaException? rejected = null;
            DateTimeOffset started = clock.GetUtcNow();
            try { consumer!.Commit(message); }
            catch (KafkaException exception) { rejected = exception; }
            DateTimeOffset ended = clock.GetUtcNow();
            Append(() => ConsumerRecordCodec.ExplicitCommit(identity!.PodName, rows, submitted, rejected, started, ended, clock.GetUtcNow()));
            ThrowIfAppendFailed();
            // A failed commit does not stop the member, except a fatal one, which ends it after its row is written.
            if (rejected?.Error.IsFatal == true) throw rejected;
        }

        // One connections row per statistics callback before Close returns (plan k04-dns-smoke 3A.5). As with statistics rows, no failure reaches Consume.
        void RecordConnections(string raw)
        {
            if (Volatile.Read(ref closeReturned)) return;
            try
            {
                Append(() => ConsumerRecordCodec.Connections(identity!.PodName, rows, raw, clock.GetUtcNow()));
                if (windowEnded) reportedAfterWindow = true;
            }
            catch (Exception) { }
        }

        // K04's pause makes the broker connection idle: it pauses the whole assignment, keeps polling and keeps the messages, then resumes (plan k04-dns-smoke 3A.4).
        async Task PauseScheduledAsync(int number, int durationMs)
        {
            TopicPartition[] paused = consumer!.Assignment.ToArray();
            consumer.Pause(paused);
            Append(() => ConsumerRecordCodec.Pause(identity!.PodName, rows, "started", number, clock.GetUtcNow()));
            ThrowIfAppendFailed();
            PollWhilePaused(durationMs);
            Append(() => ConsumerRecordCodec.Pause(identity!.PodName, rows, "ended", number, clock.GetUtcNow()));
            ThrowIfAppendFailed();
            await ResumeAndProcessAsync(paused).ConfigureAwait(false);
        }

        void PollWhilePaused(int durationMs)
        {
            long pauseStarted = clock.GetTimestamp();
            while (clock.GetElapsedTime(pauseStarted) < TimeSpan.FromMilliseconds(durationMs))
            {
                WorkToken().ThrowIfCancellationRequested();
                ConsumeResult<byte[], byte[]>? next = Poll();
                ThrowIfAppendFailed();
                if (next is not null) buffered.Enqueue((next, ++ordinal));
            }
        }

        // Resumes only the partitions the member still holds, then processes the buffer in order.
        async Task ResumeAndProcessAsync(TopicPartition[] paused)
        {
            consumer!.Resume(paused.Where(held.Contains).ToArray());
            while (buffered.TryDequeue(out var item))
                if (held.Contains(item.Message.TopicPartition))
                    await ProcessAsync(item.Message, item.Ordinal).ConfigureAwait(false);
        }

        // One resource row: the cgroup's cpu.stat (K02) or memory files and the garbage collector's figures (K03), read under the append lock, so row_sequence follows the order of the reads (ADR-022 Amendment 3, "Resource rows").
        void AppendResource() =>
            Append(() => identity!.ScenarioId == "K03"
                ? ConsumerRecordCodec.MemoryResource(identity.PodName, rows, memoryCgroup.ReadMemory(), gc.Read(), clock.GetUtcNow())
                : ConsumerRecordCodec.Resource(identity.PodName, rows, cgroup.ReadCpuStat(), clock.GetUtcNow()));

        void PartitionEvent(string name, List<TopicPartition> partitions)
        {
            if (appendFailed || !recordOpen) return;
            // An eager assignment is a member's whole holding. A cooperative one is incremental: it adds to what the member holds (S56).
            if (name == "assigned")
            {
                if (configuration!.Get("partition.assignment.strategy") != "cooperative-sticky") held.Clear();
                held.UnionWith(partitions);
            }
            else held.ExceptWith(partitions);
            int pending = buffered.Count;
            for (int index = 0; index < pending; index++)
            {
                var item = buffered.Dequeue();
                if (held.Contains(item.Message.TopicPartition)) buffered.Enqueue(item);
            }
            Append(() => ConsumerRecordCodec.PartitionEvent(identity!.PodName, rows, name,
                partitions.Select(partition => partition.Partition.Value), clock.GetUtcNow()));
        }

        // Appends one consumer_error row. A fenced-ending subject keeps the first fatal one for its receipt, noted under the append lock so it is the first by row sequence.
        void RecordConsumerError(string source, Error error) =>
            Append(() =>
            {
                DateTimeOffset time = clock.GetUtcNow();
                if (plan!.FencedEnding && error.IsFatal) fatal.Observe(error, time);
                return ConsumerRecordCodec.ConsumerError(identity!.PodName, rows, source, error, time);
            });

        // A zombie consumes and records the message and stores its offset, and does no processing (ADR-022 Amendment 2, "Zombie").
        void ZombieConsume(ConsumeResult<byte[], byte[]> message)
        {
            Append(() => ConsumerRecordCodec.ZombieConsumed(identity!.PodName, rows, message, clock.GetUtcNow()));
            ThrowIfAppendFailed();
            if (configuration!.EnableAutoOffsetStore == false)
            {
                try { consumer!.StoreOffset(message); }
                catch (KafkaException exception) when (exception.Error.Code == ErrorCode.Local_State) { }
            }
        }

        ConsumeResult<byte[], byte[]>? Poll()
        {
            try { return consumer!.Consume(TimeSpan.FromMilliseconds(100)); }
            catch (ConsumeException exception) when (!appendFailed && (plan!.RecordsConsumerErrors || !exception.Error.IsFatal))
            {
                if (plan!.RecordsConsumerErrors)
                    RecordConsumerError("consume", exception.Error);
                // A fenced-ending subject ends through its loop instead of rethrowing (F1).
                if (exception.Error.IsFatal && !plan.FencedEnding) throw;
                return null;
            }
        }

        void SelfKill(ConsumeResult<byte[], byte[]> message)
        {
            Append(() => ConsumerRecordCodec.KillIntent(identity!.PodName, rows, message.Partition.Value, message.Offset.Value, clock.GetUtcNow()));
            ThrowIfAppendFailed();
            killFailed = true;
            failure = "consumer_self_kill_failed";
            signal(9);
            throw new InvalidOperationException(failure);
        }

        async Task ProcessAsync(ConsumeResult<byte[], byte[]> message, long messageOrdinal)
        {
            ThrowIfAppendFailed();
            if (plan!.KillCount == messageOrdinal)
            {
                SelfKill(message);
                return;
            }
            bool slow = plan.SlowMessage?.Ordinal == messageOrdinal;
            DateTimeOffset started = clock.GetUtcNow();
            int duration = slow ? plan.SlowMessage!.DurationMs : plan.ProcessingDelayMs;
            TopicPartition[]? paused = null;
            if (slow && plan.SlowMessage!.Mode == "pause")
            {
                paused = consumer!.Assignment.ToArray();
                consumer.Pause(paused);
                PollWhilePaused(duration);
            }
            else if (duration > 0 && plan.CpuBound)
                CpuBurner.Burn(runtime, clock, duration, WorkToken());
            else if (duration > 0)
                await Task.Delay(TimeSpan.FromMilliseconds(duration), clock, WorkToken()).ConfigureAwait(false);
            DateTimeOffset ended = clock.GetUtcNow();
            Append(() => ConsumerRecordCodec.Processed(identity!.PodName, rows, message, slow, started, ended));
            ThrowIfAppendFailed();
            processed++;
            if (plan.CommitMode == "explicit") CommitExplicitly(message);
            else if (configuration!.EnableAutoOffsetStore == false)
            {
                try { consumer!.StoreOffset(message); }
                catch (KafkaException exception) when (exception.Error.Code == ErrorCode.Local_State) { }
            }
            if (paused is not null) await ResumeAndProcessAsync(paused).ConfigureAwait(false);
        }
    }

    // The first fatal consumer error a fenced-ending subject recorded, written under the append lock and read by the worker loop.
    private sealed class FatalObservation
    {
        internal sealed record Record(Error Error, DateTimeOffset Time);
        private Record? first;
        internal void Observe(Error error, DateTimeOffset time) => Interlocked.CompareExchange(ref first, new Record(error, time), null);
        internal Record? Observed => Volatile.Read(ref first);
    }

    // The stop request's time, read by the worker loop while the token's callback may write it from another thread.
    private sealed class StopObservation
    {
        private long ticks;
        internal void Observe(DateTimeOffset time) => Interlocked.CompareExchange(ref ticks, time.UtcTicks, 0);
        internal DateTimeOffset? Observed => Volatile.Read(ref ticks) is var value and not 0 ? new DateTimeOffset(value, TimeSpan.Zero) : null;
    }

    private static string CauseSuffix(Exception? cause) => cause is null ? string.Empty : " cause=" + ExceptionSummary.Describe(cause);

    private static string Display(string? value) => string.IsNullOrEmpty(value) ? "unknown" : value;
}
