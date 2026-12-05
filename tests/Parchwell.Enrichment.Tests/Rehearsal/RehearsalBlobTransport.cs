using System.Net;
using System.Text;
using Azure.Core.Pipeline;
using Azure.Storage.Blobs;

namespace Parchwell.Enrichment.Tests.Rehearsal;

/// <summary>
/// Answers the two Blob requests of <c>ConsumerStorageCheck</c> (Put Blob and Delete Blob) from the rehearsal file store,
/// with no network.
/// </summary>
/// <remarks>
/// <c>ConsumerStorageCheck.RunAsync</c> takes the Azure SDK's concrete <c>BlobContainerClient</c> instead of an interface, so the
/// file store cannot stand behind it as it does behind the record store. This handler stands in for the Blob service one layer
/// below the client: the production check builds its requests as usual and the store decides the outcome. The request
/// path is <c>/container/name</c>, as in the SDK's path-style addressing of an account-root endpoint.
/// </remarks>
internal sealed class RehearsalBlobTransport(RehearsalFileStore files) : HttpMessageHandler
{
    internal BlobClientOptions ClientOptions() => new()
    {
        Transport = new HttpClientTransport(new HttpClient(this, disposeHandler: false)),
        Retry = { MaxRetries = 0 }
    };

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        string[] segments = Uri.UnescapeDataString(request.RequestUri!.AbsolutePath).Trim('/').Split('/', 2);
        if (segments.Length != 2) return Reply(HttpStatusCode.BadRequest, "InvalidUri");
        string container = segments[0];
        string name = segments[1];
        if (request.Method == HttpMethod.Put)
        {
            // The check uploads with If-None-Match "*" and must never overwrite.
            bool ifNoneMatch = request.Headers.IfNoneMatch.Any(tag => tag.Tag == "*");
            byte[] content = request.Content is null ? [] : await request.Content.ReadAsByteArrayAsync(cancellationToken).ConfigureAwait(false);
            try
            {
                await files.UploadAsync(container, name, content, ifNoneMatch, cancellationToken).ConfigureAwait(false);
            }
            catch (RehearsalStoreConditionException exception)
            {
                return Reply(HttpStatusCode.Conflict, exception.Code);
            }
            return new HttpResponseMessage(HttpStatusCode.Created);
        }
        if (request.Method == HttpMethod.Delete)
            return files.Delete(container, name) ? new HttpResponseMessage(HttpStatusCode.Accepted) : Reply(HttpStatusCode.NotFound, "BlobNotFound");
        return Reply(HttpStatusCode.MethodNotAllowed, "UnsupportedHttpVerb");
    }

    private static HttpResponseMessage Reply(HttpStatusCode status, string code)
    {
        var response = new HttpResponseMessage(status);
        response.Headers.Add("x-ms-error-code", code);
        response.Content = new StringContent("<Error><Code>" + code + "</Code></Error>", Encoding.UTF8, "application/xml");
        return response;
    }
}
