using System.Reflection;
using System.Text;
using System.Text.Json;
using Confluent.Kafka;
using Confluent.Kafka.Admin;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Parchwell.LoadGen.SingleActionV2;
using Parchwell.Scenarios;
using Xunit;

namespace Parchwell.LoadGen.Tests.SingleActionV2;

#pragma warning disable CA1707
public sealed class ProbeV2LimitCheckTests
{
    private const int NoError = 0;

    [Fact]
    public void Given_LimitStage_When_Resolved_Then_ValuesAreExact()
    {
        ProbeV2Stage stage = ProbeV2Stage.For("D01", "C3", "limit");
        Assert.Equal(("create_topics_until_error", "probe", "d01-limit", 1800000), (stage.Action, stage.Account, stage.Topic, stage.WindowMs));
        Assert.Equal((false, false, true), (stage.IsAdminCall, stage.NeedsControl, stage.IsLimitCheck));
        Assert.False(ProbeV2Stage.For("D01", "C3", "action").IsLimitCheck);
        foreach ((string item, string configuration) in new[] { ("D01", "C0"), ("D01", "C4"), ("A05", "C0"), ("F06", "C3") })
            Assert.Equal("v2_stage", Assert.Throws<InvalidOperationException>(() => ProbeV2Stage.For(item, configuration, "limit")).Message);
        ProbeV2Options options = Options();
        options.Validate();
        options.ProcessLifetimeSeconds = 840;
        Assert.Equal("v2_identity", Assert.Throws<InvalidOperationException>(options.Validate).Message);
    }

    // The answer of create number "at" is the given error. Every create before it succeeds.
    [Theory]
    [InlineData(1, ErrorCode.PolicyViolation, "broker")]
    [InlineData(2, ErrorCode.Local_TimedOut, "local")]
    [InlineData(2, ErrorCode.PolicyViolation, "broker")]
    [InlineData(98, ErrorCode.PolicyViolation, "broker")]
    [InlineData(133, ErrorCode.PolicyViolation, "broker")]
    public async Task Given_Creates_When_LoopRuns_Then_EndIsExact(int at, ErrorCode code, string origin)
    {
        var run = await RunAsync((number, _) => number == at ? Fail(code, "synthetic quota") : Created());
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal(("error", at), (record.EndedBy, record.Creates.Count));
        Assert.Equal(new ProbeV2LimitError((int)code, origin, "synthetic quota"), record.Error);
        Assert.Equal(Enumerable.Range(1, at), record.Creates.Select(create => create.Number));
        Assert.Equal([.. Enumerable.Repeat("created", at - 1), "error"], record.Creates.Select(create => create.Result));
        Assert.Equal(FormattableString.Invariant($"d01-limit-{at:D3}"), run.Topics[^1].Name);
        Assert.Equal(at, run.Topics.Count);
        ProbeV2Repeat repeat = run.Capture().Repeats[0];
        Assert.Equal(("error", (int)code, origin), (repeat.Result, repeat.Error!.Code, repeat.Error.Origin));
        Assert.Equal(0, run.Exit);
    }

    [Fact]
    public async Task Given_NoError_When_LoopRuns_Then_ItStopsAt133()
    {
        var run = await RunAsync((_, _) => Created());
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal(("maximum", 133, (ProbeV2LimitError?)null), (record.EndedBy, record.Creates.Count, record.Error));
        Assert.All(record.Creates, create => Assert.Equal("created", create.Result));
        Assert.Equal(Enumerable.Range(1, 133).Select(number => FormattableString.Invariant($"d01-limit-{number:D3}")), run.Topics.Select(topic => topic.Name));
        Assert.All(run.Topics, topic => Assert.Equal((1, (short)1), (topic.NumPartitions, topic.ReplicationFactor)));
        Assert.All(run.Requests, request => Assert.Equal((TimeSpan.FromSeconds(60), false), (request.RequestTimeout, request.ValidateOnly)));
        Assert.Equal("success", run.Capture().Repeats[0].Result);
        Assert.Equal(0, run.Exit);
    }

