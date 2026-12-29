using System.Text.RegularExpressions;

namespace Parchwell.Verifier;

/// <summary>Names the executable verifier mode selected by the runner.</summary>
/// <remarks>Mode selection is case-sensitive because configuration is an execution precondition.</remarks>
internal enum VerifierMode
{
    StartLine,
    Verify,
    ConsumerVerify,
    Judge,
    ProbeGate,
    SingleActionJudge,
    B10Sweep,
    B10FinalSweep,
    B10SweepLine,
    B10AbruptVerify
}

/// <summary>Holds runner-supplied verifier settings until startup validation completes.</summary>
/// <remarks>Options bind from the <c>Verifier</c> configuration section; no value has a production default.</remarks>
internal sealed class VerifierHostOptions
{
    public Common.SingleAction.SingleActionLimits? SingleActionLimits { get; set; }
    public VerifyRun.Window.ConsumedMetadataOptions? ConsumedMetadata { get; set; }
    public string? EnrichmentImage { get; set; }
    public string? ConsumerRecordContainer { get; set; }
    public string? CaptureContainer { get; set; }
    public string? CapturePrefix { get; set; }
    public string? SeedReceiptPath { get; set; }
    public string? SeedPodIdentityPath { get; set; }
    public string? Mode { get; set; }
    public string? ScenarioId { get; set; }
    public string? VerifierCommit { get; set; }
    public TimeSpan? ProcessLifetime { get; set; }
    public TimeSpan? CleanupTimeout { get; set; }
    public TimeSpan? IoTimeout { get; set; }
    public string? B10LastVerifierCompletedUtc { get; set; }
    public string? B10LastLoadgenTerminatedUtc { get; set; }
    /// <summary>C18, C02, C06, C07 and C09 consumer-verify only: when the stopped subject's process ended, as the workflow read it from the pod's terminated state.</summary>
    public string? ConsumerSubjectProcessEndUtc { get; set; }
    /// <summary>C18, C02, C06, C07 and C09 consumer-verify only (C06 and C07: the first instance): the uid of the pod whose end <see cref="ConsumerSubjectProcessEndUtc"/> is.</summary>
    public string? ConsumerSubjectPodUid { get; set; }
    /// <summary>C07 and C14 C1 consumer-verify only: whether the workflow confirmed that the first subject instance still ran when it started the second (overlap-start.json, <c>confirmed</c>).</summary>
    public bool? ConsumerOverlapConfirmed { get; set; }
    /// <summary>C07 and C14 C1 consumer-verify only: when the workflow applied the second subject instance's Job, or the time it scheduled the apply when it applied nothing. Recorded evidence only.</summary>
    public string? ConsumerOverlapStartedUtc { get; set; }
    /// <summary>K03 consumer-verify only: whether the workflow read the subject's container as OOM killed (<c>OOMKilled</c> in the pod's terminated state).</summary>
    public bool? ConsumerSubjectOomKilled { get; set; }
    /// <summary>K03 consumer-verify only: whether the workflow read the witness's container as OOM killed.</summary>
    public bool? ConsumerWitnessOomKilled { get; set; }
    /// <summary>K04 consumer-verify only: the DNS query counts of the repeat's two members, as one JSON document the workflow wrote (plan k04-run 3B.5).</summary>
    public string? ConsumerDnsEvidence { get; set; }
    public long? B10SettleIntervalMilliseconds { get; set; }
    public long? MaxOutputBytes { get; set; }
    public int? MaxDiagnosticsPerCheck { get; set; }
    public int? MaxDiagnosticBytes { get; set; }

    public string? ConfigurationId { get; set; }
    public string? RunId { get; set; }
    public string? Phase { get; set; }
    public int? Repeat { get; set; }
    public string? JobName { get; set; }
    public string? RepeatPrefix { get; set; }
    public string? PhasePrefix { get; set; }
    public string? CandidateOutputName { get; set; }
    public string? LoadGenImage { get; set; }
    public string? VerifierImage { get; set; }
    public string? PodName { get; set; }
    public string? PodUid { get; set; }
    public string? SourceCommit { get; set; }
    public string? InstanceId { get; set; }
    public string? ExpectedInstanceId { get; set; }

    // Used only after startup validation in repeat modes.
    internal IReadOnlyList<string> ExpectedProducerJobNames
    {
        get
        {
            string first = Common.Phase.PhaseIdentity.JobName(RunId!, Phase!, Repeat!.Value);
            if (ScenarioId == "B10" && (IsB10TrialRunId(RunId) ||
                ConfigurationId == "C1" && IsB10ScientificRunId(RunId)))
                return [first, first + "-restart", first + "-successor"];
            if (ScenarioId == "B10" && ConfigurationId == "C0" && IsB10ScientificRunId(RunId)) return [first];
            return ScenarioId == "B10"
                ? [first, Common.Phase.PhaseIdentity.RestartJobName(RunId!, Phase!, Repeat.Value)]
                : [first];
        }
    }

