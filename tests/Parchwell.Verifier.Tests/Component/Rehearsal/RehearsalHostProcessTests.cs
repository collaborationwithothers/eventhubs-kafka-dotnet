using System.Globalization;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalHostProcessTests
{
    private const string Namespace = "Parchwell.Verifier.Tests.Component.Rehearsal.";
    private static readonly TimeSpan ProcessBudget = TimeSpan.FromMinutes(3);

    // R1.7: a local runner reads the host's process exit code as the role's result, so the host must end the process with the role's own code.
    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    [InlineData(124)]
    public async Task Given_RoleExitCode_When_HostEnds_Then_ProcessExitCodeEqual(int code)
    {
        RehearsalHostProcess.Result result = await RehearsalHostProcess.RunAsync(Namespace + nameof(RehearsalExitStubHost), new Dictionary<string, string?>
        {
            [RehearsalHostSettings.HostVariable] = "1",
            [RehearsalExitStubHost.ExitCodeVariable] = code.ToString(CultureInfo.InvariantCulture)
        }, ProcessBudget, TestContext.Current.CancellationToken);

        Assert.True(result.ExitCode == code, $"expected {code}, got {result.ExitCode}\n{result.Output}\n{result.Error}");
    }

    // R1.7 for the real verifier host: production returns 1 when its configuration is invalid, and that code must be the process exit code.
    [Fact]
    public async Task Given_InvalidVerifierConfiguration_When_VerifierHostRuns_Then_ProductionExitCodeIsProcessExitCode()
    {
        using var directory = new TemporaryDirectory();
        string ca = Path.Combine(directory.Path, "ca.pem");
        await File.WriteAllTextAsync(ca, "-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n", TestContext.Current.CancellationToken);

        RehearsalHostProcess.Result result = await RehearsalHostProcess.RunAsync(Namespace + nameof(VerifierRehearsalHost), new Dictionary<string, string?>
        {
            [RehearsalHostSettings.HostVariable] = "1",
            [RehearsalHostSettings.BootstrapVariable] = "127.0.0.1:9",
            [RehearsalHostSettings.CaVariable] = ca,
            [RehearsalHostSettings.StoreVariable] = Path.Combine(directory.Path, "store"),
            [RehearsalHostSettings.ArgumentsVariable] = "[]",
            ["Verifier__Mode"] = "start-line"
        }, ProcessBudget, TestContext.Current.CancellationToken);

        Assert.True(result.ExitCode == 1, $"expected 1, got {result.ExitCode}\n{result.Output}\n{result.Error}");
    }

    // The host reads its mode as production does, from Verifier__Mode, and supports only start-line and consumer-verify.
    [Fact]
    public async Task Given_UnsupportedVerifierMode_When_VerifierHostRuns_Then_ExitsWithHostInputCodeBeforeAnyWork()
    {
        using var directory = new TemporaryDirectory();
        string ca = Path.Combine(directory.Path, "ca.pem");
        await File.WriteAllTextAsync(ca, "-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n", TestContext.Current.CancellationToken);

        RehearsalHostProcess.Result result = await RehearsalHostProcess.RunAsync(Namespace + nameof(VerifierRehearsalHost), new Dictionary<string, string?>
        {
            [RehearsalHostSettings.HostVariable] = "1",
            [RehearsalHostSettings.BootstrapVariable] = "127.0.0.1:9",
            [RehearsalHostSettings.CaVariable] = ca,
            [RehearsalHostSettings.StoreVariable] = Path.Combine(directory.Path, "store"),
            [RehearsalHostSettings.ArgumentsVariable] = "[]",
            ["Verifier__Mode"] = "verify"
        }, ProcessBudget, TestContext.Current.CancellationToken);

        Assert.True(result.ExitCode == RehearsalHostRunner.InvalidHostInputs, $"{result.ExitCode}\n{result.Output}\n{result.Error}");
        Assert.False(Directory.Exists(Path.Combine(directory.Path, "store")), "the host wrote to the store");
    }

    // R1.2: without PARCHWELL_REHEARSAL_HOST=1 each host class passes at once and writes nothing, even when every other variable is set.
    [Theory]
    [InlineData(nameof(VerifierRehearsalHost))]
    [InlineData(nameof(RehearsalCertificateHost))]
    public async Task Given_NoRehearsalHostVariable_When_HostClassRuns_Then_PassesAndWritesNothing(string hostClass)
    {
        using var directory = new TemporaryDirectory();
        string output = Path.Combine(directory.Path, "out");

        RehearsalHostProcess.Result result = await RehearsalHostProcess.RunAsync(Namespace + hostClass, new Dictionary<string, string?>
        {
            [RehearsalHostSettings.StoreVariable] = output,
            [RehearsalCertificateHost.DirectoryVariable] = output,
            ["Verifier__Mode"] = "start-line"
        }, ProcessBudget, TestContext.Current.CancellationToken);

        Assert.True(result.ExitCode == 0, $"{result.ExitCode}\n{result.Output}\n{result.Error}");
        Assert.False(Directory.Exists(output), "the host wrote a file or directory");
        Assert.Contains("Total: 1, Errors: 0, Failed: 0, Skipped: 0", result.Output, StringComparison.Ordinal);
    }

    // R1.10: the broker fixture of the local runner needs this exact key and certificate shape (OAuthKafkaFixture), and nothing else in the directory.
    [Fact]
    public async Task Given_CertificateDirectory_When_CertificateHostRuns_Then_PemFilesWritten()
    {
        using var directory = new TemporaryDirectory();
        string output = Path.Combine(directory.Path, "certificates");
        DateTimeOffset before = DateTimeOffset.UtcNow;

        RehearsalHostProcess.Result result = await RehearsalHostProcess.RunAsync(Namespace + nameof(RehearsalCertificateHost), new Dictionary<string, string?>
        {
            [RehearsalHostSettings.HostVariable] = "1",
            [RehearsalCertificateHost.DirectoryVariable] = output
        }, ProcessBudget, TestContext.Current.CancellationToken);

        Assert.True(result.ExitCode == 0, $"{result.ExitCode}\n{result.Output}\n{result.Error}");
        Assert.Equal(["ca.pem", "key.pem"], Directory.GetFiles(output).Select(Path.GetFileName).Order(StringComparer.Ordinal));

        using X509Certificate2 certificate = X509Certificate2.CreateFromPem(await File.ReadAllTextAsync(Path.Combine(output, "ca.pem"), TestContext.Current.CancellationToken));
        Assert.Equal("CN=localhost", certificate.Subject);
        Assert.Equal(certificate.Subject, certificate.Issuer);
        var names = Assert.IsType<X509SubjectAlternativeNameExtension>(Assert.Single(certificate.Extensions, extension => extension.Oid?.Value == "2.5.29.17"));
        Assert.Equal(["localhost"], names.EnumerateDnsNames());
        Assert.Equal(["127.0.0.1"], names.EnumerateIPAddresses().Select(address => address.ToString()));
        var constraints = Assert.IsType<X509BasicConstraintsExtension>(Assert.Single(certificate.Extensions, extension => extension.Oid?.Value == "2.5.29.19"));
        Assert.True(constraints.CertificateAuthority);
        Assert.Equal(TimeSpan.FromHours(12), certificate.NotAfter - certificate.NotBefore);
        Assert.InRange((before - certificate.NotBefore.ToUniversalTime()).TotalSeconds, 50, 120);

        string keyPem = await File.ReadAllTextAsync(Path.Combine(output, "key.pem"), TestContext.Current.CancellationToken);
        PemFields fields = PemEncoding.Find(keyPem);
        Assert.Equal("PRIVATE KEY", keyPem[fields.Label]);
        using var key = RSA.Create();
        key.ImportPkcs8PrivateKey(Convert.FromBase64String(keyPem[fields.Base64Data]), out int read);
        Assert.Equal(Convert.FromBase64String(keyPem[fields.Base64Data]).Length, read);
        Assert.Equal(2048, key.KeySize);
        using RSA? certificateKey = certificate.GetRSAPublicKey();
        Assert.Equal(certificateKey!.ExportRSAPublicKey(), key.ExportRSAPublicKey());
    }

    private sealed class TemporaryDirectory : IDisposable
    {
        internal string Path { get; } = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "rehearsal-host-" + Guid.NewGuid().ToString("N"));

        internal TemporaryDirectory() => Directory.CreateDirectory(Path);

        public void Dispose() => Directory.Delete(Path, true);
    }
}
#pragma warning restore CA1707
