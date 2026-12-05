// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R003
// Constitutional basis: C-023, C-051, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>The models the Founder has switched on, as a signed-in customer may see them: no endpoint, no provider.</summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/models")]
public sealed class CustomerModelsController(ILlmModelAdminService models) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> ListAsync(CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        return Ok(await models.ListEnabledAsync(ct));
    }
}
