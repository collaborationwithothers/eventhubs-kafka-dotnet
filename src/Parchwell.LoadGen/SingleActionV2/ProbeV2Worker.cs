using System.Globalization;
using System.Text;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Parchwell.Kafka.Authentication;
using Parchwell.Scenarios;

namespace Parchwell.LoadGen.SingleActionV2;

internal sealed class ProbeV2Worker(ProbeV2Options options, ProbeV2SessionFactory sessions, ProbeV2Inputs inputs, TimeProvider clock,
    ProbeV2ConnectionCheck? connectionCheck = null)
{
    // A test registers its own check, so that it does no real name resolution or connect.
    private readonly ProbeV2ConnectionCheck connection = connectionCheck ?? ProbeV2ConnectionCheck.Default(clock);
    private readonly ProbeV2DiagnosticBudget diagnosticBudget = new(options.Limits.MaxDiagnostics);
    internal bool CleanupSucceeded { get; private set; } = true;
    internal List<ProbeV2Repeat> Repeats { get; } = [];
    private readonly Dictionary<int, ProbeV2AdminRepeat> adminRepeats = [];
    private IReadOnlyDictionary<string, string>? adminSettings;
    private ProbeV2Control? control;
    private readonly ProbeV2LimitState limitState = new();
    // From the declared row of the action stage. Null keeps the librdkafka default.
    private int? reconnectBackoffMs;

    internal async Task ExecuteAsync(ResolvedScenario scenario, TextWriter output, TextWriter logs, CancellationToken token)
    {
        ProbeV2Stage stage = ProbeV2Stage.For(options.ScenarioId, options.ConfigurationId, options.Stage);
        ResolvedRoleConfiguration resolved = scenario.Configurations[options.ConfigurationId].Roles[stage.Role];
        // The declared port applies to the measured action only, so that a read-back stays on the normal port.
        if (options.Stage == "action")
        {
            ProbeV2Configuration declared = scenario.Definition.ProbeV2!.Configurations[options.ConfigurationId];
            resolved = WithBootstrapPort(resolved, declared.BootstrapPort);
            reconnectBackoffMs = declared.ReconnectBackoffMs;
        }
        await WriteAsync(output, "PARCHWELL_PROBE_V2_REGISTRATION ", ProbeV2Wire.Registration(options), options.Limits.MaxRegistrationBytes, token).ConfigureAwait(false);
        // A06's connection is checked before any Kafka client exists, because its refused repeats are inferred to wear out the public path (issue 1103).
        bool checkConnectionFirst = options.ScenarioId == "A06";
        if (checkConnectionFirst) await ObserveConnectionAsync(resolved, output, logs, token).ConfigureAwait(false);
        // Before the first repeat, so that the record shows whether the grant was in force when the calls began.
        if (stage.NeedsControl) await SendControlAsync(resolved, token).ConfigureAwait(false);
        for (int repeat = 1; repeat <= 5; repeat++)
        {
            token.ThrowIfCancellationRequested();
            // The limit check is one repeat. The other slots of the capture stay empty.
            if (stage.IsLimitCheck && repeat > 1)
            { Repeats.Add(ProbeV2Wire.Skipped(repeat, stage.Action, "not_applicable_limit")); continue; }
            if (!CleanupSucceeded)
            { Repeats.Add(ProbeV2Wire.Skipped(repeat, stage.Action, "not_attempted_cleanup")); continue; }
            (string admission, ProbeV2Requested? requested) = stage.IsLimitCheck
                ? ("required", null)
                : await inputs.AdmitAsync(stage, repeat, token).ConfigureAwait(false);
            if (admission != "required")
            { Repeats.Add(ProbeV2Wire.Skipped(repeat, stage.Action, admission)); continue; }
            Repeats.Add(await CaptureAsync(stage, resolved, repeat, requested, logs, token).ConfigureAwait(false));
        }
        if (stage.IsAdminCall) await WriteAdminRecordAsync(stage, output, logs, token).ConfigureAwait(false);
        if (stage.IsLimitCheck) await WriteLimitRecordAsync(output, logs, token).ConfigureAwait(false);
        // For A05, after the last repeat, so that the check cannot act on a measured first connection.
        if (!checkConnectionFirst) await ObserveConnectionAsync(resolved, output, logs, token).ConfigureAwait(false);
    }
    // Changes the port alone, so that the client's recorded settings and the connection check show the same one.
    private static ResolvedRoleConfiguration WithBootstrapPort(ResolvedRoleConfiguration resolved, int port)
    {
        ResolvedSetting bootstrap = resolved.Settings["bootstrap.servers"];
        string host = bootstrap.Value[..bootstrap.Value.LastIndexOf(':')];
        return resolved with { Settings = resolved.Settings.SetItem("bootstrap.servers", bootstrap with { Value = FormattableString.Invariant($"{host}:{port}") }) };
    }
    // The line is an extra observation. Nothing that happens here may change the repeats, the capture or the exit code.
    internal async Task ObserveConnectionAsync(ResolvedRoleConfiguration resolved, TextWriter output, TextWriter logs, CancellationToken token)
    {
        if (!ProbeV2ConnectionCheck.AppliesTo(options.ScenarioId, options.Stage)) return;
        try
        {
            ProbeV2Connection? record = await connection.CheckAsync(options, resolved.Settings["bootstrap.servers"].Value, token).ConfigureAwait(false);
            if (record is not null)
                await WriteAsync(output, ProbeV2ConnectionCheck.Marker, record, ProbeV2ConnectionCheck.MaxRecordBytes, token).ConfigureAwait(false);
        }
        catch (Exception exception)
        {
            try
            {
                await logs.WriteLineAsync($"probe_v2_connection_check_failed:{exception.GetType().Name} scenario_id={options.ScenarioId} run_id={options.RunId} configuration_id={options.ConfigurationId} stage={options.Stage}".AsMemory(),
                    CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception)
            {
                // A log that cannot be written must not change the exit code either.
            }
        }
    }
    // Like the connection line, this is an extra observation: it cannot change the repeats, the capture or the exit code.
    private async Task WriteAdminRecordAsync(ProbeV2Stage stage, TextWriter output, TextWriter logs, CancellationToken token)
    {
        if (token.IsCancellationRequested) return;
        try
        {
            ProbeV2Offer offer = adminSettings is null ? ProbeV2AdminCalls.NotObserved : await ProbeV2AdminCalls.ReadOfferAsync(
                (settings, log) => sessions.OfferClient(settings, log, token),
                new Dictionary<string, string>(adminSettings, StringComparer.Ordinal) { ["client.id"] = options.PodName + "-offer" },
                clock, TimeSpan.FromMilliseconds(options.Limits.PollSliceMs), TimeSpan.FromSeconds(options.Limits.CleanupSeconds), token).ConfigureAwait(false);
            // A stop from here on is caught by the write below, which takes the same token.
            ProbeV2AdminRepeat[] repeats = [.. Enumerable.Range(1, 5).Select(repeat =>
                adminRepeats.TryGetValue(repeat, out ProbeV2AdminRepeat? value) ? value : ProbeV2AdminCalls.Describe(stage, repeat, attempted: false))];
            await WriteAsync(output, ProbeV2AdminCalls.Marker, new ProbeV2AdminRecord(2, "probe_v2_admin", true, options.RunId,
                options.ScenarioId, options.ConfigurationId, options.Stage, options.SourceCommit, options.JobName, options.PodName,
                options.PodUid, options.ServiceAccount, offer, control, repeats), ProbeV2AdminCalls.MaxRecordBytes, token).ConfigureAwait(false);
        }
        catch (Exception exception)
        {
            try
            {
                await logs.WriteLineAsync($"probe_v2_admin_record_failed:{exception.GetType().Name} scenario_id={options.ScenarioId} run_id={options.RunId} configuration_id={options.ConfigurationId} stage={options.Stage}".AsMemory(),
                    CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception)
            {
                // A log that cannot be written must not change the exit code either.
            }
        }
    }
    // Like the admin line, a line that cannot be written changes neither the capture nor the exit code.
    private async Task WriteLimitRecordAsync(TextWriter output, TextWriter logs, CancellationToken token)
    {
        if (token.IsCancellationRequested) return;
        try
        {
            await WriteAsync(output, ProbeV2LimitCheck.Marker, new ProbeV2LimitRecord(1, "probe_v2_limit", true, options.RunId,
                options.ScenarioId, options.ConfigurationId, options.Stage, options.SourceCommit, options.JobName, options.PodName,
                options.PodUid, options.ServiceAccount, ProbeV2LimitCheck.Maximum, ProbeV2LimitCheck.WindowMs, ProbeV2AdminCalls.RequestTimeoutMs,
                limitState.EndedBy, limitState.Creates, limitState.Error), ProbeV2LimitCheck.MaxRecordBytes, token).ConfigureAwait(false);
        }
        catch (Exception exception)
        {
            try
            {
                await logs.WriteLineAsync($"probe_v2_limit_record_failed:{exception.GetType().Name} scenario_id={options.ScenarioId} run_id={options.RunId} configuration_id={options.ConfigurationId} stage={options.Stage}".AsMemory(),
                    CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception)
            {
                // A log that cannot be written must not change the exit code either.
            }
        }
    }
    // The control client has a repeat's settings and its own client id.
    private async Task SendControlAsync(ResolvedRoleConfiguration resolved, CancellationToken token)
    {
        var settings = resolved.Settings.ToDictionary(pair => pair.Key, pair => pair.Value.Value, StringComparer.Ordinal);
        settings["client.id"] = options.PodName + "-control";
        control = await ProbeV2AdminCalls.SendControlAsync(() => sessions.ControlClient(settings, token),
            $"{options.ScenarioId}:{options.ConfigurationId}:{options.RunId}:control", clock,
            TimeSpan.FromSeconds(options.Limits.CleanupSeconds), token).ConfigureAwait(false);
    }
    // Makes the repeat's one admin call on the producer's handle, within the repeat's window.
    private async Task CallAdminAsync(ProbeV2Stage stage, int repeat, IProducer<byte[], byte[]> producer, ProbeV2Capture capture,
        CancellationToken window, CancellationToken token)
    {
        ProbeV2AdminRepeat call = ProbeV2AdminCalls.Describe(stage, repeat, attempted: false);
        adminRepeats[repeat] = call;
        IAdminClient admin = sessions.Admin(producer);
        try
        {
            adminRepeats[repeat] = call = call with { Attempted = true };
            (int results, DescribeConfigsResult? config) = await ProbeV2AdminCalls.CallAsync(admin, call).WaitAsync(window).ConfigureAwait(false);
            if (results != 1) { capture.Diagnostic("admin_result_count"); return; }
            if (config is not null)
            {
                (IReadOnlyList<ProbeV2ConfigEntry> entries, bool truncated) = ProbeV2AdminCalls.ConfigEntries(config);
                adminRepeats[repeat] = call with { ConfigEntries = entries, ConfigEntriesTruncated = truncated };
            }
            capture.Answer(null);
        }
        catch (KafkaException exception)
        {
            if (ProbeV2AdminCalls.TryGetError(exception, out Error error)) capture.Answer(error);
            else capture.Diagnostic("admin_result_count");
        }
        catch (OperationCanceledException) when (window.IsCancellationRequested && !token.IsCancellationRequested)
        { capture.Diagnostic("action_window_elapsed"); }
        finally { admin.Dispose(); }
    }
    internal async Task<ProbeV2Repeat> CaptureAsync(ProbeV2Stage stage, ResolvedRoleConfiguration resolved, int repeat,
        ProbeV2Requested? requested, TextWriter logs, CancellationToken token)
    {
        long started = clock.GetTimestamp();
        using var actionDeadline = new CancellationTokenSource(TimeSpan.FromMilliseconds(stage.WindowMs), clock);
        using var actionCancellation = CancellationTokenSource.CreateLinkedTokenSource(token, actionDeadline.Token);
        ProbeV2HandlerRefreshPath? refreshPath = options.TestHandlerRefreshPath
            ? sessions.CreateHandlerRefreshPath(clock, repeat, $"{options.PodName}-r{repeat}")
            : null;
        CancellationTokenSource? refreshSessionCancellation = refreshPath is null
            ? null : CancellationTokenSource.CreateLinkedTokenSource(token);
        TimeSpan initialRefreshCancellationDue = TimeSpan.Zero;
        if (refreshSessionCancellation is not null)
        {
            initialRefreshCancellationDue = TimeSpan.FromMilliseconds(stage.WindowMs + 20000) - clock.GetElapsedTime(started);
            if (initialRefreshCancellationDue < TimeSpan.Zero) initialRefreshCancellationDue = TimeSpan.Zero;
        }
        ITimer? refreshCancellationTimer = refreshSessionCancellation is null ? null : clock.CreateTimer(
            static state =>
            {
                try { ((CancellationTokenSource)state!).Cancel(); }
                catch (ObjectDisposedException) { }
            }, refreshSessionCancellation,
            initialRefreshCancellationDue, Timeout.InfiniteTimeSpan);
        CancellationToken sessionToken = refreshSessionCancellation?.Token ?? actionCancellation.Token;
        var capture = new ProbeV2Capture(options.Limits, clock, started, stage.WindowMs, diagnosticBudget,
            $"scenario_id={options.ScenarioId} run_id={options.RunId} configuration_id={options.ConfigurationId} stage={options.Stage} repeat={repeat} ",
            options.CaptureAuthenticationMetadata,
            options.NativeAuthentication.Length != 0 ? value => ProbeV2NativeAuthentication.Redact(value, options) : null,
            countErrors: options.ScenarioId == "A06" && options.Stage == "action");
        string clientId = $"{options.PodName}-r{repeat}";
        ProbeV2AuthenticationMetadataCollector? metadataCollector = null;
        if (options.CaptureAuthenticationMetadata)
        {
            metadataCollector = new(options, stage, repeat, clientId, sessions.CreateProjectedFileSampler);
            metadataCollector.BeforeClient();
        }
        var settings = resolved.Settings.ToDictionary(pair => pair.Key, pair => pair.Value.Value, StringComparer.Ordinal);
        settings["client.id"] = clientId;
        if (reconnectBackoffMs is int backoff) settings["reconnect.backoff.ms"] = backoff.ToString(CultureInfo.InvariantCulture);
        if (options.NativeAuthentication.Length != 0) settings = ProbeV2NativeAuthentication.Apply(options, settings);
        string[] omitted = resolved.Omissions.Select(value => value.Key).Concat(resolved.ScenarioOmissions.Select(value => value.Key))
            .Where(key => options.NativeAuthentication.Length == 0 || !settings.ContainsKey(key))
            .Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray();
        int[]? metadata = null;
        IProducer<byte[], byte[]>? producer = null;
        IConsumer<byte[], byte[]>? consumer = null;
        KafkaOAuthBearerSession? authentication = null;
        bool constructing = true;
        bool clientConstructed = false;
        bool clientCleanupCompleted = true;
        bool diagnosticConsumerOperationStarted = false;
        try
        {
            int settingsBytes = settings.Sum(pair => Encoding.UTF8.GetByteCount(pair.Key) + Encoding.UTF8.GetByteCount(pair.Value));
            if (settings.Count > options.Limits.MaxSettingsKeys)
                capture.CaptureLimit(nameof(options.Limits.MaxSettingsKeys), settings.Count, options.Limits.MaxSettingsKeys);
            else if (settingsBytes > options.Limits.MaxSettingsBytes)
                capture.CaptureLimit(nameof(options.Limits.MaxSettingsBytes), settingsBytes, options.Limits.MaxSettingsBytes);
            else
            {
                if (stage.Action != "assign_consume")
                {
                    producer = sessions.Producer(settings, capture, sessionToken);
                    authentication = capture.AuthenticationSession;
                }
                else (consumer, authentication) = sessions.Consumer(settings, capture, sessionToken);
                clientConstructed = producer is not null || consumer is not null;
                constructing = false;
                if (stage.IsAdminCall) adminSettings = settings;
                if (options.ScenarioId == "B08")
                {
                    if (consumer is not null)
                        Bootstrap(consumer, () => authentication!.InstalledTokenExpiresOn is not null, capture, requested!,
                            options.Limits.PollSliceMs, stage.WindowMs, token);
                    if (Continue() && (producer is not null || authentication!.InstalledTokenExpiresOn is not null))
                    {
                        metadata = sessions.Metadata((IClient?)producer ?? consumer!, stage.Topic,
                            TimeSpan.FromMilliseconds(Math.Min(options.Limits.MetadataTimeoutMs, Remaining())));
                        if (!metadata.SequenceEqual(Enumerable.Range(0, 32))) capture.Diagnostic("metadata_partition_input");
                    }
                }
                bool metadataReady = options.ScenarioId != "B08" || metadata?.SequenceEqual(Enumerable.Range(0, 32)) == true;
                if (stage.IsAdminCall)
                {
                    if (Continue()) await CallAdminAsync(stage, repeat, producer!, capture, actionCancellation.Token, token).ConfigureAwait(false);
                }
                else if (stage.IsLimitCheck)
                {
                    // No check of Continue(), which also stops at a capture limit. The loop must go on past one.
                    using IAdminClient admin = sessions.Admin(producer!);
                    await ProbeV2LimitCheck.RunAsync(admin, capture, limitState, actionCancellation.Token, token).ConfigureAwait(false);
                }
                else if (Continue() && metadataReady)
                {
                    if (producer is not null)
                    {
                        var message = new Message<byte[], byte[]>
                        {
                            Key = Convert.FromBase64String(requested!.KeyBase64),
                            Value = requested.ValueBase64 is null ? null! : Convert.FromBase64String(requested.ValueBase64)
                        };
                        Action<DeliveryReport<byte[], byte[]>> delivery = refreshPath is null
                            ? capture.Delivery
                            : report => { capture.Delivery(report); refreshPath.ObserveBeforeDelivery(report); };
                        if (stage.PartitionMode == "automatic") producer.Produce(stage.Topic, message, delivery);
                        else producer.Produce(new TopicPartition(stage.Topic, new Partition(requested.Partition!.Value)), message, delivery);
                        while (Continue())
                            await Task.Delay(Slice(), clock, token).ConfigureAwait(false);
                    }
                    else
                    {
                        consumer!.Assign(new TopicPartitionOffset(requested!.Topic, new Partition(requested.Partition!.Value), new Offset(requested.Offset!.Value)));
                        while (Continue())
                        {
                            token.ThrowIfCancellationRequested();
                            ConsumeResult<byte[], byte[]>? result = consumer.Consume(Slice());
                            capture.Read(result, requested);
                            refreshPath?.ObserveBeforeRead(result, requested);
                        }
                        if (options.ScenarioId == "F06" && options.ConfigurationId is "C10" or "C11") capture.NoOutcome();
                    }
                }
                // An admin reply that is not usable has its own diagnostic, so only a used-up window adds this one.
                if ((!(stage.IsAdminCall || stage.IsLimitCheck) || Remaining() == 0) && !capture.Terminal && !capture.Limit) capture.Diagnostic("action_window_elapsed");
            }
        }
        catch (KafkaException exception) { capture.Exception(exception.Error, constructing); }
        catch (OperationCanceledException) when (token.IsCancellationRequested) { capture.Diagnostic("action_cancelled"); }
        catch (Exception exception) { capture.Diagnostic((constructing ? "construction:" : "action:") + exception.GetType().Name); }
        finally
        {
            try
            {
                if (capture.Terminal && !capture.Limit)
                {
                    long statisticsStarted = clock.GetTimestamp();
                    refreshPath?.StartWindow(statisticsStarted);
                    ShortenRefreshCancellationDeadline();
                    while (clock.GetElapsedTime(statisticsStarted) < TimeSpan.FromSeconds(options.Limits.PostTerminalStatisticsSeconds) && !capture.Limit)
                    {
                        token.ThrowIfCancellationRequested();
                        if (refreshPath is not null && !refreshPath.CanContinue(token)) break;
                        if (refreshPath is not null && refreshPath.TryAdmit(
                                authentication?.HandlerRefreshProgress.ThirdSuccessfulAttempt, token))
                        {
                            RunDiagnosticOperation();
                            if (!refreshPath.CanContinue(token)) break;
                        }
                        TimeSpan remaining = TimeSpan.FromSeconds(options.Limits.PostTerminalStatisticsSeconds) - clock.GetElapsedTime(statisticsStarted);
                        TimeSpan slice = TimeSpan.FromMilliseconds(Math.Min(options.Limits.PollSliceMs, remaining.TotalMilliseconds));
                        if (consumer is not null)
                        {
                            try
                            {
                                ConsumeResult<byte[], byte[]>? result = consumer.Consume(slice);
                                if (!diagnosticConsumerOperationStarted) capture.Read(result, requested!);
                            }
                            catch (ConsumeException exception)
                            {
                                if (!diagnosticConsumerOperationStarted) capture.Error(exception.Error);
                            }
                        }
                        else await Task.Delay(slice, clock, token).ConfigureAwait(false);
                    }
                }
            }
            catch (Exception exception) { capture.Diagnostic("statistics:" + exception.GetType().Name); }
            finally
            {
                refreshPath?.EndWindow();
                try
                {
                    refreshCancellationTimer?.Change(Timeout.InfiniteTimeSpan, Timeout.InfiniteTimeSpan);
                    refreshSessionCancellation?.Cancel();
                }
                catch (Exception) { }
                using var cleanup = new CancellationTokenSource(TimeSpan.FromSeconds(options.Limits.CleanupSeconds), clock);
                try
                {
                    if (producer is not null) await Task.Run(producer.Dispose, CancellationToken.None).WaitAsync(cleanup.Token).ConfigureAwait(false);
                    if (consumer is not null) await Task.Run(consumer.Dispose, CancellationToken.None).WaitAsync(cleanup.Token).ConfigureAwait(false);
                }
                catch (Exception exception)
                { CleanupSucceeded = false; clientCleanupCompleted = false; capture.Diagnostic("client_cleanup_failed:" + exception.GetType().Name); }
                refreshCancellationTimer?.Dispose();
                refreshSessionCancellation?.Dispose();
                foreach (string line in capture.Logs()) await logs.WriteLineAsync(line.AsMemory(), CancellationToken.None).ConfigureAwait(false);
                if (metadataCollector is not null)
                {
                    try
                    {
                        KafkaOAuthBearerSession? attached = clientConstructed && clientCleanupCompleted ? capture.AuthenticationSession : null;
                        ProbeV2AuthenticationMetadata value = metadataCollector.Finish(clientConstructed, clientCleanupCompleted,
                            attached is null ? null : attached.GetLifecycleSnapshot,
                            refreshPath?.Finish(clientCleanupCompleted, token.IsCancellationRequested));
                        await ProbeV2AuthenticationMetadataWriter.TryWriteAsync(logs, value, options.Limits.IoSeconds, clock).ConfigureAwait(false);
                    }
                    catch (Exception)
                    {
                        // Metadata capture is isolated from the service result and cleanup state.
                    }
                }
            }
        }
        return capture.Snapshot(repeat, clientId, stage,
            options.NativeAuthentication.Length != 0 ? ProbeV2NativeAuthentication.Recorded(options, settings) : settings, omitted, metadata, requested);

        long Remaining() => Math.Max(0, stage.WindowMs - capture.ElapsedMs);
        bool Continue() => !capture.Terminal && !capture.Limit && Remaining() > 0;
        TimeSpan Slice() => TimeSpan.FromMilliseconds(Math.Min(options.Limits.PollSliceMs, Remaining()));

        void ShortenRefreshCancellationDeadline()
        {
            if (refreshCancellationTimer is null) return;
            try
            {
                TimeSpan priorRemaining = TimeSpan.FromMilliseconds(stage.WindowMs + 20000) - clock.GetElapsedTime(started);
                TimeSpan dueTime = priorRemaining < TimeSpan.FromMilliseconds(20000)
                    ? (priorRemaining > TimeSpan.Zero ? priorRemaining : TimeSpan.Zero)
                    : TimeSpan.FromMilliseconds(20000);
                refreshCancellationTimer.Change(dueTime, Timeout.InfiniteTimeSpan);
            }
            catch (Exception) { refreshPath?.RecordClockUnavailable(); }
        }

        void RunDiagnosticOperation()
        {
            if (refreshPath is null) return;
            try
            {
                if (producer is not null)
                {
                    byte[] key = Encoding.UTF8.GetBytes($"handler-refresh:{options.RunId}:{options.ConfigurationId}:{repeat}");
                    byte[] value = Encoding.UTF8.GetBytes("synthetic-handler-refresh-path");
                    var message = new Message<byte[], byte[]> { Key = key, Value = value };
                    Action<DeliveryReport<byte[], byte[]>> callback = refreshPath.ObserveAfterDelivery;
                    if (stage.PartitionMode == "automatic") producer.Produce(stage.Topic, message, callback);
                    else producer.Produce(new TopicPartition(stage.Topic, new Partition(requested!.Partition!.Value)), message, callback);
                    return;
                }

                diagnosticConsumerOperationStarted = true;
                consumer!.Seek(new TopicPartitionOffset(requested!.Topic,
                    new Partition(requested.Partition!.Value), new Offset(requested.Offset!.Value)));
                refreshPath.SeekReturned();
                while (refreshPath.CanContinue(token))
                {
                    TimeSpan diagnosticSlice = refreshPath.Slice(options.Limits.PollSliceMs, token);
                    if (diagnosticSlice <= TimeSpan.Zero) break;
                    try
                    {
                        ConsumeResult<byte[], byte[]>? result = consumer.Consume(diagnosticSlice);
                        if (refreshPath.ObserveDiagnosticRead(result, requested)) break;
                    }
                    catch (ConsumeException exception)
                    {
                        refreshPath.RecordError(exception.Error);
                        if (!refreshPath.CanContinue(token)) break;
                    }
                }
            }
            catch (Exception exception) { refreshPath.RecordOperationException(exception); }
        }
    }
    internal static bool Bootstrap(IConsumer<byte[], byte[]> consumer, Func<bool> tokenInstalled,
        ProbeV2Capture capture, ProbeV2Requested requested, int pollSliceMs, int windowMs, CancellationToken token)
    {
        while (!tokenInstalled() && !capture.Terminal && !capture.Limit && capture.ElapsedMs < windowMs)
        {
            token.ThrowIfCancellationRequested();
            capture.Read(consumer.Consume(TimeSpan.FromMilliseconds(Math.Min(pollSliceMs, windowMs - capture.ElapsedMs))), requested, unassigned: true);
        }
        return tokenInstalled() && !capture.Terminal && !capture.Limit && capture.ElapsedMs < windowMs;
    }
    internal async Task WriteAsync<T>(TextWriter output, string marker, T value, int maximum, CancellationToken token)
    {
        byte[] bytes = ProbeV2Wire.Encode(value, maximum);
        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(options.Limits.IoSeconds), clock);
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(token, deadline.Token);
        await output.WriteLineAsync((marker + Encoding.UTF8.GetString(bytes)).AsMemory(), linked.Token).WaitAsync(linked.Token).ConfigureAwait(false);
        await output.FlushAsync(linked.Token).WaitAsync(linked.Token).ConfigureAwait(false);
    }
}
