using System.Globalization;
using System.Text;
using Azure;
using Azure.Core;
using Azure.Storage.Blobs;
using Azure.Storage.Blobs.Models;
using Confluent.Kafka;
using Parchwell.Kafka.Authentication;

namespace Parchwell.LoadGen.ProducerSubject;

// The parts of the producer subject that reach outside the process, so that tests and the local rehearsal can
// replace them.

/// <summary>Creates one blob in the run's <c>ledger</c> container, failing when it already exists.</summary>
internal interface IProducerSubjectStore
{
    Task CreateAsync(string name, ReadOnlyMemory<byte> content, CancellationToken cancellationToken);
}

internal sealed class BlobProducerSubjectStore(Uri account, string container, TokenCredential credential) : IProducerSubjectStore
{
    private readonly BlobContainerClient client = new BlobServiceClient(account, credential).GetBlobContainerClient(container);

    public async Task CreateAsync(string name, ReadOnlyMemory<byte> content, CancellationToken cancellationToken) =>
        await client.GetBlobClient(name).UploadAsync(BinaryData.FromBytes(content),
            new BlobUploadOptions { Conditions = new BlobRequestConditions { IfNoneMatch = ETag.All } }, cancellationToken).ConfigureAwait(false);
}

/// <summary>The state letter and start time of one process.</summary>
internal sealed record ProducerProcessStatus(char State, long StartTimeTicks);

/// <summary>Finds the producer's process through the pod's shared process namespace.</summary>
internal interface IProducerProcessTable
{
    /// <summary>The producer's process ID, or null while it is not there.</summary>
    int? FindProducer();

    /// <summary>The process's status, or null when there is no such process.</summary>
    ProducerProcessStatus? Read(int pid);
}

/// <summary>Reads <c>/proc</c>. The producer is the process whose first argument is its fixed executable name.</summary>
internal sealed class ProcProducerProcessTable(string executable, string root = "/proc") : IProducerProcessTable
{
    internal const string ProducerExecutable = "/app/Parchwell.LoadGen";

    public int? FindProducer()
    {
        foreach (string directory in Directory.EnumerateDirectories(root))
        {
            if (!int.TryParse(Path.GetFileName(directory), NumberStyles.None, CultureInfo.InvariantCulture, out int pid)) continue;
            string? commandLine = ReadText(Path.Combine(directory, "cmdline"));
            if (commandLine?.Split('\0')[0] == executable) return pid;
        }
        return null;
    }

    public ProducerProcessStatus? Read(int pid)
    {
        string? stat = ReadText(Path.Combine(root, pid.ToString(CultureInfo.InvariantCulture), "stat"));
        // The command name in parentheses may hold spaces, so fields are counted from its closing parenthesis.
        string[] fields = stat is null ? [] : stat[(stat.LastIndexOf(')') + 1)..].Split(' ', StringSplitOptions.RemoveEmptyEntries);
        // proc_pid_stat(5): field 3 is the state and field 22 the start time.
        return fields.Length > 19 && long.TryParse(fields[19], NumberStyles.None, CultureInfo.InvariantCulture, out long start)
            ? new ProducerProcessStatus(fields[0][0], start)
            : null;
    }

    // A process can end between being listed and being read.
    private static string? ReadText(string path)
    {
        try { return Encoding.UTF8.GetString(File.ReadAllBytes(path)); }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException) { return null; }
    }
}

/// <summary>Builds the producer's Kafka client with its callbacks attached.</summary>
internal delegate IProducer<byte[], byte[]> ProducerSubjectClientFactory(ProducerConfig configuration,
    KafkaOAuthBearerSession authentication, ProducerSubjectCallbacks callbacks);

/// <summary>The directories the worker uses. Neither is a setting, so no environment value can move them.</summary>
internal sealed record ProducerSubjectPaths(string OutputRoot, string CgroupRoot)
{
    internal static ProducerSubjectPaths Production { get; } = new("/work/producer-subject", "/sys/fs/cgroup");

    internal string Journal => Path.Combine(OutputRoot, "journal.jsonl");
}
