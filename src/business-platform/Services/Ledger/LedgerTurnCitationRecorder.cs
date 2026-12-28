// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (which figures the owner was shown, recorded where the turn record is stored)
// Constitutional basis: C-002, C-049, C-059, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.TrialPlanner;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>
/// Records which reconciled figures a delivered turn showed the owner, from the turn record the runtime already stores through the planner-state route (its
/// <c>learnedFrom</c> holds only the lesson ids the turn verifiably cited, and only ids that were in the turn's own request can be there). It runs inside the
/// same request that stores the turn record, before the record is stored, so the two succeed or are retried together: a transient failure fails the request,
/// the runtime's call is retried, and the idempotent recording is simply done again; a replay of a stored record records it again harmlessly. Nothing depends on
/// a second network call that could fail on its own. Off (a no-op) unless correction delivery is on.
/// </summary>
public sealed class LedgerTurnCitationRecorder(
    ImprovementLedgerService ledger,
    ILedgerStore store,
    IConfiguration configuration
) : ITurnCitationRecorder
{
    private const int MaximumCitations = 50;

    public async Task RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        JsonElement turnRecord,
        CancellationToken ct
    )
    {
        if (!CorrectionDeliverySwitches.On(configuration))
            return;
        var cited = LessonIds(turnRecord);
        if (cited.Count == 0)
            return;
        var scope = new LedgerScope(tenantId, relationshipId);
        var reconciliations = (await store.LessonsForExportAsync(scope, ct))
            .Where(lesson =>
                cited.Contains(lesson.LessonId) && lesson.CreatedFromReconciliationId is not null
            )
            .Select(lesson => lesson.CreatedFromReconciliationId!)
            .Distinct(StringComparer.Ordinal)
            .ToArray();
        if (reconciliations.Length > 0)
            await ledger.RecordFiguresShownAsync(scope, relationshipId, reconciliations, ct);
    }

    /// <summary>The lesson ids a turn record cites (`learnedFrom`); a correction citation or anything not shaped like a lesson id is ignored.</summary>
    public static IReadOnlySet<string> LessonIds(JsonElement turnRecord)
    {
        var ids = new HashSet<string>(StringComparer.Ordinal);
        if (
            turnRecord.ValueKind != JsonValueKind.Object
            || !turnRecord.TryGetProperty("learnedFrom", out var cited)
            || cited.ValueKind != JsonValueKind.Array
        )
            return ids;
        foreach (var item in cited.EnumerateArray())
            if (
                item.ValueKind == JsonValueKind.String
                && item.GetString() is { } id
                && id.StartsWith("ls_", StringComparison.Ordinal)
                && id.Length <= 60
                && ids.Count < MaximumCitations
            )
                ids.Add(id);
        return ids;
    }
}
