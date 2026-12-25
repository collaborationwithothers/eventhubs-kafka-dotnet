using System.Globalization;

namespace Parchwell.Enrichment.ConsumerProcessing;

/// <summary>Three counts from the resolver configuration file of a member's pod. No search domain or address is kept, because a search domain can be an internal name.</summary>
internal sealed record ResolvConfFacts(int? Ndots, int? SearchCount, int? NameserverCount);

internal interface IResolvConfReader
{
    ResolvConfFacts Read();
}

/// <summary>Reads resolv.conf once for K04's registration marker (plan k04-dns-smoke 3A.5). A file that cannot be read gives three nulls.</summary>
internal sealed class ResolvConfReader(string path) : IResolvConfReader
{
    internal const string DefaultPath = "/etc/resolv.conf";
    // A real file is a few hundred characters; a larger one is treated as unreadable rather than read whole.
    private const int MaximumCharacters = 65536;

    public ResolvConfFacts Read()
    {
        try
        {
            using var reader = new StreamReader(path);
            char[] buffer = new char[MaximumCharacters + 1];
            int length = reader.ReadBlock(buffer, 0, buffer.Length);
            return length > MaximumCharacters ? new ResolvConfFacts(null, null, null) : Parse(new string(buffer, 0, length));
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
        {
            return new ResolvConfFacts(null, null, null);
        }
    }

    // A keyword counts only at the start of its line. The last ndots option and the last search line win; every nameserver line counts.
    private static ResolvConfFacts Parse(string text)
    {
        int? ndots = null;
        int search = 0;
        int nameservers = 0;
        foreach (string line in text.Split('\n'))
        {
            string[] words = line.Split([' ', '\t', '\r'], StringSplitOptions.RemoveEmptyEntries);
            if (words.Length == 0 || !line.StartsWith(words[0], StringComparison.Ordinal)) continue;
            if (words[0] == "nameserver" && words.Length > 1) nameservers++;
            else if (words[0] == "search") search = words.Length - 1;
            else if (words[0] == "options")
            {
                foreach (string option in words.Skip(1).Where(word => word.StartsWith("ndots:", StringComparison.Ordinal)))
                    ndots = int.TryParse(option.AsSpan(6), NumberStyles.None, CultureInfo.InvariantCulture, out int value) ? value : null;
            }
        }
        return new ResolvConfFacts(ndots, search, nameservers);
    }
}
