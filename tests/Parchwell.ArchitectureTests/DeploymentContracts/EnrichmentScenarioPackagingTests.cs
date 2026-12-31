using System.Text.Json;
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

    public static TheoryData<string> ConsumerScenarios()
    {
        using JsonDocument registry = JsonDocument.Parse(File.ReadAllText(Path.Combine(RepositoryRoot, "charts/parchwell/scenario-registry.json")));
        TheoryData<string> data = new();
        foreach (JsonProperty scenario in registry.RootElement.GetProperty("scenarios").EnumerateObject())
        {
            if (scenario.Value.GetProperty("consumer").GetBoolean())
            {
                data.Add(scenario.Name);
            }
        }

        Assert.True(data.Count >= 14, $"Expected at least 14 consumer scenarios in scenario-registry.json, found {data.Count}.");
        return data;
    }

    [Theory]
    [MemberData(nameof(ConsumerScenarios))]
    public void Given_EnrichmentProject_When_ContentIsRead_Then_EveryConsumerScenarioIsPublished(string scenario)
    {
        XElement project = XDocument.Load(Path.Combine(RepositoryRoot, "src/Parchwell.Enrichment/Parchwell.Enrichment.csproj")).Root!;
        XElement content = Assert.Single(project.Descendants("Content"), item => (string?)item.Attribute("Include") == $"../../scenarios/{scenario}/scenario.yaml");
        Assert.Equal($"scenarios/{scenario}/scenario.yaml", (string?)content.Attribute("Link"));
        Assert.Equal("PreserveNewest", (string?)content.Attribute("CopyToOutputDirectory"));
        Assert.Equal("PreserveNewest", (string?)content.Attribute("CopyToPublishDirectory"));
    }
}
