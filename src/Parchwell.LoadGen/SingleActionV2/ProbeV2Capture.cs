using System.Text;
using System.Text.RegularExpressions;
using Confluent.Kafka;
using Parchwell.Kafka.Authentication;

namespace Parchwell.LoadGen.SingleActionV2;

internal sealed partial class ProbeV2Capture(ProbeV2Limits limits, TimeProvider clock, long started, int windowMs, ProbeV2DiagnosticBudget? sharedBudget = null, string logContext = "", bool captureAuthenticationMetadata = false, Func<string, string>? redact = null, bool countErrors = false)
{
    private const int MaxClientErrorTotals = 16;
    private readonly List<ProbeV2ErrorTotal> totals = [];
    private readonly object gate = new();
    private readonly ProbeV2DiagnosticBudget diagnosticBudget = sharedBudget ?? new(limits.MaxDiagnostics);
    private readonly List<ProbeV2Error> errors = [];
    private readonly List<ProbeV2Statistics> statistics = [];
    private readonly List<string> diagnostics = [];
    private readonly List<string> logs = [];
    private long sequence;
    private int logBytes;
    private bool logCapped;
    private bool limit;
    private bool terminal;
    private long terminalElapsed;
    private long? terminalUnix;
    private string? result;
    private ProbeV2Error? terminalError;
    private KafkaOAuthBearerSession? authenticationSession;
    private ProbeV2Delivery? delivery;
    private ProbeV2Record? record;
    private int recordsSeen;
    private int eofCount;
    private string Text(string value) => redact is null ? value : redact(value);
    internal long ElapsedMs => (long)clock.GetElapsedTime(started).TotalMilliseconds;
    internal bool Terminal { get { lock (gate) return terminal; } }
    internal bool Limit { get { lock (gate) return limit; } }
    internal bool HasErrors { get { lock (gate) return errors.Count != 0; } }
    internal bool CaptureAuthenticationMetadata => captureAuthenticationMetadata;
    internal int MaxStatisticsReportBytes => limits.MaxStatisticsReportBytes;
    internal KafkaOAuthBearerSession? AuthenticationSession { get { lock (gate) return authenticationSession; } }

    internal void AttachAuthentication(KafkaOAuthBearerSession session)
    {
        lock (gate)
        {
            if (captureAuthenticationMetadata) authenticationSession = session;
        }
    }

