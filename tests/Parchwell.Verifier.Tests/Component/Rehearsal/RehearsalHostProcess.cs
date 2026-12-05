using System.Diagnostics;
using System.Reflection;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>Starts a rehearsal host class of this test assembly as a subprocess, as a local rehearsal runner does.</summary>
internal static class RehearsalHostProcess
{
    internal sealed record Result(int ExitCode, string Output, string Error);

    /// <summary>Runs <c>dotnet &lt;this assembly&gt; -class &lt;hostClass&gt;</c> with the given variables and waits for it to end.</summary>
    internal static async Task<Result> RunAsync(string hostClass, IReadOnlyDictionary<string, string?> environment, TimeSpan timeout, CancellationToken cancellationToken)
    {
        string assembly = Assembly.GetExecutingAssembly().Location;
        var start = new ProcessStartInfo("dotnet") { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
        start.ArgumentList.Add(assembly);
        start.ArgumentList.Add("-class");
        start.ArgumentList.Add(hostClass);
        foreach (string name in start.Environment.Keys.Where(key => key.StartsWith("PARCHWELL_REHEARSAL_", StringComparison.Ordinal)
            || key.StartsWith("Verifier__", StringComparison.Ordinal) || key.StartsWith("Telemetry__", StringComparison.Ordinal)
            || key.StartsWith("NativeMonitoring__", StringComparison.Ordinal)).ToArray())
            start.Environment.Remove(name);
        foreach (var pair in environment) start.Environment[pair.Key] = pair.Value;
        using Process child = Process.Start(start) ?? throw new InvalidOperationException("rehearsal_host_start_failed");
        Task<string> output = child.StandardOutput.ReadToEndAsync(cancellationToken);
        Task<string> error = child.StandardError.ReadToEndAsync(cancellationToken);
        try
        {
            await child.WaitForExitAsync(cancellationToken).WaitAsync(timeout, cancellationToken).ConfigureAwait(false);
        }
        finally
        {
            if (!child.HasExited)
            {
                child.Kill(true);
                child.WaitForExit(10_000);
            }
        }
        return new Result(child.ExitCode, await output.ConfigureAwait(false), await error.ConfigureAwait(false));
    }
}
