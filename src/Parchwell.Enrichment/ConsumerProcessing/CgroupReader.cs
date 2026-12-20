using System.Globalization;
using System.Text;

namespace Parchwell.Enrichment.ConsumerProcessing;

/// <summary>The limits a member reads once from its own cgroup at start (ADR-022 Amendment 3, "Subject resources"). A value is null when its file cannot be read.</summary>
internal sealed record CgroupLimits(bool CgroupV2, string? CpuMax, string? MemoryMax);

/// <summary>The counters of the member's cgroup <c>cpu.stat</c> (ADR-022 Amendment 3, "Resource rows"). A value is null when the file or the key cannot be read.</summary>
internal sealed record CgroupCpuStat(long? UsageUsec, long? NrPeriods, long? NrThrottled, long? ThrottledUsec);

internal interface ICgroupReader
{
    CgroupLimits ReadLimits();

    CgroupCpuStat ReadCpuStat();
}

/// <summary>
/// Reads the cgroup v2 files of the member's own cgroup under <paramref name="root"/>, which is <c>/sys/fs/cgroup</c> in a container (plan k02-cpu-smoke, deployment assumption D1).
/// A file that does not exist, cannot be read or is larger than 4096 bytes reads as null, and no read throws.
/// </summary>
internal sealed class CgroupReader(string root) : ICgroupReader, ICgroupMemoryReader
{
    public const string DefaultRoot = "/sys/fs/cgroup";

    private const int MaximumBytes = 4096;

    public CgroupLimits ReadLimits() => new(File.Exists(Path.Combine(root, "cgroup.controllers")), ReadText("cpu.max"), ReadText("memory.max"));

    public CgroupCpuStat ReadCpuStat()
    {
        string? text = ReadText("cpu.stat", trimNewline: false);
        var values = new Dictionary<string, long>(StringComparer.Ordinal);
        if (text is not null)
        {
            foreach (string line in text.Split('\n'))
            {
                string[] parts = line.Split(' ');
                // Only a flat key and a nonnegative integer that fits 64 bits read as a value (S61, "cpu.stat").
                if (parts.Length == 2 && long.TryParse(parts[1], NumberStyles.None, CultureInfo.InvariantCulture, out long value))
                    values.TryAdd(parts[0], value);
            }
        }
        return new CgroupCpuStat(Get("usage_usec"), Get("nr_periods"), Get("nr_throttled"), Get("throttled_usec"));

        long? Get(string key) => values.TryGetValue(key, out long value) ? value : null;
    }

    public CgroupMemoryStat ReadMemory()
    {
        // memory.current and memory.peak hold one nonnegative integer (plan k03-memory-smoke 3A.5, source L1). Text that is not one reads as null.
        long? ReadSingle(string name) => ReadText(name) is { } text && long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out long value) ? value : null;
        long? current = ReadSingle("memory.current");
        long? peak = ReadSingle("memory.peak");
        string? text = ReadText("memory.events", trimNewline: false);
        var values = new Dictionary<string, long>(StringComparer.Ordinal);
        if (text is not null)
        {
            foreach (string line in text.Split('\n'))
            {
                string[] parts = line.Split(' ');
                // Only a flat key and a nonnegative integer that fits 64 bits read as a value (plan k03-memory-smoke 3A.5, source L1, "memory.events").
                if (parts.Length == 2 && long.TryParse(parts[1], NumberStyles.None, CultureInfo.InvariantCulture, out long value))
                    values.TryAdd(parts[0], value);
            }
        }
        return new CgroupMemoryStat(current, peak, Get("max"), Get("oom"), Get("oom_kill"));

        long? Get(string key) => values.TryGetValue(key, out long value) ? value : null;
    }

    // The text of a file with one trailing newline removed, or null when it is missing, unreadable or larger than 4096 bytes.
    private string? ReadText(string name, bool trimNewline = true)
    {
        try
        {
            using var stream = new FileStream(Path.Combine(root, name), FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1, FileOptions.None);
            byte[] buffer = new byte[MaximumBytes + 1];
            int length = 0;
            while (length < buffer.Length)
            {
                int read = stream.Read(buffer, length, buffer.Length - length);
                if (read == 0) break;
                length += read;
            }
            if (length > MaximumBytes) return null;
            string text = new UTF8Encoding(false, true).GetString(buffer, 0, length);
            return trimNewline && text.EndsWith('\n') ? text[..^1] : text;
        }
        catch (Exception)
        {
            return null;
        }
    }
}
