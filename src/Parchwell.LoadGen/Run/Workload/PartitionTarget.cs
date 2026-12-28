using System.Collections.Immutable;
using System.Text;

namespace Parchwell.LoadGen.Run.Workload;

/// <summary>Chooses the partition of a key when a profile declares <c>target_partitions</c>.</summary>
internal static class PartitionTarget
{
    // The index is CRC-32 of the UTF-8 key modulo the number of targets, so one key always goes to one partition (ADR-001).
    internal static int For(ImmutableArray<int> targets, string key) =>
        targets[(int)(Crc32(Encoding.UTF8.GetBytes(key)) % (uint)targets.Length)];

    // CRC-32, IEEE form (reflected polynomial 0xEDB88320). Written here so the project adds no package.
    private static uint Crc32(ReadOnlySpan<byte> bytes)
    {
        uint crc = 0xFFFFFFFF;
        foreach (byte value in bytes)
        {
            crc ^= value;
            for (int bit = 0; bit < 8; bit++) crc = (crc & 1) != 0 ? (crc >> 1) ^ 0xEDB88320u : crc >> 1;
        }
        return ~crc;
    }
}
