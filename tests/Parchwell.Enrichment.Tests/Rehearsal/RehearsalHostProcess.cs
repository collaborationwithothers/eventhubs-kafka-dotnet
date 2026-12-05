using System.Diagnostics;
using System.Text;
using System.Text.Json;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// A running <see cref="EnrichmentRehearsalHost"/> in its own process, started the way the rehearsal runner starts it:
/// <c>dotnet &lt;test assembly&gt; -class &lt;host class&gt;</c> with the host variables in the environment.
/// </summary>
internal sealed class RehearsalHostProcess : IDisposable
{
    private readonly Process process;
    private readonly StringBuilder standardOutput = new();
    private readonly StringBuilder standardError = new();
    private readonly object gate = new();

    private RehearsalHostProcess(Process process) => this.process = process;

    internal bool HasExited => process.HasExited;

    internal int ExitCode => process.ExitCode;

    internal string StandardOutput { get { lock (gate) return standardOutput.ToString(); } }

    internal string StandardError { get { lock (gate) return standardError.ToString(); } }

    /// <summary>Starts the host with the given variables on top of this process's environment, with PARCHWELL_REHEARSAL_HOST=1.</summary>
    internal static RehearsalHostProcess Start(string[] args, IReadOnlyDictionary<string, string> environment)
    {
        string assembly = Path.Combine(AppContext.BaseDirectory, "Parchwell.Enrichment.Tests.dll");
        if (!File.Exists(assembly)) throw new FileNotFoundException("rehearsal_host_assembly_missing", assembly);
        var start = new ProcessStartInfo("dotnet") { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
        start.ArgumentList.Add(assembly);
        // Without it the runner's own output carries colour codes, and a role's line may follow one on the same line.
        start.ArgumentList.Add("-noColor");
        start.ArgumentList.Add("-class");
        start.ArgumentList.Add(typeof(EnrichmentRehearsalHost).FullName!);
        start.Environment[EnrichmentRehearsalHost.HostVariable] = "1";
        start.Environment[EnrichmentRehearsalHost.ArgsVariable] = JsonSerializer.Serialize(args);
        foreach (KeyValuePair<string, string> variable in environment) start.Environment[variable.Key] = variable.Value;
        var process = new Process { StartInfo = start };
        var host = new RehearsalHostProcess(process);
        process.OutputDataReceived += (_, data) => { if (data.Data is not null) lock (host.gate) host.standardOutput.AppendLine(data.Data); };
        process.ErrorDataReceived += (_, data) => { if (data.Data is not null) lock (host.gate) host.standardError.AppendLine(data.Data); };
        if (!process.Start()) throw new InvalidOperationException("rehearsal_host_start_failed");
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        return host;
    }

    /// <summary>Waits for the process to end, ends it (with its children) when the time runs out, and returns whether it ended by itself.</summary>
    internal async Task<bool> WaitForExitAsync(TimeSpan limit, CancellationToken cancellationToken)
    {
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        deadline.CancelAfter(limit);
        try
        {
            await process.WaitForExitAsync(deadline.Token).ConfigureAwait(false);
            // The readers finish after the process ends. This second wait drains them.
            process.WaitForExit();
            return true;
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            Kill();
            return false;
        }
    }

    /// <summary>Ends the process and its children with SIGKILL and waits for them to end.</summary>
    internal void Kill()
    {
        if (!process.HasExited) process.Kill(entireProcessTree: true);
        process.WaitForExit();
    }

    public void Dispose()
    {
        if (!process.HasExited) process.Kill(entireProcessTree: true);
        process.Dispose();
    }
}
