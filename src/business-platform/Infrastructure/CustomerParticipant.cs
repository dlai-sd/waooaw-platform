// Implements: architecture/reference/product/wc085-identity-architecture-decision.md First Slice Defaults
// constitutional_basis: C-005, C-023, C-026, C-059

using System.Security.Claims;
using Waooaw.BusinessPlatform.Services;

namespace Waooaw.BusinessPlatform.Infrastructure;

/// <summary>
/// The one place a customer-facing route learns which participant is calling. A customer signs in with a
/// Keycloak subject, but the participant stored on every relationship is the workspace membership's AccountId;
/// the two differ. The membership resolved by <see cref="CustomerMembershipMiddleware"/> therefore wins, and the
/// token claims are only the fallback for callers that have no membership (service and channel principals).
/// </summary>
public static class CustomerParticipant
{
    public static bool TryGetId(HttpContext context, out Guid participantId)
    {
        if (TryGetMembershipAccountId(context, out participantId))
            return true;
        return Guid.TryParse(ClaimValue(context.User), out participantId);
    }

    public static string? Resolve(HttpContext context) =>
        TryGetMembershipAccountId(context, out var accountId)
            ? accountId.ToString()
            : ClaimValue(context.User);

    private static bool TryGetMembershipAccountId(HttpContext context, out Guid accountId)
    {
        accountId = default;
        if (
            !context.Items.TryGetValue(CustomerMembershipMiddleware.MembershipItem, out var item)
            || item is not CustomerWorkspaceMembership membership
            || membership.AccountId == Guid.Empty
        )
            return false;
        // A membership never speaks for a different tenant than the one the request was isolated to.
        if (
            context.Items.TryGetValue(TenantIsolationMiddleware.TenantIdItemKey, out var tenant)
            && tenant is string tenantText
            && Guid.TryParse(tenantText, out var tenantId)
            && tenantId != membership.TenantId
        )
            return false;
        accountId = membership.AccountId;
        return true;
    }

    private static string? ClaimValue(ClaimsPrincipal user) =>
        user.FindFirstValue("participant_id")
        ?? user.FindFirstValue(ClaimTypes.NameIdentifier)
        ?? user.FindFirstValue("sub");
}
