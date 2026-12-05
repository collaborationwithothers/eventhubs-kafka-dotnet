using System.Net;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
/// <summary>
/// Writes the rehearsal broker's key and certificate (plan for issue 736, section 5.3) into the directory named by
/// PARCHWELL_REHEARSAL_CERTIFICATE_DIR. A local runner starts it with dotnet, naming this class. In every other test run it
/// returns at once.
/// </summary>
public sealed class RehearsalCertificateHost
{
    internal const string DirectoryVariable = "PARCHWELL_REHEARSAL_CERTIFICATE_DIR";

    // Without PARCHWELL_REHEARSAL_HOST=1 the method must pass without writing a file, so CI never skips it (R1.2).
    [Fact]
    public void Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns()
    {
        if (!RehearsalHostSettings.IsRequested()) return;
        string? directory = Environment.GetEnvironmentVariable(DirectoryVariable);
        if (string.IsNullOrWhiteSpace(directory)) throw new InvalidOperationException("rehearsal_setting_missing:" + DirectoryVariable);
        Write(directory, TimeProvider.System);
    }

    /// <summary>
    /// Writes key.pem (a PKCS#8 RSA 2048 private key) and ca.pem (a self-signed certificate for CN=localhost, with DNS localhost
    /// and IP 127.0.0.1 as subject alternative names, basic constraints CA true, valid from 1 minute before now for 12 hours).
    /// The shape is the one of OAuthKafkaFixture, which tests the same broker settings.
    /// </summary>
    internal static void Write(string directory, TimeProvider clock)
    {
        Directory.CreateDirectory(directory);
        using var key = RSA.Create(2048);
        var request = new CertificateRequest("CN=localhost", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
        var names = new SubjectAlternativeNameBuilder();
        names.AddDnsName("localhost");
        names.AddIpAddress(IPAddress.Loopback);
        request.CertificateExtensions.Add(names.Build());
        request.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
        DateTimeOffset now = clock.GetUtcNow();
        using X509Certificate2 certificate = request.CreateSelfSigned(now.AddMinutes(-1), now.AddMinutes(-1).AddHours(12));
        File.WriteAllText(Path.Combine(directory, "key.pem"), key.ExportPkcs8PrivateKeyPem());
        File.WriteAllText(Path.Combine(directory, "ca.pem"), certificate.ExportCertificatePem());
    }
}
#pragma warning restore CA1707
