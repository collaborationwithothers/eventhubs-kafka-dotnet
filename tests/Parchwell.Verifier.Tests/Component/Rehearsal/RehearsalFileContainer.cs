using System.Text;
using Parchwell.Verifier.Common.Storage;

namespace Parchwell.Verifier.Tests.Component.Rehearsal;

/// <summary>
/// One container of the rehearsal file store. A blob named N in container K is the file {root}/K/N, with a slash in N
/// as a directory separator, so a file that one rehearsal host writes is the blob that another host reads
/// (plan for issue 736, section 5.2).
/// </summary>
/// <remarks>
/// The rehearsal reaches no Azure resource, so this stands in for Azure Blob only where the verifier reads or writes
/// evidence. The size and listing limits copy the Blob stores' limits so that the production reader code runs unchanged.
/// </remarks>
internal sealed class RehearsalFileContainer
{
    private const int ListingPageHint = 64;
    private readonly string root;
    private readonly string directory;

    internal RehearsalFileContainer(string storeRoot, string container)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(storeRoot);
        ArgumentException.ThrowIfNullOrWhiteSpace(container);
        if (container.Contains('/', StringComparison.Ordinal) || container.Contains('\\', StringComparison.Ordinal) || container is "." or "..")
            throw new ArgumentException("rehearsal_container_name_invalid", nameof(container));
        root = Path.GetFullPath(storeRoot);
        directory = Path.Combine(root, container);
    }

    /// <summary>Returns the file path of a blob name, rejecting any name that is not a plain relative path.</summary>
    internal string PathOf(string name)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(name);
        if (name.StartsWith('/') || name.Contains('\\', StringComparison.Ordinal) || name.Contains('\0', StringComparison.Ordinal)
            || name.Split('/').Any(segment => segment is "" or "." or ".."))
            throw new ArgumentException("rehearsal_blob_name_invalid", nameof(name));
        return Path.Combine(directory, name.Replace('/', Path.DirectorySeparatorChar));
    }

    /// <summary>Reads a whole file, or returns null when it does not exist, as a Blob read returns null for a missing blob.</summary>
    internal async Task<byte[]?> ReadBoundedAsync(string name, long maximumBytes, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        string path = PathOf(name);
        FileStream stream;
        try { stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 4096, useAsync: true); }
        catch (Exception exception) when (exception is FileNotFoundException or DirectoryNotFoundException) { return null; }
        await using (stream.ConfigureAwait(false))
        {
            if (stream.Length > maximumBytes) throw new InvalidDataException("verifier_input_byte_limit_exceeded");
            using var content = new MemoryStream();
            await stream.CopyToAsync(content, cancellationToken).ConfigureAwait(false);
            if (content.Length > maximumBytes) throw new InvalidDataException("verifier_input_byte_limit_exceeded");
            return content.ToArray();
        }
    }

    /// <summary>Lists every file whose name starts with the prefix, in ordinal order, with the Blob listing's bounds.</summary>
    internal Task<BlobListing> ListAsync(string prefix, CancellationToken cancellationToken)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(prefix);
        cancellationToken.ThrowIfCancellationRequested();
        int slash = prefix.LastIndexOf('/');
        string start = slash < 0 ? directory : Path.Combine(directory, prefix[..slash].Replace('/', Path.DirectorySeparatorChar));
        var all = new List<string>();
        if (Directory.Exists(start))
        {
            foreach (string file in Directory.EnumerateFiles(start, "*", SearchOption.AllDirectories))
            {
                string name = Path.GetRelativePath(directory, file).Replace(Path.DirectorySeparatorChar, '/');
                if (name.StartsWith(prefix, StringComparison.Ordinal)) all.Add(name);
            }
        }
        all.Sort(StringComparer.Ordinal);
        var names = new List<string>();
        long nameBytes = 0;
        int pages = 0;
        foreach (string name in all)
        {
            if (names.Count % ListingPageHint == 0) pages++;
            nameBytes = checked(nameBytes + Encoding.UTF8.GetByteCount(name));
            if (names.Count == BoundedBlobListing.MaximumEntries || nameBytes > BoundedBlobListing.MaximumNameBytes || pages > BoundedBlobListing.MaximumPages)
                return Task.FromResult(new BlobListing(names, pages, false, "listing_incomplete"));
            names.Add(name);
        }
        return Task.FromResult(new BlobListing(names, pages, true));
    }

    /// <summary>
    /// Creates a file whole and fails if it already exists, as an upload with an if-none-match condition fails for an existing blob.
    /// </summary>
    /// <remarks>
    /// The content is written under {root}/.tmp and then moved, so a reader never sees a part-written file, and the move
    /// without overwrite is the atomic existence check.
    /// </remarks>
    internal async Task CreateAsync(string name, Stream content, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(content);
        cancellationToken.ThrowIfCancellationRequested();
        string path = PathOf(name);
        string temporaryDirectory = Path.Combine(root, ".tmp");
        Directory.CreateDirectory(temporaryDirectory);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        string temporary = Path.Combine(temporaryDirectory, Guid.NewGuid().ToString("N"));
        try
        {
            FileStream file = new(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None, 4096, useAsync: true);
            await using (file.ConfigureAwait(false))
                await content.CopyToAsync(file, cancellationToken).ConfigureAwait(false);
            File.Move(temporary, path, overwrite: false);
        }
        finally
        {
            if (File.Exists(temporary)) File.Delete(temporary);
        }
    }

    internal async Task CreateAsync(string name, ReadOnlyMemory<byte> content, CancellationToken cancellationToken)
    {
        using var stream = new MemoryStream(content.ToArray(), writable: false);
        await CreateAsync(name, stream, cancellationToken).ConfigureAwait(false);
    }
}
