using System.Buffers;
using System.Globalization;
using System.Text;
using System.Text.Json;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>
/// The producer subject's record of what it did, one JSON object per line, written so that it survives an
/// out-of-memory kill of the producer (docs/adr/ADR-024.md, "Journal").
/// </summary>
/// <remarks>
/// Each writer is one thread with its own sequence. A writer forms a whole record before it takes the journal lock and
/// holds the lock only while it writes and flushes, so records never interleave and a kill loses at most the last
/// record of a writer. The lock is an integer holding the owner's managed thread ID, so taking it allocates nothing.
/// The record kinds and their keys are listed in docs/operations/k03-producer-subject.md.
/// </remarks>
internal sealed class ProducerSubjectJournal : IDisposable
{
    internal const int OutOfMemoryExitCode = 70;
    private const string UtcFormat = "yyyy-MM-ddTHH:mm:ss.fffffffZ";
    // The "O" form of a UTC DateTime is exactly UtcFormat and formats without allocating.
    private const string PlaceholderUtc = "0000-00-00T00:00:00.0000000Z";

    private readonly FileStream file;
    private readonly TimeProvider clock;
    private readonly int maxRecordBytes;
    private readonly long maxJournalBytes;
    private readonly Action<int> exit;
    private readonly Action<string, long>? beforeLock;
    private readonly byte[] outOfMemoryRecord;
    private readonly int outOfMemoryUtcOffset;
    private long writtenBytes;
    private int lockOwner;
    private bool outOfMemoryWritten;

    /// <param name="path">The journal file, which must not exist.</param>
    /// <param name="clock">The source of each record's time.</param>
    /// <param name="maxRecordBytes">The longest record, newline included.</param>
    /// <param name="maxJournalBytes">The longest file.</param>
    /// <param name="exit">Ends the process; production passes <see cref="Environment.Exit"/>.</param>
    /// <param name="beforeLock">Test hook run between forming a record and taking the lock.</param>
    internal ProducerSubjectJournal(string path, TimeProvider clock, int maxRecordBytes, long maxJournalBytes,
        Action<int> exit, Action<string, long>? beforeLock = null)
    {
        this.clock = clock;
        this.maxRecordBytes = maxRecordBytes;
        this.maxJournalBytes = maxJournalBytes;
        this.exit = exit;
        this.beforeLock = beforeLock;
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        // No stream buffer: every write reaches the kernel at once, and none is allocated later.
        file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read, bufferSize: 0);
        // Prepared now because there may be no memory to form it later.
        outOfMemoryRecord = Encoding.UTF8.GetBytes(
            "{\"schema_version\":1,\"kind\":\"managed_out_of_memory\",\"writer\":\"oom\",\"sequence\":1,\"written_utc\":\"" + PlaceholderUtc + "\"}\n");
        outOfMemoryUtcOffset = outOfMemoryRecord.AsSpan().IndexOf(Encoding.UTF8.GetBytes(PlaceholderUtc));
    }

    /// <summary>Creates the writer of one thread. It must not be shared between threads.</summary>
    internal Writer CreateWriter(string name) => new(this, name);

    /// <summary>
    /// Writes the prepared out-of-memory record once and exits with code 70. A thread that already holds the lock
    /// writes nothing, because the record it was writing may be torn (ADR-024, "Journal"). Allocates nothing.
    /// </summary>
    internal void RecordOutOfMemory()
    {
        if (Volatile.Read(ref lockOwner) != Environment.CurrentManagedThreadId)
        {
            Acquire();
            try
            {
                if (!outOfMemoryWritten)
                {
                    outOfMemoryWritten = true;
                    clock.GetUtcNow().UtcDateTime.TryFormat(outOfMemoryRecord.AsSpan(outOfMemoryUtcOffset, PlaceholderUtc.Length), out _, "O", CultureInfo.InvariantCulture);
                    file.Write(outOfMemoryRecord, 0, outOfMemoryRecord.Length);
                    file.Flush();
                }
            }
            finally { Release(); }
        }
        exit(OutOfMemoryExitCode);
    }

    public void Dispose() => file.Dispose();

    private void Acquire()
    {
        int thread = Environment.CurrentManagedThreadId;
        while (Interlocked.CompareExchange(ref lockOwner, thread, 0) != 0) Thread.Yield();
    }

    private void Release() => Volatile.Write(ref lockOwner, 0);

    private void Commit(ReadOnlySpan<byte> line)
    {
        if (line.Length > maxRecordBytes) throw new InvalidDataException("k03_producer_subject_record_too_large");
        Acquire();
        try
        {
            if (writtenBytes + line.Length > maxJournalBytes) throw new InvalidDataException("k03_producer_subject_journal_too_large");
            file.Write(line);
            file.Flush();
            writtenBytes += line.Length;
        }
        finally { Release(); }
    }

    /// <summary>One thread's appender, with its own sequence numbers and formatting buffer.</summary>
    internal sealed class Writer
    {
        private readonly ProducerSubjectJournal journal;
        private readonly string name;
        private readonly ArrayBufferWriter<byte> buffer = new(1024);
        private long sequence;

        internal Writer(ProducerSubjectJournal journal, string name)
        {
            this.journal = journal;
            this.name = name;
        }

        /// <summary>Appends a record of this kind and flushes it before returning.</summary>
        internal void Append(string kind) => Append(kind, 0, static (_, _) => { });

        /// <summary>Appends a record whose own keys <paramref name="keys"/> writes after the common ones.</summary>
        internal void Append<TState>(string kind, TState state, Action<Utf8JsonWriter, TState> keys)
        {
            buffer.ResetWrittenCount();
            using var json = new Utf8JsonWriter(buffer);
            long next = ++sequence;
            json.WriteStartObject();
            json.WriteNumber("schema_version", 1);
            json.WriteString("kind", kind);
            json.WriteString("writer", name);
            json.WriteNumber("sequence", next);
            json.WriteString("written_utc", journal.clock.GetUtcNow().UtcDateTime.ToString(UtcFormat, CultureInfo.InvariantCulture));
            keys(json, state);
            json.WriteEndObject();
            json.Flush();
            buffer.GetSpan(1)[0] = (byte)'\n';
            buffer.Advance(1);
            journal.beforeLock?.Invoke(name, next);
            journal.Commit(buffer.WrittenSpan);
        }
    }
}
