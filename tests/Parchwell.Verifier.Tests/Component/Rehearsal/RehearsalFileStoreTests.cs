using System.Text;
using Parchwell.Verifier.Common.Storage;
using Xunit;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalFileStoreTests : IDisposable
{
    private readonly string root = Path.Combine(Path.GetTempPath(), "rehearsal-store-" + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        if (Directory.Exists(root)) Directory.Delete(root, true);
    }

    // Plan section 5.2: blob N in container K is the file {root}/K/N, so another host's files are read by the same name.
    [Fact]
    public async Task Given_BlobName_When_Created_Then_FileIsAtContainerAndNamePath()
    {
        var store = new RehearsalVerifierArtifactStore(root, "verifier", 1024, 1024);

        await store.CreateAsync("run/C0/r1/start-line.json", Encoding.UTF8.GetBytes("{}"), TestContext.Current.CancellationToken);

        Assert.Equal("{}", await File.ReadAllTextAsync(Path.Combine(root, "verifier", "run", "C0", "r1", "start-line.json"), TestContext.Current.CancellationToken));
        Assert.Equal("{}", Encoding.UTF8.GetString((await store.ReadAsync("run/C0/r1/start-line.json", TestContext.Current.CancellationToken))!));
    }

    // The verifier publishes each artifact once; a second create must fail as an if-none-match upload does, and must keep the first content.
    [Fact]
    public async Task Given_ExistingFile_When_CreatedAgain_Then_FailsAndKeepsFirstContent()
    {
        var store = new RehearsalVerifierArtifactStore(root, "verifier", 1024, 1024);
        await store.CreateAsync("a.json", [1, 2, 3], TestContext.Current.CancellationToken);

        await Assert.ThrowsAsync<IOException>(() => store.CreateAsync("a.json", [9], TestContext.Current.CancellationToken));

        Assert.Equal([1, 2, 3], await store.ReadAsync("a.json", TestContext.Current.CancellationToken));
        Assert.Empty(Directory.GetFiles(Path.Combine(root, ".tmp")));
    }

    // The Blob store returns null for a missing blob; the producer readers treat null as "absent", not as a failure.
    [Fact]
    public async Task Given_MissingFile_When_Read_Then_ReturnsNull()
    {
        var store = new RehearsalVerifierArtifactStore(root, "verifier", 1024, 1024);

        Assert.Null(await store.ReadAsync("none/a.json", TestContext.Current.CancellationToken));
    }

    // The Blob reader refuses an artifact above its ceiling with this exact code, and the verifier judges on the code.
    [Fact]
    public async Task Given_FileAboveCeiling_When_ReadBounded_Then_ThrowsByteLimitCode()
    {
        var store = new RehearsalVerifierArtifactStore(root, "verifier", 4, 1024);
        await store.CreateAsync("big.json", new byte[5], TestContext.Current.CancellationToken);
        await store.CreateAsync("fits.json", new byte[4], TestContext.Current.CancellationToken);

        InvalidDataException failure = await Assert.ThrowsAsync<InvalidDataException>(() => store.ReadAsync("big.json", TestContext.Current.CancellationToken));

        Assert.Equal("verifier_input_byte_limit_exceeded", failure.Message);
        Assert.Equal(4, (await store.ReadAsync("fits.json", TestContext.Current.CancellationToken))!.Length);
    }

    [Fact]
    public async Task Given_ContentAboveOutputCeiling_When_Created_Then_ThrowsOutputLimitCodeAndWritesNothing()
    {
        var store = new RehearsalVerifierArtifactStore(root, "verifier", 1024, 4);

        InvalidDataException failure = await Assert.ThrowsAsync<InvalidDataException>(() => store.CreateAsync("big.json", new byte[5], TestContext.Current.CancellationToken));

        Assert.Equal("verifier_output_byte_limit_exceeded", failure.Message);
        Assert.False(File.Exists(Path.Combine(root, "verifier", "big.json")));
    }

    // Plan section 5.2: a list with prefix X returns every file whose relative name starts with X, in ordinal order.
    [Fact]
    public async Task Given_Files_When_ListedByPrefix_Then_ReturnsOnlyMatchingNamesInOrdinalOrder()
    {
        var store = new RehearsalProducerArtifactStore(root, "ledger", 1024);
        var writer = new RehearsalVerifierArtifactStore(root, "ledger", 1024, 1024);
        foreach (string name in new[] { "run/C0/r1/producer/b/completion.json", "run/C0/r1/producer/a/registration.json", "run/C0/r1/producer-x.json", "run/C0/r2/producer/a/x.json", "run/C0/r1/producer/B/x.json" })
            await writer.CreateAsync(name, [1], TestContext.Current.CancellationToken);

        BlobListing listing = await store.ListAsync("run/C0/r1/producer/", TestContext.Current.CancellationToken);

        Assert.True(listing.IsComplete);
        Assert.Equal(["run/C0/r1/producer/B/x.json", "run/C0/r1/producer/a/registration.json", "run/C0/r1/producer/b/completion.json"], listing.Names);
        BlobListing partial = await store.ListAsync("run/C0/r1/producer", TestContext.Current.CancellationToken);
        Assert.Equal(4, partial.Names.Count);
        Assert.Empty((await store.ListAsync("nothing/", TestContext.Current.CancellationToken)).Names);
    }

    // A listing above the Blob listing's entry bound must be reported incomplete, never truncated silently.
    [Fact]
    public async Task Given_MoreFilesThanListingBound_When_Listed_Then_ReportsIncomplete()
    {
        var store = new RehearsalProducerArtifactStore(root, "ledger", 1024);
        var writer = new RehearsalVerifierArtifactStore(root, "ledger", 1024, 1024);
        for (int index = 0; index <= BoundedBlobListing.MaximumEntries; index++)
            await writer.CreateAsync($"p/{index:D5}", [1], TestContext.Current.CancellationToken);

        BlobListing listing = await store.ListAsync("p/", TestContext.Current.CancellationToken);

        Assert.False(listing.IsComplete);
        Assert.Equal("listing_incomplete", listing.FailureCode);
        Assert.Equal(BoundedBlobListing.MaximumEntries, listing.Names.Count);
    }

    // A name that leaves the container directory would let a verifier input read or write outside the store.
    [Theory]
    [InlineData("../x")]
    [InlineData("a/../x")]
    [InlineData("/x")]
    [InlineData("a//x")]
    [InlineData("a\\x")]
    public async Task Given_NameThatEscapesContainer_When_Read_Then_Rejected(string name)
    {
        var store = new RehearsalVerifierArtifactStore(root, "verifier", 1024, 1024);

        await Assert.ThrowsAsync<ArgumentException>(() => store.ReadAsync(name, TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task Given_FixedLedgerNames_When_ReadThroughSource_Then_ReadsUnderPrefixAndRejectsOtherNames()
    {
        var writer = new RehearsalVerifierArtifactStore(root, "ledger", 1024, 1024);
        await writer.CreateAsync("run/C0/r1/producer/manifest.json", [7], TestContext.Current.CancellationToken);
        var source = new RehearsalLedgerArtifactSource(root, "ledger", "run/C0/r1/producer", 1024);

        Assert.Equal([7], await source.ReadAsync("manifest.json", TestContext.Current.CancellationToken));
        Assert.Null(await source.ReadAsync("index.json", TestContext.Current.CancellationToken));
        await Assert.ThrowsAsync<ArgumentException>(() => source.ReadAsync("other.json", TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task Given_NativeMonitoringObject_When_CreatedTwice_Then_SecondFails()
    {
        var store = new RehearsalNativeMonitoringStore(root, "native-monitoring");
        await store.CreateAsync("run/C0/a.json", new byte[] { 1 }, TestContext.Current.CancellationToken);

        await Assert.ThrowsAsync<IOException>(() => store.CreateAsync("run/C0/a.json", new byte[] { 2 }, TestContext.Current.CancellationToken));

        Assert.Equal([1], await File.ReadAllBytesAsync(Path.Combine(root, "native-monitoring", "run", "C0", "a.json"), TestContext.Current.CancellationToken));
    }
}
#pragma warning restore CA1707
