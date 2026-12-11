// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §5 (WC218-R032)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The public address the provider fetches an approved picture from. The route is anonymous because the provider holds no platform
/// identity; the random token in the path is the only authority, it is valid only between container creation and settle, and it is never
/// logged. Anything that is not a live token for an asset whose bytes still match the approved digest is a plain 404.
/// Set <c>Publication:MediaBaseUrl</c> to <c>https://{host}/api/v1/publication/media</c>.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("api/v1/publication/media")]
public sealed class PublicationMediaController(ApprovedAssetDelivery delivery) : ControllerBase
{
    [HttpGet("{token}")]
    [HttpHead("{token}")]
    public async Task<IActionResult> GetAsync(string token, CancellationToken cancellationToken)
    {
        var asset = await delivery.ServeAsync(token, cancellationToken);
        if (asset is null)
            return NotFound();
        Response.Headers.CacheControl = "private, no-store";
        Response.Headers.XContentTypeOptions = "nosniff";
        return File(asset.Content, asset.ContentType);
    }
}
