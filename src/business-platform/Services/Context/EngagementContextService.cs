// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 2 (S2: what the runtime reads to decide whether to start a conversation)
// Constitutional basis: C-023, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Context;

public sealed record EngagementContextView(
    ContextSnapshot Snapshot,
    EngagementPreferences Preferences,
    IReadOnlyList<EngagementRecordEntry> Record,
    IReadOnlyList<LedgerContextReconciliation> Outcomes
);

/// <summary>
/// The one relationship's engagement context, assembled from what the platform already holds: the context snapshot the dispatch carries, the owner's engagement
/// preferences (owner memory), the engagement record (derived from the relationship's goal-engagement alerts) and the reconciled outcomes of its skills. Read-only.
/// </summary>
public sealed class EngagementContextService(
    ContextSnapshotBuilder snapshots,
    EngagementPreferenceService preferences,
    EngagementRecordReader record,
    ImprovementLedgerService ledger,
    IConfiguration configuration
)
{
    public const int MaximumOutcomes = 20;

    /// <summary>Null when the context snapshot cannot be built (the context switch is off or a read failed): the runtime then has no basis to engage.</summary>
    public async Task<EngagementContextView?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var snapshot = await snapshots.BuildForRelationshipAsync(tenantId, relationshipId, ct);
        if (snapshot is null)
            return null;
        IReadOnlyList<LedgerContextReconciliation> outcomes = [];
        if (MemorySwitches.On(configuration, MemorySwitches.ImprovementLedger))
            outcomes = await ledger.OutcomesAsync(
                new LedgerScope(tenantId, relationshipId),
                relationshipId,
                MaximumOutcomes,
                ct
            );
        return new EngagementContextView(
            snapshot,
            await preferences.ReadAsync(tenantId, relationshipId, ct),
            await record.ReadAsync(tenantId, relationshipId, ct),
            outcomes
        );
    }
}
