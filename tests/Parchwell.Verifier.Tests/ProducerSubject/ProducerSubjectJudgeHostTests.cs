using System.Collections;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Parchwell.Verifier.VerifyRun.ProducerSubject;
using Xunit;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.ProducerSubject;

/// <summary>The program's two arguments and the real service registrations, with the settings a judge Job has. Nothing connects to Azure.</summary>
/// <remarks>It sets environment variables and the console, which the whole process shares, so it runs with no other test.</remarks>
[Collection("VerifierEnvironment")]
public sealed class ProducerSubjectJudgeHostTests
{
    private const string ValidateArgument = "--validate-producer-subject-judge-configuration", RunArgument = "--producer-subject-judge";

    [Fact]
    public async Task Given_ValidSettings_When_Validated_Then_OneLineSaysSo() =>
        Assert.Equal((0, "{\"producer_subject_judge_configuration_valid\":true}" + Environment.NewLine, ""), await RunAsync(ValidateArgument, ProducerSubjectFixture.Environment()));

    [Theory]
    [InlineData(ValidateArgument, 2)]
    [InlineData(RunArgument, 1)]
    public async Task Given_ARefusedSetting_When_Started_Then_OnlyItsNameIsPrinted(string argument, int exitCode)
    {
        Hashtable settings = ProducerSubjectFixture.Environment();
        settings["ProducerSubjectJudge__LedgerContainer"] = "synthetic-secret";
        Assert.Equal((exitCode, "", "producer_subject_judge_options:LedgerContainer" + Environment.NewLine), await RunAsync(argument, settings));
    }

    [Fact]
    public async Task Given_ValidSettings_When_HostIsBuilt_Then_TheHandlerResolves()
    {
        Hashtable settings = ProducerSubjectFixture.Environment();
        settings["ProducerSubjectJudge__ScenarioRoot"] = Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory);
        settings["Telemetry__ConnectionString"] = "InstrumentationKey=11111111-1111-1111-1111-111111111111;IngestionEndpoint=https://telemetry.invalid/";
        await WithSettingsAsync(settings, () =>
        {
            using IHost host = ProducerSubjectJudgeHost.BuildHost();
            Assert.NotNull(host.Services.GetRequiredService<ProducerSubjectJudgeHandler>());
            return Task.CompletedTask;
        });
    }

    [Fact]
    public async Task Given_AFailedReadAndAFailedWrite_When_HostRuns_Then_BothLinesNameTheScenarioAndTheRun()
    {
        string blob = $"{ProducerSubjectFixture.Run}/C1/r2/producer-subject/{ProducerSubjectFixture.PodName(2)}/journal.jsonl";
        string ids = " scenario_id=K03-producer run_id=" + ProducerSubjectFixture.Run;
        var fixture = new ProducerSubjectJudgeHandlerTests.Fixture();
        fixture.Ledger.Faults[blob] = "throws";
        fixture.Store.Failing = "candidate.json";
        (int exitCode, _, string error) = await CaptureAsync(fixture.RunAsync);
        Assert.Equal(1, exitCode);
        Assert.Equal([$"producer_subject_judge_read_failed:RequestFailedException{ids} blob={blob}", "producer_subject_judge_failed:IOException" + ids],
            error.Split(Environment.NewLine, StringSplitOptions.RemoveEmptyEntries));
    }

    private static async Task<(int ExitCode, string Output, string Error)> RunAsync(string argument, Hashtable settings)
    {
        int exitCode = -1;
        return await CaptureAsync(async () =>
        {
            await WithSettingsAsync(settings, async () => exitCode = await Program.Main([argument]));
            return exitCode;
        });
    }

    private static async Task<(int ExitCode, string Output, string Error)> CaptureAsync(Func<Task<int>> action)
    {
        TextWriter previousOutput = Console.Out, previousError = Console.Error;
        using StringWriter output = new(), error = new();
        try
        {
            Console.SetOut(output);
            Console.SetError(error);
            int exitCode = await action();
            return (exitCode, output.ToString(), error.ToString());
        }
        finally { Console.SetOut(previousOutput); Console.SetError(previousError); }
    }

    private static async Task WithSettingsAsync(Hashtable settings, Func<Task> action)
    {
        Dictionary<string, string?> previous = settings.Keys.Cast<string>().ToDictionary(name => name, Environment.GetEnvironmentVariable, StringComparer.Ordinal);
        try
        {
            foreach (DictionaryEntry setting in settings) Environment.SetEnvironmentVariable((string)setting.Key, (string?)setting.Value);
            await action();
        }
        finally { foreach ((string name, string? value) in previous) Environment.SetEnvironmentVariable(name, value); }
    }
}
