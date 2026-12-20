// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Security.Claims;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.FounderViewAs;

/// <summary>Finds the workspace membership of the customer a Founder chose, so a request can be served as that customer.</summary>
public interface IViewAsCustomerResolver
{
    /// <summary>The viewed customer's active membership, or null when the registration is not a registered, active customer.</summary>
    Task<CustomerWorkspaceMembership?> ResolveAsync(
        ClaimsPrincipal founder,
        Guid registrationId,
        CancellationToken cancellationToken
    );
}

/// <summary>
/// Reads the sign-in identity that owns a registration through the same narrow, Founder-and-operations capability the sign-in repair uses
/// (identity.operator_relink_subject), then resolves that identity's current membership exactly as the customer's own request would. No
/// contact detail, key or secret is read, and nothing is written.
/// </summary>
public sealed class IdentityViewAsCustomerResolver(
    IDbContextFactory<IdentityDbContext> factory,
    VerifiedIdentityProofAdapter proofAdapter,
    ILogger<IdentityViewAsCustomerResolver> logger
) : IViewAsCustomerResolver
{
    private sealed class ActorRow
    {
        public string? ActorIssuer { get; set; }
        public string? ActorSubject { get; set; }
        public string? State { get; set; }
    }

    public async Task<CustomerWorkspaceMembership?> ResolveAsync(
        ClaimsPrincipal founder,
        Guid registrationId,
        CancellationToken cancellationToken
    )
    {
        if (registrationId == Guid.Empty)
            return null;
        await using var db = await factory.CreateDbContextAsync(cancellationToken);
        var actor = (
            await db
                .Database.SqlQuery<ActorRow>(
                    $"""
                    SELECT actor_issuer AS "ActorIssuer", actor_subject AS "ActorSubject", state AS "State"
                    FROM identity.operator_relink_subject({registrationId})
                    """
                )
                .ToListAsync(cancellationToken)
        ).SingleOrDefault();
        if (actor is not { State: "Completed", ActorIssuer: not null, ActorSubject: not null })
            return null;
        var provisioning = new CustomerWorkspaceProvisioningService(
            factory,
            proofAdapter.TrustFor(founder)
        );
        try
        {
            return await provisioning.ResolveAsync(
                new VerifiedCustomerActor(actor.ActorIssuer, actor.ActorSubject),
                null,
                cancellationToken
            );
        }
        catch (CustomerWorkspaceException exception)
            when (exception.Error
                    is CustomerWorkspaceError.MembershipRequired
                        or CustomerWorkspaceError.MembershipInactive
            )
        {
            logger.LogInformation("The viewed customer has no active workspace membership.");
            return null;
        }
    }
}
