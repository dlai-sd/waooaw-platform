// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §5.2 and §7 (ledger records, row security by relationship)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R034, WC213-R036, WC213-R037, WC213-R041, WC213-R042, WC213-R043
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Text.Json;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>
/// The append-only ledger. A row is added and never changed. Every call names the relationship, and the store reads and writes that
/// relationship's rows only.
/// </summary>
public interface ILedgerStore
{
    /// <summary>False when the prediction id already exists (an idempotent replay).</summary>
    Task<bool> AddPredictionAsync(LedgerScope scope, PredictionRecord row, CancellationToken ct);

    /// <summary>False when this event and sequence were already recorded.</summary>
    Task<bool> AddResultAsync(LedgerScope scope, ResultRecord row, CancellationToken ct);

    Task<bool> AddReconciliationAsync(
        LedgerScope scope,
        ReconciliationRecord row,
        CancellationToken ct
    );

    Task<bool> AddLessonAsync(LedgerScope scope, LessonRecord row, CancellationToken ct);

    Task<IReadOnlyList<PredictionRecord>> PredictionsAsync(LedgerScope scope, CancellationToken ct);

    Task<IReadOnlyList<ResultRecord>> ResultsAsync(LedgerScope scope, CancellationToken ct);

    Task<IReadOnlyList<ReconciliationRecord>> ReconciliationsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>Lessons that may be used: erased lessons, and lessons hidden by a withdrawn or missing consent when the gate is on, are not returned.</summary>
    Task<IReadOnlyList<LessonRecord>> LessonsAsync(LedgerScope scope, CancellationToken ct);

    /// <summary>The evidence export: every lesson of the relationship, an erased one shown as erased with no text.</summary>
    Task<IReadOnlyList<LessonRecord>> LessonsForExportAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>ERASED, ALREADY_ERASED, NOT_FOUND or LEGACY_INLINE_TEXT (a lesson whose text is still in the append-only ledger row cannot be erased selectively).</summary>
    Task<string> EraseLessonAsync(
        LedgerScope scope,
        string lessonId,
        string reason,
        string requestedBy,
        CancellationToken ct
    );

    Task RecordLearningConsentAsync(
        LedgerScope scope,
        string state,
        string recordedBy,
        CancellationToken ct
    );

    Task<IReadOnlyList<LearningConsentEvent>> LearningConsentEventsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>Keeps what a prediction, result or lesson is about beside it (kind: prediction, result or lesson). False on a replay.</summary>
    Task<bool> AddIdentityAsync(
        LedgerScope scope,
        string kind,
        string recordId,
        MatchIdentity identity,
        CancellationToken ct
    );

    /// <summary>Every identity of the relationship, keyed <c>kind:recordId</c>.</summary>
    Task<IReadOnlyDictionary<string, MatchIdentity>> IdentitiesAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>ADDED, REPLAY (the same successor again) or FORK (the reconciliation already has a different successor, or the link is invalid). Never changes an existing row.</summary>
    Task<string> AddChainLinkAsync(
        LedgerScope scope,
        ReconciliationRecord successor,
        ChainLink link,
        CancellationToken ct
    );

    Task<IReadOnlyList<ChainLink>> ChainLinksAsync(LedgerScope scope, CancellationToken ct);

    /// <summary>A governed comparison between two revisions of one goal (WC231-R008). False when the same comparison already exists. Nothing here validates authority; the service does.</summary>
    Task<bool> AddGovernedComparisonAsync(
        LedgerScope scope,
        GovernedComparison comparison,
        CancellationToken ct
    );

    /// <summary>Records that the owner was shown these reconciled figures (WC231-R009). Returns how many were new.</summary>
    Task<int> AddFiguresShownAsync(
        LedgerScope scope,
        IReadOnlyList<string> reconciliationIds,
        CancellationToken ct
    );

    Task<IReadOnlySet<string>> FiguresShownAsync(LedgerScope scope, CancellationToken ct);

