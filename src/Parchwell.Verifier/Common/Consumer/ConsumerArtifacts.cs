namespace Parchwell.Verifier.Common.Consumer;

internal sealed record ConsumerRegistration(string RunId, string ScenarioId, string ConfigurationId, string Phase,
    int RepeatNumber, string Role, string InstanceId, string JobName, string PodName, string PodUid, string NodeName,
    string SourceCommit, string GroupId, IReadOnlyDictionary<string, string> EffectiveSettings, DateTimeOffset RegisteredUtc,
    string? ShutdownMode = null, bool? CgroupV2 = null, string? CpuMax = null, string? MemoryMax = null, int? ProcessorCount = null,
    int? ThreadPoolMinWorkerThreads = null, int? ThreadPoolMaxWorkerThreads = null, bool? ServerGc = null, long? GcTotalAvailableMemoryBytes = null,
    int? ResolvNdots = null, int? ResolvSearchCount = null, int? ResolvNameserverCount = null);
internal sealed record ConsumerCompletion(string RunId, string ScenarioId, string ConfigurationId, string Phase,
    int RepeatNumber, string Role, string InstanceId, string JobName, string PodUid, string SourceCommit,
    long Rows, int RecordBlobs, long MessagesProcessed, DateTimeOffset ClosedUtc);
/// <summary>The receipt a C18 subject writes in place of the completion receipt, after it observed its stop request and ran its shutdown.</summary>
internal sealed record ConsumerStopReceipt(string RunId, string ScenarioId, string ConfigurationId, string Phase,
    int RepeatNumber, string Role, string InstanceId, string JobName, string PodUid, string SourceCommit,
    long Rows, int RecordBlobs, long MessagesProcessed, DateTimeOffset StopObservedUtc, string ShutdownMode,
    DateTimeOffset ShutdownStartedUtc, DateTimeOffset ShutdownEndedUtc, string ShutdownOutcome, DateTimeOffset ReceiptWrittenUtc);
/// <summary>The receipt a C14 C1 subject instance writes in place of the completion receipt after a fatal error ended it (ADR-022 Amendment 2, "Fenced ending").</summary>
internal sealed record ConsumerFencedReceipt(string RunId, string ScenarioId, string ConfigurationId, string Phase,
    int RepeatNumber, string Role, string InstanceId, string JobName, string PodUid, string SourceCommit,
    long Rows, int RecordBlobs, long MessagesProcessed, int ErrorCode, string ErrorReason, DateTimeOffset FatalUtc, DateTimeOffset ReceiptWrittenUtc);
internal sealed record ConsumerCommitOffset(string Topic, int Partition, long Offset, int ErrorCode = 0);
internal sealed record ConsumerRow(string Kind, string InstanceId, long RowSequence, DateTimeOffset Time,
    int Partition = 0, long Offset = 0, string? ProducerInstanceId = null, string? AttemptId = null,
    string? Key = null, long? Sequence = null, bool Slow = false, DateTimeOffset? ProcessingStartedUtc = null,
    string? Source = null, string? Outcome = null, int ErrorCode = 0, string? ErrorReason = null,
    IReadOnlyList<ConsumerCommitOffset>? Submitted = null, IReadOnlyList<ConsumerCommitOffset>? Offsets = null,
    string? Event = null, IReadOnlyList<int>? Partitions = null, bool IsFatal = false,
    long? UsageUsec = null, long? NrPeriods = null, long? NrThrottled = null, long? ThrottledUsec = null,
    long? RebalanceCount = null, string? RebalanceReason = null,
    long? MemoryCurrent = null, long? MemoryPeak = null, long? MemoryEventsMax = null, long? MemoryEventsOom = null, long? MemoryEventsOomKill = null,
    long? GcTotalMemoryBytes = null, long? GcHeapSizeBytes = null, long? GcCommittedBytes = null,
    int PauseNumber = 0, IReadOnlyList<ConsumerBrokerStats>? Brokers = null,
    DateTimeOffset? CommitStartedUtc = null, DateTimeOffset? CommitEndedUtc = null,
    long? ReportTime = null, long? OffsetCommitRequests = null, long? ThrottleMaxMs = null, long? ThrottleCount = null);
/// <summary>One broker handle of a K04 member's <c>connections</c> row: the librdkafka statistics fields, each null when the statistics lacked it (plan k04-dns-smoke 3A.5).</summary>
internal sealed record ConsumerBrokerStats(string? Source, long? NodeId, string? State, long? Connects, long? Disconnects, long? TxIdleUs, long? RxIdleUs);
internal sealed record ConsumerStartSnapshot(string GroupId, DateTimeOffset FirstReadStartedUtc,
    DateTimeOffset SecondReadEndedUtc, IReadOnlyList<ConsumerSnapshotMember> Members);
internal sealed record ConsumerSnapshotMember(string InstanceId, string Role, long FirstReadLastRowSequence, long SecondReadLastRowSequence);
internal sealed record ConsumerDiagnostic(string Reason, string? Member = null, string? Artifact = null,
    long? RowSequence = null, string? Field = null, string? Detail = null);
internal sealed record ConsumerMember(string Prefix, ConsumerRegistration? Registration, IReadOnlyList<ConsumerRow> Rows,
    ConsumerCompletion? Completion, int RecordBlobs, bool RegistrationInvalid, bool RecordInvalid,
    ConsumerStopReceipt? StopReceipt = null, ConsumerFencedReceipt? FencedReceipt = null);
internal sealed record ConsumerArtifacts(IReadOnlyList<ConsumerMember> Members, int RegistrationCount,
    bool Unavailable, IReadOnlyList<ConsumerDiagnostic> Diagnostics);
