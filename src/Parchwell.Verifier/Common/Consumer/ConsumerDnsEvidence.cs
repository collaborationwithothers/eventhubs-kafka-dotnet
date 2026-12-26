using System.Diagnostics.CodeAnalysis;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Parchwell.Verifier.Common.Consumer;

/// <summary>One count of a member's DNS queries: the name class, query type and response code, and how many queries had them.</summary>
internal sealed record ConsumerDnsRow(string Class, string Type, string Rcode, int Count);

/// <summary>What the workflow counted for one member of a K04 repeat. It holds no DNS name and no address.</summary>
internal sealed record ConsumerDnsMember(string PodUid, int Unparsed, int DistinctSearchNames, IReadOnlyList<ConsumerDnsRow> Rows);

/// <summary>
/// The DNS evidence document a K04 consumer verify is given in <c>Verifier:ConsumerDnsEvidence</c> (plan k04-run of issue 1023, 3B.5 and 3C.1).
/// The shape is closed at every level. The workflow counts the queries from the CoreDNS logs; the verifier checks the shape here and derives every published figure from it.
/// </summary>
internal sealed partial record ConsumerDnsEvidence(ConsumerDnsMember Subject, ConsumerDnsMember Witness)
{
    private const int MaximumRows = 64;

    [GeneratedRegex(@"\A[A-Z0-9-]{1,16}\z")]
    private static partial Regex QueryType();

    [GeneratedRegex(@"\A(?:[A-Z0-9]{1,16}|-)\z")]
    private static partial Regex ResponseCode();

    /// <summary>Reads the document, and returns false for text that is not exactly its shape.</summary>
    internal static bool TryParse(string? text, [NotNullWhen(true)] out ConsumerDnsEvidence? evidence)
    {
        evidence = null;
        if (text is null) return false;
        try
        {
            using JsonDocument document = JsonDocument.Parse(text);
            JsonElement root = document.RootElement;
            if (!Has(root, "schema_version", "subject", "witness") || !Count(root.GetProperty("schema_version"), 1, out int version) || version != 1) return false;
            if (!TryReadMember(root.GetProperty("subject"), out ConsumerDnsMember? subject) || !TryReadMember(root.GetProperty("witness"), out ConsumerDnsMember? witness)) return false;
            evidence = new(subject, witness);
            return true;
        }
        // A lone UTF-16 surrogate escape parses but cannot be read as text.
        catch (Exception exception) when (exception is JsonException or InvalidOperationException or ArgumentException)
        {
            return false;
        }
    }

    private static bool TryReadMember(JsonElement member, [NotNullWhen(true)] out ConsumerDnsMember? result)
    {
        result = null;
        if (!Has(member, "pod_uid", "unparsed", "distinct_search_names", "rows")) return false;
        JsonElement uid = member.GetProperty("pod_uid");
        if (uid.ValueKind != JsonValueKind.String || !Guid.TryParseExact(uid.GetString(), "D", out _)) return false;
        if (!Count(member.GetProperty("unparsed"), 0, out int unparsed) || !Count(member.GetProperty("distinct_search_names"), 0, out int searchNames) ||
            !TryReadRows(member.GetProperty("rows"), out ConsumerDnsRow[]? rows)) return false;
        result = new(uid.GetString()!, unparsed, searchNames, rows);
        return true;
    }

    /// <summary>
    /// Reads a <c>rows</c> array: at most 64 rows, sorted by class, type and response code in ordinal order with no repeated triple, each with a count of at least 1.
    /// The candidate judge holds the <c>k04</c> block's rows to the same rules.
    /// </summary>
    internal static bool TryReadRows(JsonElement array, [NotNullWhen(true)] out ConsumerDnsRow[]? rows)
    {
        rows = null;
        if (array.ValueKind != JsonValueKind.Array || array.GetArrayLength() > MaximumRows) return false;
        var read = new List<ConsumerDnsRow>();
        foreach (JsonElement row in array.EnumerateArray())
        {
            if (!Has(row, "class", "type", "rcode", "count")) return false;
            JsonElement kind = row.GetProperty("class"), type = row.GetProperty("type"), rcode = row.GetProperty("rcode");
            if (kind.ValueKind != JsonValueKind.String || type.ValueKind != JsonValueKind.String || rcode.ValueKind != JsonValueKind.String) return false;
            var next = new ConsumerDnsRow(kind.GetString()!, type.GetString()!, rcode.GetString()!, 0);
            if (next.Class is not ("absolute" or "search" or "other") || !QueryType().IsMatch(next.Type) || !ResponseCode().IsMatch(next.Rcode) ||
                !Count(row.GetProperty("count"), 1, out int count)) return false;
            if (read.Count > 0 && Compare(read[^1], next) >= 0) return false;
            read.Add(next with { Count = count });
        }
        rows = read.ToArray();
        return true;
    }

    private static int Compare(ConsumerDnsRow left, ConsumerDnsRow right)
    {
        int order = string.CompareOrdinal(left.Class, right.Class);
        if (order == 0) order = string.CompareOrdinal(left.Type, right.Type);
        return order == 0 ? string.CompareOrdinal(left.Rcode, right.Rcode) : order;
    }

    // Exactly these property names, once each.
    private static bool Has(JsonElement element, params string[] names) =>
        element.ValueKind == JsonValueKind.Object &&
        element.EnumerateObject().Select(property => property.Name).Order(StringComparer.Ordinal).SequenceEqual(names.Order(StringComparer.Ordinal));

    private static bool Count(JsonElement element, int minimum, out int value)
    {
        value = 0;
        return element.ValueKind == JsonValueKind.Number && element.TryGetInt32(out value) && value >= minimum;
    }
}
