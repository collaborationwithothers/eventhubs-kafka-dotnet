using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;
using Confluent.Kafka;
using Confluent.Kafka.Admin;

namespace Parchwell.LoadGen.SingleActionV2;

internal sealed record ProbeV2ApiVersions(int MinVersion, int MaxVersion);
internal sealed record ProbeV2Offer(string Status, ProbeV2ApiVersions? Metadata, ProbeV2ApiVersions? CreateTopics,
    ProbeV2ApiVersions? CreatePartitions, ProbeV2ApiVersions? DescribeConfigs);
internal sealed record ProbeV2ConfigEntry(string Name, string? Value, bool IsDefault, bool IsReadOnly, bool IsSensitive);
internal sealed record ProbeV2AdminRepeat(int Repeat, string Call, string Target, int? RequestedPartitions,
    int? ReplicationFactor, int RequestTimeoutMs, bool Attempted, IReadOnlyList<ProbeV2ConfigEntry>? ConfigEntries,
    bool ConfigEntriesTruncated);
internal sealed record ProbeV2AdminRecord(int SchemaVersion, string Mode, bool Synthetic, string RunId,
    string ScenarioId, string ConfigurationId, string Stage, string SourceCommit, string JobName,
    string PodName, string PodUid, string ServiceAccount, ProbeV2Offer Offer, ProbeV2Control? Control,
    IReadOnlyList<ProbeV2AdminRepeat> Repeats);
// What happened to the one control send of C3 to C5: delivered, refused or no_answer.
internal sealed record ProbeV2Control(string Outcome, int? Code, string? Origin);

// D01 asks what Event Hubs does with three Kafka admin calls (docs/blueprint.md section 12).
// Each repeat makes exactly one call. The record beside the capture says what was asked for.
internal static partial class ProbeV2AdminCalls
{
    internal const string Marker = "PARCHWELL_PROBE_V2_ADMIN ";
    internal const int MaxRecordBytes = 262144;
    internal const int RequestTimeoutMs = 60000;
    private const int MaxEntries = 64;
    private const int MaxNameLength = 128;
    private const int MaxValueLength = 256;
    private static readonly TimeSpan ControlWindow = TimeSpan.FromSeconds(30);
    // Both lists are in configuration order: C0, C1, C2. C3 to C5 repeat them under the probe identity.
    internal static readonly string[] Actions = ["create_topics", "create_partitions", "describe_configs"];
    internal static readonly string[] Topics = ["d01-create", "d01-partitions", "document-events"];
    // The wait for the client's version log. The client logs the broker's offered calls only there.
    private static readonly TimeSpan OfferWindow = TimeSpan.FromSeconds(20);
    // The lines of one reply come together. This much silence after them means that the reply is complete.
    private static readonly TimeSpan OfferQuiet = TimeSpan.FromSeconds(1);

    internal static ProbeV2AdminRepeat Describe(ProbeV2Stage stage, int repeat, bool attempted) => new(repeat, stage.Action,
        stage.Action == Actions[0] ? Invariant($"{stage.Topic}-r{repeat}") : stage.Topic,
        stage.Action == Actions[0] ? 1 : stage.Action == Actions[1] ? 1 + repeat : null,
        stage.Action == Actions[0] ? 1 : null, RequestTimeoutMs, attempted, null, false);

