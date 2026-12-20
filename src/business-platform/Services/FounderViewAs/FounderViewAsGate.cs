// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Security.Claims;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Services.FounderViewAs;

public sealed record ViewAsRefusal(int Status, string Code);

/// <param name="Membership">The viewed customer's membership when the request is served as that customer.</param>
/// <param name="Refusal">Set when the request asked for a view and must be refused.</param>
/// <param name="Ticket">The view the request is served under.</param>
/// <param name="Principal">The viewed customer's identity for this request, in place of the Founder's (see <see cref="ViewAsPrincipal"/>).</param>
public sealed record ViewAsDecision(
    CustomerWorkspaceMembership? Membership,
    ViewAsRefusal? Refusal,
    ViewAsTicket? Ticket,
    ClaimsPrincipal? Principal = null
)
{
    /// <summary>The request carried no view header: it is the caller's own, as before.</summary>
    public static readonly ViewAsDecision NotRequested = new(null, null, null);
}

/// <summary>
/// Decides, for one customer-route request, whether a Founder may see it as a chosen customer (WC222-R002). A request that carries the view
/// header is either served as the viewed customer or refused; it is never quietly served as the Founder, who would then read the wrong
/// customer. Every refusal and every viewed request is audited. The Founder is whoever holds the stored Founder grant, never a role the
/// token claims. The answer is the same for an administrator and for a customer: refused.
/// </summary>
public sealed class FounderViewAsGate(
    IConfiguration configuration,
    ViewAsTicketService tickets,
    IViewAsCustomerResolver resolver,
    IViewAsAudit audit,
    TimeProvider clock,
    ILogger<FounderViewAsGate> logger
)
{
    public const string ItemKey = "waooaw:founder-view-as";

    // Routes that show a sign-in, a one-time code, a payment instrument, a document or a way to export or change the account never show
    // through a view (C-063), whatever the method.
    private static readonly string[] BlockedPrefixes =
    [
        "/api/v1/identity/registrations",
        "/api/v1/identity/login-methods",
        "/api/v1/identity/provider-links",
        "/api/v1/identity/phone-changes",
        "/api/v1/identity/account-links",
        "/api/v1/identity/memberships",
        "/api/v1/identity/mobile-verifications",
        "/api/v1/customer-data-requests",
        "/api/v1/customers",
    ];

    private static readonly string[] BlockedFragments =
    [
        "/evidence-export",
        "/documents/",
        "otp",
        "secret",
        "credential",
        "token",
        "payment-method",
        "checkout",
    ];

    public static bool RouteBlocked(PathString path)
    {
        var value = path.Value;
        if (string.IsNullOrEmpty(value))
            return false;
        return BlockedPrefixes.Any(prefix =>
                value.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)
            )
            || BlockedFragments.Any(fragment =>
                value.Contains(fragment, StringComparison.OrdinalIgnoreCase)
            );
    }

    /// <summary>True only for the person the Business Platform's stored grants (PlatformAccess:Founders) name as the Founder.</summary>
    public static bool TryFounder(ClaimsPrincipal user, out string subject)
    {
        subject = string.Empty;
        if (!PlatformRoles.TryIdentity(user, out _, out var verifiedSubject))
            return false;
        var held = user.Identities.Any(identity =>
            identity.AuthenticationType == PlatformRoles.ClaimSourceMarker
            && identity.Claims.Any(claim =>
                claim.Type == ClaimTypes.Role
                && string.Equals(
                    claim.Value,
                    PlatformRoles.Founder,
                    StringComparison.OrdinalIgnoreCase
                )
            )
        );
        if (held)
            subject = verifiedSubject;
        return held;
    }

    public static string? SubjectOf(ClaimsPrincipal user) =>
        user.FindFirstValue("sub") ?? user.FindFirstValue(ClaimTypes.NameIdentifier);

    public async Task<ViewAsDecision> EvaluateAsync(
        HttpContext context,
        CancellationToken cancellationToken
    )
    {
        if (!context.Request.Headers.TryGetValue(FounderViewAsSwitch.HeaderName, out var values))
            return ViewAsDecision.NotRequested;
        var method = context.Request.Method;
        var route = ViewAsAuditRecord.RouteOf(context.Request.Path);
        var isFounder = TryFounder(context.User, out var founder);
        var actor = isFounder ? founder : SubjectOf(context.User);

        ViewAsDecision Refuse(string code, int status = 403, ViewAsTicket? viewed = null)
        {
            TryRecord(
                new ViewAsAuditRecord(
                    ViewAsAuditRecord.Refused,
                    actor,
                    viewed?.RegistrationId,
                    null,
                    method,
                    route,
                    code,
                    clock.GetUtcNow()
                )
            );
            return new ViewAsDecision(null, new ViewAsRefusal(status, code), null);
        }

        if (!isFounder)
            return Refuse("VIEW_AS_FOUNDER_ONLY");
        if (!FounderViewAsSwitch.On(configuration))
            return Refuse("VIEW_AS_DISABLED");
        if (!HttpMethods.IsGet(method) && !HttpMethods.IsHead(method))
            return Refuse("VIEW_AS_READ_ONLY");
        if (values.Count != 1)
            return Refuse("VIEW_AS_DENIED");
        var ticket = tickets.Read(values[0]);
        if (ticket is null)
            return Refuse("VIEW_AS_ENDED");
        if (!string.Equals(ticket.FounderSubject, founder, StringComparison.Ordinal))
            return Refuse("VIEW_AS_DENIED");
        if (RouteBlocked(context.Request.Path))
            return Refuse("VIEW_AS_ROUTE_NOT_AVAILABLE", viewed: ticket);

        ViewedCustomer? viewedCustomer;
        try
        {
            viewedCustomer = await resolver.ResolveAsync(
                context.User,
                ticket.RegistrationId,
                cancellationToken
            );
        }
        catch (Exception exception)
            when (exception is CustomerWorkspaceException or IdentityActionDeniedException)
        {
            logger.LogWarning(exception, "The viewed customer could not be resolved for a view.");
            return Refuse("VIEW_AS_UNAVAILABLE", 503, ticket);
        }
        if (viewedCustomer is null)
            return Refuse("VIEW_AS_CUSTOMER_UNAVAILABLE", 403, ticket);
        var membership = viewedCustomer.Membership;

        // A view that cannot be audited is not served.
        if (
            !TryRecord(
                new ViewAsAuditRecord(
                    ViewAsAuditRecord.Request,
                    founder,
                    ticket.RegistrationId,
                    membership.AccountId,
                    method,
                    route,
                    ViewAsAuditRecord.Allowed,
                    clock.GetUtcNow()
                )
            )
        )
            return new ViewAsDecision(null, new ViewAsRefusal(503, "VIEW_AS_UNAVAILABLE"), null);
        context.Items[ItemKey] = ticket;
        context.Response.Headers[FounderViewAsSwitch.ModeHeaderName] =
            FounderViewAsSwitch.ReadOnlyMode;
        return new ViewAsDecision(
            membership,
            null,
            ticket,
            ViewAsPrincipal.For(context.User, viewedCustomer)
        );
    }

    /// <summary>Writes one audit record; false when it could not be written.</summary>
    public bool TryRecord(ViewAsAuditRecord record)
    {
        try
        {
            audit.Record(record);
            return true;
        }
        catch (Exception exception) when (exception is not OutOfMemoryException)
        {
            logger.LogError(exception, "A view-as audit record could not be written.");
            return false;
        }
    }
}
