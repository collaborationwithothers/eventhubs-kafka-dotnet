using System.Collections.Immutable;
using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using Parchwell.Kafka.Configuration;
using Parchwell.LoadGen.SingleActionV2;
using Parchwell.Scenarios;
using Xunit;

namespace Parchwell.LoadGen.Tests.SingleActionV2;

#pragma warning disable CA1707
public sealed class ProbeV2ConnectionCheckTests
{
    private const string Bootstrap = "synthetic-namespace.servicebus.windows.net:9092";

    [Theory]
    [InlineData("9.255.255.255", "public")]
    [InlineData("10.0.0.0", "private")]
    [InlineData("10.255.255.255", "private")]
    [InlineData("11.0.0.0", "public")]
    [InlineData("172.15.255.255", "public")]
    [InlineData("172.16.0.0", "private")]
    [InlineData("172.31.255.255", "private")]
    [InlineData("172.32.0.0", "public")]
    [InlineData("192.167.255.255", "public")]
    [InlineData("192.168.0.0", "private")]
    [InlineData("192.168.255.255", "private")]
    [InlineData("192.169.0.0", "public")]
    [InlineData("127.0.0.1", "other")]
    [InlineData("169.254.1.1", "other")]
    [InlineData("0.0.0.0", "other")]
    [InlineData("::1", "other")]
    [InlineData("fe80::1", "other")]
    [InlineData("fc00::1", "private")]
    [InlineData("fdff::1", "private")]
    [InlineData("2001:db8::1", "public")]
    [InlineData("::ffff:10.0.0.1", "private")]
    public void Given_Address_When_Classified_Then_ClassFollowsItsRange(string address, string expected) =>
        Assert.Equal(expected, ProbeV2ConnectionCheck.Classify(IPAddress.Parse(address)));

    [Theory]
    [InlineData(9999, "connected")]
    [InlineData(10000, "timed_out")]
    [InlineData(10001, "timed_out")]
    public async Task Given_ConnectorThatDoesNotReturn_When_TimePasses_Then_AttemptEndsAtTheLimit(int milliseconds, string outcome)
    {
        var clock = new StepClock();
        var pending = new TaskCompletionSource();
        Task<ProbeV2Connection?> check = new ProbeV2ConnectionCheck(Resolves("10.0.0.4"), (_, _) => pending.Task, clock)
            .CheckAsync(Options(), Bootstrap, TestContext.Current.CancellationToken);
        clock.Advance(milliseconds);
        pending.TrySetResult();
        ProbeV2ConnectionAttempt attempt = Assert.Single((await check)!.Attempts);
        Assert.Equal((outcome, (long)milliseconds), (attempt.Outcome, attempt.ElapsedMs));
    }

    [Theory]
    [InlineData(9999, "resolved")]
    [InlineData(10000, "failed")]
    [InlineData(10001, "failed")]
    public async Task Given_ResolverThatDoesNotReturn_When_TimePasses_Then_ResolutionEndsAtTheLimit(int milliseconds, string resolution)
    {
        var clock = new StepClock();
        var pending = new TaskCompletionSource<IPAddress[]>();
        Task<ProbeV2Connection?> check = new ProbeV2ConnectionCheck((_, _) => pending.Task, (_, _) => Task.CompletedTask, clock)
            .CheckAsync(Options(), Bootstrap, TestContext.Current.CancellationToken);
        clock.Advance(milliseconds);
        pending.TrySetResult([]);
        ProbeV2Connection record = (await check)!;
        Assert.Equal((resolution, 0), (record.Resolution, record.AddressCount));
        Assert.Empty(record.Attempts);
    }

