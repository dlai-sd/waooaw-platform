// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5 (the owner acts in the portal on a thread of her own relationship) (WC219-R013)
// Constitutional basis: C-001, C-023, C-059, C-062, FD-22

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>An owner may act in a relationship only while she is one of its active participants, the same test the engagement workspace uses.</summary>
public sealed class EmploymentInboxOwnerAccess(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory
) : IInboxOwnerAccess
{
    public async Task<bool> IsActiveParticipantAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        return await db
            .RelationshipParticipants.AsNoTracking()
            .AnyAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ParticipantId == participantId
                    && value.Status == "ACTIVE",
                ct
            );
    }
}