    // The window time used before create 5. A create starts only while its 60 s are left.
    [Theory]
    [InlineData(1740000, "maximum", 133)]
    [InlineData(1740001, "time", 4)]
    public async Task Given_TimeUsedBeforeACreate_When_LoopRuns_Then_ItNeedsItsWholeTimeout(int used, string endedBy, int creates)
    {
        // After create 5 the clock does not move, so the later creates start at the same time.
        var run = await RunAsync((number, state) => { if (number == 4) state.Clock.Elapse(used); return Created(); });
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal((endedBy, creates), (record.EndedBy, record.Creates.Count));
        Assert.Equal(used, record.Creates[3].EndedMs);
        Assert.Equal("success", run.Capture().Repeats[0].Result);
    }

    [Theory]
    [InlineData("no result", "admin_result_count")]
    [InlineData("two error results", "admin_result_count")]
    [InlineData("outlives the window", "action_window_elapsed")]
    public async Task Given_UnusableReply_When_LoopRuns_Then_ItIsIncomplete(string kind, string diagnostic)
    {
        var run = await RunAsync((number, state) =>
        {
            if (number < 3) return Created();
            if (kind == "no result") return Task.FromResult(new List<CreateTopicReport>());
            if (kind == "two error results")
                throw new CreateTopicsException([.. Enumerable.Range(0, 2).Select(_ => new CreateTopicReport { Topic = "t", Error = new Error(ErrorCode.Unknown) })]);
            state.Clock.Elapse(1800000);
            return new TaskCompletionSource<List<CreateTopicReport>>().Task;
        });
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal(("incomplete", 3, "incomplete", (ProbeV2LimitError?)null), (record.EndedBy, record.Creates.Count, record.Creates[2].Result, record.Error));
        ProbeV2Repeat repeat = run.Capture().Repeats[0];
        Assert.False(repeat.Terminal);
        Assert.Equal([diagnostic], repeat.Diagnostics);
    }