    [Theory]
    [InlineData(SocketError.ConnectionRefused, "refused")]
    [InlineData(SocketError.TimedOut, "timed_out")]
    [InlineData(SocketError.NetworkUnreachable, "unreachable")]
    [InlineData(SocketError.HostUnreachable, "unreachable")]
    [InlineData(SocketError.AccessDenied, "failed")]
    public async Task Given_ConnectFailure_When_Checked_Then_OutcomeNamesIt(SocketError error, string outcome)
    {
        var check = new ProbeV2ConnectionCheck(Resolves("10.0.0.4", "20.0.0.1"), (endpoint, _) => endpoint.Address.ToString() == "10.0.0.4"
            ? Task.FromException(new SocketException((int)error)) : Task.CompletedTask, new StepClock());
        ProbeV2Connection record = (await check.CheckAsync(Options(), Bootstrap, TestContext.Current.CancellationToken))!;
        Assert.Equal([outcome, "connected"], record.Attempts.Select(value => value.Outcome));
        Assert.Equal([1, 2], record.Attempts.Select(value => value.Ordinal));
        Assert.Equal(["private", "public"], record.Attempts.Select(value => value.AddressClass));
    }

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 1)]
    [InlineData(4, 4)]
    [InlineData(5, 4)]
    public async Task Given_ResolvedAddresses_When_Checked_Then_AtMostFourDistinctOnesAreTried(int count, int attempts)
    {
        string[] addresses = [.. Enumerable.Range(1, count).Select(n => $"10.0.0.{n}")];
        var tried = new List<IPEndPoint>();
        var asked = new List<string>();
        Func<string, CancellationToken, Task<IPAddress[]>> resolve = Resolves([.. addresses, .. addresses.Take(1)]);
        var check = new ProbeV2ConnectionCheck((host, token) =>
        {
            asked.Add(host);
            return resolve(host, token);
        }, (endpoint, _) =>
        {
            tried.Add(endpoint);
            return Task.CompletedTask;
        }, new StepClock());
        ProbeV2Connection record = (await check.CheckAsync(Options(), Bootstrap, TestContext.Current.CancellationToken))!;
        Assert.Equal(("resolved", count, 9092), (record.Resolution, record.AddressCount, record.Port));
        Assert.Equal(addresses.Take(attempts), tried.Select(value => value.Address.ToString()));
        Assert.All(tried, value => Assert.Equal(9092, value.Port));
        Assert.Equal(["synthetic-namespace.servicebus.windows.net"], asked);
        Assert.Equal(attempts, record.Attempts.Count);
    }

    [Fact]
    public async Task Given_ResolverAndConnectorErrors_When_Checked_Then_TheRecordStillForms()
    {
        var unresolved = new ProbeV2ConnectionCheck((_, _) => throw new SocketException((int)SocketError.HostNotFound),
            (_, _) => Task.CompletedTask, new StepClock());
        Assert.Equal("failed", (await unresolved.CheckAsync(Options(), Bootstrap, TestContext.Current.CancellationToken))!.Resolution);
        var broken = new ProbeV2ConnectionCheck(Resolves("fc00::1"), (_, _) => throw new InvalidOperationException("synthetic"), new StepClock());
        ProbeV2ConnectionAttempt attempt = Assert.Single(
            (await broken.CheckAsync(Options(), Bootstrap, TestContext.Current.CancellationToken))!.Attempts);
        Assert.Equal(("ipv6", "private", "failed"), (attempt.AddressFamily, attempt.AddressClass, attempt.Outcome));
    }

    [Fact]
    public async Task Given_LoopbackPort_When_Connected_Then_ListeningAndClosedPortsDiffer()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int port = ((IPEndPoint)listener.LocalEndpoint).Port;
        var check = new ProbeV2ConnectionCheck(Resolves("127.0.0.1"), ProbeV2ConnectionCheck.ConnectAsync, TimeProvider.System);
        Assert.Equal("connected", Assert.Single(
            (await check.CheckAsync(Options(), $"localhost:{port}", TestContext.Current.CancellationToken))!.Attempts).Outcome);
        listener.Stop();
        Assert.Equal("refused", Assert.Single(
            (await check.CheckAsync(Options(), $"localhost:{port}", TestContext.Current.CancellationToken))!.Attempts).Outcome);
    }

    [Fact]
    public async Task Given_StoppingProcess_When_Checked_Then_ThereIsNoRecord()
    {
        foreach (bool duringResolution in new[] { true, false })
        {
            using var stopping = new CancellationTokenSource();
            var check = new ProbeV2ConnectionCheck((_, _) =>
            {
                if (duringResolution) stopping.Cancel();
                return Task.FromResult(new[] { IPAddress.Parse("10.0.0.4") });
            }, (_, _) => { stopping.Cancel(); return Task.CompletedTask; }, new StepClock());
            Assert.Null(await check.CheckAsync(Options(), Bootstrap, stopping.Token));
        }
    }

    [Fact]
    public async Task Given_PendingResolver_When_ProcessStops_Then_CheckEndsAtOnceWithoutARecord()
    {
        using var stopping = new CancellationTokenSource();
        var pending = new TaskCompletionSource<IPAddress[]>();
        CancellationToken seen = default;
        Task<ProbeV2Connection?> check = new ProbeV2ConnectionCheck((_, token) => { seen = token; return pending.Task; },
            (_, _) => Task.CompletedTask, new StepClock()).CheckAsync(Options(), Bootstrap, stopping.Token);
        await stopping.CancelAsync();
        Assert.True(seen.IsCancellationRequested);
        Assert.Null(await check.WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task Given_PendingConnector_When_ProcessStops_Then_NoFurtherAddressIsTried()
    {
        using var stopping = new CancellationTokenSource();
        var pending = new TaskCompletionSource();
        var tried = new List<CancellationToken>();
        Task<ProbeV2Connection?> check = new ProbeV2ConnectionCheck(Resolves("10.0.0.4", "10.0.0.5"),
            (_, token) => { tried.Add(token); return pending.Task; }, new StepClock()).CheckAsync(Options(), Bootstrap, stopping.Token);
        await stopping.CancelAsync();
        Assert.True(Assert.Single(tried).IsCancellationRequested);
        Assert.Null(await check.WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken));
        Assert.Single(tried);
    }

    [Fact]
    public async Task Given_ProcessAlreadyStopping_When_Checked_Then_NothingIsResolved()
    {
        var check = new ProbeV2ConnectionCheck((_, _) => throw new InvalidOperationException("synthetic_resolver_called"),
            (_, _) => Task.CompletedTask, new StepClock());
        Assert.Null(await check.CheckAsync(Options(), "no-port", new CancellationToken(canceled: true)));
    }

    [Fact]
    public async Task Given_ResolverThatStopsAndReturnsNothing_When_Checked_Then_ThereIsNoRecord()
    {
        using var stopping = new CancellationTokenSource();
        var check = new ProbeV2ConnectionCheck((_, _) => { stopping.Cancel(); return Task.FromResult(Array.Empty<IPAddress>()); },
            (_, _) => Task.CompletedTask, new StepClock());
        Assert.Null(await check.CheckAsync(Options(), Bootstrap, stopping.Token));
    }

    [Theory]
    [InlineData("A05", "action", true)]
    [InlineData("A06", "action", true)]
    [InlineData("A05", "read", false)]
    [InlineData("A06", "read", false)]
    [InlineData("D01", "action", false)]
    [InlineData("D03", "action", false)]
    [InlineData("B08", "action", false)]
    [InlineData("E01", "action", false)]
    [InlineData("F06", "action", false)]
    public void Given_Item_When_AskedWhetherItApplies_Then_OnlyTheTwoActionStagesDo(string item, string stage, bool expected) =>
        Assert.Equal(expected, ProbeV2ConnectionCheck.AppliesTo(item, stage));

    // The connection record is the evidence of the network path, so it must try the port the client used.
    [Theory]
    [InlineData("A05", "C2", 9092)]
    [InlineData("A06", "C1", 9093)]
    public async Task Given_NetworkItem_When_WorkerRuns_Then_ConnectionLineUsesTheClientsPort(string item, string configuration, int port)
    {
        var tried = new List<int>();
        var check = new ProbeV2ConnectionCheck(Resolves("10.0.0.4"),
            (endpoint, _) => { tried.Add(endpoint.Port); return Task.CompletedTask; }, TimeProvider.System);
        string output = await ProbeV2LifecycleTests.RunForOutputAsync(item, configuration, check);
        string[] lines = output.Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(["PARCHWELL_PROBE_V2_REGISTRATION", "PARCHWELL_PROBE_V2_CONNECTION", "PARCHWELL_PROBE_V2_CAPTURE"],
            lines.Select(line => line[..line.IndexOf(' ', StringComparison.Ordinal)]));
        using JsonDocument record = JsonDocument.Parse(lines[1][ProbeV2ConnectionCheck.Marker.Length..]);
        Assert.Equal(port, record.RootElement.GetProperty("port").GetInt32());
        Assert.Equal([port], tried);
    }

    // A06 checks before any client exists; A05 checks after its fifth repeat.
    [Theory]
    [InlineData("A06", "C0", 0)]
    [InlineData("A06", "C1", 0)]
    [InlineData("A05", "C1", 5)]
    public async Task Given_NetworkItem_When_WorkerRuns_Then_TheCheckHasItsPlace(string item, string configuration, int clientsBefore)
    {
        var builtAtConnect = new List<int>();
        string output = await ProbeV2LifecycleTests.RunForOutputAsync(item, configuration, events =>
            new(Resolves("10.0.0.4"), (_, _) =>
            {
                builtAtConnect.Add(events.Count(value => value.StartsWith("client-", StringComparison.Ordinal)));
                return Task.CompletedTask;
            }, TimeProvider.System));
        Assert.Equal([clientsBefore], builtAtConnect);
        string[] lines = output.Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(["PARCHWELL_PROBE_V2_REGISTRATION", "PARCHWELL_PROBE_V2_CONNECTION", "PARCHWELL_PROBE_V2_CAPTURE"],
            lines.Select(line => line[..line.IndexOf(' ', StringComparison.Ordinal)]));
    }

    [Fact]
    public async Task Given_FailingCheck_When_A06Runs_Then_TheRepeatsStillRun()
    {
        var check = new ProbeV2ConnectionCheck(Resolves("10.0.0.4"), (_, _) => Task.CompletedTask, new ThrowingClock());
        (string output, string logs) = await ProbeV2LifecycleTests.RunForOutputAndLogsAsync("A06", "C1", check);
        string[] lines = output.Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(["PARCHWELL_PROBE_V2_REGISTRATION", "PARCHWELL_PROBE_V2_CAPTURE"],
            lines.Select(line => line[..line.IndexOf(' ', StringComparison.Ordinal)]));
        using JsonDocument capture = JsonDocument.Parse(lines[1][(lines[1].IndexOf(' ', StringComparison.Ordinal) + 1)..]);
        Assert.Equal(["required", "required", "required", "required", "required"],
            capture.RootElement.GetProperty("repeats").EnumerateArray().Select(repeat => repeat.GetProperty("admission").GetString()));
        Assert.Single(logs.Split('\n'), line => line.StartsWith("probe_v2_connection_check_failed:", StringComparison.Ordinal));
    }

    // Fails inside the check, outside its own catch blocks.
    private sealed class ThrowingClock : TimeProvider
    {
        public override long GetTimestamp() => throw new InvalidOperationException("synthetic_clock");
    }

    // These cases call the worker's check alone, so the item is set directly on the options.
    [Theory]
    [InlineData("A05", 1)]
    [InlineData("A06", 1)]
    [InlineData("B08", 0)]
    public async Task Given_Item_When_WorkerObserves_Then_OnlyTheTwoItemsWriteOneConnectionLine(string item, int lines)
    {
        ProbeV2Options options = Options();
        options.ScenarioId = item;
        ProbeV2Worker worker = Worker(options);
        var output = new StringWriter();
        var logs = new StringWriter();
        await worker.ObserveConnectionAsync(Configuration(), output, logs, TestContext.Current.CancellationToken);
        string[] written = output.ToString().Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(lines, written.Length);
        Assert.Empty(logs.ToString());
        if (lines == 0) return;
        Assert.StartsWith(ProbeV2ConnectionCheck.Marker, written[0], StringComparison.Ordinal);
        using JsonDocument record = JsonDocument.Parse(written[0][ProbeV2ConnectionCheck.Marker.Length..]);
        Assert.Equal(["schema_version", "mode", "synthetic", "run_id", "scenario_id", "configuration_id", "stage", "source_commit",
            "job_name", "pod_name", "pod_uid", "service_account", "port", "resolution", "address_count", "attempts"],
            record.RootElement.EnumerateObject().Select(value => value.Name));
        Assert.Equal(["ordinal", "address_family", "address_class", "outcome", "elapsed_ms"],
            record.RootElement.GetProperty("attempts")[0].EnumerateObject().Select(value => value.Name));
        Assert.DoesNotContain("10.0.0.4", written[0], StringComparison.Ordinal);
        Assert.DoesNotContain("servicebus", written[0], StringComparison.Ordinal);
    }

    [Fact]
    public async Task Given_OutputThatFails_When_WorkerObserves_Then_TheFailureIsOnlyLogged()
    {
        ProbeV2Options options = Options();
        options.ScenarioId = "A05";
        ProbeV2Worker worker = Worker(options);
        var output = new StringWriter();
        output.Dispose();
        var logs = new StringWriter();
        await worker.ObserveConnectionAsync(Configuration(), output, logs, TestContext.Current.CancellationToken);
        Assert.StartsWith("probe_v2_connection_check_failed:ObjectDisposedException ", logs.ToString(), StringComparison.Ordinal);
        var closed = new StringWriter();
        closed.Dispose();
        await worker.ObserveConnectionAsync(Configuration(), output, closed, TestContext.Current.CancellationToken);
    }

    private static ProbeV2Worker Worker(ProbeV2Options options) => new(options, null!, null!, new StepClock(),
        new(Resolves("10.0.0.4"), (_, _) => Task.CompletedTask, new StepClock()));

    private static ProbeV2Options Options() => ProbeV2OptionsTests.Options();

    private static Func<string, CancellationToken, Task<IPAddress[]>> Resolves(params string[] addresses) =>
        (_, _) => Task.FromResult(addresses.Select(IPAddress.Parse).ToArray());

    private static ResolvedRoleConfiguration Configuration() => new(KafkaClientRole.LoadGenProducer,
        ImmutableDictionary<string, ResolvedSetting>.Empty.Add("bootstrap.servers", new(Bootstrap, null!, null)), []);

    private sealed class StepClock : TimeProvider
    {
        private readonly List<StepTimer> timers = [];
        private long timestamp;
        public override long TimestampFrequency => 1000;
        public override long GetTimestamp() => timestamp;
        public override ITimer CreateTimer(TimerCallback callback, object? state, TimeSpan dueTime, TimeSpan period)
        {
            var timer = new StepTimer(callback, state, dueTime == Timeout.InfiniteTimeSpan ? long.MaxValue : timestamp + (long)dueTime.TotalMilliseconds);
            lock (timers) timers.Add(timer);
            return timer;
        }
        internal void Advance(long milliseconds)
        {
            timestamp += milliseconds;
            StepTimer[] due;
            lock (timers)
            {
                due = [.. timers.Where(timer => timer.Due <= timestamp)];
                timers.RemoveAll(timer => timer.Due <= timestamp);
            }
            foreach (StepTimer timer in due) timer.Fire();
        }
        private sealed class StepTimer(TimerCallback callback, object? state, long due) : ITimer
        {
            internal long Due { get; private set; } = due;
            internal void Fire() => callback(state);
            public bool Change(TimeSpan dueTime, TimeSpan period) { if (dueTime == Timeout.InfiniteTimeSpan) Due = long.MaxValue; return true; }
            public void Dispose() => Due = long.MaxValue;
            public ValueTask DisposeAsync() { Dispose(); return ValueTask.CompletedTask; }
        }
    }
}
