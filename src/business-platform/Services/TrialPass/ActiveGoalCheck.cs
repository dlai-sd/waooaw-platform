// Implements: work-contracts/WC-228-dma-intelligence-engineering.md (conditional layer selection: the goal-led layers are served only to a relationship with an active goal)
// Constitutional basis: C-023, C-059, C-063

using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

/// <summary>Whether a relationship holds at least one active, owner-confirmed goal, answered from the platform's own records.</summary>
public interface IActiveGoalCheck
{
    Task<bool> HasActiveGoalAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>
/// Reads the relationship's Agent Operation goal items (no table of its own, and only this tenant's and relationship's). A goal is active by exactly the rule the
/// context read serves as standing, <see cref="ContextLinks.IsStanding"/>: CONFIRMED, or APPROVED at the approved version. The runtime selects the goal-led layers
/// from that served context, so the two can never disagree. A goal in PENDING_CONFIRMATION does not count, even when it was confirmed before: the owner has not
/// yet confirmed the revision. Proposed, suggested, rejected and hidden goals do not count either.
/// </summary>
public sealed class OperationActiveGoalCheck(IAgentOperationStore items) : IActiveGoalCheck
{
    public async Task<bool> HasActiveGoalAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        (await items.ListAsync(tenantId, relationshipId, ct)).Any(item =>
            item.TenantId == tenantId
            && item.RelationshipId == relationshipId
            && item.Kind == OperationVocabulary.Kinds.Goal
            && ContextLinks.IsStanding(item)
        );
}
