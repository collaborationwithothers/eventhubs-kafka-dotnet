using System.Text;
using Xunit;

namespace Parchwell.LoadGen.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalFileStoreTests : IDisposable
{
    private readonly string _root = Path.Combine(Path.GetTempPath(), "loadgen-rehearsal-store-" + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        if (Directory.Exists(_root)) Directory.Delete(_root, recursive: true);
    }

    // The layout is the contract between hosts: a blob in container K named N is the file <root>/K/N.
    [Fact]
    public async Task Given_NestedBlobName_When_Uploaded_Then_FileIsContainerSlashName()
    {
        var store = new RehearsalFileStore(_root);

        await store.UploadAsync("ledger", "run/C0/r1/producer/pod/completion.json", Encoding.UTF8.GetBytes("{}"), ifNoneMatch: true, TestContext.Current.CancellationToken);

        Assert.Equal("{}", await File.ReadAllTextAsync(Path.Combine(_root, "ledger", "run", "C0", "r1", "producer", "pod", "completion.json"), TestContext.Current.CancellationToken));
        Assert.Empty(Directory.EnumerateFiles(Path.Combine(_root, ".rehearsal-staging")));
    }

    // Create-only objects such as the completion receipt must never be overwritten, as with an if-none-match upload.
    [Fact]
    public async Task Given_ExistingObject_When_UploadedIfNoneMatch_Then_FailsAndKeepsContent()
    {
        var store = new RehearsalFileStore(_root);
        await store.UploadAsync("ledger", "a", Encoding.UTF8.GetBytes("first"), ifNoneMatch: true, TestContext.Current.CancellationToken);

        await Assert.ThrowsAsync<IOException>(() =>
            store.UploadAsync("ledger", "a", Encoding.UTF8.GetBytes("second"), ifNoneMatch: true, TestContext.Current.CancellationToken));

        Assert.Equal("first", await File.ReadAllTextAsync(Path.Combine(_root, "ledger", "a"), TestContext.Current.CancellationToken));
        Assert.Empty(Directory.EnumerateFiles(Path.Combine(_root, ".rehearsal-staging")));
    }

    [Fact]
    public async Task Given_ExistingObject_When_UploadedWithoutCondition_Then_ReplacesContent()
    {
        var store = new RehearsalFileStore(_root);
        await store.UploadAsync("ledger", "a", Encoding.UTF8.GetBytes("first"), ifNoneMatch: false, TestContext.Current.CancellationToken);

        await store.UploadAsync("ledger", "a", Encoding.UTF8.GetBytes("second"), ifNoneMatch: false, TestContext.Current.CancellationToken);

        Assert.Equal("second", await File.ReadAllTextAsync(Path.Combine(_root, "ledger", "a"), TestContext.Current.CancellationToken));
    }

    // The predecessor listing depends on ordinal order and on the prefix matching the whole relative name.
    [Fact]
    public async Task Given_ObjectsInTwoContainers_When_Listed_Then_OrdinalPrefixMatchesOfThatContainerOnly()
    {
        var store = new RehearsalFileStore(_root);
        foreach (string name in new[] { "run/b", "run/a/z", "run/B", "other/a", "runx" })
            await store.UploadAsync("ledger", name, new byte[1], ifNoneMatch: true, TestContext.Current.CancellationToken);
        await store.UploadAsync("native-monitoring", "run/n", new byte[1], ifNoneMatch: true, TestContext.Current.CancellationToken);

        Assert.Equal(["run/B", "run/a/z", "run/b"], store.List("ledger", "run/"));
        Assert.Equal(["run/B", "run/a/z", "run/b", "runx"], store.List("ledger", "run"));
        Assert.Empty(store.List("ledger", "missing/"));
        Assert.Empty(store.List("absent-container", "run/"));
    }

    [Fact]
    public async Task Given_ObjectLongerThanLimit_When_Read_Then_FailsWithoutReturningBytes()
    {
        var store = new RehearsalFileStore(_root);
        await store.UploadAsync("ledger", "a", new byte[10], ifNoneMatch: true, TestContext.Current.CancellationToken);

        Assert.Equal(10, (await store.ReadAsync("ledger", "a", 10, TestContext.Current.CancellationToken)).Length);
        await Assert.ThrowsAsync<InvalidDataException>(() => store.ReadAsync("ledger", "a", 9, TestContext.Current.CancellationToken));
        await Assert.ThrowsAsync<FileNotFoundException>(() => store.ReadAsync("ledger", "missing", 10, TestContext.Current.CancellationToken));
    }

    // A Blob name cannot climb out of its container, so neither may a file name.
    [Theory]
    [InlineData("../escape")]
    [InlineData("a/../../escape")]
    [InlineData("/rooted")]
    [InlineData("a//b")]
    [InlineData("a\\b")]
    public async Task Given_NameLeavingItsContainer_When_Uploaded_Then_Rejected(string name)
    {
        var store = new RehearsalFileStore(_root);

        await Assert.ThrowsAsync<ArgumentException>(() => store.UploadAsync("ledger", name, new byte[1], ifNoneMatch: true, TestContext.Current.CancellationToken));
        await Assert.ThrowsAsync<ArgumentException>(() => store.UploadAsync("../ledger", "a", new byte[1], ifNoneMatch: true, TestContext.Current.CancellationToken));
    }
}
#pragma warning restore CA1707
