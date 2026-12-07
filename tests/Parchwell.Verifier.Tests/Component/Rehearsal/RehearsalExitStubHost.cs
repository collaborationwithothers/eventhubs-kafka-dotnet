using System.Globalization;
using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
/// <summary>
/// A host whose role is a stub that ends with a chosen exit code. It runs the same process-ending code as the verifier host, so a
/// test can start it as a subprocess and read the code the process ends with (R1.7). In every other test run it returns at once.
/// </summary>
public sealed class RehearsalExitStubHost
{
    internal const string ExitCodeVariable = "PARCHWELL_REHEARSAL_STUB_EXIT";

    [Fact]
    public async Task Given_RehearsalStub_When_Started_Then_EndsWithStubExitCode()
    {
        string? code = Environment.GetEnvironmentVariable(ExitCodeVariable);
        if (!RehearsalHostSettings.IsRequested() || string.IsNullOrEmpty(code)) return;
        await RehearsalHostRunner.EndWithRoleExitCodeAsync(() => Task.FromResult(int.Parse(code, CultureInfo.InvariantCulture)));
    }
}
#pragma warning restore CA1707
