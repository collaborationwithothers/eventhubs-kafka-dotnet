using System.Collections.Immutable;
using System.Reflection;
using Confluent.Kafka;
using Microsoft.Extensions.Options;
using Parchwell.LoadGen.Run.Contracts;
using Parchwell.LoadGen.Run.Ledger;
using Parchwell.LoadGen.Run.Execution;
using Parchwell.LoadGen.Run.Input;
using Parchwell.LoadGen.Run.Workload;
using Parchwell.Scenarios;
using Xunit;

namespace Parchwell.LoadGen.Tests.Workload;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.

// Protects plan c09-commit-smoke 3A.7 (test M7) and plan c09-run 3A.1 (test M2), and plan h02-run 3B.1 (test W2): a profile with target partitions sends each key to one of them.
[Trait("Category", "Unit")]
public sealed class TargetPartitionTests
{
    private static readonly ImmutableArray<int> Targets = [3, 5, 7];
    private static readonly ImmutableArray<string> EventTypes = ["uploaded", "ocr-started", "ocr-finished", "classified", "indexed"];

    [Fact]
    public async Task Given_the_committed_C09_profile_When_generating_Then_the_messages_split_over_partitions_0_and_16()
    {
        var limits = Options.Create(new ScenarioLoadOptions { MaxDocumentCharacters = 100000, MaxNestingDepth = 32, MaxScalarCharacters = 10000, MaxParserEvents = 10000 });
        LoadedScenario loaded = await new ScenarioLoader(new FileSystemScenarioSource(Root()), limits).LoadAsync("C09", TestContext.Current.CancellationToken);
        var events = WorkloadGenerator.Generate(loaded.Profile, 2000, 1_000_000, TestContext.Current.CancellationToken).ToList();
        Assert.Equal(1320, events.Count);

        var sent = events.Select(planned => (Event: planned, Partition: PartitionTarget.For(loaded.Profile.TargetPartitions!.Value, planned.Key))).ToList();

        Assert.Equal(660, sent.Count(item => item.Partition == 0));
        Assert.Equal(660, sent.Count(item => item.Partition == 16));
        Assert.Equal(454545, sent.First(item => item.Partition == 0).Event.DueMicroseconds);
        Assert.Equal(0, sent.First(item => item.Partition == 16).Event.DueMicroseconds);
        Assert.Equal(29977272, sent.Max(item => item.Event.DueMicroseconds));
        Assert.All(sent.GroupBy(item => item.Event.Key), group => Assert.Single(group.Select(item => item.Partition).Distinct()));
    }

    [Fact]
    public async Task Given_the_committed_H02_profile_When_generating_Then_160_of_the_300_messages_go_to_partition_16()
    {
        var limits = Options.Create(new ScenarioLoadOptions { MaxDocumentCharacters = 100000, MaxNestingDepth = 32, MaxScalarCharacters = 10000, MaxParserEvents = 10000 });
        LoadedScenario loaded = await new ScenarioLoader(new FileSystemScenarioSource(Root()), limits).LoadAsync("H02", TestContext.Current.CancellationToken);
        var sent = WorkloadGenerator.Generate(loaded.Profile, 2000, 1_000_000, TestContext.Current.CancellationToken)
            .Select(planned => (Event: planned, Partition: PartitionTarget.For(loaded.Profile.TargetPartitions!.Value, planned.Key))).ToList();

        Assert.Equal(140, sent.Count(item => item.Partition == 0));
        Assert.Equal(160, sent.Count(item => item.Partition == 16));
        Assert.Equal(0, sent.First(item => item.Partition == 16).Event.DueMicroseconds);
        Assert.Equal(20000000, sent.First(item => item.Partition == 0).Event.DueMicroseconds);
        Assert.Equal(289000000, sent.Where(item => item.Partition == 0).Max(item => item.Event.DueMicroseconds));
        Assert.Equal(299000000, sent.Where(item => item.Partition == 16).Max(item => item.Event.DueMicroseconds));
        Assert.Equal(299000000, sent.Max(item => item.Event.DueMicroseconds));
    }

