// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §5 (improvement ledger) and §8, §9
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R034, WC213-R037, WC213-R038, WC213-R039, WC213-R040, WC213-R041, WC213-R043, WC213-R047
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>The data minimum for a score is a placeholder from the worked cases (60 days); the Founder sets the real value after the pilot (pack L section 13.1).</summary>
public sealed record LedgerOptions(
    int MinimumScoreDays = 60,
    int DefaultScoreWindowDays = 90,
    bool StrictMatching = false
);

/// <summary>The owner's goal for a skill, with the baseline it started from. Read from the owner's Agent Operation items.</summary>
public interface IGoalBaselineSource
{
    Task<GoalBaseline?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string skillId,
        CancellationToken ct
    );
}

public sealed class OperationGoalBaselineSource(IAgentOperationStore items) : IGoalBaselineSource
{
    public async Task<GoalBaseline?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string skillId,
        CancellationToken ct
    )
    {
        var goal = (await items.ListAsync(tenantId, relationshipId, ct))
            .Where(item =>
                item.Kind == OperationVocabulary.Kinds.Goal
                && item.State
                    is not (
                        OperationVocabulary.States.Hidden
                        or OperationVocabulary.States.Rejected
                    )
                && item.Payload.ValueKind == JsonValueKind.Object
                && item.Payload.TryGetProperty("skillId", out var skill)
                && skill.ValueKind == JsonValueKind.String
                && skill.GetString() == skillId
                && item.Payload.TryGetProperty("measure", out var measureValue)
                && measureValue.ValueKind == JsonValueKind.String
                && NumberOf(item.Payload, "baseline") is not null
            )
            .OrderByDescending(item => item.UpdatedAt)
            .FirstOrDefault();
        if (goal is null)
            return null;
        var payload = goal.Payload;
        var measure = payload.GetProperty("measure").GetString();
        if (string.IsNullOrWhiteSpace(measure))
            return null;
        DateTimeOffset? asOf =
            payload.TryGetProperty("asOf", out var asOfValue)
            && asOfValue.ValueKind == JsonValueKind.String
            && DateTimeOffset.TryParse(asOfValue.GetString(), out var parsed)
                ? parsed
                : null;
        return new GoalBaseline(
            measure,
            NumberOf(payload, "baseline")!.Value,
            asOf,
            payload.TryGetProperty("source", out var source)
            && source.ValueKind == JsonValueKind.String
                ? source.GetString()
                : null,
            payload.TryGetProperty("direction", out var direction)
                && direction.ValueKind == JsonValueKind.String
                && direction.GetString() == "down",
            Context.ContextLinks.GoalId(goal),
            goal.VersionNo
        );
    }

    /// <summary>A baseline is a number, or text that is only a number. Words like "about five a week" are not a baseline a score can use.</summary>
    private static decimal? NumberOf(JsonElement payload, string name)
    {
        if (!payload.TryGetProperty(name, out var value))
            return null;
        if (value.ValueKind == JsonValueKind.Number && value.TryGetDecimal(out var number))
            return number;
        return
            value.ValueKind == JsonValueKind.String
            && decimal.TryParse(
                value.GetString(),
                System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture,
                out var parsedNumber
            )
            ? parsedNumber
            : null;
    }
}

