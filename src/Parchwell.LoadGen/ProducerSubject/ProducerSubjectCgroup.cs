using System.Globalization;
using System.Text;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>
/// Reads the files of the container's own cgroup (version 2), which hold its memory limit, its memory use and the
/// kernel's count of out-of-memory kills in it.
/// </summary>
/// <remarks>Every read returns null for a file that is missing, oversized or not in the expected form, and never throws.</remarks>
internal sealed class ProducerSubjectCgroup(string root)
{
    private const int MaximumBytes = 4096;

    internal bool IsVersion2 => File.Exists(Path.Combine(root, "cgroup.controllers"));

    internal long? MemoryMax => Number(Read("memory.max"));

    internal long? MemoryCurrent => Number(Read("memory.current"));

    internal long? MemoryPeak => Number(Read("memory.peak"));

    /// <summary>The quota and period as the file holds them, for example <c>200000 100000</c>.</summary>
    internal string? CpuMax
    {
        get
        {
            string[]? parts = Read("cpu.max")?.Split(' ');
            return parts is [var quota, var period] && (quota == "max" || Number(quota) is not null) && Number(period) is not null
                ? quota + " " + period
                : null;
        }
    }

    /// <summary>Reads <c>anon</c> or <c>file</c> from <c>memory.stat</c>.</summary>
    internal long? MemoryStat(string key) => Keyed(Read("memory.stat"), key);

    /// <summary>The number of processes the kernel has killed in this cgroup for memory.</summary>
    internal long? OomKill() => Keyed(Read("memory.events"), "oom_kill");

    private static long? Number(string? text) =>
        long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out long value) ? value : null;

    private static long? Keyed(string? text, string key)
    {
        foreach (string line in (text ?? "").Split('\n'))
            if (line.Split(' ') is [var name, var value] && name == key) return Number(value);
        return null;
    }

    private string? Read(string name)
    {
        try
        {
            // Cgroup files report a length of zero, so the bound is applied to what is read.
            using var file = new FileStream(Path.Combine(root, name), FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
            byte[] bytes = new byte[MaximumBytes + 1];
            int length = file.ReadAtLeast(bytes, bytes.Length, throwOnEndOfStream: false);
            if (length > MaximumBytes) return null;
            string text = Encoding.ASCII.GetString(bytes, 0, length).TrimEnd('\n');
            return text.Length == 0 ? null : text;
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException) { return null; }
    }
}
