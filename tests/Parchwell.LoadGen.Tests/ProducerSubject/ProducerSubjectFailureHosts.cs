using System.Globalization;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.LoadGen.ProducerSubject;
using Parchwell.LoadGen.Tests.Rehearsal;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

// Stub hosts for failures that end a process or read its environment, so each runs in its own child process. Each
// returns at once unless its variable is set, so an ordinary test run does nothing.

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
#pragma warning disable CA2201 // The failures under test are exactly these runtime exceptions.
/// <summary>
/// Runs the production producer and has a second thread throw while it runs. It is started by the test assembly's
/// .NET startup hook, before the test runner attaches its own unhandled-exception handler, which would otherwise
/// take the exception first.
/// </summary>
internal static class ProducerSubjectUnhandledExceptionHost
{
    internal const string DirectoryVariable = "PARCHWELL_PRODUCER_UNHANDLED_DIRECTORY";
    internal const string KindVariable = "PARCHWELL_PRODUCER_UNHANDLED_KIND";

    internal static void Run()
    {
        string? directory = Environment.GetEnvironmentVariable(DirectoryVariable);
        if (string.IsNullOrEmpty(directory)) return;
        foreach ((string name, string value) in ProducerSubjectFixture.Environment())
            Environment.SetEnvironmentVariable(name, value);
        RehearsalEnvironment.ApplySyntheticWorkloadIdentity(directory);
        string? kind = Environment.GetEnvironmentVariable(KindVariable);
        bool outOfMemory = kind == "out_of_memory";
        ProducerSubjectHost.RunProducerAsync(services =>
        {
            services.AddSingleton(new ProducerSubjectPaths(directory, directory));
            // Thrown while the client factory is resolved, after the journal is open and before the run starts.
            if (kind == "out_of_memory_before_run")
                services.AddSingleton<ProducerSubjectClientFactory>(_ => throw new OutOfMemoryException());
            else services.AddSingleton<ProducerSubjectClientFactory>((_, _, _) =>
            {
                var thread = new Thread(() => throw (outOfMemory ? new OutOfMemoryException() : new InvalidOperationException("synthetic")));
                thread.Start();
                thread.Join();
                throw new NotSupportedException("the thread's exception ends the process");
            });
        }).GetAwaiter().GetResult();
    }
}

/// <summary>Runs the production publisher with a store that fails.</summary>
public sealed class ProducerSubjectFailingPublisherHost
{
    internal const string DirectoryVariable = "PARCHWELL_PRODUCER_FAILING_PUBLISHER";
    internal const string Marker = "synthetic-tenant-";
    internal const int Messages = 1000;
    internal static readonly string[] Blobs = ["registration.json", "journal.jsonl", "manifest.json", "completion.json"];

    [Fact]
    public async Task Given_StubHost_When_Started_Then_ThePublisherFails()
    {
        string? directory = Environment.GetEnvironmentVariable(DirectoryVariable);
        if (string.IsNullOrEmpty(directory)) return;
        foreach ((string name, string value) in ProducerSubjectFixture.Environment("publisher"))
            Environment.SetEnvironmentVariable(name, value);
        await File.WriteAllTextAsync(Path.Combine(directory, "journal.jsonl"), "{}\n", TestContext.Current.CancellationToken);
        await RehearsalProcess.RunAndExitAsync(async () =>
        {
            foreach (string blob in Blobs)
                Console.Out.WriteLine($"{blob} exit={await PublishAsync(directory, blob, new IOException("synthetic"))}");
            // Library messages of many shapes: none may reach the log.
            var random = new Random(982);
            for (int index = 0; index < Messages; index++)
            {
                string message = string.Create(CultureInfo.InvariantCulture,
                    $"AADSTS{random.Next(10000, 99999)}: {Marker}{random.NextInt64()} {(char)random.Next(32, 126)}{index}");
                Exception failure = (index % 3) switch
                {
                    0 => new IOException(message),
                    1 => new InvalidOperationException(message),
                    _ => new UnauthorizedAccessException(message),
                };
                if (await PublishAsync(directory, "registration.json", failure) != 1) return 2;
            }
            // The worker's own failure names are kept, so an operator can tell them apart.
            return await PublishAsync(directory, "registration.json", new IOException("k03_producer_subject_synthetic")) == 1 ? 0 : 2;
        });
    }

