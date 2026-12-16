// This file sits under Component/ only so the default mutation-only build drops it (the csproj removes Component/**/*.cs).
// The tests still run in the normal build and in the full-suite mutation build. Why: docs/operations/verifier-mutation.md, section "Issue 602 fast-suite equivalence check".
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Parchwell.Verifier.ProbeGate;
using Parchwell.Verifier.Tests.Support;
using Xunit;

namespace Parchwell.Verifier.Tests.ProbeGate;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed partial class ProbeGateHostTests
{
    [Fact]
    public async Task Given_SynchronousBlockedGateRead_When_WatchdogExpires_Then_ProductionHostExits124()
    {
        using var fixture = new ProbeGateEvidenceBuilder();
        ProcessStartInfo start = TestChildStartInfo();
        start.Environment["PARCHWELL_PROBE_GATE_CHILD"] = fixture.Root;
        using var child = Process.Start(start)!;
        Task<string> stdout = child.StandardOutput.ReadToEndAsync(TestContext.Current.CancellationToken);
        Task<string> stderr = child.StandardError.ReadToEndAsync(TestContext.Current.CancellationToken);
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        limit.CancelAfter(TimeSpan.FromSeconds(20));
        try { await child.WaitForExitAsync(limit.Token); }
        finally { if (!child.HasExited) child.Kill(entireProcessTree: true); }
        string log = await stdout + await stderr;
        Assert.True(child.ExitCode == 124, log);
        Assert.False(File.Exists(Path.Combine(fixture.Root, "blocked-gate.json")));
    }

    private static ProcessStartInfo TestChildStartInfo()
    {
        string executable = Environment.ProcessPath!;
        var start = new ProcessStartInfo(executable) { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
        if (Path.GetFileNameWithoutExtension(executable).Equals("dotnet", StringComparison.OrdinalIgnoreCase)) start.ArgumentList.Add(typeof(ProbeGateWatchdogChildTests).Assembly.Location);
        start.ArgumentList.Add("-class");
        start.ArgumentList.Add(typeof(ProbeGateWatchdogChildTests).FullName!);
        return start;
    }
}

/// <summary>Runs the actual gate handler against a deliberately blocked local stream in isolation.</summary>
public sealed class ProbeGateWatchdogChildTests
{
    [Fact]
    public async Task Given_ChildMarker_When_RunningGate_Then_UsesProductionHandlerAndWatchdog()
    {
        string? root = Environment.GetEnvironmentVariable("PARCHWELL_PROBE_GATE_CHILD");
        if (root is null) return;
        using var fixture = new ProbeGateEvidenceBuilder();
        fixture.Options.GateOutputPath = Path.Combine(root, "blocked-gate.json");
        fixture.Options.ProcessLifetime = TimeSpan.FromSeconds(3);
        fixture.Options.IoTimeout = TimeSpan.FromSeconds(1);
        fixture.Options.CleanupTimeout = TimeSpan.FromMilliseconds(100);
        int exit = await Program.RunAsync(fixture.Arguments(), services =>
        {
            services.RemoveAll<IProbeGateFileStore>();
            services.AddSingleton<IProbeGateFileStore>(new BlockedFiles());
        });
        Environment.Exit(exit);
    }

    private sealed class BlockedFiles : IProbeGateFileStore
    {
        public ValueTask<Stream> OpenReadAsync(string path, CancellationToken cancellationToken) => ValueTask.FromResult<Stream>(new BlockedStream());
        public ValueTask<Stream> CreateNewAsync(string path, CancellationToken cancellationToken) => throw new InvalidOperationException("Must not publish blocked input.");
    }
    private sealed class BlockedStream : MemoryStream
    {
        public override ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken cancellationToken = default)
        {
            Thread.Sleep(Timeout.Infinite);
            return ValueTask.FromResult(0);
        }
    }
}
#pragma warning restore CA1707
