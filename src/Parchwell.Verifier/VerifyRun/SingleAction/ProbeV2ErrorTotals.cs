using System.Text;
using System.Text.RegularExpressions;

namespace Parchwell.Verifier.VerifyRun.SingleAction;

// Checks that a repeat's error totals agree with its error rows
// (docs/operations/single-action-contract.md, "Enforced evidence checks"). They cannot prove the counts right.
internal static partial class ProbeV2ErrorTotals
{
    internal const string Reason = "v2_error_totals";
    private const int MaxEntries = 16;
    private const int MaxTextBytes = 1024;
    private const int MaxRows = 32;

    // The item and stage are the judge's own, never the capture's.
    internal static bool Defective(string item, string stage, ProbeV2Repeat row)
    {
        bool counted = item == "A06" && stage == "action" && row.Admission == "required";
        if (!counted) return row.ClientErrorTotals is not null;
        if (row.ClientErrorTotals is not { } entries) return true;
        if (entries.Count > MaxEntries ||
            entries.Select(x => (x.Code, x.IsFatal, x.Origin, x.Text)).Distinct().Count() != entries.Count) return true;
        if (entries.Any(x => x.Code == 0 || x.Origin is not ("local" or "broker") ||
            Encoding.UTF8.GetByteCount(x.Text) > MaxTextBytes || WithoutEnding(x.Text) != x.Text ||
            x.Count < 1 || x.FirstElapsedMs < 0 || x.LastElapsedMs < x.FirstElapsedMs)) return true;

        var rows = row.ClientErrors.GroupBy(x => (x.Code, x.IsFatal, x.Origin, Text: WithoutEnding(x.Reason)))
            .ToDictionary(group => group.Key, group => group.ToArray());
        foreach (var (key, matching) in rows)
        {
            var entry = entries.FirstOrDefault(x => (x.Code, x.IsFatal, x.Origin, x.Text) == key);
            if (entry is null || entry.Count < matching.Length || entry.FirstElapsedMs != matching[0].ObservedElapsedMs ||
                entry.LastElapsedMs < matching[^1].ObservedElapsedMs ||
                entry.Count == matching.Length && entry.LastElapsedMs != matching[^1].ObservedElapsedMs) return true;
        }

        // Below the row limit every error has a row, so the totals add nothing to the rows.
        bool full = row.ClientErrors.Count >= MaxRows;
        long sum = entries.Sum(x => (long)x.Count);
        if (full ? sum < MaxRows : sum != row.ClientErrors.Count) return true;
        return entries.Any(x => !rows.ContainsKey((x.Code, x.IsFatal, x.Origin, x.Text)) &&
            (!full || x.FirstElapsedMs < row.ClientErrors[^1].ObservedElapsedMs));
    }

    internal static string WithoutEnding(string reason) => ErrorEnding().Replace(reason, string.Empty);

    // The same rule as the client's: \z, so that a final newline keeps the ending in place.
    [GeneratedRegex(@" \(after [0-9]+ms in state [A-Z0-9_]+(, [0-9]+ identical error\(s\) suppressed)?\)\z", RegexOptions.CultureInvariant)]
    private static partial Regex ErrorEnding();
}
