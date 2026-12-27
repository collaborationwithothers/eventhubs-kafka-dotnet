using System.Globalization;
using System.Text.Json.Serialization;

namespace Parchwell.Verifier.VerifyRun.ProducerSubject;

/// <summary>What the workflow saw of one repeat's pod and network policy, one object of the <c>RepeatEvidence</c> setting.</summary>
/// <remarks>
/// The workflow records facts and this judge decides what they mean (docs/adr/ADR-019.md). A null value was not observed.
/// The keys are listed in docs/operations/verifier-contract.md, "Producer-subject judgement".
/// </remarks>
internal sealed record ProducerSubjectPodEvidence(int Repeat, bool Observed, string? PodName, string? PodUid, string? PodReason,
    string? ProducerReason, int? ProducerExitCode, string? PublisherReason, int? PublisherExitCode,
    bool PolicyConfirmed, bool PolicyDeleted, bool? PolicyLate);

/// <summary>The three published objects of one repeat. A null object is missing, over its limit or could not be read.</summary>
internal sealed record ProducerSubjectPublication(byte[]? Manifest, byte[]? Completion, byte[]? Journal);

/// <summary>What every repeat of one phase must match: the run's identity and the scenario's configuration.</summary>
internal sealed record ProducerSubjectExpectation(string RunId, string ScenarioId, string Phase, string SourceCommit,
    string Topic, string StallMode, int LateDeliveryMs, int MemoryLimitMib, int? HeapLimitPercent = null)
{
    /// <summary>The Job that ran the producer of one repeat.</summary>
    internal string JobName(int repeat) =>
        string.Create(CultureInfo.InvariantCulture, $"{RunId}-{Phase.ToLowerInvariant()}-r{repeat}-producer-subject");
}

internal sealed record ProducerSubjectPod(string? Name, string? Uid, string? ProducerReason, int? ProducerExitCode,
    string? PublisherReason, int? PublisherExitCode, bool? PolicyLate);
internal sealed record ProducerSubjectRegistration(long? MemoryMax, string? CpuMax, bool ServerGc, long GcTotalAvailableMemoryBytes,
    IReadOnlyDictionary<string, string> GcEnvironment);

/// <summary>Counts of the load window, so the warm-up message (index -1) is left out. Times count from <c>window_start</c>.</summary>
internal sealed record ProducerSubjectProduce(int Prepared, int Accepted, IReadOnlyDictionary<string, int> Rejections, long? FirstQueueFullMs,
    int? AcceptedBeforeQueueFull, long? LastPreparedMs, int OutstandingMax, int DeliveredInWindow, IReadOnlyDictionary<string, int> FailedTerminals);
internal sealed record ProducerSubjectMemory(int Rows, IReadOnlyDictionary<string, long?> Last, IReadOnlyDictionary<string, long?> Maximum);
internal sealed record ProducerSubjectBrokerCount(int? Maximum);

/// <summary>One repeat's judgement. The parts after <c>Pod</c> are null unless the repeat is <c>complete_valid</c>.</summary>
/// <param name="Ending">Which of ADR-024's endings the repeat reached, or null.</param>
internal sealed record ProducerSubjectRepeat(int Repeat, string Status, string[] Reasons, string? Ending, ProducerSubjectPod Pod,
    ProducerSubjectRegistration? Registration, ProducerSubjectProduce? Produce, ProducerSubjectMemory? Memory,
    IReadOnlyDictionary<string, int>? ClientErrors, ProducerSubjectBrokerCount? BrokerCount);

/// <summary>A repeat's judgement with the client versions its producer registered, which the candidate reports once for the phase.</summary>
internal sealed record ProducerSubjectJudgedRepeat(ProducerSubjectRepeat Result, string? ManagedVersion, string? NativeVersion);

/// <summary>The limits K03-heap-limit ran its configuration with. A null percent means the runtime's default.</summary>
internal sealed record ProducerSubjectHeapLimit(int QueueLimitKbytes, int? Percent);

/// <summary>The phase's candidate: evidence and endings for five repeats, and no verdict.</summary>
/// <param name="HeapLimit">Set for K03-heap-limit only. K03-producer's candidate has no such key.</param>
internal sealed record ProducerSubjectCandidate(int SchemaVersion, string Mode, bool Synthetic, string ScenarioId, string RunId, string Phase,
    string ConfigurationId, string SourceCommit, IReadOnlyDictionary<string, string> ImageDigests, string Status, string? Gate, int MemoryLimitMib,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] ProducerSubjectHeapLimit? HeapLimit,
    string StallMode, int LateDeliveryMs, string? ManagedVersion, string? NativeVersion, ProducerSubjectRepeat[] Repeats);

/// <summary>Written last: it says that the judge finished and which candidate it wrote.</summary>
internal sealed record ProducerSubjectJudgeReceipt(int SchemaVersion, string Mode, string RunId, string ScenarioId, string Phase,
    string ConfigurationId, string SourceCommit, string JobName, string PodName, string PodUid, string CandidateSha256, string Status);

internal sealed record ProducerSubjectCandidateReference(string CandidateSha256, string Status);
