using System.Net;
using System.Net.Sockets;

namespace Parchwell.LoadGen.SingleActionV2;

internal sealed record ProbeV2ConnectionAttempt(int Ordinal, string AddressFamily, string AddressClass, string Outcome, long ElapsedMs);
internal sealed record ProbeV2Connection(int SchemaVersion, string Mode, bool Synthetic, string RunId,
    string ScenarioId, string ConfigurationId, string Stage, string SourceCommit, string JobName,
    string PodName, string PodUid, string ServiceAccount, int Port, string Resolution, int AddressCount,
    IReadOnlyList<ProbeV2ConnectionAttempt> Attempts);

// Records which kind of address the pod got for the bootstrap host, and whether TCP connected to it.
// A05 and A06 need this to show that the client was on the intended network path (issue 1102).
// It connects and closes without sending a byte, and the record holds no address or host name.
internal sealed class ProbeV2ConnectionCheck(Func<string, CancellationToken, Task<IPAddress[]>> resolve,
    Func<IPEndPoint, CancellationToken, Task> connect, TimeProvider clock)
{
    internal const string Marker = "PARCHWELL_PROBE_V2_CONNECTION ";
    internal const int MaxRecordBytes = 65536;
    // With these two values the check adds at most 50 s, which fits in the process's time together with
    // its five repeats, whether it runs before them (A06) or after them (A05).
    private const int MaxAttempts = 4;
    private static readonly TimeSpan OperationLimit = TimeSpan.FromSeconds(10);

    internal static ProbeV2ConnectionCheck Default(TimeProvider clock) => new(Dns.GetHostAddressesAsync, ConnectAsync, clock);

    internal static bool AppliesTo(string scenarioId, string stage) => scenarioId is "A05" or "A06" && stage == "action";

    internal static async Task ConnectAsync(IPEndPoint endpoint, CancellationToken token)
    {
        using var socket = new Socket(endpoint.AddressFamily, SocketType.Stream, ProtocolType.Tcp);
        await socket.ConnectAsync(endpoint, token).ConfigureAwait(false);
    }

    // Returns null when the process is stopping, so that no line is written.
    internal async Task<ProbeV2Connection?> CheckAsync(ProbeV2Options options, string bootstrapServers, CancellationToken token)
    {
        if (token.IsCancellationRequested) return null;
        string first = bootstrapServers.Split(',')[0];
        int separator = first.LastIndexOf(':');
        string host = first[..separator].Trim('[', ']');
        int port = int.Parse(first[(separator + 1)..], System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture);
        IPAddress[] addresses;
        try
        {
            addresses = await WithinLimitAsync(cancellation => resolve(host, cancellation), token).ConfigureAwait(false);
        }
        catch (Exception) when (!token.IsCancellationRequested) { return Record(options, port, "failed", 0, []); }
        catch (Exception) { return null; }

        IPAddress[] distinct = [.. addresses.Distinct()];
        var attempts = new List<ProbeV2ConnectionAttempt>();
        foreach (IPAddress address in distinct.Take(MaxAttempts))
        {
            long started = clock.GetTimestamp();
            string outcome;
            try
            {
                await WithinLimitAsync(async cancellation =>
                {
                    await connect(new IPEndPoint(address, port), cancellation).ConfigureAwait(false);
                    return true;
                }, token).ConfigureAwait(false);
                outcome = "connected";
            }
            catch (TimeoutException) { outcome = "timed_out"; }
            catch (SocketException exception)
            {
                outcome = exception.SocketErrorCode switch
                {
                    SocketError.ConnectionRefused => "refused",
                    SocketError.TimedOut => "timed_out",
                    SocketError.NetworkUnreachable or SocketError.HostUnreachable => "unreachable",
                    _ => "failed"
                };
            }
            catch (Exception) { outcome = "failed"; }
            if (token.IsCancellationRequested) return null;
            attempts.Add(new(attempts.Count + 1, address.AddressFamily == AddressFamily.InterNetwork ? "ipv4" : "ipv6",
                Classify(address), outcome, (long)clock.GetElapsedTime(started).TotalMilliseconds));
        }
        return token.IsCancellationRequested ? null : Record(options, port, "resolved", distinct.Length, attempts);
    }

    internal static string Classify(IPAddress address)
    {
        if (address.IsIPv4MappedToIPv6) address = address.MapToIPv4();
        if (IPAddress.IsLoopback(address) || address.Equals(IPAddress.Any) || address.Equals(IPAddress.IPv6Any)) return "other";
        if (address.AddressFamily != AddressFamily.InterNetwork)
            return address.IsIPv6LinkLocal ? "other" : address.IsIPv6UniqueLocal ? "private" : "public";
        byte[] bytes = address.GetAddressBytes();
        if (bytes[0] == 169 && bytes[1] == 254) return "other";
        bool isPrivate = bytes[0] == 10 || (bytes[0] == 172 && bytes[1] is >= 16 and <= 31) || (bytes[0] == 192 && bytes[1] == 168);
        return isPrivate ? "private" : "public";
    }

    // The wait ends at the limit, or when the process stops, even when the operation ignores its cancellation
    // token. Every way out then cancels the operation.
    private async Task<T> WithinLimitAsync<T>(Func<CancellationToken, Task<T>> operation, CancellationToken token)
    {
        using var abandon = new CancellationTokenSource();
        try { return await operation(abandon.Token).WaitAsync(OperationLimit, clock, token).ConfigureAwait(false); }
        finally { await abandon.CancelAsync().ConfigureAwait(false); }
    }

    private static ProbeV2Connection Record(ProbeV2Options options, int port, string resolution, int addressCount,
        IReadOnlyList<ProbeV2ConnectionAttempt> attempts) => new(1, "probe_v2_connection", true, options.RunId,
        options.ScenarioId, options.ConfigurationId, options.Stage, options.SourceCommit, options.JobName,
        options.PodName, options.PodUid, options.ServiceAccount, port, resolution, addressCount, attempts);
}
