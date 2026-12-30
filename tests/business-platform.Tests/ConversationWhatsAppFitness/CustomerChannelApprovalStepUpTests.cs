// Implements: adr/ADR-060-founder-google-sign-in-and-user-preserving-realm-import.md Amendment 1
// Constitutional basis: C-023, C-059, ADR-023, ADR-060

using System.Security.Claims;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

public sealed class CustomerChannelApprovalStepUpTests
{
    private static readonly DateTimeOffset Now = new(2026, 12, 5, 12, 0, 0, TimeSpan.Zero);

    private static ClaimsPrincipal User(
        TimeSpan signedInAgo,
        string? idp = null,
        string? acr = null,
        string? amr = null,
        string? assurance = null,
        string? emailVerified = "true"
    )
    {
        var claims = new List<Claim>
        {
            new("auth_time", Now.Subtract(signedInAgo).ToUnixTimeSeconds().ToString()),
        };
        if (idp is not null)
            claims.Add(new("idp", idp));
        if (acr is not null)
            claims.Add(new("acr", acr));
        if (amr is not null)
            claims.Add(new("amr", amr));
        if (assurance is not null)
            claims.Add(new("authentication_assurance", assurance));
        if (emailVerified is not null)
            claims.Add(new("email_verified", emailVerified));
        return new ClaimsPrincipal(new ClaimsIdentity(claims, "Test"));
    }

    [Fact]
    public void AFreshGoogleSignInByTheOwnerWithAVerifiedEmailPasses() =>
        Assert.True(
            CustomerChannelApprovalStepUp.IsSatisfied(
                User(TimeSpan.FromMinutes(2), idp: "google"),
                isOwner: true,
                Now
            )
        );

    [Fact]
    public void AStrongSignInAndTheExplicitFreshAssurancePassWithoutGoogle()
    {
        Assert.True(
            CustomerChannelApprovalStepUp.IsSatisfied(
                User(TimeSpan.FromMinutes(1), acr: "2", amr: "otp"),
                isOwner: true,
                Now
            )
        );
        Assert.True(
            CustomerChannelApprovalStepUp.IsSatisfied(
                User(TimeSpan.FromMinutes(1), assurance: "AAL3_FRESH"),
                isOwner: false,
                Now
            )
        );
    }

    [Theory]
    [InlineData("stale-google")]
    [InlineData("fresh-not-google")]
    [InlineData("google-not-owner")]
    [InlineData("google-email-unverified")]
    [InlineData("google-email-missing")]
    [InlineData("other-provider")]
    [InlineData("stale-strong")]
    [InlineData("acr-without-method")]
    // covers M06-A10-02, M06-A10-01: a channel approval needs a fresh strong sign-in by the current owner; every other assurance is refused
    public void EverythingElseIsRefused(string change)
    {
        var owner = change != "google-not-owner";
        var user = change switch
        {
            "stale-google" => User(TimeSpan.FromMinutes(6), idp: "google"),
            "fresh-not-google" => User(TimeSpan.FromMinutes(1)),
            "google-not-owner" => User(TimeSpan.FromMinutes(1), idp: "google"),
            "google-email-unverified" => User(
                TimeSpan.FromMinutes(1),
                idp: "google",
                emailVerified: "false"
            ),
            "google-email-missing" => User(
                TimeSpan.FromMinutes(1),
                idp: "google",
                emailVerified: null
            ),
            "other-provider" => User(TimeSpan.FromMinutes(1), idp: "facebook"),
            "stale-strong" => User(TimeSpan.FromMinutes(9), acr: "2", amr: "otp"),
            _ => User(TimeSpan.FromMinutes(1), acr: "2"),
        };

        Assert.False(CustomerChannelApprovalStepUp.IsSatisfied(user, owner, Now));
    }

    // The participant of a relationship is the membership account, never the identity subject kept in actor_id
    // (ADR-060 Amendment 1 and the WC-196 route fix): no code may compare a route's actor to a participant again.
    [Fact]
    public void NoCodeComparesARoutesIdentitySubjectToAParticipant()
    {
        var root = RepositoryPaths.Root();
        var offenders = Directory
            .EnumerateFiles(
                Path.Combine(root, "src/business-platform"),
                "*.cs",
                SearchOption.AllDirectories
            )
            .Where(path => !path.Contains("/obj/") && !path.Contains("/bin/"))
            .Where(path =>
                Regex.IsMatch(
                    File.ReadAllText(path),
                    @"(ParticipantId\s*(==|!=)\s*(route|candidate)\.ActorId|(route|candidate)\.ActorId\s*(==|!=)\s*\S*ParticipantId|participant_id\s*=\s*\{(route|candidate)\.ActorId\})"
                )
            )
            .Select(path => Path.GetRelativePath(root, path))
            .ToArray();

        Assert.Empty(offenders);
    }
}
