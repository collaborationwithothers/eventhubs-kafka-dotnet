namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>Runs a role and ends the process with the role's exit code, so a local runner reads the same code as Kubernetes would.</summary>
internal static class RehearsalHostRunner
{
    /// <summary>The exit code of a rehearsal host that could not start its role because its own inputs are wrong.</summary>
    internal const int InvalidHostInputs = 2;

    /// <summary>Runs the role, flushes the console and ends the process with the role's code. Does not return.</summary>
    internal static async Task EndWithRoleExitCodeAsync(Func<Task<int>> role)
    {
        ArgumentNullException.ThrowIfNull(role);
        int code;
        try
        {
            code = await role().ConfigureAwait(false);
        }
        catch (InvalidOperationException exception) when (exception.Message.StartsWith("rehearsal_", StringComparison.Ordinal))
        {
            await Console.Error.WriteLineAsync(exception.Message).ConfigureAwait(false);
            code = InvalidHostInputs;
        }
        await Console.Out.FlushAsync().ConfigureAwait(false);
        await Console.Error.FlushAsync().ConfigureAwait(false);
        Environment.Exit(code);
    }
}
