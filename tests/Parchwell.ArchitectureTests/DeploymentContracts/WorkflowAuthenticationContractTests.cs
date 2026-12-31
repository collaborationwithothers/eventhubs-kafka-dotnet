#pragma warning disable CA1707 // Repository-required Given_When_Then names.
using Xunit;

namespace Parchwell.ArchitectureTests.DeploymentContracts;

public sealed class WorkflowAuthenticationContractTests
{
    private static string RepositoryRoot =>
        Environment.GetEnvironmentVariable("PARCHWELL_REPOSITORY_ROOT")
        ?? throw new InvalidOperationException("Missing repository root. Run ./scripts/verify-dotnet.sh.");

    private const string LoginStep = """
        - name: Existing environment OIDC login
          uses: azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6
          with:
            client-id: ${{ secrets.AZURE_CLIENT_ID }}
            tenant-id: ${{ secrets.AZURE_TENANT_ID }}
            subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
        """;

    private const string InstallationStep = """
        - name: Enable renewable serialized Azure CLI session
          id: azure_session
          shell: bash
          run: |
            set -euo pipefail
            umask 077
            real_az="$(command -v az)"
            test -x "$real_az"
            session_dir="$(mktemp -d "$RUNNER_TEMP/a01-oidc.XXXXXX")"
            chmod 700 "$session_dir"
            test -x "$GITHUB_WORKSPACE/scripts/azure-cli-session/az"
            printf 'PARCHWELL_REAL_AZ=%s\n' "$real_az" >> "$GITHUB_ENV"
            printf 'PARCHWELL_AZ_SESSION_DIRECTORY=%s\n' "$session_dir" >> "$GITHUB_ENV"
            printf '%s\n' "$GITHUB_WORKSPACE/scripts/azure-cli-session" >> "$GITHUB_PATH"
        """;

    [Fact]
    public void Given_LifecycleSweeper_When_Authenticated_Then_RenewalPrecedesIndependentCleanup()
    {
        string[] lines = ReadJob("sweeper.yml", "sweep");
        string[] steps = ReadSteps(lines);
        string login = Assert.Single(steps, step => step == LoginStep);
        string setup = Assert.Single(steps, step => step == InstallationStep);
        int setupIndex = Array.IndexOf(steps, setup);
        Assert.Equal(Array.IndexOf(steps, login) + 1, setupIndex);
        Assert.Single(lines, line => line == "        id: azure_session");
        Assert.Single(lines, line => line.Contains("PARCHWELL_REAL_AZ", StringComparison.Ordinal));
        Assert.Single(lines, line => line.Contains("PARCHWELL_AZ_SESSION_DIRECTORY", StringComparison.Ordinal));
        Assert.Contains("        id: prepare", lines);
        Assert.Equal("""
            - name: Read dispatch activity and end time
              id: history
              shell: bash
              env:
                GITHUB_TOKEN: ${{ github.token }}
              run: python3 infra/scripts/lifecycle/dispatch-state.py
            """, steps[setupIndex + 1]);
        Assert.Equal("""
            - name: Destroy idle ephemeral infrastructure
              id: destroy
              if: always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.history.outputs.idle == 'true'
              shell: bash
              run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral
            """, steps[setupIndex + 2]);
        Assert.Equal("""
            - name: Stop idle AKS cluster
              id: stop
              if: always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.history.outputs.stop_eligible == 'true'
              shell: bash
              run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster
            """, steps[setupIndex + 3]);
        Assert.DoesNotContain("steps.destroy", steps[setupIndex + 3], StringComparison.Ordinal);
        Assert.Contains("\n  if: always()\n", steps[setupIndex + 4], StringComparison.Ordinal);
    }

    [Fact]
    public void GivenRefreshPathWorkflowFlag_When_Dispatched_Then_DefaultOffTupleGatesEntryAndStop()
    {
        string[] lines = File.ReadAllLines(Path.Combine(RepositoryRoot, ".github/workflows", "scenario.yml"));
        string[] resolve = ReadJob("scenario.yml", "resolve");
        Assert.Contains("      test_handler_refresh_path:", lines);
        Assert.Contains("        description: Test our handler refresh path with a 5000 ms advertised expiry cap (selected authentication controls only)", lines);
        Assert.Contains("      PARCHWELL_TEST_HANDLER_REFRESH_PATH: ${{ inputs.test_handler_refresh_path && 'true' || 'false' }}", resolve);
        Assert.Equal(6, lines.Count(line => line == "      PARCHWELL_TEST_HANDLER_REFRESH_PATH: ${{ inputs.test_handler_refresh_path && 'true' || 'false' }}"));
        Assert.Contains("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.run_batch == 'true'", lines);
        Assert.Contains("    if: always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.result == 'success' && needs.resolve.outputs.run_batch_stop == 'true'", lines);
        Assert.Contains("        if: always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success'", lines);
        Assert.Contains("        if: always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'", lines);
    }