    // Makes the one call. It returns the number of results in the reply, and the DescribeConfigs result when
    // there is exactly one. The broker's error for the topic or resource is thrown as the library's admin exception.
    internal static async Task<(int Results, DescribeConfigsResult? Config)> CallAsync(IAdminClient admin, ProbeV2AdminRepeat call)
    {
        TimeSpan timeout = TimeSpan.FromMilliseconds(call.RequestTimeoutMs);
        if (call.Call == Actions[0])
        {
            // The replication factor is set: with the default of -1 the client itself answers
            // "unsupported feature" below CreateTopics version 4, which would look like a missing call.
            Task creation = admin.CreateTopicsAsync(
                [new TopicSpecification { Name = call.Target, NumPartitions = call.RequestedPartitions!.Value, ReplicationFactor = (short)call.ReplicationFactor!.Value }],
                new CreateTopicsOptions { RequestTimeout = timeout, ValidateOnly = false });
            await creation.ConfigureAwait(false);
            // The interface hides the reply, but the pinned library's task holds it, and an empty reply
            // without an error completes the task: AdminClient.cs#L1457-L1468 at v2.16.0.
            return (creation is Task<List<CreateTopicReport>> topics ? (await topics.ConfigureAwait(false)).Count : 0, null);
        }
        if (call.Call == Actions[1])
        {
            Task increase = admin.CreatePartitionsAsync([new PartitionsSpecification { Topic = call.Target, IncreaseTo = call.RequestedPartitions!.Value }],
                new CreatePartitionsOptions { RequestTimeout = timeout, ValidateOnly = false });
            await increase.ConfigureAwait(false);
            return (increase is Task<List<CreatePartitionsReport>> partitions ? (await partitions.ConfigureAwait(false)).Count : 0, null);
        }
        List<DescribeConfigsResult> configs = await admin.DescribeConfigsAsync([new ConfigResource { Type = ResourceType.Topic, Name = call.Target }],
            new DescribeConfigsOptions { RequestTimeout = timeout }).ConfigureAwait(false);
        return (configs.Count, configs is [var single] ? single : null);
    }

    // The library throws one exception for the call and puts the broker's error on each result.
    // Returns false when the reply does not hold exactly one result.
    internal static bool TryGetError(KafkaException exception, out Error error)
    {
        IReadOnlyList<Error>? results = exception switch
        {
            CreateTopicsException topics => [.. topics.Results.Select(value => value.Error)],
            CreatePartitionsException partitions => [.. partitions.Results.Select(value => value.Error)],
            DescribeConfigsException configs => [.. configs.Results.Select(value => value.Error)],
            _ => null
        };
        error = results is [{ IsError: true } single] ? single : exception.Error;
        return results is null or { Count: 1 };
    }

    internal static (IReadOnlyList<ProbeV2ConfigEntry> Entries, bool Truncated) ConfigEntries(DescribeConfigsResult result)
    {
        bool truncated = result.Entries.Count > MaxEntries;
        var entries = new List<ProbeV2ConfigEntry>();
        foreach (ConfigEntryResult entry in result.Entries.Values.Take(MaxEntries))
            entries.Add(new(Cut(entry.Name, MaxNameLength), entry.IsSensitive || entry.Value is null ? null : Cut(entry.Value, MaxValueLength),
                entry.IsDefault, entry.IsReadOnly, entry.IsSensitive));
        return (entries, truncated);

        string Cut(string value, int length)
        {
            if (value.Length <= length) return value;
            truncated = true;
            // Do not split a surrogate pair.
            return value[..(char.IsHighSurrogate(value[length - 1]) ? length - 1 : length)];
        }
    }

    // Sends one unmeasured message to partition 0 of document-events, on a client of its own.
    // The client's error text is never printed, because it holds the host name.
    internal static async Task<ProbeV2Control> SendControlAsync(Func<IProducer<byte[], byte[]>> start, string text,
        TimeProvider clock, TimeSpan cleanup, CancellationToken token)
    {
        IProducer<byte[], byte[]>? client = null;
        try
        {
            client = start();
            var report = new TaskCompletionSource<DeliveryReport<byte[], byte[]>>(TaskCreationOptions.RunContinuationsAsynchronously);
            byte[] bytes = Encoding.UTF8.GetBytes(text);
            client.Produce(new TopicPartition(Topics[2], new Partition(0)), new Message<byte[], byte[]> { Key = bytes, Value = bytes },
                value => report.TrySetResult(value));
            DeliveryReport<byte[], byte[]> delivery = await report.Task.WaitAsync(ControlWindow, clock, token).ConfigureAwait(false);
            // Only an error that the broker sent says that the send was refused.
            if (delivery.Error.IsError)
                return delivery.Error.IsLocalError ? LocalFailure(delivery.Error) : new("refused", (int)delivery.Error.Code, "broker");
            return delivery.Status == PersistenceStatus.Persisted ? new("delivered", null, null) : NoAnswer;
        }
        catch (KafkaException exception) when (!token.IsCancellationRequested)
        { return exception.Error.IsLocalError ? LocalFailure(exception.Error) : NoAnswer; }
        catch (Exception) when (!token.IsCancellationRequested) { return NoAnswer; }
        finally
        {
            if (client is not null) await CloseAsync(client, clock, cleanup).ConfigureAwait(false);
        }

        static ProbeV2Control LocalFailure(Error error) => new("no_answer", (int)error.Code, "local");
    }

