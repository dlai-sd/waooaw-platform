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
public sealed record LedgerOptions(int MinimumScoreDays = 60, int DefaultScoreWindowDays = 90);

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
    LedgerOptions? options = null
)
{
    private static readonly Regex SkillPattern = new(
        "^[A-Za-z0-9_.-]{1,100}$",
        RegexOptions.Compiled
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
        return row;
    }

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
        await store.AddLessonAsync(scope, row, ct);
        return row;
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

        var results = await store.ResultsAsync(scope, ct);
        var same = results.FirstOrDefault(row =>
            row.EventId == input.EventId && row.Sequence == input.Sequence
        );
        if (same is not null)
            return new ResultOutcome(
                same.ResultId,
                true,
                false,
                same.PredictionMissing,
                null,
                null
            );
        var superseded = results.Any(row =>
            row.EventId == input.EventId && row.Sequence > input.Sequence
        );
        var reconciliations = await store.ReconciliationsAsync(scope, ct);
        var target = FindPrediction(
            await store.PredictionsAsync(scope, ct),
            results,
            reconciliations,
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
        if (!await store.AddResultAsync(scope, row, ct))
            return new ResultOutcome(row.ResultId, true, false, row.PredictionMissing, null, null);
        if (superseded || target is null)
            return new ResultOutcome(row.ResultId, false, superseded, target is null, null, null);

        // Computed here from the stored range and the platform's value; nothing the skill said can change it.
        var error =
            input.Value > target.High ? input.Value - target.High
            : input.Value < target.Low ? input.Value - target.Low
            : 0m;
        var reconciliation = new ReconciliationRecord(
            Id("rc", target.PredictionId, row.ResultId),
            target.PredictionId,
            row.ResultId,
            error == 0m,
            error,
            now
        );
        await store.AddReconciliationAsync(scope, reconciliation, ct);
        return new ResultOutcome(row.ResultId, false, false, false, reconciliation, null);
    }

    private static PredictionRecord? FindPrediction(
        IReadOnlyList<PredictionRecord> predictions,
        IReadOnlyList<ResultRecord> results,
        IReadOnlyList<ReconciliationRecord> reconciliations,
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
        return predictions
            .Where(row =>
                row.Metric == input.Metric
                && !answered.Contains(row.PredictionId)
                && row.CreatedAt <= input.MeasuredAt
                && input.MeasuredAt <= row.CreatedAt.AddDays(row.HorizonDays)
            )
            .OrderByDescending(row => row.CreatedAt)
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
        var reconciled = (await store.ReconciliationsAsync(scope, ct))
            .Where(row =>
                predictions.ContainsKey(row.PredictionId) && logical.ContainsKey(row.ResultId)
            )
            .Select(row =>
            {
                var prediction = predictions[row.PredictionId];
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
                    measures ? goal!.Revision : null
                );
            })
            .OrderByDescending(row => row.ComputedAt)
            .ToArray();
        var lessons = (await store.LessonsAsync(scope, ct))
            .Where(row => row.SkillId == skill)
            .OrderByDescending(row => row.CreatedAt)
            .Take(20)
            .ToArray();
        return new LedgerContext(
            skill,
            lessons,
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
        var independent = (await store.ReconciliationsAsync(scope, ct))
            .Where(row =>
                logical.TryGetValue(row.ResultId, out var result)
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
