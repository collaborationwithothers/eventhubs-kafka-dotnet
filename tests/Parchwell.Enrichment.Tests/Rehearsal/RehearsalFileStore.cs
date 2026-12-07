using System.Globalization;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// The rehearsal file store: a directory tree that stands in for Azure Blob storage when a worker runs on one machine.
/// </summary>
/// <remarks>
/// A blob named <c>N</c> in container <c>K</c> is the file <c>root/K/N</c>, and a <c>/</c> in <c>N</c> is a directory
/// separator. Every host of a rehearsal gets the same root, so a file one host writes is what another host reads.
/// The behaviour of each operation follows the Blob service operation it replaces: an upload that must not overwrite fails
/// when the file exists (Blob: If-None-Match "*"), and an append fails unless the file already has the expected length
/// (Blob: the append-position condition). The contract is plan section 5.2 of issue 736.
/// </remarks>
internal sealed class RehearsalFileStore
{
    // Whole-file writes go through this directory first and are moved into place, so a reader sees a file whole or not at all,
    // as a reader of a block blob does. It sits beside the containers, on the same file system, and is never listed.
    private const string TemporaryDirectory = ".rehearsal-tmp";

    private readonly string root;
    private readonly object appendGate = new();

    internal RehearsalFileStore(string root)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(root);
        this.root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(root));
        Directory.CreateDirectory(this.root);
    }

    internal string Root => root;

    /// <summary>Writes the whole file. With <paramref name="ifNoneMatch"/> it fails when the file already exists.</summary>
    internal async Task UploadAsync(string container, string name, ReadOnlyMemory<byte> content, bool ifNoneMatch, CancellationToken cancellationToken)
    {
        string path = PathOf(container, name);
        string temporary = Path.Combine(root, TemporaryDirectory, Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.GetDirectoryName(temporary)!);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        try
        {
            await File.WriteAllBytesAsync(temporary, content.ToArray(), cancellationToken).ConfigureAwait(false);
            // Without the overwrite flag the move fails when the target exists. That is the if-none-match condition.
            if (ifNoneMatch) MoveWithoutOverwrite(temporary, path, container, name);
            else File.Move(temporary, path, overwrite: true);
        }
        finally
        {
            if (File.Exists(temporary)) File.Delete(temporary);
        }
    }

    /// <summary>Creates an empty file for appends. It fails when the file exists, as an append blob create with If-None-Match "*" does.</summary>
    internal Task CreateAppendFileAsync(string container, string name, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        string path = PathOf(container, name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        try
        {
            using var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
        }
        catch (IOException) when (File.Exists(path))
        {
            throw new RehearsalStoreConditionException("BlobAlreadyExists", container, name);
        }
        return Task.CompletedTask;
    }

    /// <summary>Appends the bytes in one write, and only when the file's length equals <paramref name="expectedPosition"/>.</summary>
    /// <remarks>One write keeps a reader from seeing half of a row, as a reader of an append blob sees a block whole or not at all.</remarks>
    internal Task AppendAsync(string container, string name, ReadOnlyMemory<byte> content, long expectedPosition, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        string path = PathOf(container, name);
        lock (appendGate)
        {
            using Microsoft.Win32.SafeHandles.SafeFileHandle handle = File.OpenHandle(path, FileMode.Open, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
            long length = RandomAccess.GetLength(handle);
            if (length != expectedPosition) throw new RehearsalStoreConditionException("AppendPositionConditionNotMet", container, name);
            RandomAccess.Write(handle, content.Span, length);
        }
        return Task.CompletedTask;
    }

    /// <summary>Returns the relative names of the files under the container whose name starts with the prefix, in ordinal order.</summary>
    internal IReadOnlyList<string> List(string container, string prefix)
    {
        string directory = Path.Combine(root, ContainerOf(container));
        if (!Directory.Exists(directory)) return [];
        List<string> names = [];
        foreach (string file in Directory.EnumerateFiles(directory, "*", SearchOption.AllDirectories))
        {
            string relative = Path.GetRelativePath(directory, file).Replace(Path.DirectorySeparatorChar, '/');
            if (relative.StartsWith(prefix, StringComparison.Ordinal)) names.Add(relative);
        }
        names.Sort(StringComparer.Ordinal);
        return names;
    }

    /// <summary>Deletes the file and reports whether it existed.</summary>
    internal bool Delete(string container, string name)
    {
        string path = PathOf(container, name);
        if (!File.Exists(path)) return false;
        File.Delete(path);
        return true;
    }

    internal bool Exists(string container, string name) => File.Exists(PathOf(container, name));

    /// <summary>Reads the whole file. It shares the file with a writer that is appending to it.</summary>
    internal byte[] ReadAll(string container, string name)
    {
        using var stream = new FileStream(PathOf(container, name), FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
        using var content = new MemoryStream();
        stream.CopyTo(content);
        return content.ToArray();
    }

    private static string ContainerOf(string container)
    {
        if (string.IsNullOrEmpty(container) || container.Contains('/', StringComparison.Ordinal) || container.StartsWith('.'))
            throw new ArgumentException("rehearsal_store_container_invalid", nameof(container));
        return container;
    }

    private string PathOf(string container, string name)
    {
        string[] segments = name.Split('/');
        // A name that climbs out of the container would let a host write outside the store.
        if (name.Length == 0 || segments.Any(segment => segment is "" or "." or ".." || segment.Contains('\\', StringComparison.Ordinal)))
            throw new ArgumentException("rehearsal_store_name_invalid", nameof(name));
        return Path.Combine([root, ContainerOf(container), .. segments]);
    }

    private static void MoveWithoutOverwrite(string temporary, string path, string container, string name)
    {
        try { File.Move(temporary, path, overwrite: false); }
        catch (IOException) when (File.Exists(path)) { throw new RehearsalStoreConditionException("BlobAlreadyExists", container, name); }
    }
}

/// <summary>A store condition failed: the blob exists, or the append position differs from the file's length.</summary>
/// <remarks>The codes are those of the Blob service error each condition mirrors.</remarks>
internal sealed class RehearsalStoreConditionException(string code, string container, string name)
    : InvalidOperationException(string.Create(CultureInfo.InvariantCulture, $"{code} container={container} name={name}"))
{
    internal string Code { get; } = code;
}
