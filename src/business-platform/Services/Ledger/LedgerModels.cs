// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §5.2 and §9 (ledger records and errors)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R037, WC213-R038, WC213-R039, WC213-R040, WC213-R041, WC213-R042, WC213-R043
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>The relationship a ledger call is for. Every row read or written belongs to exactly one.</summary>
public readonly record struct LedgerScope(Guid TenantId, Guid RelationshipId);

public static class LedgerErrors
{
    public const string NotEnoughData = "not_enough_data";
    public const string ScopeDenied = "scope_denied";
    public const string PredictionMissing = "prediction_missing";
    public const string RangeRequired = "prediction_range_required";
    public const string PredictionInvalid = "prediction_invalid";
    public const string LessonInvalid = "lesson_invalid";
    public const string ResultInvalid = "result_invalid";
    public const string AgentStatedNotReconciled = "agent_stated_not_reconciled";
    public const string EvidenceRequired = "evidence_required";
    public const string ReconciliationNotFound = "reconciliation_not_found";
    public const string WindowInvalid = "window_invalid";
}

public static class ResultDerivations
{
    public const string Independent = "INDEPENDENT";
    public const string AgentStated = "AGENT_STATED";
}

public sealed record PredictionRecord(
    string PredictionId,
    string SkillId,
    string? SkillVersion,
    string? Operation,
    string? InvocationId,
    string Metric,
    decimal Low,
    decimal High,
    string Unit,
    string Confidence,
    int HorizonDays,
    IReadOnlyList<string> Basis,
    DateTimeOffset CreatedAt
);

public sealed record ResultRecord(
    string ResultId,
    string EventId,
    long Sequence,
    string Metric,
    decimal Value,
    string Unit,
    DateTimeOffset MeasuredAt,
    string Source,
    string WorkItemId,
    string EvidenceId,
    string Derivation,
    bool PredictionMissing,
    DateTimeOffset RecordedAt
);

public sealed record ReconciliationRecord(
    string ReconciliationId,
    string PredictionId,
    string ResultId,
    bool InRange,
    decimal ErrorSize,
    DateTimeOffset ComputedAt
);

public sealed record LessonRecord(
    string LessonId,
    string SkillId,
    string Text,
    string? Hypothesis,
    string? Outcome,
    string? CreatedFromReconciliationId,
    DateTimeOffset CreatedAt,
    bool Erased = false,
    // WC229-R046: what is asserted about the lesson beyond its text. Each is present only when it was recorded; an absent one is absent, never a default, so a reader that
    // needs it must treat the lesson as not established. Absent on a lesson with none, so an envelope without them keeps its hash.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] string? Kind = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        DateTimeOffset? ValidUntil = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? CausalBasis = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? SupersededBy = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        IReadOnlyList<string>? ContradictedBy = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        bool? ClaimsCause = null
);

/// <summary>One thing asserted about a lesson (WC229-R046). The names are closed; a value is a plain token, an instant, or another lesson's id.</summary>
public sealed record LessonAssertion(
    string LessonId,
    string Assertion,
    string Value,
    DateTimeOffset RecordedAt
);

public static class LessonAssertions
{
    public const string Kind = "KIND";
    public const string ValidUntil = "VALID_UNTIL";
    public const string CausalBasis = "CAUSAL_BASIS";
    public const string SupersededBy = "SUPERSEDED_BY";
    public const string ContradictedBy = "CONTRADICTED_BY";
    public const string ClaimsCause = "CLAIMS_CAUSE";
    public const string Yes = "YES";
}

/// <summary>A lesson applied to a piece of work, written when the work was proposed (WC229-R047). The baseline is the result of the lesson's own reconciliation.</summary>
public sealed record LessonApplicationRecord(
    string LessonId,
    string WorkRef,
    DateTimeOffset AppliedAt
);

/// <summary>One measured value of a metric over an observation window, as served with a lesson application.</summary>
public sealed record AppliedWindow(
    decimal Value,
    DateTimeOffset Start,
    DateTimeOffset End,
    int? GoalRevision
);

/// <summary>
/// What the platform knows about one application of a lesson, for the runtime to assess (WC229-R047): the baseline (the result of the lesson's own
/// reconciliation), earlier comparable results that show how much the baseline varies, and later independent results of the same metric, unit and population.
/// Facts only; the verdict is not made here.
/// </summary>
public sealed record LessonApplicationEvidence(
    string WorkRef,
    DateTimeOffset AppliedAt,
    string? GoalRef,
    int? GoalRevision,
    string Metric,
    string Unit,
    string Population,
    AppliedWindow Baseline,
    IReadOnlyList<AppliedWindow> History,
    IReadOnlyList<AppliedWindow> Later,
    string? ExecutionRef = null
);

/// <summary>One append-only learning-consent event; the highest epoch of a relationship is its current state.</summary>
public sealed record LearningConsentEvent(
    string State,
    long Epoch,
    string RecordedBy,
    DateTimeOffset RecordedAt
);

public sealed record BenchmarkRow(
    string Domain,
    string? City,
    string Metric,
    decimal? ValueLow,
    decimal? ValueHigh,
    string ValueText,
    string Source,
    DateOnly SourceDate,
    DateTimeOffset RetrievedAt
);

/// <summary>What a skill proposes as a prediction. A range, a confidence word and a horizon; a single number has nowhere to go.</summary>
public sealed record PredictionInput(
    string SkillId,
    string? SkillVersion,
    string? Operation,
    string? InvocationId,
    string Metric,
    decimal? Low,
    decimal? High,
    string Unit,
    string Confidence,
    int HorizonDays,
    IReadOnlyList<string> Basis,
    MatchIdentity? Identity = null
);