    internal static bool IsB10TrialRunId(string? runId) =>
        runId is not null && B10TrialRunIdPattern.Match().IsMatch(runId);

    internal static bool IsB10ScientificRunId(string? runId) =>
        runId is not null && B10ScientificRunIdPattern.Match().IsMatch(runId);

    public string? ClientId { get; set; }
    public string? VerifierClientId { get; set; }
    public string? NamespaceName { get; set; }
    public string? BlobServiceUri { get; set; }
    public string? VerifierContainer { get; set; }
    public TimeSpan? TokenTimeout { get; set; }
    public TimeSpan? MetadataTimeout { get; set; }
    public TimeSpan? WatermarkTimeout { get; set; }
    public TimeSpan? PollSlice { get; set; }
    public TimeSpan? BlobIoTimeout { get; set; }
    public string? TenantId { get; set; }
    public string? WorkloadIdentityClientId { get; set; }
    public string? FederatedTokenFilePath { get; set; }

    public string? BrokerInventoryOutputName { get; set; }
    public string? StartLineOutputName { get; set; }
    public int? MaxPartitions { get; set; }
    public int? MaxInputDepth { get; set; }

    public string? LedgerContainer { get; set; }
    public string? ArtifactPrefix { get; set; }
    public string? StartLineInputName { get; set; }
    public string? ResultOutputName { get; set; }
    public string? ScenarioRoot { get; set; }
    public List<string>? ExpectedBrokerNames { get; set; }
    public TimeSpan? SafetyStop { get; set; }
    public long? MaxConsumedRecords { get; set; }
    public long? MaxConsumedBytes { get; set; }
    public long? MaxArtifactBytes { get; set; }
    public long? MaxTotalInputBytes { get; set; }
    public int? MaxRowBytes { get; set; }
    public long? MaxRowsPerArtifact { get; set; }
    public long? MaxInventoryEntries { get; set; }
    public long? MaxInputEntries { get; set; }
    public int? MaxNativeReportBytes { get; set; }
    public int? MaxBrokerEntries { get; set; }
    public VerifierScenarioLoadOptions? ScenarioLoadOptions { get; set; }

    public string? GateOutputPath { get; set; }
    public List<ExpectedProbeRepeat>? ExpectedRepeats { get; set; }
    public List<string>? RepeatResultPaths { get; set; }
}

internal static partial class B10ScientificRunIdPattern
{
    [GeneratedRegex("\\Ab10-[0-9]+-[0-9]+\\z", RegexOptions.CultureInvariant)]
    internal static partial Regex Match();
}

internal static partial class B10TrialRunIdPattern
{
    [GeneratedRegex("\\Ab10d-[0-9]+-[0-9]+\\z", RegexOptions.CultureInvariant)]
    internal static partial Regex Match();
}

/// <summary>Provides the explicit parser limits used while loading a scenario.</summary>
internal sealed class VerifierScenarioLoadOptions
{
    public int? MaxDocumentCharacters { get; set; }
    public int? MaxNestingDepth { get; set; }
    public int? MaxScalarCharacters { get; set; }
    public int? MaxParserEvents { get; set; }
}

/// <summary>Identifies one runner-expected A01/C0 probe repeat.</summary>
internal sealed record ExpectedProbeRepeat
{
    public string? ScenarioId { get; init; }
    public string? ConfigurationId { get; init; }
    public string? RunId { get; init; }
    public string? InstanceId { get; init; }
    public string? ExpectedInstanceId { get; init; }
    public string? ClientId { get; init; }
}

/// <summary>Parses the runner's exact, case-sensitive mode name.</summary>
internal static class VerifierModeParser
{
    public static bool TryParse(string? value, out VerifierMode mode)
    {
        mode = value switch
        {
            "start-line" => VerifierMode.StartLine,
            "verify" => VerifierMode.Verify,
            "consumer-verify" => VerifierMode.ConsumerVerify,
            "judge" => VerifierMode.Judge,
            "single-action-judge" => VerifierMode.SingleActionJudge,
            "probe-gate" => VerifierMode.ProbeGate,
            "b10-sweep-line" => VerifierMode.B10SweepLine,
            "b10-sweep" => VerifierMode.B10Sweep,
            "b10-final-sweep" => VerifierMode.B10FinalSweep,
            "b10-abrupt-verify" => VerifierMode.B10AbruptVerify,
            _ => default
        };

        return value is "start-line" or "verify" or "consumer-verify" or "judge" or "probe-gate" or "single-action-judge" or "b10-sweep" or "b10-final-sweep" or "b10-sweep-line" or "b10-abrupt-verify";
    }
}
