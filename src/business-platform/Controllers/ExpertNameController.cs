// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R001, WC205-R002
// Constitutional basis: C-023, C-026, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record ReplaceExpertNameRequest(string? Name);

/// <summary>
/// The name a customer gives the professional they hired, kept with the hire. Only an active participant of the
/// relationship reads or replaces it. A name that is not allowed is refused and nothing is saved; when none is saved the
/// family name is answered.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/employment/relationships/{relationshipId:guid}/expert-name")]
public sealed class ExpertNameController(
    EmploymentRelationshipService relationships,
    IExpertNameStore store
) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetAsync(Guid relationshipId, CancellationToken ct)
    {
        if (await TenantAsync(relationshipId, ct) is not { } tenantId)
            return NotAccessible();
        return Ok(Reply(await store.GetAsync(tenantId, relationshipId, ct)));
    }

    [HttpPut]
    public async Task<IActionResult> ReplaceAsync(
        Guid relationshipId,
        [FromBody] ReplaceExpertNameRequest request,
        CancellationToken ct
    )
    {
        if (ExpertName.Normalize(request?.Name) is not { } name)
            return Problem(statusCode: 400, title: "Invalid name");
        if (await TenantAsync(relationshipId, ct) is not { } tenantId)
            return NotAccessible();
        await store.SaveAsync(tenantId, relationshipId, name, ct);
        return Ok(Reply(name));
    }

    private static object Reply(string? saved) =>
        new { name = saved ?? ExpertName.DefaultName, isDefault = saved is null };

    private async Task<Guid?> TenantAsync(Guid relationshipId, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        if (
            !HttpContext.Items.TryGetValue(
                TenantIsolationMiddleware.TenantIdItemKey,
                out var tenant
            )
            || tenant is not string tenantText
            || !Guid.TryParse(tenantText, out var tenantId)
        )
            return null;
        return
            CustomerParticipant.TryGetId(HttpContext, out var actorId)
            && await relationships.IsActiveParticipantAsync(tenantId, relationshipId, actorId, ct)
            ? tenantId
            : null;
    }

    private ObjectResult NotAccessible() =>
        StatusCode(404, new { code = "EMPLOYMENT_NOT_ACCESSIBLE" });
}