    private static ProbeV2Control NoAnswer { get; } = new("no_answer", null, null);

    // Waits a limited time for an unmeasured client to close. A client that fails to close changes no result.
    private static async Task CloseAsync(IDisposable client, TimeProvider clock, TimeSpan limit)
    {
        try
        {
            using var deadline = new CancellationTokenSource(limit, clock);
            await Task.Run(client.Dispose, CancellationToken.None).WaitAsync(deadline.Token).ConfigureAwait(false);
        }
        catch (Exception) { }
    }

    // Starts one more client with debug=feature, which makes no call, and reads the offered calls from its log.
    // The log lines are never printed or kept. Only the version numbers leave this method.
    internal static async Task<ProbeV2Offer> ReadOfferAsync(Func<IReadOnlyDictionary<string, string>, Action<LogMessage>, IDisposable> start,
        IReadOnlyDictionary<string, string> settings, TimeProvider clock, TimeSpan poll, TimeSpan cleanup, CancellationToken token)
    {
        var gate = new object();
        var versions = new Dictionary<int, ProbeV2ApiVersions>();
        long lastLine = 0;
        bool closed = false;
        var offerSettings = new Dictionary<string, string>(settings, StringComparer.Ordinal) { ["debug"] = "feature" };
        IDisposable? client = null;
        try
        {
            long started = clock.GetTimestamp();
            client = start(offerSettings, message =>
            {
                if (!TryParseVersions(message.Message, out int key, out ProbeV2ApiVersions? value)) return;
                lock (gate)
                {
                    if (closed) return;
                    versions.TryAdd(key, value);
                    lastLine = clock.GetTimestamp();
                }
            });
            while (clock.GetElapsedTime(started) < OfferWindow)
            {
                lock (gate)
                {
                    if (versions.ContainsKey(3) && clock.GetElapsedTime(lastLine) >= OfferQuiet) break;
                }
                TimeSpan left = OfferWindow - clock.GetElapsedTime(started);
                if (left > TimeSpan.Zero) await Task.Delay(left < poll ? left : poll, clock, token).ConfigureAwait(false);
            }
            // A line that arrives from now on, such as during disposal, is too late.
            lock (gate) closed = true;
        }
        catch (Exception) when (!token.IsCancellationRequested) { return NotObserved; }
        finally
        {
            if (client is not null) await CloseAsync(client, clock, cleanup).ConfigureAwait(false);
        }
        lock (gate)
        {
            return versions.TryGetValue(3, out ProbeV2ApiVersions? metadata)
                ? new("observed", metadata, versions.GetValueOrDefault(19), versions.GetValueOrDefault(37), versions.GetValueOrDefault(32))
                : NotObserved;
        }
    }

    internal static ProbeV2Offer NotObserved { get; } = new("not_observed", null, null, null, null);

    // librdkafka logs one line for each offered call:
    // https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c#L3304-L3318
    internal static bool TryParseVersions(string line, out int key, [System.Diagnostics.CodeAnalysis.NotNullWhen(true)] out ProbeV2ApiVersions? versions)
    {
        Match match = VersionsPattern().Match(line);
        key = 0;
        versions = null;
        if (!match.Success || !int.TryParse(match.Groups[1].ValueSpan, NumberStyles.None, CultureInfo.InvariantCulture, out key) ||
            !int.TryParse(match.Groups[2].ValueSpan, NumberStyles.None, CultureInfo.InvariantCulture, out int min) ||
            !int.TryParse(match.Groups[3].ValueSpan, NumberStyles.None, CultureInfo.InvariantCulture, out int max))
            return false;
        versions = new(min, max);
        return true;
    }

    private static string Invariant(FormattableString value) => FormattableString.Invariant(value);

    [GeneratedRegex(@"ApiKey \S+ \(([0-9]+)\) Versions ([0-9]+)\.\.([0-9]+)")]
    private static partial Regex VersionsPattern();
}