    private static Task<int> PublishAsync(string directory, string failing, Exception failure) =>
        ProducerSubjectHost.RunPublisherAsync(services =>
        {
            services.AddSingleton(new ProducerSubjectPaths(directory, directory));
            services.AddSingleton<IProducerProcessTable>(new EndedProducer());
            services.AddSingleton<IProducerSubjectStore>(new FailingStore(failing, failure));
        });

    private sealed class EndedProducer : IProducerProcessTable
    {
        public int? FindProducer() => 41;
        public ProducerProcessStatus? Read(int pid) => null;
    }

    private sealed class FailingStore(string failing, Exception failure) : IProducerSubjectStore
    {
        public Task CreateAsync(string name, ReadOnlyMemory<byte> content, CancellationToken cancellationToken) =>
            name.EndsWith("/" + failing, StringComparison.Ordinal) ? Task.FromException(failure) : Task.CompletedTask;
    }
}

public sealed class ProducerSubjectFailureTests : IDisposable
{
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();

    public void Dispose() => Directory.Delete(directory, recursive: true);

    // The producer's own subscription in a real process: only an out-of-memory error adds a record and exits with 70.
    [Theory]
    [InlineData("out_of_memory", true)]
    [InlineData("other", false)]
    [InlineData("out_of_memory_before_run", true)]
    public async Task Given_AnUncaughtExceptionOnAThread_When_TheProducerRuns_Then_OnlyOutOfMemoryIsRecorded(string kind, bool recorded)
    {
        LoadGenRehearsalProcessTests.ChildResult result = await LoadGenRehearsalProcessTests.RunChildAsync(
            "Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost", environment =>
            {
                environment["DOTNET_STARTUP_HOOKS"] = Path.Combine(AppContext.BaseDirectory, "Parchwell.LoadGen.Tests.dll");
                environment[ProducerSubjectUnhandledExceptionHost.DirectoryVariable] = directory;
                environment[ProducerSubjectUnhandledExceptionHost.KindVariable] = kind;
            });

        Assert.NotEqual(0, result.ExitCode);
        Assert.True(recorded == (result.ExitCode == 70), result.ExitCode + " " + result.Output);
        string[] expected = kind switch
        {
            "out_of_memory" => ["registration", "managed_out_of_memory"],
            "other" => ["registration"],
            _ => ["managed_out_of_memory"],
        };
        Assert.Equal(expected,
            ProducerSubjectFixture.Records(Path.Combine(directory, "journal.jsonl")).Select(record => record.Text("kind")));
    }

    // Enforced: a failed upload ends with code 1, and the log names the scenario and run but no library message.
    [Fact]
    public async Task Given_AFailingStore_When_ThePublisherRuns_Then_ExitOneAndOnlyTypeAndIdentityAreLogged()
    {
        LoadGenRehearsalProcessTests.ChildResult result = await LoadGenRehearsalProcessTests.RunChildAsync(
            "Parchwell.LoadGen.Tests.ProducerSubject.ProducerSubjectFailingPublisherHost",
            environment => environment[ProducerSubjectFailingPublisherHost.DirectoryVariable] = directory);

        Assert.True(result.ExitCode == 0, result.Output);
        foreach (string blob in ProducerSubjectFailingPublisherHost.Blobs)
            Assert.Contains(blob + " exit=1", result.Output, StringComparison.Ordinal);
        Assert.DoesNotContain(ProducerSubjectFailingPublisherHost.Marker, result.Output, StringComparison.Ordinal);
        string[] lines = [.. result.Output.Split('\n').Where(line => line.StartsWith("k03_producer_subject_publisher_failed:", StringComparison.Ordinal))];
        Assert.Equal(ProducerSubjectFailingPublisherHost.Messages + 5, lines.Length);
        Assert.Contains(lines, line => line.Contains(":IOException:k03_producer_subject_synthetic ", StringComparison.Ordinal));
        Assert.All(lines, line => Assert.EndsWith(" scenario_id=K03-producer run_id=k03p-1-1", line.TrimEnd('\r'), StringComparison.Ordinal));
    }
}
#pragma warning restore CA2201
#pragma warning restore CA1707