    // The IEEE CRC-32 check string hashes to 0xCBF43926, so the index is that value modulo the number of targets.
    [Theory]
    [InlineData(new[] { 0, 16 }, 0)]
    [InlineData(new[] { 3, 5, 7, 9, 11 }, 7)]
    public void Given_the_CRC_32_check_string_When_choosing_a_target_Then_the_index_is_the_hash_modulo_the_count(int[] targets, int expected) =>
        Assert.Equal(expected, PartitionTarget.For([.. targets], "123456789"));

    // A retry must go where its first attempt went; a profile without the field leaves the choice to the client's partitioner.
    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task Given_a_timed_out_send_When_the_executor_retries_Then_both_attempts_use_the_declared_target(bool targeted)
    {
        string directory = Path.Combine(Path.GetTempPath(), "loadgen-target-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        try
        {
            await using var ledger = new LocalLedgerStore(new LedgerStoreOptions(Path.Combine(directory, "ledger.jsonl"),
                Path.Combine(directory, "manifest.json"), 8, 4096, 64 * 1024, 64 * 1024, TimeSpan.FromSeconds(2)));
            var native = DispatchProxy.Create<IProducer<byte[], byte[]>, TargetRecorder>();
            var recorder = (TargetRecorder)(object)native;
            var payloads = EventTypes
                .ToImmutableDictionary(name => name, _ => ImmutableArray.Create(new PayloadBucket(4, 1)), StringComparer.Ordinal);
            var profile = new WorkloadProfile(1, "target-fixture", 7, [new TenantWeight("tenant", 1)], 1, payloads,
                [new LoadStage("one", 1, 1)], new SourceLocation("synthetic-test-fixture"),
                TargetPartitions: targeted ? Targets : null);
            var options = new RunExecutionOptions(8, 256, TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(2), TimeSpan.FromSeconds(5),
                4096, 64 * 1024, 64 * 1024, directory, "document-events", [], false,
                ApplicationRetry: ApplicationRetryPolicy.ForScenario("B10"));

            await new RunExecutor(() => native, ledger, TimeProvider.System).ExecuteAsync(profile,
                new RunIdentity("A01", "baseline", "run-1", "instance-1", "instance-1", "loadgen"), options, TestContext.Current.CancellationToken);

            string expected = targeted ? "document-events [[" + PartitionTarget.For(Targets, "tenant-d0") + "]]" : "document-events";
            Assert.Equal(2, recorder.Destinations.Count);
            Assert.All(recorder.Destinations, destination => Assert.Equal(expected, destination));
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    public class TargetRecorder : DispatchProxy
    {
        private readonly List<string> destinations = [];
        public IReadOnlyList<string> Destinations => destinations;

        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
        {
            switch (targetMethod?.Name)
            {
                case "Produce" when args is { Length: 3 }:
                    destinations.Add(args[0]!.ToString()!);
                    ErrorCode code = destinations.Count == 1 ? ErrorCode.Local_MsgTimedOut : ErrorCode.NoError;
                    ((Action<DeliveryReport<byte[], byte[]>>)args[2]!)(
                        new DeliveryReport<byte[], byte[]> { Error = new Error(code), Status = PersistenceStatus.PossiblyPersisted });
                    return null;
                case "Flush": return 0;
                case "Dispose": return null;
                default: throw new NotSupportedException(targetMethod?.Name);
            }
        }
    }

    private static string Root()
    {
        DirectoryInfo? directory = new(AppContext.BaseDirectory);
        while (directory is not null)
        {
            if (File.Exists(Path.Combine(directory.FullName, "scenarios", "C09", "scenario.yaml"))) return directory.FullName;
            directory = directory.Parent;
        }
        throw new DirectoryNotFoundException("repository_root_not_found");
    }
}
