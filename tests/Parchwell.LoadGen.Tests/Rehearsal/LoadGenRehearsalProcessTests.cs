using System.Diagnostics;
using System.Globalization;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class LoadGenRehearsalProcessTests
{
    private const string HostClass = "Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost";
    private const string StubClass = "Parchwell.LoadGen.Tests.Rehearsal.RehearsalExitCodeStubHost";

    // A rehearsal runner sees only the process exit code, so the host must end with the role's code and nothing else.
    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    [InlineData(124)]
    public async Task Given_RoleExitCode_When_HostEnds_Then_ProcessExitCodeEqual(int roleExitCode)
    {
        ChildResult result = await RunChildAsync(StubClass, environment =>
            environment[RehearsalExitCodeStubHost.ExitVariable] = roleExitCode.ToString(CultureInfo.InvariantCulture));

        Assert.Equal(roleExitCode, result.ExitCode);
    }

    // The ordinary test run must start no worker, open no connection and write no file.
    [Fact]
    public async Task Given_HostVariableUnset_When_HostClassRuns_Then_ReturnsAndWritesNothing()
    {
        string store = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-store-" + Guid.NewGuid().ToString("N"));
        try
        {
            ChildResult result = await RunChildAsync(HostClass, environment =>
            {
                environment[RehearsalEnvironment.StoreVariable] = store;
                environment[RehearsalEnvironment.BootstrapVariable] = "127.0.0.1:1";
            });

            Assert.Equal(0, result.ExitCode);
            Assert.False(Directory.Exists(store), result.Output);
        }
        finally
        {
            if (Directory.Exists(store)) Directory.Delete(store, recursive: true);
        }
    }

    // The production entry point returns 1 when the host cannot start; the host must pass that code through.
    [Fact]
    public async Task Given_MissingLoadGenSettings_When_LoadGenHostStarts_Then_ProcessExitsWithProductionCodeOne()
    {
        string store = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-store-" + Guid.NewGuid().ToString("N"));
        string ca = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-ca-" + Guid.NewGuid().ToString("N") + ".pem");
        await File.WriteAllTextAsync(ca, "-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n", TestContext.Current.CancellationToken);
        try
        {
            ChildResult result = await RunChildAsync(HostClass, environment =>
            {
                environment[RehearsalEnvironment.HostVariable] = "1";
                environment[RehearsalEnvironment.StoreVariable] = store;
                environment[RehearsalEnvironment.BootstrapVariable] = "127.0.0.1:1";
                environment[RehearsalEnvironment.CaVariable] = ca;
            });

            Assert.Equal(1, result.ExitCode);
            Assert.Contains("loadgen_startup_or_host_failure", result.Output, StringComparison.Ordinal);
            // The host creates the empty token file that the synthetic workload identity names, and nothing else.
            Assert.Equal(0, new FileInfo(Path.Combine(store, "rehearsal-token-file")).Length);
            Assert.Equal(["rehearsal-token-file"], Directory.EnumerateFileSystemEntries(store).Select(Path.GetFileName));
        }
        finally
        {
            File.Delete(ca);
            if (Directory.Exists(store)) Directory.Delete(store, recursive: true);
        }
    }

    /// <summary>Starts a host class as <c>dotnet &lt;test assembly&gt; -class &lt;class&gt;</c>, as the rehearsal runner does.</summary>
    internal static async Task<ChildResult> RunChildAsync(string hostClass, Action<IDictionary<string, string?>> configure,
        TimeSpan? timeout = null)
    {
        string assembly = Path.Combine(AppContext.BaseDirectory, "Parchwell.LoadGen.Tests.dll");
        Assert.True(File.Exists(assembly), "The load generator test assembly must be present beside the running test.");
        var start = new ProcessStartInfo("dotnet")
        {
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false
        };
        foreach (string key in start.Environment.Keys
            .Where(key => key.StartsWith("PARCHWELL_REHEARSAL_", StringComparison.Ordinal) ||
                key.StartsWith("LoadGen__", StringComparison.OrdinalIgnoreCase) ||
                key.StartsWith("NativeMonitoring__", StringComparison.OrdinalIgnoreCase)).ToArray())
            start.Environment.Remove(key);
        start.ArgumentList.Add(assembly);
        start.ArgumentList.Add("-class");
        start.ArgumentList.Add(hostClass);
        configure(start.Environment);
        using Process process = Process.Start(start) ?? throw new InvalidOperationException("rehearsal_child_failed_to_start");
        Task<string> stdout = process.StandardOutput.ReadToEndAsync();
        Task<string> stderr = process.StandardError.ReadToEndAsync();
        using var deadline = new CancellationTokenSource(timeout ?? TimeSpan.FromSeconds(90));
        try
        {
            await process.WaitForExitAsync(deadline.Token);
        }
        catch (OperationCanceledException)
        {
            process.Kill(entireProcessTree: true);
            await process.WaitForExitAsync(CancellationToken.None);
            throw new TimeoutException("rehearsal_child_process_did_not_stop_in_time");
        }
        return new ChildResult(process.ExitCode, await stdout + await stderr);
    }

    internal sealed record ChildResult(int ExitCode, string Output);
}
#pragma warning restore CA1707
