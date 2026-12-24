// Implements: architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md (WC227-R010, R025, R028; Founder review finding R01)
// Constitutional basis: C-059, C-063, C-091

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.ReservationLifecycle;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The Founder's read of one spend reservation's authoritative lifecycle: RESERVE, then SETTLE or RELEASE, with their evidence identifiers and paise. A staff identity
/// route with no workload grant, scoped to the tenant and relationship named in the query; an unknown or cross-tenant id answers the same 404.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/founder/reservations")]
public sealed class FounderReservationLifecycleController(
    ReservationLifecycleService service,
    ILogger<FounderReservationLifecycleController> logger
) : ControllerBase
{
    [HttpGet("{reservationId}/lifecycle")]
    public async Task<IActionResult> GetAsync(
        string reservationId,
        [FromQuery] Guid? tenantId,
        [FromQuery] Guid? relationshipId,
        CancellationToken cancellationToken
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (FounderAdminGate.Refuse(User, false, "FOUNDER_RESERVATION_LIFECYCLE") is { } refused)
            return refused;
        if (
            !Guid.TryParse(reservationId, out var reservation)
            || tenantId is null
            || tenantId == Guid.Empty
            || relationshipId is null
            || relationshipId == Guid.Empty
        )
            return FounderAdminGate.Problem(
                400,
                "FOUNDER_RESERVATION_LIFECYCLE_SCOPE_INVALID",
                "Send the reservation id with the tenantId and relationshipId it belongs to."
            );
        ReservationLifecycleReport? lifecycle;
        try
        {
            lifecycle = await service.ReadAsync(
                tenantId.Value,
                relationshipId.Value,
                reservation,
                cancellationToken
            );
        }
        catch (ReservationLifecycleContradictionException exception)
        {
            logger.LogError(
                "A reservation row contradicts its state: {Reservation} {Reason}",
                reservation,
                exception.Message
            );
            return FounderAdminGate.Problem(
                500,
                "FOUNDER_RESERVATION_LIFECYCLE_CONTRADICTORY",
                "The stored reservation is inconsistent; no lifecycle is projected."
            );
        }
        if (lifecycle is null)
            return FounderAdminGate.Problem(
                404,
                "FOUNDER_RESERVATION_LIFECYCLE_NOT_FOUND",
                "No reservation for this id in this relationship."
            );
        logger.LogInformation(
            "A reservation lifecycle was read: {Subject} {Reservation} {Tenant} {Relationship}",
            FounderAdminGate.Subject(User),
            lifecycle.ReservationId,
            lifecycle.TenantId,
            lifecycle.RelationshipId
        );
        return Ok(lifecycle);
    }
}