    [Fact]
    public async Task Given_SlowCreate_When_NextIsDue_Then_CallsDoNotOverlap()
    {
        var first = new TaskCompletionSource<List<CreateTopicReport>>(TaskCreationOptions.RunContinuationsAsynchronously);
        var started = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        int calls = 0;
        Task<Run> running = RunAsync((number, _) =>
        {
            Interlocked.Increment(ref calls);
            if (number != 1) return Created();
            started.SetResult();
            return first.Task;
        });
        await started.Task.WaitAsync(TimeSpan.FromSeconds(10), TestContext.Current.CancellationToken);
        await Task.Delay(200, TestContext.Current.CancellationToken);
        Assert.Equal(1, Volatile.Read(ref calls));
        first.SetResult([new CreateTopicReport()]);
        Run run = await running.WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken);
        Assert.Equal((133, 133), (calls, run.Record().Creates.Count));
    }

    [Fact]
    public async Task Given_LimitStage_When_WorkerRuns_Then_OneLineFollowsRegistration()
    {
        var run = await RunAsync((number, _) => number == 98 ? Fail(ErrorCode.PolicyViolation, "synthetic quota") : Created());
        string[] lines = run.Output.Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(3, lines.Length);
        Assert.StartsWith("PARCHWELL_PROBE_V2_REGISTRATION ", lines[0], StringComparison.Ordinal);
        Assert.StartsWith(ProbeV2LimitCheck.Marker, lines[1], StringComparison.Ordinal);
        Assert.StartsWith("PARCHWELL_PROBE_V2_CAPTURE ", lines[2], StringComparison.Ordinal);
        using (JsonDocument document = JsonDocument.Parse(lines[1][ProbeV2LimitCheck.Marker.Length..]))
        {
            JsonElement root = document.RootElement;
            string[] topKeys = ["schema_version", "mode", "synthetic", "run_id", "scenario_id", "configuration_id", "stage", "source_commit",
                "job_name", "pod_name", "pod_uid", "service_account", "maximum", "window_ms", "request_timeout_ms", "ended_by", "creates", "error"];
            string[] createKeys = ["number", "started_ms", "ended_ms", "result"];
            string[] errorKeys = ["code", "origin", "reason"];
            Assert.Equal(topKeys, Names(root));
            Assert.Equal(createKeys, Names(root.GetProperty("creates")[0]));
            Assert.Equal(errorKeys, Names(root.GetProperty("error")));
        }
        ProbeV2LimitRecord record = run.Record();
        ProbeV2Options options = Options();
        Assert.Equal((1, "probe_v2_limit", true, 133, 1800000, 60000),
            (record.SchemaVersion, record.Mode, record.Synthetic, record.Maximum, record.WindowMs, record.RequestTimeoutMs));
        Assert.Equal((options.RunId, "D01", "C3", "limit", options.SourceCommit, options.JobName, options.PodName, options.PodUid, "probe"),
            (record.RunId, record.ScenarioId, record.ConfigurationId, record.Stage, record.SourceCommit, record.JobName, record.PodName, record.PodUid, record.ServiceAccount));
        IReadOnlyList<ProbeV2Repeat> repeats = run.Capture().Repeats;
        Assert.Equal(("required", "create_topics_until_error", options.PodName + "-r1", (ProbeV2Requested?)null),
            (repeats[0].Admission, repeats[0].Action, repeats[0].ClientId, repeats[0].Requested));
        Assert.Equal([2, 3, 4, 5], repeats.Skip(1).Select(repeat => repeat.Repeat));
        Assert.All(repeats.Skip(1), repeat =>
        {
            Assert.Equal("not_applicable_limit", repeat.Admission);
            Assert.Equal(["not_applicable_limit"], repeat.Diagnostics);
        });
        Assert.Equal((1, 0, 0), (run.Producers, run.Controls, run.Offers));
        Assert.Equal(0, run.Exit);
    }

    [Fact]
    public async Task Given_ClientThatCannotBeBuilt_When_WorkerRuns_Then_TheLineIsIncompleteAndEmpty()
    {
        var run = await RunAsync((_, _) => Created(), build: () => throw new InvalidOperationException("synthetic"));
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal(("incomplete", 0), (record.EndedBy, record.Creates.Count));
        Assert.Equal(["construction:InvalidOperationException"], run.Capture().Repeats[0].Diagnostics);
    }

    [Fact]
    public async Task Given_StoppingProcess_When_WorkerRuns_Then_ThereIsNoLine()
    {
        var run = await RunAsync((number, state) => { if (number == 2) state.Stop(); return Created(); });
        Assert.DoesNotContain(ProbeV2LimitCheck.Marker, run.Output, StringComparison.Ordinal);
        Assert.Equal(["action_cancelled"], run.Capture().Repeats[0].Diagnostics);
    }

    [Fact]
    public async Task Given_LineThatCannotBeWritten_When_WorkerRuns_Then_CaptureAndExitCodeStand()
    {
        var run = await RunAsync((_, _) => Created(), output: new RefusingWriter());
        Assert.DoesNotContain(ProbeV2LimitCheck.Marker, run.Output, StringComparison.Ordinal);
        Assert.Contains("probe_v2_limit_record_failed:IOException", run.Logs, StringComparison.Ordinal);
        Assert.Equal(("success", 0), (run.Capture().Repeats[0].Result, run.Exit));
    }

    // Before create 5 the client reports errors. Then create 6 fails. No limit of the capture ends the loop.
    [Theory]
    [InlineData(32, 10, false)]
    [InlineData(33, 10, false)]
    [InlineData(1, 1024, false)]
    [InlineData(1, 1025, true)]
    public async Task Given_CaptureLimit_When_LoopRuns_Then_TheLineIsComplete(int errors, int bytes, bool limited)
    {
        var run = await RunAsync((number, state) =>
        {
            if (number == 4)
                for (int index = 0; index < errors; index++) state.Capture!.Error(new Error(ErrorCode.Local_AllBrokersDown, new string('e', bytes)));
            return number == 6 ? Fail(ErrorCode.PolicyViolation, "synthetic quota") : Created();
        });
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal(("error", 6, "synthetic quota"), (record.EndedBy, record.Creates.Count, record.Error!.Reason));
        ProbeV2Repeat repeat = run.Capture().Repeats[0];
        if (errors >= 32)
        {
            Assert.Equal(32, repeat.ClientErrors.Count);
            Assert.Equal(errors == 33 ? 1L : 0L, repeat.ClientErrorsDropped);
        }
        Assert.Equal(limited, repeat.Diagnostics.Contains("capture_limit"));
        Assert.Equal(limited ? null : "error", repeat.Result);
        Assert.Equal(limited ? 1 : NoError, run.Exit);
    }

    // A text of 1024 bytes is kept. A longer one is cut without a broken character, here before a two-byte one.
    [Theory]
    [InlineData(1024, 0, 1024, false)]
    [InlineData(1023, 1, 1023, true)]
    [InlineData(1025, 0, 1024, true)]
    public async Task Given_LongErrorText_When_LoopEnds_Then_TheLineHoldsItsStart(int ascii, int wide, int kept, bool limited)
    {
        string reason = new string('e', ascii) + new string('\u00e9', wide);
        var run = await RunAsync((_, _) => Fail(ErrorCode.PolicyViolation, reason));
        ProbeV2LimitRecord record = run.Record();
        Assert.Equal(("error", new string('e', kept)), (record.EndedBy, record.Error!.Reason));
        Assert.Equal(kept, Encoding.UTF8.GetByteCount(record.Error.Reason));
        ProbeV2Repeat repeat = run.Capture().Repeats[0];
        Assert.Equal(limited, repeat.Diagnostics.Contains("capture_limit"));
        Assert.Equal(limited ? null : reason, repeat.Error?.Reason);
        Assert.Equal(!limited, repeat.Terminal);
    }

    private static List<string> Names(JsonElement element) => [.. element.EnumerateObject().Select(property => property.Name)];
    private static Task<List<CreateTopicReport>> Created() => Task.FromResult(new List<CreateTopicReport> { new() });
    private static Task<List<CreateTopicReport>> Fail(ErrorCode code, string reason) =>
        throw new CreateTopicsException([new CreateTopicReport { Topic = "t", Error = new Error(code, reason) }]);
    private static ProbeV2Options Options()
    {
        ProbeV2Options options = ProbeV2OptionsTests.Options("D01", "C3", "limit");
        options.ProcessLifetimeSeconds = 1920;
        return options;
    }

    // Runs the whole host with a faked producer and admin client. answer gets the number of the create.
    private static async Task<Run> RunAsync(Func<int, State, Task<List<CreateTopicReport>>> answer, Action? build = null, TextWriter? output = null)
    {
        string root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "Parchwell.slnx"))) root = Path.GetDirectoryName(root) ?? throw new DirectoryNotFoundException("repository_root");
        var state = new State();
        var run = new Run();
        var sessions = new ProbeV2SessionFactory(
            (_, capture, _) =>
            {
                run.Producers++;
                build?.Invoke();
                state.Capture = capture;
                return DispatchProxy.Create<IProducer<byte[], byte[]>, ProbeV2AdminCallsTests.Silent>();
            },
            (_, _, _) => throw new InvalidOperationException("synthetic"),
            (_, _, _) => [],
            admin: _ =>
            {
                IAdminClient admin = DispatchProxy.Create<IAdminClient, ProbeV2AdminCallsTests.Recorder>();
                ((ProbeV2AdminCallsTests.Recorder)(object)admin).Answer = (method, arguments) =>
                {
                    Assert.Equal("CreateTopicsAsync", method);
                    run.Topics.Add(Assert.Single((IEnumerable<TopicSpecification>)arguments[0]!));
                    run.Requests.Add((CreateTopicsOptions)arguments[1]!);
                    return answer(run.Topics.Count, state);
                };
                return admin;
            },
            offerClient: (_, _, _) => { run.Offers++; throw new InvalidOperationException("synthetic"); },
            controlClient: (_, _) => { run.Controls++; throw new InvalidOperationException("synthetic"); });
        output ??= new StringWriter();
        using var logs = new StringWriter();
        run.Exit = await ProbeV2Host.RunAsync(hostFactory: () =>
        {
            IHost host = ProbeV2Host.BuildHost(services =>
            {
                services.AddSingleton<TimeProvider>(state.Clock);
                services.AddSingleton<IScenarioSource>(new ProbeV2ScenarioSource(root));
                services.AddSingleton(sessions);
            }, telemetry: false, environment: ProbeV2OptionsTests.Environment(Options()));
            state.Stop = host.Services.GetRequiredService<IHostApplicationLifetime>().StopApplication;
            return host;
        }, output: output, logs: logs);
        run.Output = output.ToString()!;
        run.Logs = logs.ToString();
        return run;
    }

    private sealed class State
    {
        internal AutoClock Clock { get; } = new();
        internal ProbeV2Capture? Capture { get; set; }
        internal Action Stop { get; set; } = () => { };
    }

    private sealed class Run
    {
        internal int Exit { get; set; }
        internal int Producers { get; set; }
        internal int Controls { get; set; }
        internal int Offers { get; set; }
        internal string Output { get; set; } = "";
        internal string Logs { get; set; } = "";
        internal List<TopicSpecification> Topics { get; } = [];
        internal List<CreateTopicsOptions> Requests { get; } = [];
        internal ProbeV2LimitRecord Record() => Read<ProbeV2LimitRecord>(ProbeV2LimitCheck.Marker, ProbeV2LimitCheck.MaxRecordBytes);
        internal ProbeV2CaptureFile Capture() => Read<ProbeV2CaptureFile>("PARCHWELL_PROBE_V2_CAPTURE ", 2097152);
        private T Read<T>(string marker, int maximum) => ProbeV2Wire.Read<T>(Encoding.UTF8.GetBytes(
            Output.Split('\n').Single(line => line.StartsWith(marker, StringComparison.Ordinal))[marker.Length..].TrimEnd('\r')), maximum);
    }

    private sealed class RefusingWriter : StringWriter
    {
        public override Task WriteLineAsync(ReadOnlyMemory<char> buffer, CancellationToken cancellationToken = default) =>
            buffer.Span.StartsWith(ProbeV2LimitCheck.Marker, StringComparison.Ordinal)
                ? Task.FromException(new IOException("synthetic")) : base.WriteLineAsync(buffer, cancellationToken);
    }

    // Every wait of one second or less passes at once. A longer limit fires only when the test elapses it.
    private sealed class AutoClock : TimeProvider
    {
        private long timestamp;
        private readonly List<Timer> limits = [];
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => Interlocked.Read(ref timestamp);
        internal void Elapse(long milliseconds)
        {
            long now = Interlocked.Add(ref timestamp, milliseconds);
            Timer[] due;
            lock (limits)
            {
                due = [.. limits.Where(timer => timer.Due <= now)];
                limits.RemoveAll(timer => timer.Due <= now);
            }
            foreach (Timer timer in due) timer.Fire();
        }
        public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
        {
            if (dueTime >= TimeSpan.Zero && dueTime <= TimeSpan.FromSeconds(1))
            {
                Interlocked.Add(ref timestamp, (long)dueTime.TotalMilliseconds);
                ThreadPool.QueueUserWorkItem(_ => callback(state));
                return new Timer(callback, state, long.MaxValue);
            }
            var limit = new Timer(callback, state, dueTime < TimeSpan.Zero ? long.MaxValue : GetTimestamp() + (long)dueTime.TotalMilliseconds);
            lock (limits) limits.Add(limit);
            return limit;
        }
        private sealed class Timer(TimerCallback callback, object? state, long due) : ITimer
        {
            internal long Due { get; private set; } = due;
            internal void Fire() => callback(state);
            public bool Change(TimeSpan dueTime, TimeSpan period) => true;
            public void Dispose() => Due = long.MaxValue;
            public ValueTask DisposeAsync() { Dispose(); return ValueTask.CompletedTask; }
        }
    }
}
