// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R005
// Constitutional basis: C-023, C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>
/// Everything the learning ledger and the owner's memory hold about one relationship, as one export: lessons (an erased one shown as erased with no text),
/// predictions, results, the reconciliation chain with its supersession history, governed comparisons, lesson applications, memory facts and learning
/// consent events. It reads through the stores' own relationship scope, so another relationship's rows cannot appear. It authorises nothing: the caller
/// (a route with its own owner authority) decides who may ask.
/// </summary>
public sealed class LedgerEvidenceExport(
    ILedgerStore ledger,
    IContextFactStore facts,
    TimeProvider clock
)
{
    public async Task<LedgerEvidenceBundle> ExportAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var scope = new LedgerScope(tenantId, relationshipId);
        return new LedgerEvidenceBundle(
            tenantId,
            relationshipId,
            clock.GetUtcNow(),
            await ledger.LessonsForExportAsync(scope, ct),
            await ledger.PredictionsAsync(scope, ct),
            await ledger.ResultsAsync(scope, ct),
            await ledger.ReconciliationsAsync(scope, ct),
            await ledger.ChainLinksAsync(scope, ct),
            await ledger.GovernedComparisonsAsync(scope, ct),
            await ledger.LessonApplicationsAsync(scope, ct),
            await facts.ListAsync(tenantId, relationshipId, clock.GetUtcNow(), ct),
            await ledger.LearningConsentEventsAsync(scope, ct)
        );
    }
}

public sealed record LedgerEvidenceBundle(
    Guid TenantId,
    Guid RelationshipId,
    DateTimeOffset ExportedAt,
    IReadOnlyList<LessonRecord> Lessons,
    IReadOnlyList<PredictionRecord> Predictions,
    IReadOnlyList<ResultRecord> Results,
    IReadOnlyList<ReconciliationRecord> Reconciliations,
    IReadOnlyList<ChainLink> SupersessionHistory,
    IReadOnlyList<GovernedComparison> GovernedComparisons,
    IReadOnlyList<LessonApplicationRecord> LessonApplications,
    IReadOnlyList<ContextFact> MemoryFacts,
    IReadOnlyList<LearningConsentEvent> ConsentEvents
);