    [Fact]
    public void Given_NativeAuthenticationWorkflowFlag_When_Dispatched_Then_DefaultOffTupleGatesEveryJob()
    {
        string[] lines = File.ReadAllLines(Path.Combine(RepositoryRoot, ".github/workflows", "scenario.yml"));
        string[] resolve = ReadJob("scenario.yml", "resolve");
        Assert.Contains("      test_native_authentication:", lines);
        Assert.Contains("        description: Build three native librdkafka OIDC producers beside the custom-handler control (selected authentication controls only)", lines);
        Assert.Contains("      PARCHWELL_TEST_NATIVE_AUTHENTICATION: ${{ inputs.test_native_authentication && 'true' || 'false' }}", resolve);
        Assert.Equal(6, lines.Count(line => line == "      PARCHWELL_TEST_NATIVE_AUTHENTICATION: ${{ inputs.test_native_authentication && 'true' || 'false' }}"));
        Assert.Equal(5, lines.Count(line => line.StartsWith("    needs: [authorize, resolve", StringComparison.Ordinal)));
        Assert.Contains("    needs: [authorize]", resolve);
        string[] graph = lines.SkipWhile(line => line != "jobs:").Where(line =>
            (line.StartsWith("  ", StringComparison.Ordinal) && !line.StartsWith("   ", StringComparison.Ordinal))
            || line.StartsWith("    needs: ", StringComparison.Ordinal)).ToArray();
        string[] expectedGraph =
        [
            "  qualify:",
            "  authorize:", "    needs: [qualify]",
            "  probe:", "    needs: [authorize, resolve]",
            "  full-C0:", "    needs: [authorize, resolve, probe]",
            "  full-C3:", "    needs: [authorize, resolve, probe, full-C0]",
            "  batch:", "    needs: [authorize, resolve]",
            "  batch-stop:", "    needs: [authorize, resolve, batch]",
            "  resolve:", "    needs: [authorize]",
        ];
        Assert.Equal(expectedGraph, graph);
        string[] authorize = ReadJob("scenario.yml", "authorize");
        Assert.Contains("    needs: [qualify]", authorize);
        const string qualification = "    if: success() && needs.qualify.result == 'success' && needs.qualify.outputs.checked_attempt == github.run_attempt";
        Assert.Contains(qualification, authorize);
        Assert.Single(lines, line => line == qualification);
        string[] conditions = lines.Where(line => line.StartsWith("    if: ", StringComparison.Ordinal) && line != qualification).ToArray();
        Assert.Equal(6, conditions.Length);
        Assert.All(conditions, line => Assert.Contains("needs.authorize.outputs.authorized_attempt == github.run_attempt", line, StringComparison.Ordinal));
        Assert.Equal(5, conditions.Count(line => line.Contains("needs.resolve.outputs.run_", StringComparison.Ordinal)));
    }

    private static string[] ReadJob(string file, string job)
    {
        string[] lines = File.ReadAllLines(Path.Combine(RepositoryRoot, ".github/workflows", file));
        string heading = "  " + job + ":";
        Assert.Single(lines, line => line == heading);
        int start = Array.IndexOf(lines, heading);
        int end = Array.FindIndex(lines, start + 1, line => line.StartsWith("  ", StringComparison.Ordinal) && !line.StartsWith("   ", StringComparison.Ordinal));
        return lines[start..(end < 0 ? lines.Length : end)];
    }

    private static string[] ReadSteps(string[] lines)
    {
        int[] starts = Enumerable.Range(0, lines.Length).Where(index => lines[index].StartsWith("      - name: ", StringComparison.Ordinal)).ToArray();
        return starts.Select((start, index) => string.Join('\n', lines[start..(index + 1 < starts.Length ? starts[index + 1] : lines.Length)]
            .Where(line => !string.IsNullOrWhiteSpace(line) && !line.StartsWith("      #", StringComparison.Ordinal))
            .Select(line => line[6..]))).ToArray();
    }
}
#pragma warning restore CA1707
