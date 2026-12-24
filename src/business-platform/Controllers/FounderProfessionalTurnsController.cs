// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md SD-26 (operator turn trace, R059)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.ProfessionalTrace;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder's read of one professional turn: the ten operator answers as identifiers and digests only. A staff identity route with no workload grant; reading
/// needs the signed-in Founder and is scoped to the one tenant and relationship named in the query, which is how row security keeps one customer's turn from another's.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/founder/professional-turns")]
public sealed class FounderProfessionalTurnsController(
    ProfessionalTurnTraceService service,
    ILogger<FounderProfessionalTurnsController> logger
) : ControllerBase
{
    [HttpGet("{turnRef}")]
    public async Task<IActionResult> GetAsync(
        string turnRef,
        [FromQuery] Guid? tenantId,
        [FromQuery] Guid? relationshipId,
        CancellationToken cancellationToken
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "FOUNDER_PROFESSIONAL_TURN") is { } refused)
            return refused;
        if (
            !Guid.TryParse(turnRef, out var turn)
            || tenantId is null
            || tenantId == Guid.Empty
            || relationshipId is null
            || relationshipId == Guid.Empty
        )
            return FounderAdminGate.Problem(
                400,
                "FOUNDER_PROFESSIONAL_TURN_SCOPE_INVALID",
                "Send the turn reference with the tenantId and relationshipId it belongs to."
            );
        var trace = await service.ReadAsync(
            tenantId.Value,
            relationshipId.Value,
            turn,
            cancellationToken
        );
        if (trace is null)
            return FounderAdminGate.Problem(
                404,
                "FOUNDER_PROFESSIONAL_TURN_NOT_FOUND",
                "No stored turn for this reference in this relationship."
            );
        logger.LogInformation(
            "A professional turn trace was read: {Subject} {TurnRef}",
            FounderAdminGate.Subject(User),
            trace.TurnRef
        );
        return Ok(new { schemaVersion = "1.0", trace });
    }
}