    /// <summary>
    /// Records that these lessons were applied to this piece of work (WC229-R047). Only lessons of this relationship are recorded: an id that is not one of its
    /// lessons is skipped, never recorded for another relationship. Idempotent per lesson and work reference. Returns how many were new.
    /// </summary>
    Task<int> AddLessonApplicationsAsync(
        LedgerScope scope,
        IReadOnlyList<string> lessonIds,
        string workRef,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task<IReadOnlyList<LessonApplicationRecord>> LessonApplicationsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>
    /// Records that the work a lesson was applied to was actually executed, from the authoritative execution receipt (WC229-R047). Only a work reference that has an application in this
    /// relationship is recorded; the first execution reference for a work reference stands and a repeat changes nothing. Returns whether it was new.
    /// </summary>
    Task<bool> AddApplicationExecutionAsync(
        LedgerScope scope,
        string workRef,
        string executionRef,
        DateTimeOffset at,
        CancellationToken ct
    );

    /// <summary>The executed work references of this relationship with the execution reference each was recorded under.</summary>
    Task<IReadOnlyDictionary<string, string>> ApplicationExecutionsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>Records one assertion about a lesson of this relationship (WC229-R046), once. False when the lesson is not one of this relationship's or the same assertion was already recorded.</summary>
    Task<bool> AddLessonAssertionAsync(
        LedgerScope scope,
        string lessonId,
        string assertion,
        string value,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task<IReadOnlyList<LessonAssertion>> LessonAssertionsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>Makes sure each of these corrections is an obligation to the owner (idempotent: one per successor). Returns how many were new.</summary>
    Task<int> EnsureCorrectionObligationsAsync(
        LedgerScope scope,
        IReadOnlyList<string> successorReconciliationIds,
        CancellationToken ct
    );

    Task<IReadOnlyList<string>> CorrectionObligationsAsync(LedgerScope scope, CancellationToken ct);

    /// <summary>
    /// Records one attempt to tell the owner. DELIVERED is recorded only after the notice was accepted by the alert machinery, and only once per obligation (a
    /// second DELIVERED returns false and changes nothing); FAILED and REFUSED leave the obligation pending for a retry.
    /// </summary>
    Task<bool> AddCorrectionAttemptAsync(
        LedgerScope scope,
        CorrectionAttempt attempt,
        CancellationToken ct
    );

    Task<IReadOnlyList<CorrectionAttempt>> CorrectionAttemptsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    Task<IReadOnlyList<GovernedComparison>> GovernedComparisonsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    /// <summary>
    /// One transaction for a result, its identity and the reconciliation it produces (WC231-R010): all are stored or none. False when the result already existed
    /// (nothing is then written). A reconciliation on its own, for repairing a result stored without one, goes through <see cref="AddReconciliationAsync"/>.
    /// </summary>
    Task<bool> AddResultWithReconciliationAsync(
        LedgerScope scope,
        ResultRecord result,
        MatchIdentity? identity,
        ReconciliationRecord? reconciliation,
        CancellationToken ct
    );

    /// <summary>Public benchmark rows. They hold no customer data and have no relationship.</summary>
    Task<IReadOnlyList<BenchmarkRow>> BenchmarksAsync(
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    );
}

public sealed class InMemoryLedgerStore : ILedgerStore, ICorrectionObligationDirectory
{
    private readonly object gate = new();
    private readonly List<(LedgerScope Scope, PredictionRecord Row)> predictions = [];
    private readonly List<(LedgerScope Scope, ResultRecord Row)> results = [];
    private readonly List<(LedgerScope Scope, ReconciliationRecord Row)> reconciliations = [];
    private readonly List<(LedgerScope Scope, LessonRecord Row)> lessons = [];
    private readonly HashSet<(LedgerScope Scope, string LessonId)> erasedLessons = [];
    private readonly List<(LedgerScope Scope, LearningConsentEvent Row)> consents = [];
    private long consentEpoch;
    private readonly List<BenchmarkRow> benchmarks = [];

    public void AddBenchmark(BenchmarkRow row)
    {
        lock (gate)
            benchmarks.Add(row);
    }

    public Task<bool> AddPredictionAsync(
        LedgerScope scope,
        PredictionRecord row,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (predictions.Any(pair => pair.Row.PredictionId == row.PredictionId))
                return Task.FromResult(false);
            predictions.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<bool> AddResultAsync(LedgerScope scope, ResultRecord row, CancellationToken ct)
    {
        lock (gate)
        {
            if (
                results.Any(pair =>
                    pair.Scope == scope
                    && pair.Row.EventId == row.EventId
                    && pair.Row.Sequence == row.Sequence
                )
            )
                return Task.FromResult(false);
            results.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<bool> AddReconciliationAsync(
        LedgerScope scope,
        ReconciliationRecord row,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (
                reconciliations.Any(pair =>
                    pair.Row.PredictionId == row.PredictionId && pair.Row.ResultId == row.ResultId
                )
            )
                return Task.FromResult(false);
            reconciliations.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<bool> AddLessonAsync(LedgerScope scope, LessonRecord row, CancellationToken ct)
    {
        lock (gate)
        {
            if (EnforceConsent && !ConsentGranted(scope))
                return Task.FromResult(false);
            if (lessons.Any(pair => pair.Row.LessonId == row.LessonId))
                return Task.FromResult(false);
            lessons.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<PredictionRecord>> PredictionsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(predictions, scope, row => row.CreatedAt));

    public Task<IReadOnlyList<ResultRecord>> ResultsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(results, scope, row => row.RecordedAt));

    public Task<IReadOnlyList<ReconciliationRecord>> ReconciliationsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(reconciliations, scope, row => row.ComputedAt));

    public Task<IReadOnlyList<LessonRecord>> LessonsAsync(LedgerScope scope, CancellationToken ct)
    {
        lock (gate)
        {
            var allowed = !EnforceConsent || ConsentGranted(scope);
            return Task.FromResult<IReadOnlyList<LessonRecord>>(
                allowed
                    ? Read(lessons, scope, row => row.CreatedAt)
                        .Where(row => !erasedLessons.Contains((scope, row.LessonId)))
                        .ToArray()
                    : []
            );
        }
    }

    public Task<IReadOnlyList<LessonRecord>> LessonsForExportAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<LessonRecord>>(
                Read(lessons, scope, row => row.CreatedAt)
                    .Select(row =>
                        erasedLessons.Contains((scope, row.LessonId))
                            ? row with
                            {
                                Text = string.Empty,
                                Hypothesis = null,
                                Outcome = null,
                                Erased = true,
                            }
                            : row
                    )
                    .ToArray()
            );
    }

    public Task<string> EraseLessonAsync(
        LedgerScope scope,
        string lessonId,
        string reason,
        string requestedBy,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (!lessons.Any(pair => pair.Scope == scope && pair.Row.LessonId == lessonId))
                return Task.FromResult("NOT_FOUND");
            return Task.FromResult(
                erasedLessons.Add((scope, lessonId)) ? "ERASED" : "ALREADY_ERASED"
            );
        }
    }

    public Task RecordLearningConsentAsync(
        LedgerScope scope,
        string state,
        string recordedBy,
        CancellationToken ct
    )
    {
        lock (gate)
            consents.Add(
                (
                    scope,
                    new LearningConsentEvent(
                        state,
                        ++consentEpoch,
                        recordedBy,
                        DateTimeOffset.UtcNow
                    )
                )
            );
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<LearningConsentEvent>> LearningConsentEventsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<LearningConsentEvent>>(
                consents
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Row)
                    .OrderBy(e => e.Epoch)
                    .ToArray()
            );
    }

    /// <summary>When true, a relationship without a granted latest consent event has no usable lessons (the in-memory twin of the database gate).</summary>
    public bool EnforceConsent { get; set; }

    private bool ConsentGranted(LedgerScope scope) =>
        consents
            .Where(pair => pair.Scope == scope)
            .OrderByDescending(pair => pair.Row.Epoch)
            .FirstOrDefault()
            .Row?.State == "GRANTED";

    private readonly Dictionary<(LedgerScope Scope, string Key), MatchIdentity> identities = [];
    private readonly List<(LedgerScope Scope, ChainLink Link)> chain = [];

    public Task<bool> AddIdentityAsync(
        LedgerScope scope,
        string kind,
        string recordId,
        MatchIdentity identity,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(identities.TryAdd((scope, $"{kind}:{recordId}"), identity));
    }

    public Task<IReadOnlyDictionary<string, MatchIdentity>> IdentitiesAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyDictionary<string, MatchIdentity>>(
                identities
                    .Where(pair => pair.Key.Scope == scope)
                    .ToDictionary(pair => pair.Key.Key, pair => pair.Value)
            );
    }

    public Task<string> AddChainLinkAsync(
        LedgerScope scope,
        ReconciliationRecord successor,
        ChainLink link,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var known = reconciliations
                .Where(pair => pair.Scope == scope)
                .Select(pair => pair.Row)
                .ToArray();
            var original = known.FirstOrDefault(row =>
                row.ReconciliationId == link.SupersedesReconciliationId
            );
            if (
                original is null
                || successor.PredictionId != original.PredictionId
                || link.ReconciliationId != successor.ReconciliationId
            )
                return Task.FromResult("FORK");
            if (
                chain.Any(pair =>
                    pair.Scope == scope
                    && pair.Link.ReconciliationId == link.ReconciliationId
                    && pair.Link.SupersedesReconciliationId == link.SupersedesReconciliationId
                )
            )
                return Task.FromResult("REPLAY");
            if (
                chain.Any(pair =>
                    pair.Scope == scope
                    && pair.Link.SupersedesReconciliationId == link.SupersedesReconciliationId
                )
            )
                return Task.FromResult("FORK");
            reconciliations.Add((scope, successor));
            chain.Add((scope, link));
            return Task.FromResult("ADDED");
        }
    }

