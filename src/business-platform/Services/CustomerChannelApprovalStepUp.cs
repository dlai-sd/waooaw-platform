// Implements: adr/ADR-060-founder-google-sign-in-and-user-preserving-realm-import.md Amendment 1; work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R012
// Constitutional basis: C-023, C-059, C-063, ADR-023, ADR-060

using System.Security.Claims;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// The fresh sign-in a customer needs to approve WhatsApp channel access (ADR-023 Tier 4, portal only). Scope is that one
/// approval: it is not used for lifecycle or payment actions, other customer actions or any other role.
/// A token passes when the sign-in is at most five minutes old and it is either the explicit AAL3_FRESH assurance, a strong
/// sign-in (assurance level 2 or 3 with a one-time-code, multi-factor or WebAuthn method), or a fresh Google sign-in by the
/// OWNER of the account with a verified email (ADR-060 Amendment 1).
/// </summary>
public static class CustomerChannelApprovalStepUp
{
    public static bool IsSatisfied(ClaimsPrincipal user, bool isOwner, DateTimeOffset now)
    {
        if (!PlatformRoles.HasFreshSignIn(user, now))
            return false;
        if (
            string.Equals(
                user.FindFirstValue("authentication_assurance"),
                "AAL3_FRESH",
                StringComparison.Ordinal
            ) || PlatformRoles.HasStrongMethod(user)
        )
            return true;
        return isOwner
            && PlatformRoles.IsGoogleSignIn(user)
            && string.Equals(
                user.FindFirstValue("email_verified"),
                "true",
                StringComparison.OrdinalIgnoreCase
            );
    }
}
