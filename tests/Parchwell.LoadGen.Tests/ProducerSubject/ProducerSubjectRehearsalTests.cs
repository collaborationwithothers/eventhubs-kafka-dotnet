using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using Parchwell.LoadGen.Tests.Rehearsal;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerSubjectRehearsalTests : IDisposable
{
    private const string HostClass = "Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost";
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private Dictionary<string, string> Variables(string role)
    {
        var variables = new Dictionary<string, string>
        {
            [RehearsalEnvironment.HostVariable] = "1",
            [RehearsalEnvironment.ArgumentsVariable] = $"[\"--k03-{role}\"]",
            [RehearsalEnvironment.StoreVariable] = Path.Combine(directory, "store"),
            [RehearsalEnvironment.OutputRootVariable] = Path.Combine(directory, "work"),
            [RehearsalEnvironment.CgroupVariable] = Path.Combine(directory, "cgroup"),
        };
        if (role == "producer")
        {
            variables[RehearsalEnvironment.BootstrapVariable] = "127.0.0.1:1";
            variables[RehearsalEnvironment.CaVariable] = Path.Combine(directory, "ca.pem");
        }
        else variables[RehearsalEnvironment.ProducerPidFileVariable] = Path.Combine(directory, "producer.pid");
        return variables;
    }

    private static Task<LoadGenRehearsalProcessTests.ChildResult> RunAsync(IEnumerable<KeyValuePair<string, string>> variables) =>
        LoadGenRehearsalProcessTests.RunChildAsync(HostClass, environment =>
        {
            foreach ((string name, string value) in variables) environment[name] = value;
        });

    // A rehearsal must not fall back to a production path or destination when a variable is forgotten.
    [Theory]
    [InlineData("producer", RehearsalEnvironment.StoreVariable)]
    [InlineData("producer", RehearsalEnvironment.OutputRootVariable)]
    [InlineData("producer", RehearsalEnvironment.CgroupVariable)]
    [InlineData("producer", RehearsalEnvironment.BootstrapVariable)]
    [InlineData("producer", RehearsalEnvironment.CaVariable)]
    [InlineData("publisher", RehearsalEnvironment.StoreVariable)]
    [InlineData("publisher", RehearsalEnvironment.OutputRootVariable)]
    [InlineData("publisher", RehearsalEnvironment.CgroupVariable)]
    [InlineData("publisher", RehearsalEnvironment.ProducerPidFileVariable)]
    public async Task Given_AMissingVariable_When_TheHostStartsTheRole_Then_ItExitsNonZeroNamingIt(string role, string missing)
    {
        await File.WriteAllTextAsync(Path.Combine(directory, "ca.pem"), "unused", TestContext.Current.CancellationToken);
        Dictionary<string, string> variables = Variables(role);
        variables.Remove(missing);

        LoadGenRehearsalProcessTests.ChildResult result = await RunAsync(variables);

        Assert.NotEqual(0, result.ExitCode);
        Assert.Contains("rehearsal_variable_missing:" + missing, result.Output, StringComparison.Ordinal);
    }

    // Both roles run through the production entry points: the producer writes its journal under the rehearsal's
    // output root and the publisher finds it there. With no broker the warm-up fails at its 45 s limit.
    [Fact]
    [Trait("Tier", "Slow")]
    public async Task Given_NoBroker_When_ProducerThenPublisherRun_Then_TheJournalIsPublished()
    {
        using (RSA key = RSA.Create(2048))
        {
            var request = new CertificateRequest("CN=rehearsal", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
            request.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
            using X509Certificate2 certificate = request.CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1));
            await File.WriteAllTextAsync(Path.Combine(directory, "ca.pem"), certificate.ExportCertificatePem(), TestContext.Current.CancellationToken);
        }
        // No such process, so the publisher sees a producer that has already ended.
        await File.WriteAllTextAsync(Path.Combine(directory, "producer.pid"), "999999999", TestContext.Current.CancellationToken);

        LoadGenRehearsalProcessTests.ChildResult producer = await RunAsync(Variables("producer").Concat(ProducerSubjectFixture.Environment("producer", "after_warmup")));
        LoadGenRehearsalProcessTests.ChildResult publisher = await RunAsync(Variables("publisher").Concat(ProducerSubjectFixture.Environment("publisher", "after_warmup")));

        Assert.True(producer.ExitCode == 3, producer.Output);
        // The broker is unreachable, so the client logs. Pod logs are published: no line may be the client's own,
        // and each of ours names the scenario and run.
        Assert.DoesNotContain("[thrd:", producer.Output, StringComparison.Ordinal);
        string[] clientLines = [.. producer.Output.Split('\n')
            .Where(line => line.StartsWith("k03_producer_subject_client_log:", StringComparison.Ordinal))];
        Assert.NotEmpty(clientLines);
        Assert.All(clientLines, line => Assert.EndsWith(" scenario_id=K03-producer run_id=k03p-1-1", line.TrimEnd('\r'), StringComparison.Ordinal));
        Assert.True(publisher.ExitCode == 0, publisher.Output);
        string published = Path.Combine(directory, "store", "ledger", "k03p-1-1", "C0", "r2", "producer-subject");
        string pod = Assert.Single(Directory.GetDirectories(published));
        Assert.True(File.Exists(Path.Combine(pod, "completion.json")));
        using JsonDocument manifest = JsonDocument.Parse(await File.ReadAllTextAsync(Path.Combine(pod, "manifest.json"), TestContext.Current.CancellationToken));
        Assert.Equal("published", manifest.RootElement.Text("journal_status"));
        Assert.Equal("warmup_failed", ProducerSubjectFixture.Records(Path.Combine(pod, "journal.jsonl"))
            .Select(record => record.Text("kind")).Single(kind => kind == "warmup_failed"));
    }
}
#pragma warning restore CA1707