    public Task<IReadOnlyList<ChainLink>> ChainLinksAsync(LedgerScope scope, CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<ChainLink>>(
                chain.Where(pair => pair.Scope == scope).Select(pair => pair.Link).ToArray()
            );
    }

    private readonly HashSet<(LedgerScope Scope, string Id)> figuresShown = [];
    private readonly HashSet<(LedgerScope Scope, string Id)> correctionObligations = [];
    private readonly List<(LedgerScope Scope, CorrectionAttempt Attempt)> correctionAttempts = [];

    public Task<int> EnsureCorrectionObligationsAsync(
        LedgerScope scope,
        IReadOnlyList<string> successorReconciliationIds,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                successorReconciliationIds.Count(id => correctionObligations.Add((scope, id)))
            );
    }

    public Task<IReadOnlyList<string>> CorrectionObligationsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<string>>(
                correctionObligations
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Id)
                    .Order(StringComparer.Ordinal)
                    .ToArray()
            );
    }

    public Task<bool> AddCorrectionAttemptAsync(
        LedgerScope scope,
        CorrectionAttempt attempt,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (!correctionObligations.Contains((scope, attempt.SuccessorReconciliationId)))
                return Task.FromResult(false);
            if (
                attempt.Outcome == CorrectionOutcomes.Delivered
                && correctionAttempts.Any(pair =>
                    pair.Scope == scope
                    && pair.Attempt.SuccessorReconciliationId == attempt.SuccessorReconciliationId
                    && pair.Attempt.Outcome == CorrectionOutcomes.Delivered
                )
            )
                return Task.FromResult(false);
            correctionAttempts.Add((scope, attempt));
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<CorrectionAttempt>> CorrectionAttemptsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<CorrectionAttempt>>(
                correctionAttempts
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Attempt)
                    .OrderBy(a => a.At)
                    .ToArray()
            );
    }

    public Task<IReadOnlyList<PendingCorrection>> PendingAsync(
        int limit,
        TimeSpan retryAfter,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var pending = correctionObligations
                .Where(pair =>
                {
                    var own = correctionAttempts
                        .Where(a =>
                            a.Scope == pair.Scope && a.Attempt.SuccessorReconciliationId == pair.Id
                        )
                        .Select(a => a.Attempt)
                        .ToArray();
                    return !own.Any(a => a.Outcome == CorrectionOutcomes.Delivered)
                        && !own.Any(a => a.At > now - retryAfter);
                })
                .OrderBy(pair => pair.Id, StringComparer.Ordinal)
                .Take(Math.Clamp(limit, 1, 500))
                .Select(pair => new PendingCorrection(
                    pair.Scope,
                    pair.Id,
                    correctionAttempts.Count(a =>
                        a.Scope == pair.Scope && a.Attempt.SuccessorReconciliationId == pair.Id
                    )
                ))
                .ToArray();
            return Task.FromResult<IReadOnlyList<PendingCorrection>>(pending);
        }
    }

    private readonly List<(LedgerScope Scope, LessonApplicationRecord Row)> applications = [];

    public Task<int> AddLessonApplicationsAsync(
        LedgerScope scope,
        IReadOnlyList<string> lessonIds,
        string workRef,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var added = 0;
            foreach (var id in lessonIds.Distinct(StringComparer.Ordinal))
            {
                if (
                    !lessons.Any(pair => pair.Scope == scope && pair.Row.LessonId == id)
                    || applications.Any(pair =>
                        pair.Scope == scope
                        && pair.Row.LessonId == id
                        && pair.Row.WorkRef == workRef
                    )
                )
                    continue;
                applications.Add((scope, new LessonApplicationRecord(id, workRef, at)));
                added++;
            }
            return Task.FromResult(added);
        }
    }

    private readonly List<(LedgerScope Scope, LessonAssertion Row)> assertions = [];

    public Task<bool> AddLessonAssertionAsync(
        LedgerScope scope,
        string lessonId,
        string assertion,
        string value,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (
                !lessons.Any(pair => pair.Scope == scope && pair.Row.LessonId == lessonId)
                || assertions.Any(pair =>
                    pair.Scope == scope
                    && pair.Row.LessonId == lessonId
                    && pair.Row.Assertion == assertion
                    && pair.Row.Value == value
                )
            )
                return Task.FromResult(false);
            assertions.Add((scope, new LessonAssertion(lessonId, assertion, value, at)));
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<LessonAssertion>> LessonAssertionsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<LessonAssertion>>(
                assertions
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Row)
                    .OrderBy(row => row.RecordedAt)
                    .ToArray()
            );
    }

    private readonly Dictionary<(LedgerScope Scope, string WorkRef), string> executions = [];

    public Task<bool> AddApplicationExecutionAsync(
        LedgerScope scope,
        string workRef,
        string executionRef,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                applications.Any(pair => pair.Scope == scope && pair.Row.WorkRef == workRef)
                    && executions.TryAdd((scope, workRef), executionRef)
            );
    }

    public Task<IReadOnlyDictionary<string, string>> ApplicationExecutionsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyDictionary<string, string>>(
                executions
                    .Where(pair => pair.Key.Scope == scope)
                    .ToDictionary(
                        pair => pair.Key.WorkRef,
                        pair => pair.Value,
                        StringComparer.Ordinal
                    )
            );
    }

    public Task<IReadOnlyList<LessonApplicationRecord>> LessonApplicationsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<LessonApplicationRecord>>(
                applications
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Row)
                    .OrderBy(row => row.AppliedAt)
                    .ToArray()
            );
    }

    public Task<int> AddFiguresShownAsync(
        LedgerScope scope,
        IReadOnlyList<string> reconciliationIds,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(reconciliationIds.Count(id => figuresShown.Add((scope, id))));
    }

    public Task<IReadOnlySet<string>> FiguresShownAsync(LedgerScope scope, CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult<IReadOnlySet<string>>(
                figuresShown
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Id)
                    .ToHashSet(StringComparer.Ordinal)
            );
    }

    private readonly List<(LedgerScope Scope, GovernedComparison Row)> governedComparisons = [];

    public Task<bool> AddGovernedComparisonAsync(
        LedgerScope scope,
        GovernedComparison comparison,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (
                governedComparisons.Any(pair =>
                    pair.Scope == scope
                    && pair.Row.GoalId == comparison.GoalId
                    && pair.Row.FromRevision == comparison.FromRevision
                    && pair.Row.ToRevision == comparison.ToRevision
                )
            )
                return Task.FromResult(false);
            governedComparisons.Add((scope, comparison));
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<GovernedComparison>> GovernedComparisonsAsync(
        LedgerScope scope,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<GovernedComparison>>(
                governedComparisons
                    .Where(pair => pair.Scope == scope)
                    .Select(pair => pair.Row)
                    .ToArray()
            );
    }

    public Task<bool> AddResultWithReconciliationAsync(
        LedgerScope scope,
        ResultRecord result,
        MatchIdentity? identity,
        ReconciliationRecord? reconciliation,
        CancellationToken ct
    )
    {
        // One lock covers the check and every write, as the database transaction does: a lost race stores nothing.
        lock (gate)
        {
            if (
                reconciliation is not null
                && reconciliations.Any(pair =>
                    pair.Scope == scope
                    && pair.Row.PredictionId == reconciliation.PredictionId
                    && !chain.Any(link =>
                        link.Scope == scope
                        && link.Link.ReconciliationId == pair.Row.ReconciliationId
                    )
                    && results.Any(known =>
                        known.Scope == scope
                        && known.Row.ResultId == pair.Row.ResultId
                        && known.Row.EventId != result.EventId
                    )
                )
            )
                throw new OriginalAlreadyReconciledException();
            if (!AddResultAsync(scope, result, ct).GetAwaiter().GetResult())
                return Task.FromResult(false);
            if (identity is not null)
                AddIdentityAsync(scope, "result", result.ResultId, identity, ct)
                    .GetAwaiter()
                    .GetResult();
            if (reconciliation is not null)
                AddReconciliationAsync(scope, reconciliation, ct).GetAwaiter().GetResult();
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<BenchmarkRow>> BenchmarksAsync(
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<BenchmarkRow>>(
                benchmarks
                    .Where(row =>
                        row.Domain == domain
                        && row.Metric == metric
                        && (
                            row.City is null
                            || string.Equals(row.City, city, StringComparison.OrdinalIgnoreCase)
                        )
                    )
                    .ToArray()
            );
    }

    private IReadOnlyList<T> Read<T>(
        List<(LedgerScope Scope, T Row)> rows,
        LedgerScope scope,
        Func<T, DateTimeOffset> order
    )
    {
        lock (gate)
            return rows.Where(pair => pair.Scope == scope)
                .Select(pair => pair.Row)
                .OrderBy(order)
                .ToArray();
    }
}

public sealed class PostgresLedgerStore(string connectionString, bool lessonPayloadStore = false)
    : ILedgerStore
{
    private async Task<T> InScopeAsync<T>(
        LedgerScope scope,
        Func<NpgsqlConnection, NpgsqlTransaction, Task<T>> work,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            scope.TenantId,
            scope.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            var value = await work(connection, transaction);
            await transaction.CommitAsync(ct);
            return value;
        }
    }

    private static NpgsqlCommand Command(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        string sql,
        LedgerScope scope
    )
    {
        var command = new NpgsqlCommand(sql, connection, transaction);
        command.Parameters.AddWithValue("t", scope.TenantId);
        command.Parameters.AddWithValue("r", scope.RelationshipId);
        return command;
    }

    public Task<bool> AddPredictionAsync(
        LedgerScope scope,
        PredictionRecord row,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_predictions (prediction_id, tenant_id, relationship_id, skill_id, skill_version, operation, invocation_id, metric, low, high, unit, confidence, horizon_days, basis, created_at) "
                        + "VALUES (@id,@t,@r,@skill,@ver,@op,@inv,@metric,@low,@high,@unit,@conf,@horizon,@basis::jsonb,@at) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.PredictionId);
                insert.Parameters.AddWithValue("skill", row.SkillId);
                insert.Parameters.AddWithValue("ver", (object?)row.SkillVersion ?? DBNull.Value);
                insert.Parameters.AddWithValue("op", (object?)row.Operation ?? DBNull.Value);
                insert.Parameters.AddWithValue("inv", (object?)row.InvocationId ?? DBNull.Value);
                insert.Parameters.AddWithValue("metric", row.Metric);
                insert.Parameters.AddWithValue("low", row.Low);
                insert.Parameters.AddWithValue("high", row.High);
                insert.Parameters.AddWithValue("unit", row.Unit);
                insert.Parameters.AddWithValue("conf", row.Confidence);
                insert.Parameters.AddWithValue("horizon", row.HorizonDays);
                insert.Parameters.AddWithValue("basis", JsonSerializer.Serialize(row.Basis));
                insert.Parameters.AddWithValue("at", row.CreatedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<bool> AddResultAsync(LedgerScope scope, ResultRecord row, CancellationToken ct) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_results (result_id, tenant_id, relationship_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation, prediction_missing, recorded_at) "
                        + "VALUES (@id,@t,@r,@event,@seq,@metric,@value,@unit,@at,@source,@work,@evidence,@deriv,@missing,@rec) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.ResultId);
                insert.Parameters.AddWithValue("event", row.EventId);
                insert.Parameters.AddWithValue("seq", row.Sequence);
                insert.Parameters.AddWithValue("metric", row.Metric);
                insert.Parameters.AddWithValue("value", row.Value);
                insert.Parameters.AddWithValue("unit", row.Unit);
                insert.Parameters.AddWithValue("at", row.MeasuredAt);
                insert.Parameters.AddWithValue("source", row.Source);
                insert.Parameters.AddWithValue("work", row.WorkItemId);
                insert.Parameters.AddWithValue("evidence", row.EvidenceId);
                insert.Parameters.AddWithValue("deriv", row.Derivation);
                insert.Parameters.AddWithValue("missing", row.PredictionMissing);
                insert.Parameters.AddWithValue("rec", row.RecordedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<bool> AddReconciliationAsync(
        LedgerScope scope,
        ReconciliationRecord row,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_reconciliations (reconciliation_id, tenant_id, relationship_id, prediction_id, result_id, in_range, error_size, computed_at) "
                        + "VALUES (@id,@t,@r,@prediction,@result,@in,@err,@at) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.ReconciliationId);
                insert.Parameters.AddWithValue("prediction", row.PredictionId);
                insert.Parameters.AddWithValue("result", row.ResultId);
                insert.Parameters.AddWithValue("in", row.InRange);
                insert.Parameters.AddWithValue("err", row.ErrorSize);
                insert.Parameters.AddWithValue("at", row.ComputedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<bool> AddLessonAsync(LedgerScope scope, LessonRecord row, CancellationToken ct) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                if (lessonPayloadStore)
                {
                    await using var allowed = Command(
                        connection,
                        transaction,
                        "SELECT business.wc231_learning_allowed(@t,@r)",
                        scope
                    );
                    if (await allowed.ExecuteScalarAsync(ct) is not true)
                        return false;
                }
                var payloadRef = lessonPayloadStore ? Guid.NewGuid() : (Guid?)null;
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_lessons (lesson_id, tenant_id, relationship_id, skill_id, lesson_text, hypothesis, outcome, created_from_reconciliation_id, created_at"
                        + (lessonPayloadStore ? ", payload_ref_id) " : ") ")
                        + "VALUES (@id,@t,@r,@skill,@text,@hyp,@out,@rec,@at"
                        + (
                            lessonPayloadStore
                                ? ",@ref) ON CONFLICT DO NOTHING"
                                : ") ON CONFLICT DO NOTHING"
                        ),
                    scope
                );
                insert.Parameters.AddWithValue("id", row.LessonId);
                insert.Parameters.AddWithValue("skill", row.SkillId);
                insert.Parameters.AddWithValue(
                    "text",
                    payloadRef is null ? row.Text : (object)DBNull.Value
                );
                insert.Parameters.AddWithValue(
                    "hyp",
                    payloadRef is null ? (object?)row.Hypothesis ?? DBNull.Value : DBNull.Value
                );
                insert.Parameters.AddWithValue(
                    "out",
                    payloadRef is null ? (object?)row.Outcome ?? DBNull.Value : DBNull.Value
                );
                insert.Parameters.AddWithValue(
                    "rec",
                    (object?)row.CreatedFromReconciliationId ?? DBNull.Value
                );
                insert.Parameters.AddWithValue("at", row.CreatedAt);
                if (payloadRef is not null)
                    insert.Parameters.AddWithValue(
                        "ref",
                        NpgsqlTypes.NpgsqlDbType.Uuid,
                        payloadRef.Value
                    );
                if (await insert.ExecuteNonQueryAsync(ct) == 0)
                    return false;
                if (payloadRef is not null)
                {
                    // The digest lives only in the erasable payload, so erasing the payload erases it too.
                    await using var payload = Command(
                        connection,
                        transaction,
                        "INSERT INTO payload_store.lesson_payloads (payload_ref_id, tenant_id, relationship_id, lesson_id, lesson_text, hypothesis, outcome, text_digest, created_at) "
                            + "VALUES (@ref,@t,@r,@id,@text,@hyp,@out,@digest,@at)",
                        scope
                    );
                    payload.Parameters.AddWithValue("ref", payloadRef.Value);
                    payload.Parameters.AddWithValue("id", row.LessonId);
                    payload.Parameters.AddWithValue("text", row.Text);
                    payload.Parameters.AddWithValue("hyp", (object?)row.Hypothesis ?? DBNull.Value);
                    payload.Parameters.AddWithValue("out", (object?)row.Outcome ?? DBNull.Value);
                    payload.Parameters.AddWithValue(
                        "digest",
                        Convert.ToHexString(
                            System.Security.Cryptography.SHA256.HashData(
                                System.Text.Encoding.UTF8.GetBytes(row.Text)
                            )
                        )
                    );
                    payload.Parameters.AddWithValue("at", row.CreatedAt);
                    await payload.ExecuteNonQueryAsync(ct);
                }
                return true;
            },
            ct
        );

    public Task<IReadOnlyList<PredictionRecord>> PredictionsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<PredictionRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT prediction_id, skill_id, skill_version, operation, invocation_id, metric, low, high, unit, confidence, horizon_days, basis::text, created_at "
                        + "FROM business.ledger_predictions WHERE tenant_id=@t AND relationship_id=@r ORDER BY created_at, prediction_id",
                    scope
                );
                var rows = new List<PredictionRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new PredictionRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.IsDBNull(2) ? null : reader.GetString(2),
                            reader.IsDBNull(3) ? null : reader.GetString(3),
                            reader.IsDBNull(4) ? null : reader.GetString(4),
                            reader.GetString(5),
                            reader.GetDecimal(6),
                            reader.GetDecimal(7),
                            reader.GetString(8),
                            reader.GetString(9),
                            reader.GetInt32(10),
                            JsonSerializer.Deserialize<string[]>(reader.GetString(11)) ?? [],
                            reader.GetFieldValue<DateTimeOffset>(12)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<ResultRecord>> ResultsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<ResultRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT result_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation, prediction_missing, recorded_at "
                        + "FROM business.ledger_results WHERE tenant_id=@t AND relationship_id=@r ORDER BY recorded_at, result_id",
                    scope
                );
                var rows = new List<ResultRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new ResultRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetInt64(2),
                            reader.GetString(3),
                            reader.GetDecimal(4),
                            reader.GetString(5),
                            reader.GetFieldValue<DateTimeOffset>(6),
                            reader.GetString(7),
                            reader.GetString(8),
                            reader.GetString(9),
                            reader.GetString(10),
                            reader.GetBoolean(11),
                            reader.GetFieldValue<DateTimeOffset>(12)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<ReconciliationRecord>> ReconciliationsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<ReconciliationRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT reconciliation_id, prediction_id, result_id, in_range, error_size, computed_at "
                        + "FROM business.ledger_reconciliations WHERE tenant_id=@t AND relationship_id=@r ORDER BY computed_at, reconciliation_id",
                    scope
                );
                var rows = new List<ReconciliationRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new ReconciliationRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetString(2),
                            reader.GetBoolean(3),
                            reader.GetDecimal(4),
                            reader.GetFieldValue<DateTimeOffset>(5)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<LessonRecord>> LessonsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => ReadLessonsAsync(scope, forExport: false, ct);

    public Task<IReadOnlyList<LessonRecord>> LessonsForExportAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => ReadLessonsAsync(scope, forExport: true, ct);

    private Task<IReadOnlyList<LessonRecord>> ReadLessonsAsync(
        LedgerScope scope,
        bool forExport,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<LessonRecord>>(
            scope,
            async (connection, transaction) =>
            {
                var sql = lessonPayloadStore
                    ? "SELECT l.lesson_id, l.skill_id, COALESCE(p.lesson_text, l.lesson_text, ''), COALESCE(p.hypothesis, l.hypothesis), COALESCE(p.outcome, l.outcome), "
                        + "l.created_from_reconciliation_id, l.created_at, "
                        + "EXISTS (SELECT 1 FROM business.ledger_lesson_erasure_events e WHERE e.tenant_id=l.tenant_id AND e.relationship_id=l.relationship_id AND e.lesson_id=l.lesson_id), "
                        + "(l.payload_ref_id IS NOT NULL AND p.lesson_text IS NOT NULL) OR (l.payload_ref_id IS NULL AND l.lesson_text IS NOT NULL AND business.wc231_learning_allowed(l.tenant_id, l.relationship_id)) "
                        + "FROM business.ledger_lessons l LEFT JOIN payload_store.lesson_payloads p ON p.payload_ref_id = l.payload_ref_id "
                        + "WHERE l.tenant_id=@t AND l.relationship_id=@r ORDER BY l.created_at, l.lesson_id"
                    : "SELECT lesson_id, skill_id, lesson_text, hypothesis, outcome, created_from_reconciliation_id, created_at, false, true "
                        + "FROM business.ledger_lessons WHERE tenant_id=@t AND relationship_id=@r ORDER BY created_at, lesson_id";
                await using var select = Command(connection, transaction, sql, scope);
                var rows = new List<LessonRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                {
                    var erased = reader.GetBoolean(7);
                    if (!forExport && (erased || !reader.GetBoolean(8)))
                        continue;
                    rows.Add(
                        new LessonRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            erased ? string.Empty : reader.GetString(2),
                            erased || reader.IsDBNull(3) ? null : reader.GetString(3),
                            erased || reader.IsDBNull(4) ? null : reader.GetString(4),
                            reader.IsDBNull(5) ? null : reader.GetString(5),
                            reader.GetFieldValue<DateTimeOffset>(6),
                            erased
                        )
                    );
                }
                return rows;
            },
            ct
        );

    public Task<string> EraseLessonAsync(
        LedgerScope scope,
        string lessonId,
        string reason,
        string requestedBy,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var erase = Command(
                    connection,
                    transaction,
                    "SELECT business.wc231_erase_lesson(@t,@r,@lesson,@reason,@by)",
                    scope
                );
                erase.Parameters.AddWithValue("lesson", lessonId);
                erase.Parameters.AddWithValue("reason", reason);
                erase.Parameters.AddWithValue("by", requestedBy);
                return (string)(await erase.ExecuteScalarAsync(ct))!;
            },
            ct
        );

    public Task RecordLearningConsentAsync(
        LedgerScope scope,
        string state,
        string recordedBy,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.learning_consent_events (tenant_id, relationship_id, state, recorded_by) VALUES (@t,@r,@state,@by)",
                    scope
                );
                insert.Parameters.AddWithValue("state", state);
                insert.Parameters.AddWithValue("by", recordedBy);
                await insert.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<IReadOnlyList<LearningConsentEvent>> LearningConsentEventsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<LearningConsentEvent>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT state, epoch, recorded_by, recorded_at FROM business.learning_consent_events WHERE tenant_id=@t AND relationship_id=@r ORDER BY epoch",
                    scope
                );
                var rows = new List<LearningConsentEvent>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new LearningConsentEvent(
                            reader.GetString(0),
                            reader.GetInt64(1),
                            reader.GetString(2),
                            reader.GetFieldValue<DateTimeOffset>(3)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<bool> AddIdentityAsync(
        LedgerScope scope,
        string kind,
        string recordId,
        MatchIdentity identity,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            (connection, transaction) =>
                InsertIdentityAsync(connection, transaction, scope, kind, recordId, identity, ct),
            ct
        );

    private static async Task<bool> InsertIdentityAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        LedgerScope scope,
        string kind,
        string recordId,
        MatchIdentity identity,
        CancellationToken ct
    )
    {
        await using var insert = Command(
            connection,
            transaction,
            "INSERT INTO business.ledger_match_identities (tenant_id, relationship_id, kind, record_id, identity) VALUES (@t,@r,@kind,@id,@identity::jsonb) ON CONFLICT DO NOTHING",
            scope
        );
        insert.Parameters.AddWithValue("kind", kind);
        insert.Parameters.AddWithValue("id", recordId);
        insert.Parameters.AddWithValue("identity", JsonSerializer.Serialize(identity));
        return await insert.ExecuteNonQueryAsync(ct) > 0;
    }

    public Task<IReadOnlyDictionary<string, MatchIdentity>> IdentitiesAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyDictionary<string, MatchIdentity>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT kind, record_id, identity::text FROM business.ledger_match_identities WHERE tenant_id=@t AND relationship_id=@r",
                    scope
                );
                var rows = new Dictionary<string, MatchIdentity>(StringComparer.Ordinal);
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    if (
                        JsonSerializer.Deserialize<MatchIdentity>(reader.GetString(2)) is
                        { } identity
                    )
                        rows[$"{reader.GetString(0)}:{reader.GetString(1)}"] = identity;
                return rows;
            },
            ct
        );

    public Task<string> AddChainLinkAsync(
        LedgerScope scope,
        ReconciliationRecord successor,
        ChainLink link,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var check = Command(
                    connection,
                    transaction,
                    "SELECT prediction_id FROM business.ledger_reconciliations WHERE tenant_id=@t AND relationship_id=@r AND reconciliation_id=@original",
                    scope
                );
                check.Parameters.AddWithValue("original", link.SupersedesReconciliationId);
                var predictionId = await check.ExecuteScalarAsync(ct) as string;
                if (
                    predictionId is null
                    || predictionId != successor.PredictionId
                    || link.ReconciliationId != successor.ReconciliationId
                )
                    return "FORK";
                await using var replay = Command(
                    connection,
                    transaction,
                    "SELECT supersedes_reconciliation_id, reconciliation_id FROM business.ledger_reconciliation_chain WHERE tenant_id=@t AND relationship_id=@r AND supersedes_reconciliation_id=@original",
                    scope
                );
                replay.Parameters.AddWithValue("original", link.SupersedesReconciliationId);
                await using (var reader = await replay.ExecuteReaderAsync(ct))
                    if (await reader.ReadAsync(ct))
                        return reader.GetString(1) == link.ReconciliationId ? "REPLAY" : "FORK";
                await using var insertRow = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_reconciliations (reconciliation_id, tenant_id, relationship_id, prediction_id, result_id, in_range, error_size, computed_at) "
                        + "VALUES (@id,@t,@r,@prediction,@result,@in,@err,@at)",
                    scope
                );
                insertRow.Parameters.AddWithValue("id", successor.ReconciliationId);
                insertRow.Parameters.AddWithValue("prediction", successor.PredictionId);
                insertRow.Parameters.AddWithValue("result", successor.ResultId);
                insertRow.Parameters.AddWithValue("in", successor.InRange);
                insertRow.Parameters.AddWithValue("err", successor.ErrorSize);
                insertRow.Parameters.AddWithValue("at", successor.ComputedAt);
                await insertRow.ExecuteNonQueryAsync(ct);
                await using var insertLink = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_reconciliation_chain (tenant_id, relationship_id, reconciliation_id, supersedes_reconciliation_id, reason, governed_by, recorded_at) "
                        + "VALUES (@t,@r,@id,@original,@reason,@by,@at)",
                    scope
                );
                insertLink.Parameters.AddWithValue("id", link.ReconciliationId);
                insertLink.Parameters.AddWithValue("original", link.SupersedesReconciliationId);
                insertLink.Parameters.AddWithValue("reason", link.Reason);
                insertLink.Parameters.AddWithValue("by", link.GovernedBy);
                insertLink.Parameters.AddWithValue("at", link.RecordedAt);
                await insertLink.ExecuteNonQueryAsync(ct);
                return "ADDED";
            },
            ct
        );

    public Task<IReadOnlyList<ChainLink>> ChainLinksAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<ChainLink>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT reconciliation_id, supersedes_reconciliation_id, reason, governed_by, recorded_at FROM business.ledger_reconciliation_chain WHERE tenant_id=@t AND relationship_id=@r ORDER BY recorded_at, reconciliation_id",
                    scope
                );
                var rows = new List<ChainLink>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new ChainLink(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetString(2),
                            reader.GetString(3),
                            reader.GetFieldValue<DateTimeOffset>(4)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<int> AddLessonApplicationsAsync(
        LedgerScope scope,
        IReadOnlyList<string> lessonIds,
        string workRef,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                var added = 0;
                foreach (var id in lessonIds.Distinct(StringComparer.Ordinal))
                {
                    // Only a lesson of this relationship is recorded: row security hides every other relationship's lessons from the select.
                    await using var insert = Command(
                        connection,
                        transaction,
                        "INSERT INTO business.ledger_lesson_applications (tenant_id, relationship_id, lesson_id, work_ref, applied_at) "
                            + "SELECT @t, @r, lesson_id, @work, @at FROM business.ledger_lessons WHERE tenant_id=@t AND relationship_id=@r AND lesson_id=@id "
                            + "ON CONFLICT DO NOTHING",
                        scope
                    );
                    insert.Parameters.AddWithValue("id", id);
                    insert.Parameters.AddWithValue("work", workRef);
                    insert.Parameters.AddWithValue("at", at);
                    added += await insert.ExecuteNonQueryAsync(ct);
                }
                return added;
            },
            ct
        );

    public Task<bool> AddLessonAssertionAsync(
        LedgerScope scope,
        string lessonId,
        string assertion,
        string value,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                // Only a lesson of this relationship is asserted about: row security hides every other relationship's lessons from the select.
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_lesson_assertions (tenant_id, relationship_id, lesson_id, assertion, assertion_value, recorded_at) "
                        + "SELECT @t, @r, lesson_id, @assertion, @value, @at FROM business.ledger_lessons WHERE tenant_id=@t AND relationship_id=@r AND lesson_id=@id "
                        + "ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", lessonId);
                insert.Parameters.AddWithValue("assertion", assertion);
                insert.Parameters.AddWithValue("value", value);
                insert.Parameters.AddWithValue("at", at);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<IReadOnlyList<LessonAssertion>> LessonAssertionsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<LessonAssertion>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT lesson_id, assertion, assertion_value, recorded_at FROM business.ledger_lesson_assertions WHERE tenant_id=@t AND relationship_id=@r ORDER BY recorded_at, lesson_id",
                    scope
                );
                var rows = new List<LessonAssertion>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new LessonAssertion(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetString(2),
                            reader.GetFieldValue<DateTimeOffset>(3)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<bool> AddApplicationExecutionAsync(
        LedgerScope scope,
        string workRef,
        string executionRef,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                // Only a work reference that has an application in this relationship is recorded: row security hides every other relationship's applications from the select.
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_lesson_application_executions (tenant_id, relationship_id, work_ref, execution_ref, executed_at) "
                        + "SELECT DISTINCT @t, @r, work_ref, @exec, @at FROM business.ledger_lesson_applications WHERE tenant_id=@t AND relationship_id=@r AND work_ref=@work "
                        + "ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("work", workRef);
                insert.Parameters.AddWithValue("exec", executionRef);
                insert.Parameters.AddWithValue("at", at);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<IReadOnlyDictionary<string, string>> ApplicationExecutionsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyDictionary<string, string>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT work_ref, execution_ref FROM business.ledger_lesson_application_executions WHERE tenant_id=@t AND relationship_id=@r",
                    scope
                );
                var rows = new Dictionary<string, string>(StringComparer.Ordinal);
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows[reader.GetString(0)] = reader.GetString(1);
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<LessonApplicationRecord>> LessonApplicationsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<LessonApplicationRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT lesson_id, work_ref, applied_at FROM business.ledger_lesson_applications WHERE tenant_id=@t AND relationship_id=@r ORDER BY applied_at, lesson_id",
                    scope
                );
                var rows = new List<LessonApplicationRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new LessonApplicationRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetFieldValue<DateTimeOffset>(2)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<int> AddFiguresShownAsync(
        LedgerScope scope,
        IReadOnlyList<string> reconciliationIds,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                var added = 0;
                foreach (var id in reconciliationIds)
                {
                    await using var insert = Command(
                        connection,
                        transaction,
                        "INSERT INTO business.ledger_figures_shown (tenant_id, relationship_id, reconciliation_id) VALUES (@t,@r,@id) ON CONFLICT DO NOTHING",
                        scope
                    );
                    insert.Parameters.AddWithValue("id", id);
                    added += await insert.ExecuteNonQueryAsync(ct);
                }
                return added;
            },
            ct
        );

    public Task<IReadOnlySet<string>> FiguresShownAsync(LedgerScope scope, CancellationToken ct) =>
        ReadIdSetAsync(
            scope,
            "SELECT reconciliation_id FROM business.ledger_figures_shown WHERE tenant_id=@t AND relationship_id=@r",
            ct
        );

    public Task<int> EnsureCorrectionObligationsAsync(
        LedgerScope scope,
        IReadOnlyList<string> successorReconciliationIds,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                var added = 0;
                foreach (var id in successorReconciliationIds)
                {
                    await using var insert = Command(
                        connection,
                        transaction,
                        "INSERT INTO business.ledger_correction_obligations (tenant_id, relationship_id, successor_reconciliation_id) VALUES (@t,@r,@id) ON CONFLICT DO NOTHING",
                        scope
                    );
                    insert.Parameters.AddWithValue("id", id);
                    added += await insert.ExecuteNonQueryAsync(ct);
                }
                return added;
            },
            ct
        );

    public async Task<IReadOnlyList<string>> CorrectionObligationsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        (
            await ReadIdSetAsync(
                scope,
                "SELECT successor_reconciliation_id FROM business.ledger_correction_obligations WHERE tenant_id=@t AND relationship_id=@r",
                ct
            )
        )
            .Order(StringComparer.Ordinal)
            .ToArray();

    public Task<bool> AddCorrectionAttemptAsync(
        LedgerScope scope,
        CorrectionAttempt attempt,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_correction_attempts (tenant_id, relationship_id, successor_reconciliation_id, outcome, error_code, alert_ref, attempted_at) "
                        + "SELECT @t,@r,@id,@outcome,@code,@alert,@at WHERE EXISTS (SELECT 1 FROM business.ledger_correction_obligations o WHERE o.tenant_id=@t AND o.relationship_id=@r AND o.successor_reconciliation_id=@id) "
                        + "ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", attempt.SuccessorReconciliationId);
                insert.Parameters.AddWithValue("outcome", attempt.Outcome);
                insert.Parameters.AddWithValue("code", (object?)attempt.ErrorCode ?? DBNull.Value);
                insert.Parameters.AddWithValue("alert", (object?)attempt.AlertRef ?? DBNull.Value);
                insert.Parameters.AddWithValue("at", attempt.At);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<IReadOnlyList<CorrectionAttempt>> CorrectionAttemptsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<CorrectionAttempt>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT successor_reconciliation_id, outcome, error_code, alert_ref, attempted_at FROM business.ledger_correction_attempts WHERE tenant_id=@t AND relationship_id=@r ORDER BY attempted_at, attempt_id",
                    scope
                );
                var rows = new List<CorrectionAttempt>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new CorrectionAttempt(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.IsDBNull(2) ? null : reader.GetString(2),
                            reader.IsDBNull(3) ? null : reader.GetString(3),
                            reader.GetFieldValue<DateTimeOffset>(4)
                        )
                    );
                return rows;
            },
            ct
        );

    private Task<IReadOnlySet<string>> ReadIdSetAsync(
        LedgerScope scope,
        string sql,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlySet<string>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(connection, transaction, sql, scope);
                var ids = new HashSet<string>(StringComparer.Ordinal);
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    ids.Add(reader.GetString(0));
                return ids;
            },
            ct
        );

    public Task<bool> AddGovernedComparisonAsync(
        LedgerScope scope,
        GovernedComparison comparison,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_governed_comparisons (tenant_id, relationship_id, goal_id, from_revision, to_revision, reason, governed_by) "
                        + "VALUES (@t,@r,@goal,@from,@to,@reason,@by) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("goal", comparison.GoalId);
                insert.Parameters.AddWithValue("from", comparison.FromRevision);
                insert.Parameters.AddWithValue("to", comparison.ToRevision);
                insert.Parameters.AddWithValue("reason", comparison.Reason);
                insert.Parameters.AddWithValue("by", comparison.GovernedBy);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<IReadOnlyList<GovernedComparison>> GovernedComparisonsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<GovernedComparison>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT goal_id, from_revision, to_revision, reason, governed_by FROM business.ledger_governed_comparisons WHERE tenant_id=@t AND relationship_id=@r ORDER BY recorded_at, goal_id, from_revision, to_revision",
                    scope
                );
                var rows = new List<GovernedComparison>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new GovernedComparison(
                            reader.GetString(0),
                            reader.GetInt32(1),
                            reader.GetInt32(2),
                            reader.GetString(3),
                            reader.GetString(4)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<bool> AddResultWithReconciliationAsync(
        LedgerScope scope,
        ResultRecord result,
        MatchIdentity? identity,
        ReconciliationRecord? reconciliation,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_results (result_id, tenant_id, relationship_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation, prediction_missing, recorded_at) "
                        + "VALUES (@id,@t,@r,@event,@seq,@metric,@value,@unit,@at,@source,@work,@evidence,@deriv,@missing,@rec) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", result.ResultId);
                insert.Parameters.AddWithValue("event", result.EventId);
                insert.Parameters.AddWithValue("seq", result.Sequence);
                insert.Parameters.AddWithValue("metric", result.Metric);
                insert.Parameters.AddWithValue("value", result.Value);
                insert.Parameters.AddWithValue("unit", result.Unit);
                insert.Parameters.AddWithValue("at", result.MeasuredAt);
                insert.Parameters.AddWithValue("source", result.Source);
                insert.Parameters.AddWithValue("work", result.WorkItemId);
                insert.Parameters.AddWithValue("evidence", result.EvidenceId);
                insert.Parameters.AddWithValue("deriv", result.Derivation);
                insert.Parameters.AddWithValue("missing", result.PredictionMissing);
                insert.Parameters.AddWithValue("rec", result.RecordedAt);
                if (await insert.ExecuteNonQueryAsync(ct) == 0)
                    return false;
                if (identity is not null)
                    await InsertIdentityAsync(
                        connection,
                        transaction,
                        scope,
                        "result",
                        result.ResultId,
                        identity,
                        ct
                    );
                if (reconciliation is not null)
                {
                    // One original reconciliation per prediction, even when two results race for it: the lock orders them and the later one stores its result only.
                    await using var lockCommand = new NpgsqlCommand(
                        "SELECT pg_advisory_xact_lock(hashtextextended(@key, 0))",
                        connection,
                        transaction
                    );
                    lockCommand.Parameters.AddWithValue(
                        "key",
                        $"wc231-original:{scope.RelationshipId}:{reconciliation.PredictionId}"
                    );
                    await lockCommand.ExecuteNonQueryAsync(ct);
                    await using var existing = Command(
                        connection,
                        transaction,
                        "SELECT 1 FROM business.ledger_reconciliations r JOIN business.ledger_results x ON x.result_id = r.result_id "
                            + "WHERE r.tenant_id=@t AND r.relationship_id=@r AND r.prediction_id=@prediction AND x.event_id <> @event "
                            + "AND NOT EXISTS (SELECT 1 FROM business.ledger_reconciliation_chain c WHERE c.reconciliation_id = r.reconciliation_id)",
                        scope
                    );
                    existing.Parameters.AddWithValue("prediction", reconciliation.PredictionId);
                    existing.Parameters.AddWithValue("event", result.EventId);
                    if (await existing.ExecuteScalarAsync(ct) is not null)
                        throw new OriginalAlreadyReconciledException();
                    await using var rec = Command(
                        connection,
                        transaction,
                        "INSERT INTO business.ledger_reconciliations (reconciliation_id, tenant_id, relationship_id, prediction_id, result_id, in_range, error_size, computed_at) "
                            + "VALUES (@id,@t,@r,@prediction,@result,@in,@err,@at) ON CONFLICT DO NOTHING",
                        scope
                    );
                    rec.Parameters.AddWithValue("id", reconciliation.ReconciliationId);
                    rec.Parameters.AddWithValue("prediction", reconciliation.PredictionId);
                    rec.Parameters.AddWithValue("result", reconciliation.ResultId);
                    rec.Parameters.AddWithValue("in", reconciliation.InRange);
                    rec.Parameters.AddWithValue("err", reconciliation.ErrorSize);
                    rec.Parameters.AddWithValue("at", reconciliation.ComputedAt);
                    await rec.ExecuteNonQueryAsync(ct);
                }
                return true;
            },
            ct
        );

    public async Task<IReadOnlyList<BenchmarkRow>> BenchmarksAsync(
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var select = new NpgsqlCommand(
            "SELECT domain, city, metric, value_low, value_high, value_text, source, source_date, retrieved_at FROM business.benchmarks "
                + "WHERE domain=@d AND metric=@m AND (city IS NULL OR lower(city)=lower(@c)) ORDER BY source_date DESC, source",
            connection
        );
        select.Parameters.AddWithValue("d", domain);
        select.Parameters.AddWithValue("m", metric);
        select.Parameters.AddWithValue("c", (object?)city ?? DBNull.Value);
        var rows = new List<BenchmarkRow>();
        await using var reader = await select.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(
                new BenchmarkRow(
                    reader.GetString(0),
                    reader.IsDBNull(1) ? null : reader.GetString(1),
                    reader.GetString(2),
                    reader.IsDBNull(3) ? null : reader.GetDecimal(3),
                    reader.IsDBNull(4) ? null : reader.GetDecimal(4),
                    reader.GetString(5),
                    reader.GetString(6),
                    DateOnly.FromDateTime(reader.GetDateTime(7)),
                    reader.GetFieldValue<DateTimeOffset>(8)
                )
            );
        return rows;
    }
}