/// <summary>
/// The improvement ledger. A skill writes what it expects (a prediction, a lesson); the platform writes what happened (a result, from an
/// independent event); the gap between them is computed here and is never supplied by anyone. Nothing here shows an improvement without
/// a baseline and enough measured results.
/// </summary>
public sealed class ImprovementLedgerService(
    ILedgerStore store,
    IGoalBaselineSource goals,
    IScopeDenialLog denials,
    TimeProvider clock,
    LedgerOptions? options = null,
    IGovernedComparisonSource? comparisons = null
)
{
    private static readonly Regex SkillPattern = new(
        "^[A-Za-z0-9_.-]{1,100}$",
        RegexOptions.Compiled
    );

    /// <summary>A kind or a causal basis is a closed-vocabulary token, not prose: the words are the professional definition's, this only keeps the shape.</summary>
    private static readonly Regex AssertionToken = new(
        "^[A-Z][A-Z0-9_]{1,39}$",
        RegexOptions.CultureInvariant
    );

    private static readonly Regex MetricPattern = new(
        "^[a-z][a-z0-9_]{1,63}$",
        RegexOptions.Compiled
    );
    private static readonly Regex UnitPattern = new(
        "^[a-z][a-z0-9_ /%-]{0,39}$",
        RegexOptions.Compiled
    );
    private const decimal Magnitude = 100_000_000_000_000m;
    private readonly LedgerOptions settings = options ?? new LedgerOptions();

    // ───────────────────────── predictions and lessons (from a skill's proposal) ─────────────────────────

    /// <param name="idempotencyKey">The proposal key. The same key always names the same prediction, so a replay stores nothing new.</param>
    public async Task<PredictionRecord> RecordPredictionAsync(
        LedgerScope scope,
        PredictionInput input,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        if (input.Low is not { } low || input.High is not { } high || high <= low)
            throw new LedgerException(LedgerErrors.RangeRequired);
        if (
            !SkillPattern.IsMatch(input.SkillId)
            || !MetricPattern.IsMatch(input.Metric)
            || !UnitPattern.IsMatch(input.Unit)
            || input.Confidence is not ("low" or "medium" or "high")
            || input.HorizonDays is < 1 or > 365
            || input.Basis.Count is < 1 or > 10
            || input.Basis.Any(item => !OperationVocabulary.IsPlainText(item, 120))
            || Math.Abs(low) >= Magnitude
            || Math.Abs(high) >= Magnitude
            || (
                input.SkillVersion is not null
                && !OperationVocabulary.IsPlainText(input.SkillVersion, 40)
            )
            || (input.Operation is not null && !SkillPattern.IsMatch(input.Operation))
            || (
                input.InvocationId is not null
                && !OperationVocabulary.IsPlainText(input.InvocationId, 100)
            )
            || !OperationVocabulary.IsPlainText(idempotencyKey, 120)
            || !ValidIdentity(input.Identity)
        )
            throw new LedgerException(LedgerErrors.PredictionInvalid);
        var row = new PredictionRecord(
            Id("pr", scope.RelationshipId.ToString("N"), idempotencyKey),
            input.SkillId,
            input.SkillVersion,
            input.Operation,
            input.InvocationId,
            input.Metric,
            low,
            high,
            input.Unit,
            input.Confidence,
            input.HorizonDays,
            input.Basis.ToArray(),
            clock.GetUtcNow()
        );
        await store.AddPredictionAsync(scope, row, ct);
        if (input.Identity is not null)
            await store.AddIdentityAsync(scope, "prediction", row.PredictionId, input.Identity, ct);
        return row;
    }

    private static bool ValidIdentity(MatchIdentity? identity) =>
        identity is null
        || (
            new[]
            {
                identity.GoalId,
                identity.Population,
                identity.WorkItemId,
                identity.Metric,
                identity.Unit,
            }.All(value => value is null || OperationVocabulary.IsPlainText(value, 100))
            && (identity.GoalRevision is null or >= 0)
            && (identity.WindowStart is null) == (identity.WindowEnd is null)
            && (identity.WindowStart is null || identity.WindowStart < identity.WindowEnd)
        );

    public async Task<LessonRecord> RecordLessonAsync(
        LedgerScope scope,
        LessonInput input,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        if (
            !SkillPattern.IsMatch(input.SkillId)
            || !OperationVocabulary.IsPlainText(input.Text, 400)
            || (
                input.Hypothesis is not null
                && !OperationVocabulary.IsPlainText(input.Hypothesis, 300)
            )
            || (input.Outcome is not null && !OperationVocabulary.IsPlainText(input.Outcome, 300))
            || !OperationVocabulary.IsPlainText(idempotencyKey, 120)
            || !ValidIdentity(input.Identity)
            || (input.Kind is not null && !AssertionToken.IsMatch(input.Kind))
            || (input.CausalBasis is not null && !AssertionToken.IsMatch(input.CausalBasis))
        )
            throw new LedgerException(LedgerErrors.LessonInvalid);
        if (
            input.ReconciliationId is not null
            && !(await store.ReconciliationsAsync(scope, ct)).Any(row =>
                row.ReconciliationId == input.ReconciliationId
            )
        )
            throw new LedgerException(LedgerErrors.ReconciliationNotFound);
        var row = new LessonRecord(
            Id("ls", scope.RelationshipId.ToString("N"), idempotencyKey),
            input.SkillId,
            input.Text.Trim(),
            input.Hypothesis,
            input.Outcome,
            input.ReconciliationId,
            clock.GetUtcNow()
        );
        if (await store.AddLessonAsync(scope, row, ct) && input.Identity is not null)
            await store.AddIdentityAsync(scope, "lesson", row.LessonId, input.Identity, ct);
        var at = clock.GetUtcNow();
        if (input.Kind is not null)
            await store.AddLessonAssertionAsync(
                scope,
                row.LessonId,
                LessonAssertions.Kind,
                input.Kind,
                at,
                ct
            );
        if (input.ValidUntil is not null)
            await store.AddLessonAssertionAsync(
                scope,
                row.LessonId,
                LessonAssertions.ValidUntil,
                input.ValidUntil.Value.UtcDateTime.ToString("O"),
                at,
                ct
            );
        if (input.CausalBasis is not null)
            await store.AddLessonAssertionAsync(
                scope,
                row.LessonId,
                LessonAssertions.CausalBasis,
                input.CausalBasis,
                at,
                ct
            );
        if (input.ClaimsCause == true)
            await store.AddLessonAssertionAsync(
                scope,
                row.LessonId,
                LessonAssertions.ClaimsCause,
                LessonAssertions.Yes,
                at,
                ct
            );
        return row;
    }

    /// <summary>
    /// A later lesson supersedes or contradicts an earlier one (WC229-R046). Both are lessons of this relationship; a lesson cannot relate to itself; the relation is
    /// recorded once and never undone, and the earlier lesson's text is untouched. The reader decides what a superseded or contradicted lesson is worth.
    /// </summary>
    public async Task<bool> RelateLessonsAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string earlierLessonId,
        string relation,
        string laterLessonId,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.lesson-relation");
        if (
            relation is not (LessonAssertions.SupersededBy or LessonAssertions.ContradictedBy)
            || earlierLessonId == laterLessonId
        )
            throw new LedgerException(LedgerErrors.LessonInvalid);
        var known = (await store.LessonsAsync(scope, ct)).Select(row => row.LessonId).ToHashSet();
        if (!known.Contains(earlierLessonId) || !known.Contains(laterLessonId))
            throw new LedgerException(LedgerErrors.LessonInvalid);
        return await store.AddLessonAssertionAsync(
            scope,
            earlierLessonId,
            relation,
            laterLessonId,
            clock.GetUtcNow(),
            ct
        );
    }

    /// <summary>The lessons with what is asserted about each laid on them; a lesson with no assertion is returned unchanged.</summary>
    private async Task<IReadOnlyList<LessonRecord>> WithAssertionsAsync(
        LedgerScope scope,
        IReadOnlyList<LessonRecord> lessons,
        CancellationToken ct
    )
    {
        var assertions = (await store.LessonAssertionsAsync(scope, ct))
            .GroupBy(row => row.LessonId, StringComparer.Ordinal)
            .ToDictionary(group => group.Key, group => group.ToArray(), StringComparer.Ordinal);
        return lessons
            .Select(lesson =>
            {
                if (!assertions.TryGetValue(lesson.LessonId, out var rows))
                    return lesson;
                string? Single(string name) =>
                    rows.Where(row => row.Assertion == name)
                        .OrderBy(row => row.RecordedAt)
                        .Select(row => row.Value)
                        .FirstOrDefault();
                var until = Single(LessonAssertions.ValidUntil);
                var contradicted = rows.Where(row =>
                        row.Assertion == LessonAssertions.ContradictedBy
                    )
                    .Select(row => row.Value)
                    .ToArray();
                return lesson with
                {
                    Kind = Single(LessonAssertions.Kind),
                    ValidUntil =
                        until is not null
                        && DateTimeOffset.TryParse(
                            until,
                            System.Globalization.CultureInfo.InvariantCulture,
                            System.Globalization.DateTimeStyles.AssumeUniversal,
                            out var parsed
                        )
                            ? parsed
                            : null,
                    CausalBasis = Single(LessonAssertions.CausalBasis),
                    ClaimsCause =
                        Single(LessonAssertions.ClaimsCause) == LessonAssertions.Yes ? true : null,
                    SupersededBy = Single(LessonAssertions.SupersededBy),
                    ContradictedBy = contradicted.Length == 0 ? null : contradicted,
                };
            })
            .ToArray();
    }

    // ───────────────────────── results (from the platform's own events) ─────────────────────────

    /// <summary>
    /// Records what the platform observed and reconciles it against the prediction it answers. An event is one logical result however
    /// often it is replayed or reordered: the highest sequence of an event wins, and a replay of an earlier one changes nothing.
    /// </summary>
    public async Task<ResultOutcome> RecordResultAsync(
        LedgerScope scope,
        ResultInput input,
        CancellationToken ct
    )
    {
        if (input.Derivation != ResultDerivations.Independent)
            return Refused(LedgerErrors.AgentStatedNotReconciled);
        if (
            string.IsNullOrWhiteSpace(input.WorkItemId)
            || input.WorkItemId.Length > 100
            || string.IsNullOrWhiteSpace(input.EvidenceId)
            || input.EvidenceId.Length > 100
        )
            return Refused(LedgerErrors.EvidenceRequired);
        if (
            string.IsNullOrWhiteSpace(input.EventId)
            || input.EventId.Length > 100
            || input.Sequence < 0
            || !MetricPattern.IsMatch(input.Metric)
            || !UnitPattern.IsMatch(input.Unit)
            || string.IsNullOrWhiteSpace(input.Source)
            || input.Source.Length > 120
            || Math.Abs(input.Value) >= Magnitude
        )
            return Refused(LedgerErrors.ResultInvalid);

        // When another event answers the chosen prediction first, nothing was stored: pair again against what is now unanswered, or store the result flagged.
        for (var attempt = 0; ; attempt++)
            try
            {
                return await PairAndStoreAsync(scope, input, ct);
            }
            catch (OriginalAlreadyReconciledException) when (attempt < MaximumPairingAttempts) { }
    }

    private const int MaximumPairingAttempts = 8;

    private async Task<ResultOutcome> PairAndStoreAsync(
        LedgerScope scope,
        ResultInput input,
        CancellationToken ct
    )
    {
        var results = await store.ResultsAsync(scope, ct);
        var same = results.FirstOrDefault(row =>
            row.EventId == input.EventId && row.Sequence == input.Sequence
        );
        var reconciliations = await store.ReconciliationsAsync(scope, ct);
        var identities = await store.IdentitiesAsync(scope, ct);
        IReadOnlyList<GovernedComparison> governed = comparisons is null
            ? await store.GovernedComparisonsAsync(scope, ct)
            : await comparisons.ForAsync(scope, ct);
        if (same is not null)
        {
            // A result stored without its reconciliation (by an older writer) is repaired exactly once: the reconciliation id is derived from the pair. A
            // sequence that a later one superseded was never reconciled on purpose and is not repaired.
            if (
                !same.PredictionMissing
                && !results.Any(row => row.EventId == same.EventId && row.Sequence > same.Sequence)
                && reconciliations.All(row => row.ResultId != same.ResultId)
                && FindPrediction(
                    await store.PredictionsAsync(scope, ct),
                    results,
                    reconciliations,
                    identities,
                    governed,
                    input
                )
                    is { } repair
            )
            {
                var repaired = Reconcile(repair, same.ResultId, input.Value, same.RecordedAt);
                await store.AddReconciliationAsync(scope, repaired, ct);
                return new ResultOutcome(same.ResultId, true, false, false, repaired, null);
            }
            return new ResultOutcome(
                same.ResultId,
                true,
                false,
                same.PredictionMissing,
                null,
                null
            );
        }
        var superseded = results.Any(row =>
            row.EventId == input.EventId && row.Sequence > input.Sequence
        );
        var target = FindPrediction(
            await store.PredictionsAsync(scope, ct),
            results,
            reconciliations,
            identities,
            governed,
            input
        );
        var now = clock.GetUtcNow();
        var row = new ResultRecord(
            Id("rs", scope.RelationshipId.ToString("N"), input.EventId, input.Sequence.ToString()),
            input.EventId,
            input.Sequence,
            input.Metric,
            input.Value,
            input.Unit,
            input.MeasuredAt,
            input.Source.Trim(),
            input.WorkItemId,
            input.EvidenceId,
            ResultDerivations.Independent,
            target is null,
            now
        );
        // The result, its identity and its reconciliation are one transaction: all stored, or none (WC231-R010).
        var reconciliation =
            superseded || target is null ? null : Reconcile(target, row.ResultId, input.Value, now);
        if (
            !await store.AddResultWithReconciliationAsync(
                scope,
                row,
                input.Identity,
                reconciliation,
                ct
            )
        )
            return new ResultOutcome(row.ResultId, true, false, row.PredictionMissing, null, null);
        if (superseded || target is null)
            return new ResultOutcome(row.ResultId, false, superseded, target is null, null, null);
        return new ResultOutcome(row.ResultId, false, false, false, reconciliation, null);
    }

    /// <summary>Computed here from the stored range and the platform's value; nothing the skill said can change it.</summary>
    private static ReconciliationRecord Reconcile(
        PredictionRecord target,
        string resultId,
        decimal value,
        DateTimeOffset at
    )
    {
        var error =
            value > target.High ? value - target.High
            : value < target.Low ? value - target.Low
            : 0m;
        return new ReconciliationRecord(
            Id("rc", target.PredictionId, resultId),
            target.PredictionId,
            resultId,
            error == 0m,
            error,
            at
        );
    }

    /// <summary>
    /// The prediction a result answers. Deterministic: among the predictions that pair under <see cref="MatchRules"/>, the newest wins and a tie goes to the lowest
    /// prediction id (WC231-R010). With <see cref="LedgerOptions.StrictMatching"/> off, a result and prediction that carry no identity pair by the original rules.
    /// </summary>
    private PredictionRecord? FindPrediction(
        IReadOnlyList<PredictionRecord> predictions,
        IReadOnlyList<ResultRecord> results,
        IReadOnlyList<ReconciliationRecord> reconciliations,
        IReadOnlyDictionary<string, MatchIdentity> identities,
        IReadOnlyList<GovernedComparison> governed,
        ResultInput input
    )
    {
        var eventResults = results
            .Where(row => row.EventId == input.EventId)
            .Select(row => row.ResultId)
            .ToHashSet(StringComparer.Ordinal);
        // A later sequence of an event answers the same prediction as its earlier sequences.
        var existing = reconciliations.FirstOrDefault(row => eventResults.Contains(row.ResultId));
        if (existing is not null)
            return predictions.FirstOrDefault(row => row.PredictionId == existing.PredictionId);
        var answered = reconciliations
            .Select(row => row.PredictionId)
            .ToHashSet(StringComparer.Ordinal);
        var probe = new ResultRecord(
            string.Empty,
            input.EventId,
            input.Sequence,
            input.Metric,
            input.Value,
            input.Unit,
            input.MeasuredAt,
            input.Source,
            input.WorkItemId,
            input.EvidenceId,
            input.Derivation,
            false,
            input.MeasuredAt
        );
        return predictions
            .Where(row =>
                !answered.Contains(row.PredictionId)
                && MatchRules.Pairs(
                    row,
                    identities.GetValueOrDefault($"prediction:{row.PredictionId}"),
                    probe,
                    input.Identity,
                    governed,
                    settings.StrictMatching
                )
            )
            .OrderByDescending(row => row.CreatedAt)
            .ThenBy(row => row.PredictionId, StringComparer.Ordinal)
            .FirstOrDefault();
    }

    private static ResultOutcome Refused(string code) => new(null, false, false, false, null, code);

    // ───────────────────────── reads ─────────────────────────

    /// <summary>What worked and failed before for this customer and this skill: its lessons and its reconciled predictions.</summary>
    /// <summary>The newest reconciled outcomes of this relationship across its skills, each with the goal it measures where the owner's goal names the metric.</summary>
    public async Task<IReadOnlyList<LedgerContextReconciliation>> OutcomesAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        int take,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.outcomes");
        var skills = (await store.PredictionsAsync(scope, ct))
            .Select(row => row.SkillId)
            .Distinct(StringComparer.Ordinal)
            .Order(StringComparer.Ordinal)
            .ToArray();
        var all = new List<LedgerContextReconciliation>();
        foreach (var skill in skills)
            all.AddRange(
                (await ContextAsync(scope, requestedRelationshipId, skill, ct)).Reconciliations
            );
        return all.OrderByDescending(row => row.ComputedAt)
            .ThenBy(row => row.PredictionId, StringComparer.Ordinal)
            .Take(take)
            .ToArray();
    }

    /// <summary>
    /// Records the one governed comparison that lets a result of goal revision B answer a prediction of revision A (WC231-R008). The authority is validated
    /// here, never assumed: the approver must be the relationship's owner as the authenticated caller (a delegate, an agent, a skill or the Founder's tooling
    /// cannot approve a comparison of the owner's own figures); both revisions must already exist on this goal's records in this relationship (a prediction
    /// carries the earlier, a result the later); the reason must be plain words. It is append-only and replaying it changes nothing.
    /// </summary>
    public async Task<GovernedComparison> RecordGovernedComparisonAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string goalId,
        int fromRevision,
        int toRevision,
        string reason,
        ComparisonApprover approver,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.comparison");
        if (
            approver.Role != "owner"
            || approver.RelationshipId != scope.RelationshipId
            || approver.TenantId != scope.TenantId
            || !OperationVocabulary.IsPlainText(approver.PrincipalId, 120)
        )
            throw new LedgerException(LedgerErrors.ScopeDenied);
        if (
            !OperationVocabulary.IsPlainText(goalId, 100)
            || !OperationVocabulary.IsPlainText(reason, 300)
            || fromRevision < 0
            || toRevision < 0
            || fromRevision == toRevision
        )
            throw new LedgerException(LedgerErrors.ResultInvalid);
        var identities = await store.IdentitiesAsync(scope, ct);
        bool Has(string kind, int revision) =>
            identities.Any(pair =>
                pair.Key.StartsWith(kind + ":", StringComparison.Ordinal)
                && pair.Value.GoalId == goalId
                && pair.Value.GoalRevision == revision
            );
        if (!Has("prediction", fromRevision) || !Has("result", toRevision))
            throw new LedgerException(LedgerErrors.ReconciliationNotFound);
        var comparison = new GovernedComparison(
            goalId,
            fromRevision,
            toRevision,
            reason.Trim(),
            "owner:" + approver.PrincipalId
        );
        await store.AddGovernedComparisonAsync(scope, comparison, ct);
        return comparison;
    }

    /// <summary>
    /// Records that the owner was shown these reconciled figures (WC231-R009): the delivery point that put a figure in front of the owner calls this with the
    /// reconciliation ids it showed. Only ids that are reconciliations of this relationship are kept; an unknown id is ignored, so nothing can be claimed shown
    /// that the ledger does not hold. Returns how many were new.
    /// </summary>
    public async Task<int> RecordFiguresShownAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        IReadOnlyList<string> reconciliationIds,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.shown");
        var known = (await store.ReconciliationsAsync(scope, ct))
            .Select(row => row.ReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        var ids = reconciliationIds
            .Where(known.Contains)
            .Distinct(StringComparer.Ordinal)
            .Take(50)
            .ToArray();
        if (ids.Length == 0)
            return 0;
        var added = await store.AddFiguresShownAsync(scope, ids, ct);
        await EnsureCorrectionObligationsAsync(scope, ct); // a figure shown after its correction was made is still owed the correction
        return added;
    }

    /// <summary>
    /// The corrections the owner is owed and has not yet been told. First it records an obligation for each governed successor whose original figure was shown to
    /// the owner and that states a reason (idempotent; a figure never shown creates none), then it returns the obligations that no DELIVERED attempt has closed,
    /// oldest first. An obligation, once recorded, is never lost to a failure.
    /// </summary>
    public async Task<IReadOnlyList<CorrectionDisclosure>> PendingCorrectionsAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.corrections");
        var shown = await store.FiguresShownAsync(scope, ct);
        var links = await store.ChainLinksAsync(scope, ct);
        var owed = links
            .Where(link =>
                shown.Contains(link.SupersedesReconciliationId)
                && !string.IsNullOrWhiteSpace(link.Reason)
            )
            .Select(link => link.ReconciliationId)
            .ToArray();
        if (owed.Length > 0)
            await store.EnsureCorrectionObligationsAsync(scope, owed, ct);
        var closed = (await store.CorrectionAttemptsAsync(scope, ct))
            .Where(attempt => attempt.Outcome == CorrectionOutcomes.Delivered)
            .Select(attempt => attempt.SuccessorReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        var obligations = (await store.CorrectionObligationsAsync(scope, ct))
            .Where(id => !closed.Contains(id))
            .ToHashSet(StringComparer.Ordinal);
        var reconciliations = (await store.ReconciliationsAsync(scope, ct)).ToDictionary(
            row => row.ReconciliationId,
            StringComparer.Ordinal
        );
        var results = (await store.ResultsAsync(scope, ct)).ToDictionary(
            row => row.ResultId,
            StringComparer.Ordinal
        );
        var predictions = (await store.PredictionsAsync(scope, ct)).ToDictionary(
            row => row.PredictionId,
            StringComparer.Ordinal
        );
        var pending = new List<(DateTimeOffset At, CorrectionDisclosure Item)>();
        foreach (var link in links.Where(link => obligations.Contains(link.ReconciliationId)))
        {
            if (
                !reconciliations.TryGetValue(link.SupersedesReconciliationId, out var original)
                || !reconciliations.TryGetValue(link.ReconciliationId, out var successor)
                || !results.TryGetValue(original.ResultId, out var was)
                || !results.TryGetValue(successor.ResultId, out var now)
                || !predictions.TryGetValue(successor.PredictionId, out var prediction)
            )
                continue;
            pending.Add(
                (
                    link.RecordedAt,
                    new CorrectionDisclosure(
                        link.ReconciliationId,
                        link.SupersedesReconciliationId,
                        prediction.Metric,
                        prediction.Unit,
                        was.Value,
                        now.Value,
                        link.Reason
                    )
                )
            );
        }
        return pending
            .OrderBy(pair => pair.At)
            .ThenBy(pair => pair.Item.SuccessorReconciliationId, StringComparer.Ordinal)
            .Select(pair => pair.Item)
            .ToArray();
    }

    /// <summary>
    /// Every correction of a figure the owner was shown, told or not (WC231-R009: the owner's detail view). Read only: it records nothing. A correction is listed only when its original
    /// figure was shown to the owner and it states a reason, with whether the owner has been told; a figure never shown is never listed.
    /// </summary>
    public async Task<
        IReadOnlyList<(CorrectionDisclosure Correction, bool Told)>
    > CorrectionHistoryAsync(LedgerScope scope, Guid requestedRelationshipId, CancellationToken ct)
    {
        Guard(scope, requestedRelationshipId, "ledger.corrections.read");
        var shown = await store.FiguresShownAsync(scope, ct);
        var links = (await store.ChainLinksAsync(scope, ct))
            .Where(link =>
                shown.Contains(link.SupersedesReconciliationId)
                && !string.IsNullOrWhiteSpace(link.Reason)
            )
            .ToArray();
        if (links.Length == 0)
            return [];
        var told = (await store.CorrectionAttemptsAsync(scope, ct))
            .Where(attempt => attempt.Outcome == CorrectionOutcomes.Delivered)
            .Select(attempt => attempt.SuccessorReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        var reconciliations = (await store.ReconciliationsAsync(scope, ct)).ToDictionary(
            row => row.ReconciliationId,
            StringComparer.Ordinal
        );
        var results = (await store.ResultsAsync(scope, ct)).ToDictionary(
            row => row.ResultId,
            StringComparer.Ordinal
        );
        var predictions = (await store.PredictionsAsync(scope, ct)).ToDictionary(
            row => row.PredictionId,
            StringComparer.Ordinal
        );
        var history = new List<(DateTimeOffset At, CorrectionDisclosure Item, bool Told)>();
        foreach (var link in links)
        {
            if (
                !reconciliations.TryGetValue(link.SupersedesReconciliationId, out var original)
                || !reconciliations.TryGetValue(link.ReconciliationId, out var successor)
                || !results.TryGetValue(original.ResultId, out var was)
                || !results.TryGetValue(successor.ResultId, out var now)
                || !predictions.TryGetValue(successor.PredictionId, out var prediction)
            )
                continue;
            history.Add(
                (
                    link.RecordedAt,
                    new CorrectionDisclosure(
                        link.ReconciliationId,
                        link.SupersedesReconciliationId,
                        prediction.Metric,
                        prediction.Unit,
                        was.Value,
                        now.Value,
                        link.Reason
                    ),
                    told.Contains(link.ReconciliationId)
                )
            );
        }
        return history
            .OrderBy(entry => entry.At)
            .ThenBy(entry => entry.Item.SuccessorReconciliationId, StringComparer.Ordinal)
            .Select(entry => (entry.Item, entry.Told))
            .ToArray();
    }

    /// <summary>
    /// A governed successor of a reconciliation (WC231-R007): the original row is never changed, a successor names the one it supersedes, a plain reason and
    /// the authority it was made under, and a reconciliation can have only one successor (a second is refused as a fork). The successor answers the same
    /// prediction with a different result; the figure it replaces is no longer counted, and lessons learned from it stop being offered.
    /// </summary>
    public async Task<ReconciliationRecord> SupersedeReconciliationAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string supersedesReconciliationId,
        string correctedResultId,
        string reason,
        ComparisonApprover approver,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.supersede");
        if (
            approver.Role != "owner"
            || approver.RelationshipId != scope.RelationshipId
            || approver.TenantId != scope.TenantId
            || !OperationVocabulary.IsPlainText(approver.PrincipalId, 120)
        )
            throw new LedgerException(LedgerErrors.ScopeDenied);
        if (!OperationVocabulary.IsPlainText(reason, 300))
            throw new LedgerException(LedgerErrors.ResultInvalid);
        var original = (await store.ReconciliationsAsync(scope, ct)).FirstOrDefault(row =>
            row.ReconciliationId == supersedesReconciliationId
        );
        var result = (await store.ResultsAsync(scope, ct)).FirstOrDefault(row =>
            row.ResultId == correctedResultId
        );
        var prediction = original is null
            ? null
            : (await store.PredictionsAsync(scope, ct)).FirstOrDefault(row =>
                row.PredictionId == original.PredictionId
            );
        if (
            original is null
            || result is null
            || prediction is null
            || correctedResultId == original.ResultId
        )
            throw new LedgerException(LedgerErrors.ReconciliationNotFound);
        // The corrected result must answer this prediction under the same matching rules as the first (WC231-R008): a successor cannot smuggle in another goal,
        // population, unit, work item or window.
        var identities = await store.IdentitiesAsync(scope, ct);
        IReadOnlyList<GovernedComparison> governed = comparisons is null
            ? await store.GovernedComparisonsAsync(scope, ct)
            : await comparisons.ForAsync(scope, ct);
        if (
            !MatchRules.Pairs(
                prediction,
                identities.GetValueOrDefault($"prediction:{prediction.PredictionId}"),
                result,
                identities.GetValueOrDefault($"result:{result.ResultId}"),
                governed,
                settings.StrictMatching
            )
        )
            throw new LedgerException(LedgerErrors.ResultInvalid);
        var now = clock.GetUtcNow();
        var successor = Reconcile(prediction, result.ResultId, result.Value, now);
        var outcome = await store.AddChainLinkAsync(
            scope,
            successor,
            new ChainLink(
                successor.ReconciliationId,
                original.ReconciliationId,
                reason.Trim(),
                "owner:" + approver.PrincipalId,
                now
            ),
            ct
        );
        if (outcome == "FORK")
            throw new LedgerException(LedgerErrors.ResultInvalid);
        // The obligation to tell the owner is recorded here, in the same step that made the correction, if the figure was already shown; if it is shown later,
        // recording the showing creates it. Neither depends on a later pass finding the relationship.
        await EnsureCorrectionObligationsAsync(scope, ct);
        return successor;
    }

    /// <summary>Records an obligation for every governed successor whose original figure was shown to the owner and that states a reason. Idempotent.</summary>
    private async Task EnsureCorrectionObligationsAsync(LedgerScope scope, CancellationToken ct)
    {
        var shown = await store.FiguresShownAsync(scope, ct);
        var owed = (await store.ChainLinksAsync(scope, ct))
            .Where(link =>
                shown.Contains(link.SupersedesReconciliationId)
                && !string.IsNullOrWhiteSpace(link.Reason)
            )
            .Select(link => link.ReconciliationId)
            .ToArray();
        if (owed.Length > 0)
            await store.EnsureCorrectionObligationsAsync(scope, owed, ct);
    }

    /// <summary>
    /// The lessons of a skill that apply to the work in hand (WC231-R008): the same goal, goal revision, population, metric and unit they were learned on, not
    /// erased, not derived from a superseded reconciliation, newest first.
    /// </summary>
    public async Task<IReadOnlyList<LessonRecord>> ApplicableLessonsAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string skill,
        MatchIdentity current,
        int take,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.lessons");
        var identities = await store.IdentitiesAsync(scope, ct);
        var superseded = (await store.ChainLinksAsync(scope, ct))
            .Select(link => link.SupersedesReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        return (await store.LessonsAsync(scope, ct))
            .Where(row =>
                row.SkillId == skill
                && (
                    row.CreatedFromReconciliationId is null
                    || !superseded.Contains(row.CreatedFromReconciliationId)
                )
                && MatchRules.LessonApplies(
                    identities.GetValueOrDefault($"lesson:{row.LessonId}"),
                    current
                )
            )
            .OrderByDescending(row => row.CreatedAt)
            .ThenBy(row => row.LessonId, StringComparer.Ordinal)
            .Take(take)
            .ToArray();
    }

    public async Task<LedgerContext> ContextAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string skill,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.context");
        var predictions = (await store.PredictionsAsync(scope, ct))
            .Where(row => row.SkillId == skill)
            .ToDictionary(row => row.PredictionId, StringComparer.Ordinal);
        var results = await store.ResultsAsync(scope, ct);
        var logical = Logical(results);
        var goal = await goals.FindAsync(scope.TenantId, scope.RelationshipId, skill, ct);
        var links = await store.ChainLinksAsync(scope, ct);
        var resultIdentities = await store.IdentitiesAsync(scope, ct);
        var reconciled = MatchRules
            .Heads(await store.ReconciliationsAsync(scope, ct), links)
            .Where(row =>
                predictions.ContainsKey(row.PredictionId) && logical.ContainsKey(row.ResultId)
            )
            .Select(row =>
            {
                var prediction = predictions[row.PredictionId];
                resultIdentities.TryGetValue($"result:{row.ResultId}", out var resultIdentity);
                var measures =
                    goal?.GoalRef is not null
                    && string.Equals(
                        goal.Measure,
                        prediction.Metric,
                        StringComparison.OrdinalIgnoreCase
                    );
                return new LedgerContextReconciliation(
                    prediction.PredictionId,
                    prediction.Metric,
                    prediction.Low,
                    prediction.High,
                    prediction.Unit,
                    logical[row.ResultId].Value,
                    row.InRange,
                    row.ErrorSize,
                    row.ComputedAt,
                    prediction.SkillId,
                    logical[row.ResultId].Value,
                    measures ? goal!.GoalRef : null,
                    measures ? goal!.Revision : null,
                    resultIdentity?.Population,
                    resultIdentity?.WindowStart,
                    resultIdentity?.WindowEnd,
                    logical[row.ResultId].MeasuredAt
                );
            })
            .OrderByDescending(row => row.ComputedAt)
            .ToArray();
        var supersededSources = links
            .Select(link => link.SupersedesReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        var lessons = (await store.LessonsAsync(scope, ct))
            .Where(row => row.SkillId == skill)
            .Where(row =>
                row.CreatedFromReconciliationId is null
                || !supersededSources.Contains(row.CreatedFromReconciliationId)
            )
            .OrderByDescending(row => row.CreatedAt)
            .Take(20)
            .ToArray();
        return new LedgerContext(
            skill,
            await WithAssertionsAsync(scope, lessons, ct),
            reconciled,
            new LedgerCalibration(reconciled.Length, reconciled.Count(row => row.InRange)),
            logical.Values.Count(row => row.PredictionMissing)
        );
    }

    /// <summary>
    /// The newest lessons of this relationship that came from a reconciliation of a platform-observed (INDEPENDENT) result. A lesson with no
    /// reconciliation, or one whose result was only agent-stated, is never returned. Nothing is read across relationships.
    /// </summary>
    public async Task<IReadOnlyList<LessonRecord>> IndependentLessonsAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        int take,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.lessons");
        var logical = Logical(await store.ResultsAsync(scope, ct));
        var superseded = (await store.ChainLinksAsync(scope, ct))
            .Select(link => link.SupersedesReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        var independent = (await store.ReconciliationsAsync(scope, ct))
            .Where(row =>
                !superseded.Contains(row.ReconciliationId)
                && logical.TryGetValue(row.ResultId, out var result)
                && result.Derivation == ResultDerivations.Independent
            )
            .Select(row => row.ReconciliationId)
            .ToHashSet(StringComparer.Ordinal);
        return (await store.LessonsAsync(scope, ct))
            .Where(row =>
                row.CreatedFromReconciliationId is not null
                && independent.Contains(row.CreatedFromReconciliationId)
            )
            .OrderByDescending(row => row.CreatedAt)
            .ThenBy(row => row.LessonId, StringComparer.Ordinal)
            .Take(take)
            .ToArray();
    }

    /// <summary>
    /// The same lessons as <see cref="IndependentLessonsAsync"/>, each with the identity it was learned under (goal, revision, metric, unit, population), or none for a
    /// lesson recorded without one. A reader decides applicability from this; the identity is never invented for a lesson that has none (WC229-R022).
    /// </summary>
    public async Task<
        IReadOnlyList<(LessonRecord Lesson, MatchIdentity? Identity)>
    > IndependentLessonsWithIdentityAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        int take,
        CancellationToken ct
    )
    {
        var lessons = await WithAssertionsAsync(
            scope,
            await IndependentLessonsAsync(scope, requestedRelationshipId, take, ct),
            ct
        );
        var identities = await store.IdentitiesAsync(scope, ct);
        return lessons
            .Select(lesson => (lesson, identities.GetValueOrDefault($"lesson:{lesson.LessonId}")))
            .ToArray();
    }

    private const int MaximumWindowsPerApplication = 8;

    /// <summary>
    /// The work a lesson was applied to has been executed (WC229-R047): recorded from the authoritative execution receipt, never from a proposal, an approval or an attempt. Only a work
    /// reference with an application in this relationship is recorded, once; a repeat changes nothing.
    /// </summary>
    public async Task<bool> RecordApplicationExecutionAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string workRef,
        string executionRef,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.application.execution");
        if (
            !OperationVocabulary.IsPlainText(workRef, 120)
            || !OperationVocabulary.IsPlainText(executionRef, 200)
        )
            throw new LedgerException(LedgerErrors.LessonInvalid);
        return await store.AddApplicationExecutionAsync(
            scope,
            workRef,
            executionRef,
            clock.GetUtcNow(),
            ct
        );
    }

    /// <summary>
    /// The application facts of these lessons, by lesson id (WC229-R047). A lesson whose baseline has no observation window, or no population, has none: a legacy
    /// result is never comparable evidence. Results are the logical ones (a corrected sequence replaces the earlier); only independent results are stored at all.
    /// </summary>
    public async Task<
        IReadOnlyDictionary<string, IReadOnlyList<LessonApplicationEvidence>>
    > LessonApplicationEvidenceAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        IReadOnlyCollection<LessonRecord> lessons,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.lesson-applications");
        var evidence = new Dictionary<string, IReadOnlyList<LessonApplicationEvidence>>(
            StringComparer.Ordinal
        );
        var executed = await store.ApplicationExecutionsAsync(scope, ct);
        var applications = await store.LessonApplicationsAsync(scope, ct);
        if (applications.Count == 0)
            return evidence;
        var logical = Logical(await store.ResultsAsync(scope, ct));
        var reconciliations = (await store.ReconciliationsAsync(scope, ct)).ToDictionary(
            row => row.ReconciliationId,
            StringComparer.Ordinal
        );
        var identities = await store.IdentitiesAsync(scope, ct);
        foreach (var lesson in lessons)
        {
            if (
                lesson.CreatedFromReconciliationId is not { } reconciliationId
                || !reconciliations.TryGetValue(reconciliationId, out var source)
                || !logical.TryGetValue(source.ResultId, out var baseline)
                || !identities.TryGetValue($"result:{baseline.ResultId}", out var identity)
                || identity.Population is not { Length: > 0 } population
                || identity.WindowStart is not { } start
                || identity.WindowEnd is not { } end
                || end <= start
            )
                continue;
            var length = end - start;
            var comparable = logical
                .Values.Where(row =>
                    row.ResultId != baseline.ResultId
                    && row.Metric == baseline.Metric
                    && row.Unit == baseline.Unit
                    && identities.TryGetValue($"result:{row.ResultId}", out var other)
                    && other.Population == population
                    && other.WindowStart is not null
                    && other.WindowEnd is not null
                    && other.WindowEnd - other.WindowStart == length
                )
                .Select(row =>
                {
                    var other = identities[$"result:{row.ResultId}"];
                    return new AppliedWindow(
                        row.Value,
                        other.WindowStart!.Value,
                        other.WindowEnd!.Value,
                        other.GoalRevision
                    );
                })
                .ToArray();
            var rows = new List<LessonApplicationEvidence>();
            foreach (var application in applications.Where(row => row.LessonId == lesson.LessonId))
                rows.Add(
                    new LessonApplicationEvidence(
                        application.WorkRef,
                        application.AppliedAt,
                        identity.GoalId,
                        identity.GoalRevision,
                        baseline.Metric,
                        baseline.Unit,
                        population,
                        new AppliedWindow(baseline.Value, start, end, identity.GoalRevision),
                        comparable
                            .Where(window => window.End <= start)
                            .OrderByDescending(window => window.End)
                            .Take(MaximumWindowsPerApplication)
                            .ToArray(),
                        comparable
                            .Where(window => window.Start >= application.AppliedAt)
                            .OrderBy(window => window.Start)
                            .Take(MaximumWindowsPerApplication)
                            .ToArray(),
                        executed.TryGetValue(application.WorkRef, out var executionRef)
                            ? executionRef
                            : null
                    )
                );
            if (rows.Count > 0)
                evidence[lesson.LessonId] = rows;
        }
        return evidence;
    }

    /// <summary>The change against the owner's baseline, or <c>not_enough_data</c>. Below the minimum days of measured results, or without a baseline, no score exists.</summary>
    public async Task<ImprovementScore> ScoreAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string skill,
        int? days,
        CancellationToken ct
    )
    {
        Guard(scope, requestedRelationshipId, "ledger.score");
        var window = days ?? settings.DefaultScoreWindowDays;
        if (window is < 1 or > 365)
            throw new LedgerException(LedgerErrors.WindowInvalid);
        var now = clock.GetUtcNow();
        var goal = await goals.FindAsync(scope.TenantId, scope.RelationshipId, skill, ct);
        var metrics = (await store.PredictionsAsync(scope, ct))
            .Where(row => row.SkillId == skill)
            .Select(row => row.Metric)
            .ToHashSet(StringComparer.Ordinal);
        if (goal is not null)
            metrics.Add(goal.Measure);
        var measured = Logical(await store.ResultsAsync(scope, ct))
            .Values.Where(row =>
                metrics.Contains(row.Metric)
                && row.MeasuredAt <= now
                && row.MeasuredAt >= now.AddDays(-window)
            )
            .OrderBy(row => row.MeasuredAt)
            .ToArray();
        var have = new ScoreHave(
            measured.Length == 0 ? 0 : (int)Math.Floor((now - measured[0].MeasuredAt).TotalDays),
            measured.Length
        );
        var need = new ScoreNeed(settings.MinimumScoreDays, true);
        if (have.Days < settings.MinimumScoreDays)
            return new ImprovementScore(
                LedgerErrors.NotEnoughData,
                have,
                need,
                $"Score shown only with at least {settings.MinimumScoreDays} days of data"
            );
        if (goal is null || measured.Length == 0)
            return new ImprovementScore(
                LedgerErrors.NotEnoughData,
                have,
                need,
                "Score shown only with a baseline and a measured result"
            );
        var recent = measured.Where(row => row.MeasuredAt >= now.AddDays(-30)).ToArray();
        var current = Math.Round(
            (recent.Length > 0 ? recent : measured).Average(row => row.Value),
            4
        );
        var change = current - goal.Baseline;
        decimal? percent =
            goal.Baseline == 0m
                ? null
                : Math.Round(
                    change / Math.Abs(goal.Baseline) * (goal.LowerIsBetter ? -100m : 100m),
                    2
                );
        return new ImprovementScore(
            "ok",
            have,
            need,
            null,
            goal.Measure,
            goal.Baseline,
            current,
            change,
            percent,
            measured.Length < 10 ? "low"
                : measured.Length < 30 ? "medium"
                : "high",
            goal.AsOf,
            goal.Source
        );
    }

    /// <summary>A result's own history for a metric, used by the benchmark read. Only this relationship's rows are ever read.</summary>
    public async Task<OwnHistory> OwnHistoryAsync(
        LedgerScope scope,
        string metric,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var rows = Logical(await store.ResultsAsync(scope, ct))
            .Values.Where(row =>
                row.Metric == metric && row.MeasuredAt <= now && row.MeasuredAt >= now.AddDays(-90)
            )
            .ToArray();
        return rows.Length == 0
            ? new OwnHistory(null, null, 0)
            : new OwnHistory(
                Math.Round(rows.Average(row => row.Value), 4),
                rows[0].Unit,
                rows.Length
            );
    }

    /// <summary>One logical result per event: the highest sequence seen.</summary>
    internal static Dictionary<string, ResultRecord> Logical(IEnumerable<ResultRecord> results) =>
        results
            .GroupBy(row => row.EventId, StringComparer.Ordinal)
            .Select(group => group.OrderByDescending(row => row.Sequence).First())
            .ToDictionary(row => row.ResultId, StringComparer.Ordinal);

    internal void Guard(LedgerScope scope, Guid requestedRelationshipId, string surface)
    {
        if (requestedRelationshipId == scope.RelationshipId)
            return;
        denials.Denied(surface, scope.TenantId, scope.RelationshipId, requestedRelationshipId);
        throw new MemoryScopeDeniedException();
    }

    private static string Id(string prefix, params string[] parts) =>
        prefix
        + "_"
        + Convert.ToHexStringLower(
            SHA256.HashData(Encoding.UTF8.GetBytes(string.Join('|', parts)))
        )[..16];
}
