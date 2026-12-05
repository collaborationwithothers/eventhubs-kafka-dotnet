using System.Text;
using Microsoft.Extensions.Options;
using Parchwell.LoadGen.Run.Input;
using Parchwell.LoadGen.Run.Workload;
using Parchwell.Scenarios;
using Xunit;

namespace Parchwell.LoadGen.Tests.Host;

#pragma warning disable CA1707 // Repository test naming convention.

// C04's load schedule (plan c04-redesign, items/651/plan-c04-redesign.md, 3.1, 3.2 and requirement D5): its committed profile keeps the load running until every partition has received a
// document after the last restart of the subject, so the witness can process and commit one before its window ends.
public sealed class C04LoadScheduleTests
{
    private const long LastDocumentDueMicroseconds = 275_000_000L;

    [Fact]
    public async Task Given_the_committed_C04_profile_When_generating_Then_every_partition_has_a_late_document()
    {
        var limits = Options.Create(new ScenarioLoadOptions { MaxDocumentCharacters = 100000, MaxNestingDepth = 32, MaxScalarCharacters = 10000, MaxParserEvents = 10000 });
        LoadedScenario loaded = await new ScenarioLoader(new FileSystemScenarioSource(Root()), limits).LoadAsync("C04", TestContext.Current.CancellationToken);
        Assert.Equal("c04-consumer", loaded.Profile.Id);
        Assert.Equal(1320, WorkloadGenerator.GetPlannedAttemptCount(loaded.Profile));
        var events = WorkloadGenerator.Generate(loaded.Profile, 1320, 1_000_000, TestContext.Current.CancellationToken).ToList();
        Assert.Equal(1320, events.Count);
        Assert.Equal(264, events.Select(planned => planned.Key).Distinct().Count());
        var withPartition = events.Select(planned => (Event: planned, Partition: (int)(Crc32(Encoding.UTF8.GetBytes(planned.Key)) % 32))).ToList();
        // The due time of the first message of each partition's latest document is that document's start.
        var lastStart = withPartition.GroupBy(item => item.Partition)
            .ToDictionary(group => group.Key, group => group.Max(item => item.Event.DueMicroseconds - (item.Event.Sequence * 250_000L)));
        Assert.Equal(32, lastStart.Count);
        Assert.Equal(32, lastStart.Values.Count(due => due >= LastDocumentDueMicroseconds));
        var earliest = lastStart.MinBy(pair => pair.Value);
        Assert.Equal((28, LastDocumentDueMicroseconds), (earliest.Key, earliest.Value));
        Assert.Equal(31, lastStart.Values.Count(due => due >= LastDocumentDueMicroseconds + 1_000_000L));
    }

    // CRC-32 as librdkafka's consistent partitioner uses it (reflected polynomial 0xEDB88320). Written here so the test adds no package.
    private static uint Crc32(byte[] bytes)
    {
        uint crc = 0xFFFFFFFF;
        foreach (byte value in bytes)
        {
            crc ^= value;
            for (int bit = 0; bit < 8; bit++) crc = (crc & 1) != 0 ? (crc >> 1) ^ 0xEDB88320u : crc >> 1;
        }
        return ~crc;
    }

    private static string Root()
    {
        DirectoryInfo? directory = new(AppContext.BaseDirectory);
        while (directory is not null)
        {
            if (File.Exists(Path.Combine(directory.FullName, "scenarios", "C04", "scenario.yaml"))) return directory.FullName;
            directory = directory.Parent;
        }
        throw new DirectoryNotFoundException("repository_root_not_found");
    }
}