    internal void Error(Error error)
    {
        lock (gate)
        {
            if (countErrors) { CountedError(error); return; }
            if (errors.Count >= limits.MaxClientErrors)
            { MarkLimit(nameof(limits.MaxClientErrors), errors.Count + 1L, limits.MaxClientErrors); return; }
            string reason = Text(error.Reason);
            if (Encoding.UTF8.GetByteCount(reason) > limits.MaxErrorBytes)
            { MarkLimit(nameof(limits.MaxErrorBytes), Encoding.UTF8.GetByteCount(reason), limits.MaxErrorBytes); return; }
            var value = ErrorValue(error, false, ++sequence, reason);
            errors.Add(value);
            if (error.IsFatal) ObserveTerminal("error", value, value.ObservedElapsedMs);
        }
    }
    // Keeps the first errors as rows and counts every error by text, so the repeat goes on until its call ends.
    private void CountedError(Error error)
    {
        string reason = Text(error.Reason);
        if (Encoding.UTF8.GetByteCount(reason) > limits.MaxErrorBytes)
        { MarkLimit(nameof(limits.MaxErrorBytes), Encoding.UTF8.GetByteCount(reason), limits.MaxErrorBytes); return; }
        ProbeV2Error value = ErrorValue(error, false, ++sequence, reason);
        if (!Count(value)) return;
        if (errors.Count < limits.MaxClientErrors) errors.Add(value);
        if (error.IsFatal) ObserveTerminal("error", value, value.ObservedElapsedMs);
    }
    // The totals take the row's time, so a row and its entry cannot differ by a second clock read.
    private bool Count(ProbeV2Error value)
    {
        string text = ErrorEnding().Replace(value.Reason, string.Empty);
        int index = totals.FindIndex(total => total.Code == value.Code && total.IsFatal == value.IsFatal &&
            total.Origin == value.Origin && total.Text == text);
        if (index >= 0)
        {
            totals[index] = totals[index] with { Count = totals[index].Count + 1, LastElapsedMs = value.ObservedElapsedMs };
            return true;
        }
        if (totals.Count >= MaxClientErrorTotals)
        { MarkLimit(nameof(MaxClientErrorTotals), MaxClientErrorTotals + 1L, MaxClientErrorTotals); return false; }
        totals.Add(new(value.Code, value.IsFatal, value.Origin, text, 1, value.ObservedElapsedMs, value.ObservedElapsedMs));
        return true;
    }
    // The ending librdkafka adds to a broker error. It holds a duration, so two equal errors would not match.
    [GeneratedRegex(@" \(after [0-9]+ms in state [A-Z0-9_]+(, [0-9]+ identical error\(s\) suppressed)?\)\z", RegexOptions.CultureInvariant)]
    private static partial Regex ErrorEnding();
    internal void Exception(Error error, bool constructing)
    {
        lock (gate)
        {
            string reason = Text(error.Reason);
            if (Encoding.UTF8.GetByteCount(reason) > limits.MaxErrorBytes)
            { MarkLimit(nameof(limits.MaxErrorBytes), Encoding.UTF8.GetByteCount(reason), limits.MaxErrorBytes); return; }
            ProbeV2Error value = ErrorValue(error, constructing, ++sequence, reason);
            ObserveTerminal("error", value, value.ObservedElapsedMs);
        }
    }
    // The end of a call that has no delivery report and reads no record. A null error is success.
    internal void Answer(Error? error)
    {
        if (error is not null) { Exception(error, constructing: false); return; }
        lock (gate) ObserveTerminal("success", null, ElapsedMs);
    }
    internal void Delivery(DeliveryReport<byte[], byte[]> report)
    {
        lock (gate)
        {
            long order = ++sequence;
            string reason = Text(report.Error.Reason);
            if (report.Error.IsError && Encoding.UTF8.GetByteCount(reason) > limits.MaxErrorBytes)
            { MarkLimit(nameof(limits.MaxErrorBytes), Encoding.UTF8.GetByteCount(reason), limits.MaxErrorBytes); return; }
            ProbeV2Error? error = report.Error.IsError ? ErrorValue(report.Error, false, order, reason) : null;
            long elapsed = ElapsedMs;
            if (!string.IsNullOrEmpty(report.Topic) && report.Partition.Value >= 0 && report.Offset.Value >= 0)
                delivery ??= new(report.Topic, report.Partition.Value, report.Offset.Value, report.Status.ToString(), error, elapsed, order);
            ObserveTerminal(error is null ? "success" : "error", error, elapsed);
        }
    }
    internal void Read(ConsumeResult<byte[], byte[]>? value, ProbeV2Requested requested, bool unassigned = false)
    {
        if (value is null) return;
        lock (gate)
        {
            long order = ++sequence;
            if (value.IsPartitionEOF) { eofCount++; return; }
            if (unassigned) { Diagnostic("unassigned_record"); MarkLimit(); return; }
            recordsSeen++;
            if (recordsSeen > limits.MaxNonmatchingRecords)
            { MarkLimit(nameof(limits.MaxNonmatchingRecords), recordsSeen, limits.MaxNonmatchingRecords); return; }
            if (value.Topic != requested.Topic || value.Partition.Value != requested.Partition || value.Offset.Value != requested.Offset) return;
            if (value.Message?.Key is not byte[] key) { MarkLimit(); return; }
            if (key.Length > limits.MaxKeyBytes) { MarkLimit(nameof(limits.MaxKeyBytes), key.Length, limits.MaxKeyBytes); return; }
            if (value.Message.Value?.Length > limits.MaxValueBytes)
            { MarkLimit(nameof(limits.MaxValueBytes), value.Message.Value.Length, limits.MaxValueBytes); return; }
            record ??= new(value.Topic, value.Partition.Value, value.Offset.Value, Convert.ToBase64String(key),
                value.Message.Value is null ? null : Convert.ToBase64String(value.Message.Value), ElapsedMs, order);
            ObserveTerminal("success", null, record.ObservedElapsedMs);
        }
    }
    internal void NoOutcome()
    {
        lock (gate)
        {
            if (terminal || limit || errors.Any(error => error.ObservedElapsedMs <= windowMs) ||
                record is not null && record.ObservedElapsedMs <= windowMs || ElapsedMs < windowMs) return;
            terminal = true;
            terminalElapsed = windowMs;
            terminalUnix = clock.GetUtcNow().ToUnixTimeMilliseconds();
            result = "no_outcome";
        }
    }
    internal void Statistics(string raw) => TryStatistics(raw, out _);

