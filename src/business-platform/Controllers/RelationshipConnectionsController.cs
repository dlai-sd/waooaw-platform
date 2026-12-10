// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H2, §5.1, §9, §10 (GH-R001, GH-R010)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// Professional Runtime reads the connection facts of one relationship here. The call is an ADR-046 signed workload call and no
/// other caller is accepted (403); the signed context names the tenant and relationship, and a relationship that does not belong
/// to that tenant answers 404, the same as an unknown one. The response carries scopes, health and times, never a key. The
/// workload identity library accepts POST only, so the read is a POST with an empty body (the pack names GET).
/// </summary>
[ApiController]
[AllowAnonymous]
public sealed class RelationshipConnectionsController(
    IRelationshipConnectionsGate gate,
    RelationshipConnectionsService service,
    ILogger<RelationshipConnectionsController> logger
) : ControllerBase
{
    public const string RouteTemplate =
        "internal/v1/relationships/{relationshipId:guid}/connections";

    [HttpPost(RouteTemplate)]
    public async Task<IActionResult> ReadAsync(Guid relationshipId, CancellationToken ct)
    {
        Response.Headers.CacheControl = "no-store";
        PlatformWorkloadContext envelope;
        try
        {
            envelope = await gate.RequireAsync(
                HttpContext,
                $"/internal/v1/relationships/{relationshipId:D}/connections",
                ct
            );
        }
        catch (InferenceWorkloadRejectedException)
        {
            return StatusCode(403, new { code = "CONNECTION_AUTHORITY_DENIED" });
        }
        if (
            !Guid.TryParse(envelope.TenantId, out var tenantId)
            || tenantId == Guid.Empty
            || !Guid.TryParse(envelope.RelationshipId, out var signedRelationship)
        )
            return StatusCode(403, new { code = "CONNECTION_AUTHORITY_DENIED" });
        // A relationship other than the one the signed context names is not this caller's to read.
        var response =
            signedRelationship == relationshipId
                ? await service.ReadAsync(tenantId, relationshipId, ct)
                : null;
        if (response is null)
        {
            logger.LogWarning("Connection facts were not found for the signed relationship.");
            return NotFound(new { code = "connection_not_found" });
        }
        return Ok(response);
    }
}
