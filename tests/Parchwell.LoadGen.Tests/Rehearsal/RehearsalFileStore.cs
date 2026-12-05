namespace Parchwell.LoadGen.Tests.Rehearsal;

/// <summary>
/// Holds the objects a rehearsal host writes in a directory tree instead of Azure Blob Storage.
/// </summary>
/// <remarks>
/// Layout (issue 736 plan, section 5.2): the blob named <c>N</c> in container <c>K</c> is the file
/// <c>&lt;root&gt;/K/N</c>, with <c>/</c> in <c>N</c> as a directory separator, so a file one host writes is the
/// file another reads. The load generator uses block-blob uploads, a prefix listing and whole-object reads, and no
/// append blobs, so this store has no append operation.
/// </remarks>
internal sealed class RehearsalFileStore
{
    private const string StagingDirectory = ".rehearsal-staging";
    private readonly string _root;

    internal RehearsalFileStore(string root)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(root);
        _root = Path.GetFullPath(root);
    }

    internal string Root => _root;

    /// <summary>
    /// Writes the whole object. With <paramref name="ifNoneMatch"/> the upload fails when the object exists, as a
    /// Blob upload with an if-none-match condition does; otherwise it replaces the object.
    /// </summary>
    internal async Task UploadAsync(string container, string name, ReadOnlyMemory<byte> content, bool ifNoneMatch,
        CancellationToken cancellationToken)
    {
        string target = PathOf(container, name);
        Directory.CreateDirectory(Path.GetDirectoryName(target)!);
        string staging = Path.Combine(_root, StagingDirectory);
        Directory.CreateDirectory(staging);
        // The object appears only when it is complete, as a committed block blob does, because another host may
        // read it while this one is still writing.
        string staged = Path.Combine(staging, Guid.NewGuid().ToString("N"));
        try
        {
            await File.WriteAllBytesAsync(staged, content.ToArray(), cancellationToken).ConfigureAwait(false);
            // With overwrite false, File.Move throws IOException when the target exists.
            File.Move(staged, target, overwrite: !ifNoneMatch);
        }
        finally
        {
            if (File.Exists(staged)) File.Delete(staged);
        }
    }

    /// <summary>Returns every object name under the container that starts with the prefix, in ordinal order.</summary>
    internal IReadOnlyList<string> List(string container, string prefix)
    {
        ArgumentNullException.ThrowIfNull(prefix);
        string directory = ContainerPath(container);
        if (!Directory.Exists(directory)) return [];
        return [.. Directory.EnumerateFiles(directory, "*", SearchOption.AllDirectories)
            .Select(path => Path.GetRelativePath(directory, path).Replace(Path.DirectorySeparatorChar, '/'))
            .Where(name => name.StartsWith(prefix, StringComparison.Ordinal))
            .Order(StringComparer.Ordinal)];
    }

    /// <summary>Reads one whole object, failing when it is missing or longer than the limit.</summary>
    internal async Task<byte[]> ReadAsync(string container, string name, long maximumBytes, CancellationToken cancellationToken)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maximumBytes);
        string path = PathOf(container, name);
        long length = new FileInfo(path).Length;
        if (length > maximumBytes) throw new InvalidDataException("rehearsal_store_object_exceeds_byte_limit");
        return await File.ReadAllBytesAsync(path, cancellationToken).ConfigureAwait(false);
    }

    private string ContainerPath(string container)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(container);
        if (container is "." or ".." || container.Contains('/', StringComparison.Ordinal) || container.Contains('\\', StringComparison.Ordinal))
            throw new ArgumentException("rehearsal_store_container_invalid", nameof(container));
        return Path.Combine(_root, container);
    }

    // A name that climbs out of its container would write outside the store root, which no Blob name can do.
    private string PathOf(string container, string name)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(name);
        string[] segments = name.Split('/');
        if (segments.Any(segment => segment.Length == 0 || segment is "." or ".." || segment.Contains('\\', StringComparison.Ordinal)))
            throw new ArgumentException("rehearsal_store_name_invalid", nameof(name));
        return Path.Combine(ContainerPath(container), Path.Combine(segments));
    }
}
