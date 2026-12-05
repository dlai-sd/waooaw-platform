// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md
// Constitutional basis: C-023, C-059 (Implementation Traceability), C-063 (Data Minimisation)

using System.Security.Claims;

namespace Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;

/// <summary>
/// Acceptance stop-gap: no customer token carries the AAL3_FRESH claim yet and the web step-up sends everyone to Google, so a
/// synthetic acceptance customer (server-side registry, feature on, refused in Production) with a sign-in from the last
/// five minutes passes the step-up check for approving WhatsApp channel access. Every later check of the binding still runs.
/// Remove when the permanent customer step-up lands.
/// </summary>
public static class SyntheticFreshSignIn
{
    public static async Task<bool> IsAsync(
        ClaimsPrincipal user,
        ISyntheticVerificationCode? syntheticCustomers,
        DateTimeOffset now,
        CancellationToken cancellationToken
    )
    {
        if (
            syntheticCustomers is null
            || !long.TryParse(user.FindFirstValue("auth_time"), out var unixTime)
            || user.FindFirstValue("iss") is not { } issuer
            || (user.FindFirstValue("sub") ?? user.FindFirstValue(ClaimTypes.NameIdentifier))
                is not { } subject
        )
            return false;
        var age = now - DateTimeOffset.FromUnixTimeSeconds(unixTime);
        return age >= TimeSpan.FromSeconds(-30)
            && age <= TimeSpan.FromMinutes(5)
            && await syntheticCustomers.CodeForAsync(issuer, subject, cancellationToken)
                is not null;
    }
}
