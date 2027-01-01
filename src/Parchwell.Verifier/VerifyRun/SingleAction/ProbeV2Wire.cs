using System.Text.Json;
using System.Text.Json.Serialization;
using Parchwell.Verifier.Common.SingleAction;

namespace Parchwell.Verifier.VerifyRun.SingleAction;

internal sealed record ProbeV2Registration(int SchemaVersion, string Mode, bool Synthetic, string RunId,
    string ScenarioId, string ConfigurationId, string Stage, string SourceCommit, string JobName,
    string PodName, string PodUid, string ServiceAccount);
internal sealed record ProbeV2CaptureFile(int SchemaVersion, string Mode, bool Synthetic, string RunId,
    string ScenarioId, string ConfigurationId, string Stage, string SourceCommit, string JobName,
    string PodName, string PodUid, string ServiceAccount, string ManagedVersion, string NativeVersion,
    IReadOnlyList<ProbeV2Repeat> Repeats, int HandlerExitCode, bool CleanupCompleted, bool HostCleanupCompleted);
internal sealed record ProbeV2Error(int Code, bool IsFatal, string Origin, string Reason, long ObservedElapsedMs, long Sequence);
internal sealed record ProbeV2ErrorTotal(int Code, bool IsFatal, string Origin, string Text, int Count, long FirstElapsedMs, long LastElapsedMs);
internal sealed record ProbeV2Requested(string Topic, string PartitionMode, int? Partition, long? Offset, string KeyBase64, string? ValueBase64);
internal sealed record ProbeV2Delivery(string Topic, int Partition, long Offset, string PersistenceStatus,
    ProbeV2Error? Error, long ObservedElapsedMs, long Sequence);
internal sealed record ProbeV2Record(string Topic, int Partition, long Offset, string KeyBase64, string? ValueBase64,
    long ObservedElapsedMs, long Sequence);
internal sealed record ProbeV2ReadObservation(int RecordsSeen, int EofCount, ProbeV2Record? Record);
internal sealed record ProbeV2Statistics(long Sequence, long ObservedElapsedMs, string RawBase64);
internal sealed record ProbeV2Repeat(int Repeat, string Admission, string? ClientId, string Action, bool Terminal,
    long ElapsedMs, long? TerminalUnixMs, IReadOnlyDictionary<string, string> Settings, IReadOnlyList<string> OmittedKeys,
    int[]? MetadataPartitions, ProbeV2Requested? Requested, ProbeV2Delivery? Delivery,
    ProbeV2ReadObservation ReadObservation, string? Result, ProbeV2Error? Error,
    IReadOnlyList<ProbeV2Error> ClientErrors, IReadOnlyList<ProbeV2Statistics> Statistics, IReadOnlyList<string> Diagnostics,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] IReadOnlyList<ProbeV2ErrorTotal>? ClientErrorTotals = null)
{
    // A missing key leaves this unset. An explicit null is never a count.
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public long? ClientErrorsDropped
    {
        get;
        init => field = value is >= 0 ? value : throw new JsonException("v2_error_count");
    }
}
internal sealed record ProbeV2Pod(int SchemaVersion, string JobName, string PodName, string PodUid, string ServiceAccount,
    string OwnerKind, string OwnerName, string ImageDigest);

// The connection record the A05 and A06 action stages write (docs/operations/single-action-contract.md).
internal sealed record ProbeV2ConnectionAttempt(int Ordinal, string AddressFamily, string AddressClass, string Outcome, long ElapsedMs);
internal sealed record ProbeV2Connection(int SchemaVersion, string Mode, bool Synthetic, string RunId,
    string ScenarioId, string ConfigurationId, string Stage, string SourceCommit, string JobName,
    string PodName, string PodUid, string ServiceAccount, int Port, string Resolution, int AddressCount,
    IReadOnlyList<ProbeV2ConnectionAttempt> Attempts);

internal static class ProbeV2Wire
{
    internal static bool ValidDropCount(ProbeV2Repeat repeat, int capacity) =>
        repeat.ClientErrorsDropped.HasValue == (repeat.Admission == "required" && repeat.ClientErrors.Count == capacity);

    internal static T Read<T>(ReadOnlyMemory<byte> bytes, long maximum) where T : class => SingleActionWire.Read<T>(bytes, maximum);
    internal static byte[] Write<T>(T value, long maximum) => SingleActionWire.Write(value, maximum);
}
