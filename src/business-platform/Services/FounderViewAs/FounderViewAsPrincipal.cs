// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Security.Claims;
using Waooaw.BusinessPlatform.Services.PlatformAccess;

namespace Waooaw.BusinessPlatform.Services.FounderViewAs;

/// <summary>
/// The caller a viewed request is served as. Customer routes read who is calling from the token claims (subject, issuer, participant) as
/// well as from the membership, so a view needs both to be the viewed customer's. This builds a copy of the Founder's principal for that
/// one request: every claim that names or contacts the Founder, or grants a role, is dropped and the viewed customer's sign-in identity
/// is put in its place. The Founder's own subject, email and platform roles are therefore never read as, or with, customer data. The
/// token facts that are not about a person (expiry, authentication time and strength, client, provider class) are kept so the portal
/// session checks that follow still hold.
/// </summary>
public static class ViewAsPrincipal
{
    public const string AuthenticationType = "waooaw.founder-view-as";
    public const string ViewClaim = "waooaw_view_as";

    private static readonly HashSet<string> Dropped = new(StringComparer.Ordinal)
    {
        "sub",
        ClaimTypes.NameIdentifier,
        ClaimTypes.Name,
        ClaimTypes.GivenName,
        ClaimTypes.Surname,
        "name",
        "given_name",
        "family_name",
        "preferred_username",
        "iss",
        "email",
        ClaimTypes.Email,
        "participant_id",
        "participant_role",
        ClaimTypes.Role,
        "role",
        "roles",
        "waooaw_roles",
        "tenant_id",
        "external_subject_hash",
        "sid",
        "jti",
    };

    public static ClaimsPrincipal For(ClaimsPrincipal founder, ViewedCustomer viewed)
    {
        var claims = founder
            .Identities.Where(identity =>
                identity.AuthenticationType != PlatformRoles.ClaimSourceMarker
            )
            .SelectMany(identity => identity.Claims)
            .Where(claim => !Dropped.Contains(claim.Type))
            .ToList();
        claims.AddRange([
            new Claim("sub", viewed.ActorSubject),
            new Claim(ClaimTypes.NameIdentifier, viewed.ActorSubject),
            new Claim("iss", viewed.ActorIssuer),
            new Claim("participant_id", viewed.Membership.AccountId.ToString("D")),
            new Claim(ViewClaim, "read-only"),
        ]);
        return new ClaimsPrincipal(new ClaimsIdentity(claims, AuthenticationType));
    }
}
