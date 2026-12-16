namespace Parchwell.Enrichment.ConsumerProcessing;

/// <summary>What a K02 member reads from its own process: the processor count and worker thread limits that every member records at start, and the CPU time the subject has used while it computes (ADR-022 Amendment 3).</summary>
internal interface IProcessRuntime
{
    /// <summary>The CPU time the process has used so far, <c>Environment.CpuUsage.TotalTime</c> (S66).</summary>
    TimeSpan CpuTime { get; }

    int ProcessorCount { get; }

    int MinWorkerThreads { get; }

    int MaxWorkerThreads { get; }
}

internal sealed class ProcessRuntime : IProcessRuntime
{
    public TimeSpan CpuTime => Environment.CpuUsage.TotalTime;

    public int ProcessorCount => Environment.ProcessorCount;

    public int MinWorkerThreads
    {
        get { ThreadPool.GetMinThreads(out int workerThreads, out _); return workerThreads; }
    }

    public int MaxWorkerThreads
    {
        get { ThreadPool.GetMaxThreads(out int workerThreads, out _); return workerThreads; }
    }
}

/// <summary>Computes on the calling thread until the process has used a given amount of CPU time (ADR-022 Amendment 3, "CPU-bound processing").</summary>
internal static class CpuBurner
{
    private static readonly TimeSpan CancellationCheckInterval = TimeSpan.FromMilliseconds(10);

    // Written after every chunk of work, so the compiler cannot remove the arithmetic.
    private static long sink;

    /// <summary>
    /// Returns once <paramref name="runtime"/> reports at least <paramref name="durationMs"/> more CPU time than at the call's start. It checks <paramref name="token"/>
    /// at least every 10 ms of elapsed time on <paramref name="clock"/>. It allocates nothing per iteration and never waits.
    /// </summary>
    public static void Burn(IProcessRuntime runtime, TimeProvider clock, int durationMs, CancellationToken token)
    {
        TimeSpan target = runtime.CpuTime + TimeSpan.FromMilliseconds(durationMs);
        long checkStart = clock.GetTimestamp();
        long state = Volatile.Read(ref sink);
        while (runtime.CpuTime < target)
        {
            for (int index = 0; index < 256; index++) state = unchecked(state * 6364136223846793005L + 1442695040888963407L);
            Volatile.Write(ref sink, state);
            if (clock.GetElapsedTime(checkStart) >= CancellationCheckInterval)
            {
                token.ThrowIfCancellationRequested();
                checkStart = clock.GetTimestamp();
            }
        }
    }
}
