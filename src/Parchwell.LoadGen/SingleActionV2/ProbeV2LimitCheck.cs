using System.Globalization;
using System.Text;
using Confluent.Kafka;

namespace Parchwell.LoadGen.SingleActionV2;

internal sealed record ProbeV2LimitCreate(int Number, long StartedMs, long EndedMs, string Result);
internal sealed record ProbeV2LimitError(int Code, string Origin, string Reason);
internal sealed record ProbeV2LimitRecord(int SchemaVersion, string Mode, bool Synthetic, string RunId,
    string ScenarioId, string ConfigurationId, string Stage, string SourceCommit, string JobName,
    string PodName, string PodUid, string ServiceAccount, int Maximum, int WindowMs, int RequestTimeoutMs,
    string EndedBy, IReadOnlyList<ProbeV2LimitCreate> Creates, ProbeV2LimitError? Error);

// What the loop did so far. It starts as "incomplete", so that a loop that stops for any other reason says so.
internal sealed class ProbeV2LimitState
{
    internal string EndedBy { get; set; } = "incomplete";
    internal List<ProbeV2LimitCreate> Creates { get; } = [];
    internal ProbeV2LimitError? Error { get; set; }
}

// D01's note in docs/blueprint.md section 12 asks to create topics until an error, once CreateTopics works.
// docs/operations/single-action-contract.md "D01 limit check" states the three limits and the result line.
internal static class ProbeV2LimitCheck
{
    internal const string Marker = "PARCHWELL_PROBE_V2_LIMIT ";
    internal const int MaxRecordBytes = 65536;
    internal const string Action = "create_topics_until_error";
    internal const string Topic = "d01-limit";
    internal const int Maximum = 133;
    internal const int WindowMs = 1800000;
    private const int MaxReasonBytes = 1024;
    // A create starts only while its whole request timeout is left in the window.
    private const int LatestStartMs = WindowMs - ProbeV2AdminCalls.RequestTimeoutMs;

    // Creates one topic after another. It ends at the first error, at the maximum or when the time is used up.
    // It does not stop at a limit of the capture, such as too many client errors.
    internal static async Task RunAsync(IAdminClient admin, ProbeV2Capture capture, ProbeV2LimitState state,
        CancellationToken window, CancellationToken token)
    {
        for (int number = 1; number <= Maximum; number++)
        {
            token.ThrowIfCancellationRequested();
            long started = capture.ElapsedMs;
            if (started > LatestStartMs)
            {
                state.EndedBy = "time";
                capture.Answer(null);
                return;
            }
            var call = new ProbeV2AdminRepeat(number, ProbeV2AdminCalls.Actions[0],
                string.Create(CultureInfo.InvariantCulture, $"{Topic}-{number:D3}"), 1, 1,
                ProbeV2AdminCalls.RequestTimeoutMs, true, null, false);
            state.Creates.Add(new(number, started, started, "incomplete"));
            try
            {
                (int results, _) = await ProbeV2AdminCalls.CallAsync(admin, call).WaitAsync(window).ConfigureAwait(false);
                if (results != 1) { End("incomplete"); capture.Diagnostic("admin_result_count"); return; }
                End("created");
            }
            catch (KafkaException exception)
            {
                if (!ProbeV2AdminCalls.TryGetError(exception, out Error error))
                { End("incomplete"); capture.Diagnostic("admin_result_count"); return; }
                End("error");
                state.EndedBy = "error";
                state.Error = new((int)error.Code, error.IsLocalError ? "local" : "broker", Cut(error.Reason));
                capture.Answer(error);
                return;
            }
            catch (OperationCanceledException) when (window.IsCancellationRequested && !token.IsCancellationRequested)
            {
                End("incomplete");
                capture.Diagnostic("action_window_elapsed");
                return;
            }

            void End(string result) => state.Creates[^1] = state.Creates[^1] with { EndedMs = capture.ElapsedMs, Result = result };
        }
        state.EndedBy = "maximum";
        capture.Answer(null);
    }

    // The first 1024 bytes of the text, without a broken character at the cut.
    private static string Cut(string value)
    {
        byte[] bytes = Encoding.UTF8.GetBytes(value);
        if (bytes.Length <= MaxReasonBytes) return value;
        int length = MaxReasonBytes;
        while ((bytes[length] & 0xC0) == 0x80) length--;
        return Encoding.UTF8.GetString(bytes, 0, length);
    }
}
