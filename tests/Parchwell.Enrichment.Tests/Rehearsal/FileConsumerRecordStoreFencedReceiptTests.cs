using System.Text;
using Xunit;

namespace Parchwell.Enrichment.Tests.Rehearsal;

#pragma warning disable CA1707 // Repository test naming convention.
// Protects the rehearsal store's fenced receipt: one create-only blob, written as completion.json is.
public sealed class FileConsumerRecordStoreFencedReceiptTests : IDisposable
{
    private readonly string root = Path.Combine(Path.GetTempPath(), "rehearsal-fenced-" + Guid.NewGuid().ToString("N"));

    public void Dispose() => Directory.Delete(root, recursive: true);

    [Fact]
    public async Task Given_a_fenced_receipt_When_written_twice_Then_the_first_is_kept_and_the_second_fails()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        var files = new RehearsalFileStore(root);
        var store = new FileConsumerRecordStore(files, "run1/C1/r2/consumer/pod/");
        byte[] first = Encoding.UTF8.GetBytes("{\"kind\":\"consumer_fenced_receipt\"}");
        await store.WriteFencedReceiptAsync(first, cancel);
        Assert.Equal(first, files.ReadAll(FileConsumerRecordStore.Container, "run1/C1/r2/consumer/pod/fenced-receipt.json"));
        await Assert.ThrowsAsync<RehearsalStoreConditionException>(() => store.WriteFencedReceiptAsync("{}"u8.ToArray(), cancel));
        Assert.Equal(first, files.ReadAll(FileConsumerRecordStore.Container, "run1/C1/r2/consumer/pod/fenced-receipt.json"));
        Assert.Empty(files.List(FileConsumerRecordStore.Container, "run1/C1/r2/consumer/pod/completion.json"));
    }
}
