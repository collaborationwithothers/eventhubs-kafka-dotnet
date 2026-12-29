#pragma warning disable CA1707 // Repository-required Given/When/Then test names.
using System.Text.Json;
using Xunit;

namespace Parchwell.ArchitectureTests.DeploymentContracts;

public sealed class ChartContractTests
{
    private static string RepositoryRoot =>
        Environment.GetEnvironmentVariable("PARCHWELL_REPOSITORY_ROOT")
        ?? throw new InvalidOperationException("Missing repository root. Run ./scripts/verify-dotnet.sh.");

    [Fact]
    public void Given_ChartSchema_When_Read_Then_OnlyApprovedScenariosAndClosedRuntimeAreAccepted()
    {
        using JsonDocument schema = JsonDocument.Parse(File.ReadAllText(Path.Combine(RepositoryRoot, "charts/parchwell/values.schema.json")));
        JsonElement properties = schema.RootElement.GetProperty("properties");
        Assert.Collection(properties.GetProperty("scenario_id").GetProperty("enum").EnumerateArray(),
            value => Assert.Equal("A01", value.GetString()),
            value => Assert.Equal("B04", value.GetString()),
            value => Assert.Equal("B10", value.GetString()),
            value => Assert.Equal("B01", value.GetString()),
            value => Assert.Equal("B03", value.GetString()),
            value => Assert.Equal("B05", value.GetString()),
            value => Assert.Equal("C08", value.GetString()),
            value => Assert.Equal("C12", value.GetString()),
            value => Assert.Equal("F04", value.GetString()),
            value => Assert.Equal("B08", value.GetString()),
            value => Assert.Equal("E01", value.GetString()),
            value => Assert.Equal("F06", value.GetString()),
            value => Assert.Equal("A02", value.GetString()),
            value => Assert.Equal("A03", value.GetString()),
            value => Assert.Equal("A04", value.GetString()),
            value => Assert.Equal("B06", value.GetString()),
            value => Assert.Equal("B07", value.GetString()),
            value => Assert.Equal("C01", value.GetString()),
            value => Assert.Equal("C02", value.GetString()),
            value => Assert.Equal("C03", value.GetString()),
            value => Assert.Equal("C04", value.GetString()),
            value => Assert.Equal("C06", value.GetString()),
            value => Assert.Equal("C07", value.GetString()),
            value => Assert.Equal("C10", value.GetString()),
            value => Assert.Equal("C14", value.GetString()),
            value => Assert.Equal("C18", value.GetString()),
            value => Assert.Equal("K02", value.GetString()),
            value => Assert.Equal("K03", value.GetString()),
            value => Assert.Equal("K03-producer", value.GetString()),
            value => Assert.Equal("K04", value.GetString()),
            value => Assert.Equal("K03-heap-limit", value.GetString()),
            value => Assert.Equal("C09", value.GetString()),
            value => Assert.Equal("H02", value.GetString()),
            value => Assert.Equal("A05", value.GetString()),
            value => Assert.Equal("A06", value.GetString()),
            value => Assert.Equal("D01", value.GetString()),
            value => Assert.Equal("D03", value.GetString()));
        Assert.False(schema.RootElement.GetProperty("additionalProperties").GetBoolean());
        JsonElement runtime = properties.GetProperty("runtime");
        Assert.False(runtime.GetProperty("additionalProperties").GetBoolean());
        string?[] required = runtime.GetProperty("required").EnumerateArray().Select(property => property.GetString()).ToArray();
        JsonElement runtimeProperties = runtime.GetProperty("properties");
        Assert.DoesNotContain("service_tags", required);
        Assert.False(runtimeProperties.TryGetProperty("service_tags", out _));
        foreach (string endpoint in new[] { "eventhubs_ip", "blob_ip" })
        {
            Assert.Contains(endpoint, required);
            Assert.True(runtimeProperties.TryGetProperty(endpoint, out _));
        }
    }
}