public sealed record LessonInput(
    string SkillId,
    string Text,
    string? Hypothesis,
    string? Outcome,
    string? ReconciliationId,
    MatchIdentity? Identity = null,
    string? Kind = null,
    DateTimeOffset? ValidUntil = null,
    string? CausalBasis = null,
    bool? ClaimsCause = null
);

/// <summary>A result as the platform observed it. Only the platform builds one; there is no route for a skill to supply it.</summary>
public sealed record ResultInput(
    string EventId,
    long Sequence,
    string Metric,
    decimal Value,
    string Unit,
    DateTimeOffset MeasuredAt,
    string Source,
    string WorkItemId,
    string EvidenceId,
    string Derivation,
    MatchIdentity? Identity = null
);

/// <summary>What recording a result did. A replay or a superseded earlier sequence changes nothing; a result with no earlier prediction is flagged.</summary>
public sealed record ResultOutcome(
    string? ResultId,
    bool Duplicate,
    bool Superseded,
    bool PredictionMissing,
    ReconciliationRecord? Reconciliation,
    string? RefusalCode
);

/// <summary>
/// What a prediction, a result or a lesson is about, kept beside the record (WC231-R008): the owner's goal, its revision, the population measured, the work item
/// and the observation window. A lesson also names the metric and unit it was learned on. Absent on a record that predates it; two absent identities
/// are compared by the original rules only.
/// </summary>
public sealed record MatchIdentity(
    string? GoalId,
    int? GoalRevision,
    string? Population,
    string? WorkItemId,
    DateTimeOffset? WindowStart,
    DateTimeOffset? WindowEnd,
    string? Metric = null,
    string? Unit = null
);

/// <summary>A governed successor of a reconciliation (WC231-R007). The original row is never changed; a successor names what it supersedes, why, and under what authority.</summary>
public sealed record ChainLink(
    string ReconciliationId,
    string SupersedesReconciliationId,
    string Reason,
    string GovernedBy,
    DateTimeOffset RecordedAt
);

/// <summary>The only way a result of one goal revision may be compared with a prediction of another (WC231-R008).</summary>
public sealed record GovernedComparison(
    string GoalId,
    int FromRevision,
    int ToRevision,
    string Reason,
    string GovernedBy
);

/// <summary>The authenticated caller of a comparison or correction: who, in which relationship, in which role (only <c>owner</c> is accepted).</summary>
public sealed record ComparisonApprover(
    Guid TenantId,
    Guid RelationshipId,
    string PrincipalId,
    string Role
);

public interface IGovernedComparisonSource
{
    Task<IReadOnlyList<GovernedComparison>> ForAsync(LedgerScope scope, CancellationToken ct);
}

public sealed record LedgerContextReconciliation(
    string PredictionId,
    string Metric,
    decimal Low,
    decimal High,
    string Unit,
    decimal Actual,
    bool InRange,
    decimal ErrorSize,
    DateTimeOffset ComputedAt,
    // WC228 S3: the skill of the prediction, the measured value under the name a goal reading uses, and the owner's goal (with its revision) the outcome measures,
    // only when the owner's goal for that skill names this metric. All are read from records that exist; none is supplied by a skill.
    string? Skill = null,
    decimal? Value = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? GoalRef = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        int? GoalRevision = null,
    // WC229-R018: the population and observation window the result was recorded with, so a reader can compare two results only when they are the same
    // thing over the same length of time. Absent on a result recorded without them; a reader must then treat it as not comparable, never as a window.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] string? Population = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        DateTimeOffset? WindowStart = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        DateTimeOffset? WindowEnd = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        DateTimeOffset? MeasuredAt = null
);

public sealed record LedgerCalibration(int Reconciled, int InRange);

/// <summary>What worked and failed before for this customer: the lessons and the reconciled predictions of one skill.</summary>
public sealed record LedgerContext(
    string Skill,
    IReadOnlyList<LessonRecord> Lessons,
    IReadOnlyList<LedgerContextReconciliation> Reconciliations,
    LedgerCalibration Calibration,
    int ResultsWithoutPrediction
);

public sealed record ScoreHave(int Days, int Samples);

public sealed record ScoreNeed(int Days, bool Baseline);

/// <summary>An improvement score, or <c>not_enough_data</c> with what exists and what is needed. A score is never invented.</summary>
public sealed record ImprovementScore(
    string Status,
    ScoreHave Have,
    ScoreNeed Need,
    string? Message,
    string? Measure = null,
    decimal? Baseline = null,
    decimal? Current = null,
    decimal? Change = null,
    decimal? ImprovementPercent = null,
    string? Confidence = null,
    DateTimeOffset? BaselineAsOf = null,
    string? BaselineSource = null
);

public sealed record GoalBaseline(
    string Measure,
    decimal Baseline,
    DateTimeOffset? AsOf,
    string? Source,
    bool LowerIsBetter,
    string? GoalRef = null,
    int? Revision = null
);

public sealed record OwnHistory(decimal? Last90Days, string? Unit, int Samples);

/// <summary>Public figures with source and date, plus the customer's own history. Nothing here comes from another customer.</summary>
public sealed record BenchmarkView(
    IReadOnlyList<BenchmarkRow> Public,
    OwnHistory Own,
    bool PooledFromOtherCustomers,
    IReadOnlyList<string> Limitations
);

/// <summary>Thrown by a store when the prediction a result was paired with was answered first by another event: nothing of this write is kept, and the caller pairs again.</summary>
public sealed class OriginalAlreadyReconciledException : Exception;

public sealed class LedgerException(string code) : Exception(code)
{
    public string Code { get; } = code;
}