    internal bool TryStatistics(string raw, out long admittedSequence)
    {
        admittedSequence = 0;
        lock (gate)
        {
            long order = ++sequence;
            if (!terminal || statistics.Count != 0 || limit || ElapsedMs - terminalElapsed > limits.PostTerminalStatisticsSeconds * 1000L) return false;
            try
            {
                var utf8 = new UTF8Encoding(false, true);
                int bytes = utf8.GetByteCount(raw);
                if (bytes > limits.MaxStatisticsReportBytes)
                { MarkLimit(nameof(limits.MaxStatisticsReportBytes), bytes, limits.MaxStatisticsReportBytes); return false; }
                statistics.Add(new(order, ElapsedMs, Convert.ToBase64String(utf8.GetBytes(raw))));
                admittedSequence = order;
                return true;
            }
            catch (EncoderFallbackException) { MarkLimit("capture_rejected:StatisticsUtf8"); return false; }
        }
    }
    internal void Log(LogMessage message)
    {
        lock (gate)
        {
            string text = Text(message.Message);
            if (text.Length > limits.MaxClientLogBytes || message.Facility.Length > limits.MaxClientLogBytes)
            { logCapped = true; return; }
            string line = "probe_v2_client_log " + logContext + message.Facility.Replace("\r", "\\r", StringComparison.Ordinal).Replace("\n", "\\n", StringComparison.Ordinal) + " " +
                text.Replace("\r", "\\r", StringComparison.Ordinal).Replace("\n", "\\n", StringComparison.Ordinal);
            int bytes = Encoding.UTF8.GetByteCount(line) + 1;
            if (bytes > limits.MaxClientLogBytes - logBytes - Encoding.UTF8.GetByteCount("probe_v2_client_log_capped " + logContext) - 1) { logCapped = true; return; }
            logs.Add(line);
            logBytes += bytes;
        }
    }
    internal IReadOnlyList<string> Logs()
    {
        lock (gate) return logCapped ? [.. logs, "probe_v2_client_log_capped " + logContext] : logs.ToArray();
    }
    internal void Diagnostic(string reason)
    {
        lock (gate)
        {
            if (diagnostics.Contains(reason, StringComparer.Ordinal)) return;
            if (Encoding.UTF8.GetByteCount(reason) > limits.MaxDiagnosticBytes)
            { MarkLimit(nameof(limits.MaxDiagnosticBytes), Encoding.UTF8.GetByteCount(reason), limits.MaxDiagnosticBytes); return; }
            if (!diagnosticBudget.TryAdd(diagnostics, reason))
            { MarkLimit(nameof(limits.MaxDiagnostics), limits.MaxDiagnostics + 1L, limits.MaxDiagnostics); return; }
        }
    }
    internal void CaptureLimit() { lock (gate) MarkLimit(); }
    internal void CaptureLimit(string name, long observed, long allowed) { lock (gate) MarkLimit(name, observed, allowed); }
    internal ProbeV2Repeat Snapshot(int repeat, string clientId, ProbeV2Stage stage, IReadOnlyDictionary<string, string> settings,
        IReadOnlyList<string> omitted, int[]? metadata, ProbeV2Requested? requested)
    {
        lock (gate) return new(repeat, "required", clientId, stage.Action, terminal, terminal ? terminalElapsed : ElapsedMs,
            terminalUnix, settings, omitted, metadata, requested, delivery, new(recordsSeen, eofCount, record), result,
            terminalError, errors.ToArray(), statistics.ToArray(), diagnostics.AsReadOnly(),
            countErrors ? totals.ToArray() : null);
    }
    private ProbeV2Error ErrorValue(Error error, bool constructing, long order, string reason) => new((int)error.Code, error.IsFatal,
        constructing ? "construction" : error.IsLocalError ? "local" : "broker", reason, ElapsedMs, order);
    private void ObserveTerminal(string outcome, ProbeV2Error? error, long elapsed)
    {
        if (terminal || limit || elapsed > windowMs) return;
        terminal = true;
        terminalElapsed = elapsed;
        terminalUnix = clock.GetUtcNow().ToUnixTimeMilliseconds();
        result = outcome;
        terminalError = error;
    }
    private void MarkLimit(string name, long observed, long allowed) =>
        MarkLimit(FormattableString.Invariant($"capture_rejected:{name}:observed={observed}:allowed={allowed}"));
    private void MarkLimit(string? detail = null)
    {
        limit = true;
        if (!diagnostics.Contains("capture_limit", StringComparer.Ordinal))
        {
            diagnosticBudget.MarkLimit(diagnostics, detail);
        }
    }
}

internal sealed class ProbeV2DiagnosticBudget(int maximum)
{
    private readonly object gate = new();
    private readonly List<List<string>> lists = [];
    private int count;
    internal bool TryAdd(List<string> target, string value)
    {
        lock (gate)
        {
            if (count >= maximum) return false;
            if (!lists.Contains(target)) lists.Add(target);
            target.Add(value);
            count++;
            return true;
        }
    }
    internal void MarkLimit(List<string> target, string? detail)
    {
        lock (gate)
        {
            if (!lists.Contains(target)) lists.Add(target);
            foreach (string value in detail is null ? ["capture_limit"] : new[] { "capture_limit", detail })
            {
                if (count >= maximum)
                {
                    List<string> previous = lists.Last(value => value.Any(reason => reason != "capture_limit" && !reason.StartsWith("capture_rejected:", StringComparison.Ordinal)));
                    previous.RemoveAt(previous.FindLastIndex(reason => reason != "capture_limit" && !reason.StartsWith("capture_rejected:", StringComparison.Ordinal)));
                    count--;
                }
                target.Add(value);
                count++;
            }
        }
    }
}
