using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
/// <summary>
/// Starts the production verifier (modes start-line and consumer-verify) as a local process for a rehearsal. A local runner
/// starts it with dotnet, naming this class (plan for issue 736, section 5.3). In every other test run it returns at once.
/// </summary>
public sealed class VerifierRehearsalHost
{
    // Without PARCHWELL_REHEARSAL_HOST=1 the method must pass without starting a worker, so CI never skips it (R1.2).
    [Fact]
    public async Task Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns()
    {
        if (!RehearsalHostSettings.IsRequested()) return;
        await RehearsalHostRunner.EndWithRoleExitCodeAsync(() => VerifierRehearsalRole.RunAsync(RehearsalHostSettings.Read()));
    }
}
#pragma warning restore CA1707
