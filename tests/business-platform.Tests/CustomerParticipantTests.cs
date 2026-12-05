// Implements: work-contracts/WC-179-login-defects.md WC179-R023
// constitutional_basis: C-005, C-023, C-026, C-059

using System.Security.Claims;
using Microsoft.AspNetCore.Http;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class CustomerParticipantTests
{
    // Staff routes carry no membership. ChannelNeutralConversationController builds a channel identity that is
    // deliberately strict (participant_id or NameIdentifier only, never `sub`), and its other lookups use the resolver.
    private static readonly string[] StaffControllers =
    [
        "PricingAdminController.cs",
        "FounderController.cs",
        "ProviderCredentialAdminController.cs",
        "LlmModelAdminController.cs",
        "OperationsController.cs",
        "OperationsDataRequestsController.cs",
        "ChannelNeutralConversationController.cs",
    ];

    [Fact]
    public void TryGetId_WhenTheKeycloakSubjectDiffersFromTheMembershipAccount_UsesTheMembershipAccount()
    {
        var accountId = Guid.NewGuid();
        var tenantId = Guid.NewGuid();
        var context = Context(
            tenantId,
            new Claim("sub", Guid.NewGuid().ToString()),
            new Claim(ClaimTypes.NameIdentifier, Guid.NewGuid().ToString())
        );
        context.Items[CustomerMembershipMiddleware.MembershipItem] = Membership(
            accountId,
            tenantId
        );

        Assert.True(CustomerParticipant.TryGetId(context, out var participantId));
        Assert.Equal(accountId, participantId);
        Assert.Equal(accountId.ToString(), CustomerParticipant.Resolve(context));
    }

    [Fact]
    public void TryGetId_WithoutAMembership_FallsBackToTheClaimsInTheirExistingOrder()
    {
        var participant = Guid.NewGuid();
        var nameIdentifier = Guid.NewGuid();
        var subject = Guid.NewGuid();

        var all = Context(
            null,
            new Claim("sub", subject.ToString()),
            new Claim(ClaimTypes.NameIdentifier, nameIdentifier.ToString()),
            new Claim("participant_id", participant.ToString())
        );
        var withoutParticipantClaim = Context(
            null,
            new Claim("sub", subject.ToString()),
            new Claim(ClaimTypes.NameIdentifier, nameIdentifier.ToString())
        );
        var onlySubject = Context(null, new Claim("sub", subject.ToString()));

        Assert.True(CustomerParticipant.TryGetId(all, out var first));
        Assert.True(CustomerParticipant.TryGetId(withoutParticipantClaim, out var second));
        Assert.True(CustomerParticipant.TryGetId(onlySubject, out var third));
        Assert.Equal(participant, first);
        Assert.Equal(nameIdentifier, second);
        Assert.Equal(subject, third);
        Assert.Equal(subject.ToString(), CustomerParticipant.Resolve(onlySubject));
    }

    [Fact]
    public void TryGetId_WhenTheMembershipBelongsToAnotherTenant_IgnoresItAndUsesTheClaims()
    {
        var subject = Guid.NewGuid();
        var context = Context(Guid.NewGuid(), new Claim("sub", subject.ToString()));
        context.Items[CustomerMembershipMiddleware.MembershipItem] = Membership(
            Guid.NewGuid(),
            Guid.NewGuid()
        );

        Assert.True(CustomerParticipant.TryGetId(context, out var participantId));
        Assert.Equal(subject, participantId);
    }

    [Fact]
    public void TryGetId_WhenTheMembershipHasNoAccount_IgnoresItAndUsesTheClaims()
    {
        var subject = Guid.NewGuid();
        var tenantId = Guid.NewGuid();
        var context = Context(tenantId, new Claim("sub", subject.ToString()));
        context.Items[CustomerMembershipMiddleware.MembershipItem] = Membership(
            Guid.Empty,
            tenantId
        );

        Assert.True(CustomerParticipant.TryGetId(context, out var participantId));
        Assert.Equal(subject, participantId);
    }

    [Fact]
    public void TryGetId_WithNeitherAMembershipNorAUsableClaim_Fails()
    {
        var empty = Context(null);
        var notAGuid = Context(null, new Claim("sub", "alice@example.com"));

        Assert.False(CustomerParticipant.TryGetId(empty, out var none));
        Assert.False(CustomerParticipant.TryGetId(notAGuid, out _));
        Assert.Equal(Guid.Empty, none);
        Assert.Null(CustomerParticipant.Resolve(empty));
    }

    [Fact]
    public void CustomerFacingControllers_NeverReadTheParticipantFromClaimsDirectly()
    {
        var controllers = Path.Join(
            RepositoryPaths.Root(),
            "src",
            "business-platform",
            "Controllers"
        );

        var offenders = Directory
            .EnumerateFiles(controllers, "*.cs")
            .Where(path => !StaffControllers.Contains(Path.GetFileName(path)))
            .Where(path => File.ReadAllText(path).Contains("FindFirstValue(\"participant_id\")"))
            .Select(path => Path.GetFileName(path))
            .ToArray();

        Assert.Empty(offenders);
    }

    private static DefaultHttpContext Context(Guid? tenantId, params Claim[] claims)
    {
        var context = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(new ClaimsIdentity(claims, "Test")),
        };
        if (tenantId is { } tenant)
            context.Items[TenantIsolationMiddleware.TenantIdItemKey] = tenant.ToString();
        return context;
    }

    private static CustomerWorkspaceMembership Membership(Guid accountId, Guid tenantId) =>
        new(accountId, tenantId, Guid.NewGuid(), ["OWNER"]);
}
