using System.Security.Cryptography;
using System.Text.Json;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>
/// The publisher container's work: wait for the producer's process to end, however it ends, then publish the
/// producer's journal, a manifest of it and, last, a completion receipt (docs/adr/ADR-024.md, "Publisher").
/// </summary>
/// <remarks>It starts no process, sends no signal and uses no Kubernetes API (ADR-020).</remarks>
internal sealed class ProducerSubjectPublisher(ProducerSubjectOptions options, ProducerSubjectPaths paths,
    ProducerSubjectCgroup cgroup, IProducerProcessTable processes, IProducerSubjectStore store, TimeProvider clock,
    Func<TimeSpan, CancellationToken, Task> delay)
{
    private static readonly TimeSpan Poll = TimeSpan.FromMilliseconds(250);
    private static readonly TimeSpan SearchLimit = TimeSpan.FromSeconds(120);

    internal async Task PublishAsync(CancellationToken cancellationToken)
    {
        await UploadAsync("registration.json",
            ProducerSubjectIdentity.Document(options, json => json.WriteString("role", ProducerSubjectOptions.PublisherRole)),
            cancellationToken).ConfigureAwait(false);
        long? oomKillBefore = cgroup.OomKill();
        bool observed = await WaitForProducerAsync(cancellationToken).ConfigureAwait(false);
        long? oomKillAfter = cgroup.OomKill();

        (string status, long? length, byte[]? journal) = ReadJournal();
        if (journal is not null) await UploadAsync("journal.jsonl", journal, cancellationToken).ConfigureAwait(false);
        byte[] manifest = ProducerSubjectIdentity.Document(options, json =>
        {
            json.WriteString("producer_process", observed ? "ended" : "not_observed");
            json.WriteString("journal_status", status);
            Number(json, "journal_bytes", length);
            json.WriteString("journal_sha256", journal is null ? null : Hash(journal));
            Number(json, "oom_kill_before", oomKillBefore);
            Number(json, "oom_kill_after", oomKillAfter);
        });
        await UploadAsync("manifest.json", manifest, cancellationToken).ConfigureAwait(false);
        // Last: the receipt says everything above is in place.
        await UploadAsync("completion.json",
            ProducerSubjectIdentity.Document(options, json => json.WriteString("manifest_sha256", Hash(manifest))),
            cancellationToken).ConfigureAwait(false);
    }

    private async Task<bool> WaitForProducerAsync(CancellationToken cancellationToken)
    {
        long started = clock.GetTimestamp();
        int? pid = processes.FindProducer();
        while (pid is null && clock.GetElapsedTime(started) < SearchLimit)
        {
            await delay(Poll, cancellationToken).ConfigureAwait(false);
            pid = processes.FindProducer();
        }
        if (pid is not { } found) return false;

        // A zombie has ended, and another start time means the ID now names another process.
        ProducerProcessStatus? first = processes.Read(found);
        ProducerProcessStatus? current = first;
        while (current is not null && current.State != 'Z' && current.StartTimeTicks == first!.StartTimeTicks)
        {
            await delay(Poll, cancellationToken).ConfigureAwait(false);
            current = processes.Read(found);
        }
        return true;
    }

    // Enforced check 4: a journal over the limit is named in the manifest and not published.
    private (string Status, long? Length, byte[]? Content) ReadJournal()
    {
        var file = new FileInfo(paths.Journal);
        if (!file.Exists) return ("missing", null, null);
        long length = file.Length;
        return length > options.MaxJournalBytes ? ("too_large", length, null) : ("published", length, File.ReadAllBytes(paths.Journal));
    }

    private Task UploadAsync(string name, byte[] content, CancellationToken cancellationToken) =>
        store.CreateAsync(options.BlobPrefix + name, content, cancellationToken);

    private static string Hash(byte[] content) => Convert.ToHexString(SHA256.HashData(content)).ToLowerInvariant();

    private static void Number(Utf8JsonWriter json, string name, long? value)
    {
        if (value is { } number) json.WriteNumber(name, number);
        else json.WriteNull(name);
    }
}
