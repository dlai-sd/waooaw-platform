// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R007, WC231-R008
// Constitutional basis: C-049, C-059, C-063, FD-22

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>
/// When a result answers a prediction and when a lesson applies (WC231-R008). Pure functions: no store, clock or network. A result pairs with a prediction only
/// on equal goal id, goal revision, population, metric, unit, work item and observation window; a difference of revision is bridged only by a governed
/// comparison record. A lesson applies only to the goal, revision, population, metric and unit it was learned on.
/// </summary>
public static class MatchRules
{
    public static bool Pairs(
        PredictionRecord prediction,
        MatchIdentity? predicted,
        ResultRecord result,
        MatchIdentity? observed,
        IReadOnlyList<GovernedComparison> comparisons,
        bool strict
    )
    {
        if (!string.Equals(prediction.Metric, result.Metric, StringComparison.Ordinal))
            return false;
        if (predicted is null && observed is null && !strict)
            return LegacyWindow(prediction, result.MeasuredAt);
        if (!string.Equals(prediction.Unit, result.Unit, StringComparison.Ordinal))
            return false;
        if (predicted is null || observed is null)
            return false;
        if (
            !string.Equals(predicted.GoalId, observed.GoalId, StringComparison.Ordinal)
            || !string.Equals(predicted.Population, observed.Population, StringComparison.Ordinal)
            || !string.Equals(predicted.WorkItemId, observed.WorkItemId, StringComparison.Ordinal)
            || !string.Equals(result.WorkItemId, observed.WorkItemId, StringComparison.Ordinal)
        )
            return false;
        if (
            predicted.GoalRevision != observed.GoalRevision
            && !Bridged(predicted, observed, comparisons)
        )
            return false;
        if (predicted.WindowStart is not null || predicted.WindowEnd is not null)
            return predicted.WindowStart == observed.WindowStart
                && predicted.WindowEnd == observed.WindowEnd;
        return observed.WindowStart is null
            && observed.WindowEnd is null
            && LegacyWindow(prediction, result.MeasuredAt);
    }

    private static bool Bridged(
        MatchIdentity predicted,
        MatchIdentity observed,
        IReadOnlyList<GovernedComparison> comparisons
    ) =>
        predicted.GoalRevision is { } from
        && observed.GoalRevision is { } to
        && comparisons.Any(c =>
            c.GoalId == predicted.GoalId
            && c.FromRevision == from
            && c.ToRevision == to
            && !string.IsNullOrWhiteSpace(c.Reason)
            && !string.IsNullOrWhiteSpace(c.GovernedBy)
        );

    private static bool LegacyWindow(PredictionRecord prediction, DateTimeOffset measuredAt) =>
        prediction.CreatedAt <= measuredAt
        && measuredAt <= prediction.CreatedAt.AddDays(prediction.HorizonDays);

    /// <summary>A lesson with no identity is a legacy lesson: it applies only when the current work has none either.</summary>
    public static bool LessonApplies(MatchIdentity? lesson, MatchIdentity? current)
    {
        if (current is null)
            return true;
        if (lesson is null)
            return false;
        return string.Equals(lesson.GoalId, current.GoalId, StringComparison.Ordinal)
            && lesson.GoalRevision == current.GoalRevision
            && string.Equals(lesson.Population, current.Population, StringComparison.Ordinal)
            && string.Equals(lesson.Metric, current.Metric, StringComparison.Ordinal)
            && string.Equals(lesson.Unit, current.Unit, StringComparison.Ordinal);
    }

    /// <summary>The reconciliations that are the head of their chain: no successor supersedes them.</summary>
    public static IReadOnlyList<ReconciliationRecord> Heads(
        IEnumerable<ReconciliationRecord> reconciliations,
        IEnumerable<ChainLink> links
    )
    {
        var superseded = links
            .Select(l => l.SupersedesReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        return reconciliations.Where(r => !superseded.Contains(r.ReconciliationId)).ToArray();
    }
}
