// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderViewAs;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record StartViewAsRequest(Guid RegistrationId);

/// <summary>
/// Starts and ends "View as customer" for the Founder (WC222-R002). Only the Founder named by PlatformAccess:Founders may call it, and only
/// with the Founder switch <c>founder_view_as_enabled</c> on. A start answers a signed ticket that ends after 15 minutes and names this
/// Founder; the web sends it with each customer page request, and the customer routes serve it read only (see <see cref="FounderViewAsGate"/>).
/// The customer is not told and sees nothing. Every start and end is audited with the Founder and the viewed registration.
/// </summary>
[ApiController]
[Authorize]
[StaffIdentityRoute]
[Route("api/v1/founder/view-as")]
public sealed class FounderViewAsController(
    IConfiguration configuration,
    ViewAsTicketService tickets,
    IViewAsCustomerResolver resolver,
    FounderViewAsGate gate,
    TimeProvider clock
) : ControllerBase
{
    private const string Prefix = "FOUNDER_VIEW_AS";

    /// <summary>Whether the switch is on, so the Founder page can say so before offering a customer.</summary>
    [HttpGet]
    public IActionResult Status()
    {
        Response.Headers.CacheControl = "no-store";
        if (!FounderViewAsGate.TryFounder(User, out _))
            return NotFounder();
        return Ok(
            new
            {
                schemaVersion = "1.0",
                switchOn = FounderViewAsSwitch.On(configuration),
                lifetimeMinutes = (int)FounderViewAsSwitch.Lifetime.TotalMinutes,
            }
        );
    }

    [HttpPost]
    public async Task<IActionResult> StartAsync(
        [FromBody] StartViewAsRequest? request,
        CancellationToken cancellationToken
    )
    {
        Response.Headers.CacheControl = "no-store";
        if (!FounderViewAsGate.TryFounder(User, out var founder))
            return NotFounder();
        if (!FounderViewAsSwitch.On(configuration))
            return FounderAdminGate.Problem(
                403,
                $"{Prefix}_DISABLED",
                "View as customer is switched off."
            );
        if (request is null || request.RegistrationId == Guid.Empty)
            return FounderAdminGate.Problem(
                400,
                $"{Prefix}_REQUEST_INVALID",
                "Send the registration of the customer to view."
            );
        CustomerWorkspaceMembership? membership;
        try
        {
            membership = await resolver.ResolveAsync(
                User,
                request.RegistrationId,
                cancellationToken
            );
        }
        catch (Exception exception)
            when (exception is CustomerWorkspaceException or IdentityActionDeniedException)
        {
            return FounderAdminGate.Problem(
                503,
                $"{Prefix}_UNAVAILABLE",
                "The customer could not be read just now."
            );
        }
        if (membership is null)
            return FounderAdminGate.Problem(
                404,
                $"{Prefix}_CUSTOMER_NOT_FOUND",
                "That customer is not registered, or is not active."
            );
        var recorded = gate.TryRecord(
            new ViewAsAuditRecord(
                ViewAsAuditRecord.Started,
                founder,
                request.RegistrationId,
                membership.AccountId,
                Request.Method,
                ViewAsAuditRecord.RouteOf(Request.Path),
                ViewAsAuditRecord.Allowed,
                clock.GetUtcNow()
            )
        );
        if (!recorded)
            return FounderAdminGate.Problem(
                503,
                $"{Prefix}_UNAVAILABLE",
                "The view could not be recorded, so it was not started."
            );
        var (ticket, expiresAt) = tickets.Issue(founder, request.RegistrationId);
        return Ok(
            new
            {
                schemaVersion = "1.0",
                ticket,
                expiresAt,
                lifetimeMinutes = (int)FounderViewAsSwitch.Lifetime.TotalMinutes,
            }
        );
    }

    /// <summary>Ends the view whose ticket the request carries. Ending an expired or unknown ticket is recorded and still answers 204.</summary>
    [HttpDelete]
    public IActionResult End()
    {
        Response.Headers.CacheControl = "no-store";
        if (!FounderViewAsGate.TryFounder(User, out var founder))
            return NotFounder();
        var ticket = tickets.Read(Request.Headers[FounderViewAsSwitch.HeaderName].FirstOrDefault());
        if (
            ticket is not null
            && !string.Equals(ticket.FounderSubject, founder, StringComparison.Ordinal)
        )
            ticket = null;
        gate.TryRecord(
            new ViewAsAuditRecord(
                ViewAsAuditRecord.Ended,
                founder,
                ticket?.RegistrationId,
                null,
                Request.Method,
                ViewAsAuditRecord.RouteOf(Request.Path),
                ViewAsAuditRecord.Allowed,
                clock.GetUtcNow()
            )
        );
        return NoContent();
    }

    private static IActionResult NotFounder() =>
        FounderAdminGate.Problem(
            403,
            $"{Prefix}_FORBIDDEN",
            "Only the Founder may use this operation."
        );
}
