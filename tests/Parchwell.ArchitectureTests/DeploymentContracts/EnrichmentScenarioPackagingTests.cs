using System.Xml.Linq;
using Xunit;

// The repository requires Given_When_Then test names (docs/engineering/dotnet.md).
#pragma warning disable CA1707

namespace Parchwell.ArchitectureTests.DeploymentContracts;

// Protects the packaging of the scenario files the Enrichment worker reads at /app/scenarios: each consumer scenario has one
// Content item that is copied to the build output and to the publish directory.
public sealed class EnrichmentScenarioPackagingTests
{
    private static string RepositoryRoot => Environment.GetEnvironmentVariable("PARCHWELL_REPOSITORY_ROOT")
        ?? throw new InvalidOperationException("Missing repository root. Run ./scripts/verify-dotnet.sh.");

    [Theory]
    [InlineData("C03")]
    [InlineData("C10")]
    [InlineData("C01")]
    [InlineData("C18")]
    [InlineData("C02")]
    [InlineData("C07")]
    [InlineData("C06")]
    [InlineData("C04")]
    [InlineData("C14")]
    [InlineData("K02")]
    [InlineData("K03")]
    [InlineData("K04")]
    [InlineData("C09")]
    [InlineData("H02")]
    public void Given_EnrichmentProject_When_ContentIsRead_Then_EveryConsumerScenarioIsPublished(string scenario)
    {
        XElement project = XDocument.Load(Path.Combine(RepositoryRoot, "src/Parchwell.Enrichment/Parchwell.Enrichment.csproj")).Root!;
        XElement content = Assert.Single(project.Descendants("Content"), item => (string?)item.Attribute("Include") == $"../../scenarios/{scenario}/scenario.yaml");
        Assert.Equal($"scenarios/{scenario}/scenario.yaml", (string?)content.Attribute("Link"));
        Assert.Equal("PreserveNewest", (string?)content.Attribute("CopyToOutputDirectory"));
        Assert.Equal("PreserveNewest", (string?)content.Attribute("CopyToPublishDirectory"));
    }
}
