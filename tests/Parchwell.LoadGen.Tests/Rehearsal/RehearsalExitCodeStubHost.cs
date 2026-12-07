using System.Globalization;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

/// <summary>
/// A rehearsal host whose role is a stub that returns the exit code in <c>PARCHWELL_REHEARSAL_STUB_EXIT</c>.
/// </summary>
/// <remarks>
/// It lets <see cref="LoadGenRehearsalProcessTests"/> start a real host process that ends with an exit code the
/// production load generator would return, such as 124 from its process lifetime watchdog, without a broker. It
/// ends the process through the same <see cref="RehearsalProcess"/> that <see cref="LoadGenRehearsalHost"/> uses.
/// </remarks>
#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class RehearsalExitCodeStubHost
{
    internal const string ExitVariable = "PARCHWELL_REHEARSAL_STUB_EXIT";

    // Without the variable the test returns and passes, so an ordinary test run ends no process.
    [Fact]
    public async Task Given_StubHost_When_Started_Then_EndsProcessWithRoleExitCode()
    {
        string? raw = Environment.GetEnvironmentVariable(ExitVariable);
        if (string.IsNullOrEmpty(raw)) return;
        int code = int.Parse(raw, CultureInfo.InvariantCulture);
        await RehearsalProcess.RunAndExitAsync(() => Task.FromResult(code));
    }
}
#pragma warning restore CA1707
