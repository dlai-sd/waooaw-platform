// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §5 F5, §7, §9 GF-R009 (WC213-R064)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Text;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>
/// Takes a PROPOSED artifact back without a successor and leaves one plain sentence on the timeline. A withdrawn artifact is
/// SUPERSEDED, so the approval path refuses it. Repeating the call changes nothing.
/// </summary>
public sealed class RealWorkWithdrawalService(
    RealWorkArtifactService artifacts,
    RealWorkTimelineService timeline,
    TimeProvider clock
)
{
    public ArtifactView Withdraw(Guid tenantId, Guid relationshipId, Guid artifactId)
    {
        var withdrawn = artifacts.Withdraw(tenantId, relationshipId, artifactId);
        timeline.Ingest(
            tenantId,
            relationshipId,
            new TimelineEventInput(
                EventIdFor(artifactId),
                artifactId,
                withdrawn.ArtifactType,
                TimelineStates.Halted,
                clock.GetUtcNow(),
                artifactId,
                withdrawn.Digest,
                ReasonCode: TimelineReasons.Withdrawn
            )
        );
        return withdrawn;
    }

    private static Guid EventIdFor(Guid artifactId) =>
        new(SHA256.HashData(Encoding.UTF8.GetBytes($"withdrawn:{artifactId:N}"))[..16]);
}
