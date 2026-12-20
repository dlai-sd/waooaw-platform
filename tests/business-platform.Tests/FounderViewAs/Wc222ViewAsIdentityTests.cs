// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Security.Claims;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderViewAs;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderViewAs;

public sealed class Wc222ViewAsIdentityTests
{
    private const string FounderIssuer = "https://idp.example/realms/waooaw";
    private static readonly ViewedCustomer Viewed = new(
        new CustomerWorkspaceMembership(
            Wc222ViewAsRig.Account,
            Wc222ViewAsRig.Tenant,
            Guid.NewGuid(),
            ["OWNER"]
        ),
        "https://idp.example/realms/customers",
        "customer-actor-subject-9"
    );

    private static ClaimsPrincipal FounderWithTokenFacts()
    {
        var founder = Wc222ViewAsRig.Founder();
        var identity = founder.Identities.First();
        identity.AddClaims([
            new Claim("iss", FounderIssuer),
            new Claim(ClaimTypes.NameIdentifier, Wc222ViewAsRig.FounderSubject),
            new Claim("name", "The Founder"),
            new Claim("preferred_username", "founder-login"),
            new Claim("participant_id", "founder-participant"),
            new Claim("sid", "founder-session"),
            new Claim("jti", "founder-token-id"),
            new Claim("role", "founder"),
            new Claim("exp", "1766221200"),
            new Claim("iat", "1766220600"),
            new Claim("auth_time", "1766220600"),
            new Claim("aud", "waooaw-platform"),
            new Claim("idp", "google"),
        ]);
        return founder;
    }

    [Fact]
    public void TheViewedCustomerReplacesTheFoundersIdentityOnTheCopyAndNothingOfTheFounderIsLeft()
    {
        var founder = FounderWithTokenFacts();

        var view = ViewAsPrincipal.For(founder, Viewed);

        Assert.Equal("customer-actor-subject-9", view.FindFirstValue("sub"));
        Assert.Equal("customer-actor-subject-9", view.FindFirstValue(ClaimTypes.NameIdentifier));
        Assert.Equal("https://idp.example/realms/customers", view.FindFirstValue("iss"));
        Assert.Equal(Wc222ViewAsRig.Account.ToString("D"), view.FindFirstValue("participant_id"));
        Assert.Single(view.FindAll("sub"));
        Assert.Single(view.FindAll("iss"));
        Assert.True(view.Identity!.IsAuthenticated);
        var everything = string.Join(
            "|",
            view.Claims.Select(claim => $"{claim.Type}={claim.Value}")
        );
        foreach (
            var founders in new[]
            {
                Wc222ViewAsRig.FounderSubject,
                "example.org",
                "The Founder",
                "founder-",
            }
        )
            Assert.DoesNotContain(founders, everything);
        var roles = view
            .Claims.Where(claim => claim.Type is ClaimTypes.Role or "role")
            .Select(claim => claim.Value);
        Assert.DoesNotContain(PlatformRoles.Founder, roles);
        Assert.False(view.IsInRole(PlatformRoles.Founder));
        Assert.DoesNotContain(
            view.Identities,
            identity => identity.AuthenticationType == PlatformRoles.ClaimSourceMarker
        );
    }

    [Fact]
    public void TheTokenFactsThatAreNotAboutAPersonSurviveSoThePortalSessionChecksStillHold()
    {
        var view = ViewAsPrincipal.For(FounderWithTokenFacts(), Viewed);

        foreach (var kept in new[] { "exp", "iat", "auth_time", "azp", "aud", "idp" })
            Assert.True(view.HasClaim(claim => claim.Type == kept), kept);
        Assert.Equal("read-only", view.FindFirstValue(ViewAsPrincipal.ViewClaim));
        Assert.False(view.HasClaim(claim => claim.Type is "tenant_id" or "waooaw_roles"));
    }

    [Fact]
    public void TheCopyIsNeverAFounderSoItCannotStartAnotherViewOrReachAFounderRoute()
    {
        var view = ViewAsPrincipal.For(FounderWithTokenFacts(), Viewed);

        Assert.False(FounderViewAsGate.TryFounder(view, out _));
    }

    [Fact]
    public async Task AnAcceptedViewCarriesTheCustomersIdentityAndARefusedOneCarriesNone()
    {
        var rig = new Wc222ViewAsRig();
        rig.Resolver.ActorIssuer = "https://idp.example/realms/customers";
        rig.Resolver.ActorSubject = "customer-actor-subject-9";
        var founder = FounderWithTokenFacts();

        var served = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(founder, rig.Ticket()),
            default
        );
        var refused = await rig.Gate.EvaluateAsync(
            Wc222ViewAsRig.Request(founder, rig.Ticket(), "POST"),
            default
        );

        Assert.Equal("customer-actor-subject-9", served.Principal!.FindFirstValue("sub"));
        Assert.Equal(Wc222ViewAsRig.Account, served.Membership!.AccountId);
        Assert.Null(refused.Principal);
        Assert.Null(refused.Membership);
        // The audit still names the Founder, not the customer's sign-in subject.
        var viewed = rig.Audit.Records.Where(record => record.Event == ViewAsAuditRecord.Request);
        Assert.Equal(Wc222ViewAsRig.FounderSubject, Assert.Single(viewed).ActorId);
    }
}
