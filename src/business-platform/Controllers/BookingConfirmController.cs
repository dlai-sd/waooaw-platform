// Implements: architecture/reference/components/dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md option B (one-tap confirmation from the owner digest) (WC-219 package W1)
// Constitutional basis: C-001, C-023, C-041, C-059, C-062, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>What the owner's tap names: the approved item version the booking came from and the version of the hold she saw. Nothing else is read from the caller.</summary>
public sealed record ConfirmPaidBookingRequest(Guid ItemId, int ItemVersion, int ExpectedVersion);

/// <summary>
/// The owner's one-tap confirmation of a paid booking hold, offered from her digest. The caller is the owner or the named delegate of the
/// relationship, read from the session; the tap is her second act and the service then runs the normal booking confirmation. A payment
/// alone never confirms a booking. Off with the booking executor: while <c>BookingExecutor:Enabled</c> is off every route answers 404.
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[RequestSizeLimit(4096)]
[Route("api/v1/employment/relationships/{relationshipId:guid}/bookings")]
public sealed class BookingConfirmController(
    EmploymentRelationshipService relationships,
    BookingOneTapConfirm confirmation,
    BookingOptions options
) : ControllerBase
{
    [HttpGet("awaiting-confirm")]
    public async Task<IActionResult> AwaitingAsync(Guid relationshipId, CancellationToken ct)
    {
        var (actor, failure) = await ActorAsync(relationshipId, ct);
        if (actor is null)
            return failure!;
        var held = await confirmation.ListAwaitingAsync(actor.TenantId, actor.RelationshipId, ct);
        return Ok(new { items = held });
    }

    [HttpPost("{bookingRef:guid}/confirm")]
    public async Task<IActionResult> ConfirmAsync(
        Guid relationshipId,
        Guid bookingRef,
        [FromBody] ConfirmPaidBookingRequest body,
        CancellationToken ct
    )
    {
        var (actor, failure) = await ActorAsync(relationshipId, ct);
        if (actor is null)
            return failure!;
        if (body.ItemId == Guid.Empty || body.ItemVersion < 1 || body.ExpectedVersion < 1)
            return Problem(400, "BOOKING_REQUEST_INVALID");
        var result = await confirmation.ConfirmAsync(
            actor,
            new BookingTapRequest(bookingRef, body.ItemId, body.ItemVersion, body.ExpectedVersion),
            ct
        );
        if (!result.Confirmed)
            return Problem(StatusOf(result.Code), result.Code ?? "BOOKING_NOT_CONFIRMED");
        return Ok(
            new
            {
                confirmed = true,
                bookingRef = result.BookingRef,
                state = result.BookingState,
                version = result.Version,
                alreadyConfirmed = result.AlreadyConfirmed,
                noticeQueued = result.NoticeQueued,
                approvalEvidenceId = result.ApprovalEvidenceId,
                scopeEvidenceId = result.ScopeEvidenceId,
            }
        );
    }

    private static int StatusOf(string? code) =>
        code switch
        {
            BookingTapCodes.NotFound => 404,
            BookingTapCodes.OwnerActRequired => 403,
            _ => 409,
        };

    private async Task<(ApprovalActor? Actor, IActionResult? Failure)> ActorAsync(
        Guid relationshipId,
        CancellationToken ct
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (!options.Enabled)
            return (null, Problem(404, "BOOKING_DISABLED"));
        if (
            !HttpContext.Items.TryGetValue(TenantIsolationMiddleware.TenantIdItemKey, out var raw)
            || raw is not string text
            || !Guid.TryParse(text, out var tenantId)
            || !CustomerParticipant.TryGetId(HttpContext, out var participantId)
        )
            return (null, Problem(403, "BOOKING_NOT_ACCESSIBLE"));
        var role = await relationships.GetActiveRoleAsync(
            tenantId,
            relationshipId,
            participantId,
            ct
        );
        var relationship = role is null
            ? null
            : await relationships.GetAsync(tenantId, relationshipId, ct);
        if (role is null || relationship is null)
            return (null, Problem(403, "BOOKING_NOT_ACCESSIBLE"));
        var audience = WorkbenchAudiences.FromRole(role.Value);
        if (!WorkbenchAudiences.MayDecide(audience))
            return (null, Problem(403, BookingTapCodes.OwnerActRequired));
        return (
            new ApprovalActor(
                tenantId,
                relationshipId,
                participantId,
                audience,
                relationship.ProfessionalType
            ),
            null
        );
    }

    private ObjectResult Problem(int status, string code)
    {
        var response = StatusCode(
            status,
            new
            {
                type = $"https://waooaw.com/problems/{code.ToLowerInvariant().Replace('_', '-')}",
                title = "The booking could not be confirmed",
                status,
                code,
            }
        );
        response.ContentTypes.Add("application/problem+json");
        return response;
    }
}
