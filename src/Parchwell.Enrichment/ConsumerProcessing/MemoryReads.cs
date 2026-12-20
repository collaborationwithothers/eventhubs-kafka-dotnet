using System.Runtime;

namespace Parchwell.Enrichment.ConsumerProcessing;

/// <summary>
/// The counters of the member's cgroup memory files (plan k03-memory-smoke 3A.5, source L1: the kernel documentation of cgroup v2, "memory.current", "memory.peak" and "memory.events").
/// A value is null when its file or key cannot be read. The <c>memory.events</c> counts are hierarchical.
/// </summary>
internal sealed record CgroupMemoryStat(long? Current, long? Peak, long? EventsMax, long? EventsOom, long? EventsOomKill);

/// <summary>Reads the cgroup memory files of the member's own cgroup. A separate interface from <see cref="ICgroupReader"/>, so the test doubles of that interface are unchanged.</summary>
internal interface ICgroupMemoryReader
{
    CgroupMemoryStat ReadMemory();
}

/// <summary>The figures the .NET garbage collector reports (plan k03-memory-smoke 3A.5; L2). The GC figures describe the last collection, except <see cref="TotalMemory"/>.</summary>
internal sealed record GcMemoryFigures(bool ServerGc, long TotalAvailableMemoryBytes, long TotalMemory, long HeapSizeBytes, long TotalCommittedBytes);

/// <summary>Reads the garbage collector's figures. A separate interface from <see cref="IProcessRuntime"/>, so the test doubles of that interface are unchanged.</summary>
internal interface IGcMemoryRuntime
{
    GcMemoryFigures Read();
}

internal sealed class GcMemoryRuntime : IGcMemoryRuntime
{
    // One GetGCMemoryInfo call and one GetTotalMemory(false) call per read. Neither forces a collection.
    public GcMemoryFigures Read()
    {
        GCMemoryInfo info = GC.GetGCMemoryInfo();
        return new GcMemoryFigures(GCSettings.IsServerGC, info.TotalAvailableMemoryBytes, GC.GetTotalMemory(false), info.HeapSizeBytes, info.TotalCommittedBytes);
    }
}
