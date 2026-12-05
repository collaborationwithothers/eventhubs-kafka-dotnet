using System.Text;
using Xunit;

namespace Parchwell.Enrichment.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
public sealed class RehearsalFileStoreTests : IDisposable
{
    private const string Container = "consumer-record";
    private readonly string root = Path.Combine(Path.GetTempPath(), "rehearsal-store-" + Guid.NewGuid().ToString("N"));
    private readonly RehearsalFileStore files;

    public RehearsalFileStoreTests() => files = new RehearsalFileStore(root);

    public void Dispose() => Directory.Delete(root, recursive: true);

    // The record store relies on the append position to turn a duplicate or lost append into a failed run (BlobConsumerRecordStore.cs),
    // so the file store must refuse an append at any position but the file's length, on both sides of it.
    [Fact]
    public async Task Given_AppendAtWrongPosition_When_Appended_Then_ConditionFails()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        await files.CreateAppendFileAsync(Container, "run/record/000000.jsonl", cancel);
        await files.AppendAsync(Container, "run/record/000000.jsonl", Encoding.ASCII.GetBytes("0123456789"), 0, cancel);

        RehearsalStoreConditionException below = await Assert.ThrowsAsync<RehearsalStoreConditionException>(() =>
            files.AppendAsync(Container, "run/record/000000.jsonl", "x"u8.ToArray(), 9, cancel));
        RehearsalStoreConditionException above = await Assert.ThrowsAsync<RehearsalStoreConditionException>(() =>
            files.AppendAsync(Container, "run/record/000000.jsonl", "x"u8.ToArray(), 11, cancel));
        Assert.Equal("AppendPositionConditionNotMet", below.Code);
        Assert.Equal("AppendPositionConditionNotMet", above.Code);
        Assert.Equal("0123456789", Encoding.ASCII.GetString(files.ReadAll(Container, "run/record/000000.jsonl")));

        await files.AppendAsync(Container, "run/record/000000.jsonl", "x"u8.ToArray(), 10, cancel);
        Assert.Equal("0123456789x", Encoding.ASCII.GetString(files.ReadAll(Container, "run/record/000000.jsonl")));
    }

    // A second registration or completion of the same member must fail as a blob upload with If-None-Match does, and leave the first file whole.
    [Fact]
    public async Task Given_ExistingFile_When_UploadedWithIfNoneMatch_Then_ConditionFailsAndFileIsUnchanged()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        await files.UploadAsync(Container, "run/registration.json", "first"u8.ToArray(), ifNoneMatch: true, cancel);
        RehearsalStoreConditionException failure = await Assert.ThrowsAsync<RehearsalStoreConditionException>(() =>
            files.UploadAsync(Container, "run/registration.json", "second"u8.ToArray(), ifNoneMatch: true, cancel));
        Assert.Equal("BlobAlreadyExists", failure.Code);
        Assert.Equal("first", Encoding.ASCII.GetString(files.ReadAll(Container, "run/registration.json")));
        Assert.Equal(["run/registration.json"], files.List(Container, ""));
    }

    // The record files are found by prefix and read in name order, so the list must be ordinal and must not show the store's own temporary files.
    [Fact]
    public async Task Given_FilesUnderPrefixes_When_Listed_Then_OnlyPrefixedNamesInOrdinalOrder()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        foreach (string name in new[] { "b/2", "a/10", "a/1", "ab", "a/2" })
            await files.UploadAsync(Container, name, new byte[] { 1 }, ifNoneMatch: true, cancel);
        Assert.Equal(["a/1", "a/10", "a/2"], files.List(Container, "a/"));
        Assert.Equal(["a/1", "a/10", "a/2", "ab", "b/2"], files.List(Container, ""));
        Assert.Empty(files.List("other-container", ""));
    }

    // A blob name that climbs out of its container would let a host write outside the store, so the store refuses it.
    [Theory]
    [InlineData("../escape")]
    [InlineData("a/../../escape")]
    [InlineData("/rooted")]
    [InlineData("a//b")]
    public async Task Given_NameOutsideContainer_When_Uploaded_Then_Rejected(string name)
    {
        await Assert.ThrowsAsync<ArgumentException>(() =>
            files.UploadAsync(Container, name, new byte[] { 1 }, ifNoneMatch: true, TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task Given_ExistingFile_When_Deleted_Then_ItIsGoneAndASecondDeleteReportsNone()
    {
        await files.UploadAsync(Container, "run/probe", new byte[] { 1 }, ifNoneMatch: true, TestContext.Current.CancellationToken);
        Assert.True(files.Delete(Container, "run/probe"));
        Assert.False(files.Delete(Container, "run/probe"));
        Assert.Empty(files.List(Container, ""));
    }
}
#pragma warning restore CA1707
