// Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §Story 6 (dispatch context snapshot, inherited gap 1)
// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md SD-24 (dispatch envelope)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using System.Text.Json.Serialization;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>
/// What the dispatch carries of a relationship's context: the same entries the context read serves, for the five kinds the loop uses, and nothing about any other
/// relationship. <c>Truncated</c> is true when the oldest entries were dropped to keep the envelope within its bound.
/// </summary>
public sealed record ContextSnapshot(
    DateTimeOffset GeneratedAt,
    bool Truncated,
    IReadOnlyDictionary<string, IReadOnlyList<ContextEntry>> Kinds,
    int MaxAgeSeconds = ContextSnapshotBuilder.MaximumAgeSeconds,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        SnapshotLedger? Ledger = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        SnapshotConversation? Conversation = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        SnapshotReadiness? Readiness = null,
    // True only when the platform records what the owner states (SkillEngine:OwnerStatementMemoryEnabled): the runtime then names the reasoner text that carries
    // the owner points. Absent otherwise, so a snapshot without it reads as "memory off".
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] bool? OwnerMemory = null,
    // Deliverables awaiting the owner's decision (SkillEngine:PendingApprovalsEnabled); absent when the switch is off or the read failed.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] IReadOnlyList<SnapshotPendingApproval>? PendingApprovals = null,
    // WC229-R010 / P1.3: the platform's record of public observations that carry structured subject, measure, value, unit, date and source kind, by evidence id. Present only with
    // SkillEngine:ObservationRecordEnabled on and at least one whole entry; a professional that judges a fact against it treats a fact missing from it as unsupported.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] IReadOnlyDictionary<string, SnapshotObservation>? ObservationRecord = null
);

public sealed record SnapshotObservation(
    string Subject,
    string Measure,
    decimal Value,
    string Unit,
    string ObservedAt,
    string SourceKind
);

/// <summary>What the relationship has learned that was measured by the platform: lessons only, as ids and plain lines.</summary>
public sealed record SnapshotLedger(
    IReadOnlyList<SnapshotLesson> Lessons,
    DateTimeOffset GeneratedAt
);

public sealed record SnapshotLesson(
    string LessonId,
    string Line,
    string Skill,
    string? EvidenceRef,
    string Derivation,
    // WC229-R022: what the lesson was learned under, so the runtime applies it only to the active goal it matches. Absent for a lesson recorded without an identity.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] SnapshotLessonIdentity? Identity = null,
    // WC229-R047: the facts of each time this lesson was applied (baseline, earlier and later windows) so the runtime can say whether applying it helped.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] IReadOnlyList<SnapshotLessonApplication>? Applications = null,
    // WC229-R046: what the platform recorded about the lesson beyond its text. Each is present only when recorded; absent stays absent, never a default.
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
    // WC229-R046: how many outcomes of the same goal revision, metric, unit and population are established as independent from the structured records (observation windows that
    // do not overlap). Absent when it cannot be established; never counted from wording.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] int? IndependentEvidenceCount = null,
    // WC229-R046: the lesson states a cause. Recorded by the writer as a structured assertion, never read from wording; absent means no cause is claimed.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] bool? ClaimsCause = null
);

public sealed record SnapshotLessonApplication(
    string WorkRef,
    DateTimeOffset AppliedAt,
    string? GoalRef,
    int? GoalRevision,
    SnapshotWindow Baseline,
    IReadOnlyList<SnapshotWindow> History,
    IReadOnlyList<SnapshotWindow> Later,
    // WC229-R047: true only when an authoritative execution receipt was recorded for this work; absent otherwise, never defaulted to executed.
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )] bool? Executed = null
);

public sealed record SnapshotWindow(
    decimal Value,
    DateTimeOffset Start,
    DateTimeOffset End,
    string? Metric,
    string? Unit,
    string? Population,
    int? GoalRevision
);

public sealed record SnapshotLessonIdentity(
    string? GoalRef,
    int? GoalRevision,
    string? Metric,
    string? Unit,
    string? Population
);

/// <summary>The tenant and relationship a snapshot is built for.</summary>
public readonly record struct ContextSubject(Guid TenantId, Guid RelationshipId);

public interface IContextSnapshotBuilder
{
    /// <summary>Null when the snapshot is not wanted (a switch is off) or cannot be read: the envelope then carries none and the runtime says context is not available.</summary>
    Task<ContextSnapshot?> BuildAsync(OperationalMandateV1 mandate, CancellationToken ct);
}

/// <summary>
/// Builds the snapshot with the Business Platform's own authority over the relationship of the mandate, only while the professional's loop switch and the context
/// switch (SkillEngine:ContextReadEnabled) are both on. No workload grant is involved: the read is the platform's own and is scoped to the mandate's relationship.
/// </summary>
public sealed class ContextSnapshotBuilder(
    ContextReadService read,
    IConfiguration configuration,
    TimeProvider clock,
    ILogger<ContextSnapshotBuilder>? logger = null,
    Ledger.ImprovementLedgerService? ledger = null,
    IConversationHistoryReader? history = null,
    ISkillReadinessReader? readiness = null,
    IOwnerMemoryService? ownerMemory = null,
    IPendingApprovalReader? pendingApprovals = null,
    IObservationFactSource? observations = null,
    TrialEndHire.ICarriedContextSource? carried = null
) : IContextSnapshotBuilder
{
    public const int MaximumEntries = 60;
    public const int MaximumBytes = 24576;
    public const int MaximumLessons = 20;

    /// <summary>How long a snapshot may be trusted: the lifetime of the turn's reasoning reservation.</summary>
    public const int MaximumAgeSeconds = 300;

    public static readonly IReadOnlyList<string> Kinds =
    [
        ContextKinds.Facts,
        ContextKinds.Profile,
        ContextKinds.Goals,
        ContextKinds.ApprovedOffers,
        ContextKinds.Workstreams,
    ];

    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.Never,
    };

    public async Task<ContextSnapshot?> BuildAsync(
        OperationalMandateV1 mandate,
        CancellationToken ct
    )
    {
        if (
            !ProfessionalLoopSwitches.On(configuration, mandate.ProfessionalType)
            || !MemorySwitches.On(configuration, MemorySwitches.ContextRead)
        )
            return null;
        return await BuildCoreAsync(
            new ContextSubject(mandate.TenantId, mandate.RelationshipId),
            ct
        );
    }

    /// <summary>The same snapshot for one relationship with no mandate (the engagement context read): only the context switch applies; the caller owns every other gate.</summary>
    public async Task<ContextSnapshot?> BuildForRelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        MemorySwitches.On(configuration, MemorySwitches.ContextRead)
            ? await BuildCoreAsync(new ContextSubject(tenantId, relationshipId), ct)
            : null;

    private async Task<ContextSnapshot?> BuildCoreAsync(
        ContextSubject mandate,
        CancellationToken ct
    )
    {
        try
        {
            var scope = new ContextScope(mandate.TenantId, mandate.RelationshipId);
            var result = await read.ReadAsync(scope, mandate.RelationshipId, Kinds, ct);
            var now = clock.GetUtcNow();
            var snapshot = Bound(result, now, await LessonsAsync(mandate, now, ct));
            return snapshot with
            {
                Conversation = await ConversationAsync(mandate, now, ct),
                Readiness = await ReadinessAsync(mandate, now, ct),
                PendingApprovals = await PendingAsync(mandate, ct),
                ObservationRecord = await ObservationRecordAsync(mandate, now, ct),
                OwnerMemory = MemorySwitches.On(configuration, MemorySwitches.OwnerStatements)
                    ? true
                    : null,
            };
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "No context snapshot for the dispatch: {Type}.",
                error.GetType().Name
            );
            return null;
        }
    }

    public const string WithdrawnNotice =
        "[The owner later withdrew or corrected what they said in this message.]";

    /// <summary>
    /// WC228-R006: the served conversation is the original wording, so a message whose statement the owner retracted or corrected is shown only as a
    /// notice. Otherwise the runtime would read a forgotten statement back out of the history and treat it as current. A failure to know what was
    /// withdrawn serves no history at all rather than the unfiltered one.
    /// </summary>
    private async Task<IReadOnlyList<SnapshotExchange>> WithoutWithdrawnWordingAsync(
        ContextSubject mandate,
        IReadOnlyList<SnapshotExchange> entries,
        CancellationToken ct
    )
    {
        if (
            ownerMemory is null
            || !MemorySwitches.On(configuration, MemorySwitches.OwnerStatements)
        )
            return entries;
        var withdrawn = await ownerMemory.WithdrawnMessageIdsAsync(
            mandate.TenantId,
            mandate.RelationshipId,
            ct
        );
        return withdrawn.Count == 0
            ? entries
            : entries
                .Select(entry =>
                    withdrawn.Contains(entry.Id)
                        ? entry with
                        {
                            Text = WithdrawnNotice,
                            Conclusion = null,
                        }
                        : entry
                )
                .ToArray();
    }

    /// <summary>Only with its own switch on (SkillEngine:PendingApprovalsEnabled), only this relationship's artifacts the owner has not decided. A failed read leaves the section out.</summary>
    private async Task<IReadOnlyList<SnapshotPendingApproval>?> PendingAsync(
        ContextSubject mandate,
        CancellationToken ct
    )
    {
        if (
            pendingApprovals is null
            || !MemorySwitches.On(configuration, MemorySwitches.PendingApprovals)
        )
            return null;
        try
        {
            return await pendingApprovals.ReadAsync(mandate.TenantId, mandate.RelationshipId, ct);
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "No pending approvals in the snapshot: {Type}.",
                error.GetType().Name
            );
            return null;
        }
    }

    /// <summary>Only with its own switch on (SkillEngine:SkillReadinessEnabled): which skills the platform has a verified outcome or an approved goal for, read from the ledger and the owner's goal items. A failed read leaves the section out.</summary>
    private async Task<SnapshotReadiness?> ReadinessAsync(
        ContextSubject mandate,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (readiness is null || !MemorySwitches.On(configuration, MemorySwitches.SkillReadiness))
            return null;
        try
        {
            return new SnapshotReadiness(
                await readiness.ReadAsync(mandate.TenantId, mandate.RelationshipId, ct),
                now
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning("No skill readiness in the snapshot: {Type}.", error.GetType().Name);
            return null;
        }
    }

    /// <summary>
    /// Only with its own switch on (SkillEngine:ConversationHistoryEnabled), only the mandate's tenant and relationship, the original wording and bounded. A failed read leaves the section out,
    /// so the runtime says there is no earlier conversation rather than guessing one.
    /// </summary>
    private async Task<SnapshotConversation?> ConversationAsync(
        ContextSubject mandate,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (
            history is null
            || !MemorySwitches.On(configuration, MemorySwitches.ConversationHistory)
        )
            return null;
        try
        {
            var entries = await history.ReadAsync(mandate.TenantId, mandate.RelationshipId, ct);
            entries = await WithoutWithdrawnWordingAsync(mandate, entries, ct);
            QuestionLedger asked = new([], null);
            try
            {
                asked = await history.ReadQuestionsAsync(
                    mandate.TenantId,
                    mandate.RelationshipId,
                    ct
                );
            }
            catch (Exception error) when (error is not OperationCanceledException)
            {
                // the recent exchanges are still served; the runtime then knows only what they show
                logger?.LogWarning(
                    "No question ledger in the snapshot: {Type}.",
                    error.GetType().Name
                );
            }
            return new SnapshotConversation(entries, now, asked.Questions, asked.CoveredFrom);
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "No conversation history in the snapshot: {Type}.",
                error.GetType().Name
            );
            return null;
        }
    }

    /// <summary>Only with the improvement-ledger switch on, only this relationship's lessons that came from a platform-observed result, newest first and bounded. A failed read leaves the section out.</summary>
    private async Task<SnapshotLedger?> LessonsAsync(
        ContextSubject mandate,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (ledger is null || !MemorySwitches.On(configuration, MemorySwitches.ImprovementLedger))
            return null;
        try
        {
            var own = await LessonsForAsync(mandate.TenantId, mandate.RelationshipId, null, ct);
            // WC236-R005: what the trial learned and the hire carried is read from the trial's own record, by the carried lesson ids, and served next to the hire's own.
            var fromTrial = Array.Empty<SnapshotLesson>() as IReadOnlyList<SnapshotLesson>;
            if (
                carried is not null
                && await carried.ForHireAsync(mandate.TenantId, mandate.RelationshipId, ct)
                    is { LessonIds.Count: > 0 } carriedContext
            )
                fromTrial = await LessonsForAsync(
                    mandate.TenantId,
                    carriedContext.TrialRelationshipId,
                    carriedContext.LessonIds,
                    ct
                );
            return new SnapshotLedger(
                own.Concat(fromTrial)
                    .DistinctBy(lesson => lesson.LessonId, StringComparer.Ordinal)
                    .ToArray(),
                now
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning("No ledger lessons in the snapshot: {Type}.", error.GetType().Name);
            return null;
        }
    }

    private async Task<IReadOnlyList<SnapshotLesson>> LessonsForAsync(
        Guid tenantId,
        Guid relationshipId,
        IReadOnlySet<string>? only,
        CancellationToken ct
    )
    {
        {
            var found = (
                await ledger!.IndependentLessonsWithIdentityAsync(
                    new Ledger.LedgerScope(tenantId, relationshipId),
                    relationshipId,
                    MaximumLessons,
                    ct
                )
            ).ToList();
            var lessons = only is null
                ? found
                : found.Where(pair => only.Contains(pair.Lesson.LessonId)).ToList();
            var applied = await ledger.LessonApplicationEvidenceAsync(
                new Ledger.LedgerScope(tenantId, relationshipId),
                relationshipId,
                lessons.Select(pair => pair.Lesson).ToArray(),
                ct
            );
            return lessons
                    .Select(pair => new SnapshotLesson(
                        pair.Lesson.LessonId,
                        pair.Lesson.Text,
                        pair.Lesson.SkillId,
                        pair.Lesson.CreatedFromReconciliationId,
                        Ledger.ResultDerivations.Independent,
                        pair.Identity is null
                            ? null
                            : new SnapshotLessonIdentity(
                                pair.Identity.GoalId,
                                pair.Identity.GoalRevision,
                                pair.Identity.Metric,
                                pair.Identity.Unit,
                                pair.Identity.Population
                            ),
                        applied.TryGetValue(pair.Lesson.LessonId, out var evidence)
                            ? evidence
                                .Select(item => new SnapshotLessonApplication(
                                    item.WorkRef,
                                    item.AppliedAt,
                                    item.GoalRef,
                                    item.GoalRevision,
                                    new SnapshotWindow(
                                        item.Baseline.Value,
                                        item.Baseline.Start,
                                        item.Baseline.End,
                                        item.Metric,
                                        item.Unit,
                                        item.Population,
                                        item.Baseline.GoalRevision
                                    ),
                                    item.History.Select(window => ToSnapshotWindow(window))
                                        .ToArray(),
                                    item.Later.Select(window => ToSnapshotWindow(window)).ToArray(),
                                    item.ExecutionRef is null ? null : true
                                ))
                                .ToArray()
                            : null,
                        pair.Lesson.Kind,
                        pair.Lesson.ValidUntil,
                        pair.Lesson.CausalBasis,
                        pair.Lesson.SupersededBy,
                        pair.Lesson.ContradictedBy,
                        applied.TryGetValue(pair.Lesson.LessonId, out var forCount)
                            ? IndependentCount(forCount)
                            : null,
                        pair.Lesson.ClaimsCause
                    ))
                    .ToArray();
        }
    }

    public const string ObservationRecordSwitch = "SkillEngine:ObservationRecordEnabled";

    /// <summary>
    /// Only with its own switch on. Only observations whose stored value is a structured object with every field the comparison needs are entered; an observation without them is
    /// not in the record, so it is never presented as checkable. A failed read leaves the section out.
    /// </summary>
    private async Task<IReadOnlyDictionary<string, SnapshotObservation>?> ObservationRecordAsync(
        ContextSubject mandate,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (observations is null || !MemorySwitches.On(configuration, ObservationRecordSwitch))
            return null;
        try
        {
            var record = new Dictionary<string, SnapshotObservation>(StringComparer.Ordinal);
            foreach (
                var fact in await observations.ListAsync(
                    mandate.TenantId,
                    mandate.RelationshipId,
                    now,
                    ct
                )
            )
            {
                var value = fact.Value;
                if (
                    value.ValueKind != JsonValueKind.Object
                    || Text(value, "subject") is not { } subject
                    || Text(value, "measure") is not { } measure
                    || Text(value, "unit") is not { } unit
                    || Text(value, "sourceKind") is not { } kind
                    || !value.TryGetProperty("value", out var number)
                    || number.ValueKind != JsonValueKind.Number
                    || !number.TryGetDecimal(out var amount)
                )
                    continue;
                record[fact.EvidenceRef] = new SnapshotObservation(
                    subject,
                    measure,
                    amount,
                    unit,
                    fact.ObservedAt.UtcDateTime.ToString("yyyy-MM-dd"),
                    kind
                );
            }
            return record.Count == 0 ? null : record;
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "No observation record in the snapshot: {Type}.",
                error.GetType().Name
            );
            return null;
        }
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var found)
        && found.ValueKind == JsonValueKind.String
        && found.GetString() is { Length: > 0 } text
            ? text
            : null;

    /// <summary>
    /// The independent outcomes of one lesson, from structure only: the baseline and the later results of one application that share its goal revision and whose observation windows do
    /// not overlap, counted once each. An application without a goal revision, metric, unit and population cannot establish independence and gives no count; the best of the
    /// applications that can is used. Nothing here reads wording.
    /// </summary>
    internal static int? IndependentCount(
        IReadOnlyList<Ledger.LessonApplicationEvidence> applications
    )
    {
        int? best = null;
        foreach (var application in applications)
        {
            if (
                application.GoalRevision is null
                || string.IsNullOrWhiteSpace(application.Metric)
                || string.IsNullOrWhiteSpace(application.Unit)
                || string.IsNullOrWhiteSpace(application.Population)
            )
                continue;
            var windows = new[] { application.Baseline }
                .Concat(application.Later)
                .Where(window =>
                    window.GoalRevision == application.GoalRevision && window.End > window.Start
                )
                .OrderBy(window => window.Start)
                .ToArray();
            var counted = 0;
            DateTimeOffset? reach = null;
            foreach (var window in windows)
            {
                if (reach is not null && window.Start < reach)
                    continue;
                counted++;
                reach = window.End;
            }
            best = Math.Max(best ?? 0, counted);
        }
        return best;
    }

    private static SnapshotWindow ToSnapshotWindow(Ledger.AppliedWindow window) =>
        new(window.Value, window.Start, window.End, null, null, null, window.GoalRevision);

    /// <summary>SD-17 order: Owner > Said > Observed > Inferred (anything else ranks with Inferred).</summary>
    private static int Rank(string provenance) =>
        provenance switch
        {
            ContextProvenance.Owner => 4,
            ContextProvenance.Said => 3,
            ContextProvenance.Observed => 2,
            _ => 1,
        };

    /// <summary>
    /// An earlier value of a key is flagged SUPERSEDED, and kept, when a later value of equal or higher authority exists (an owner correction over what was said).
    /// Such a pair is the last thing dropped: oldest unpaired entries go first, and only when nothing else is left does a whole pair go together.
    /// </summary>
    public static ContextSnapshot Bound(
        ContextReadResult result,
        DateTimeOffset now,
        SnapshotLedger? ledger = null
    )
    {
        var kept = Kinds.ToDictionary(
            kind => kind,
            kind => result.Kinds.TryGetValue(kind, out var entries) ? entries.ToList() : [],
            StringComparer.Ordinal
        );
        var paired = new HashSet<string>(StringComparer.Ordinal);
        var facts = kept[ContextKinds.Facts];
        foreach (var group in facts.GroupBy(entry => entry.Title, StringComparer.Ordinal))
        foreach (var earlier in group.ToArray())
        {
            var later = group.FirstOrDefault(other =>
                other.ObservedAt > earlier.ObservedAt
                && Rank(other.Provenance) >= Rank(earlier.Provenance)
                && other.Value.GetRawText() != earlier.Value.GetRawText()
            );
            if (later is null)
                continue;
            facts[facts.IndexOf(earlier)] = earlier with { State = "SUPERSEDED" };
            paired.Add(earlier.Id);
            paired.Add(later.Id);
        }
        var truncated = false;
        while (
            kept.Values.Sum(list => list.Count) > MaximumEntries
            || Size(kept, now, ledger) > MaximumBytes
        )
        {
            var all = kept.Where(pair => pair.Value.Count > 0)
                .SelectMany(pair =>
                    pair.Value.Select(entry => new { Kind = pair.Key, Entry = entry })
                )
                .ToArray();
            if (all.Length == 0)
            {
                // The bound is on the whole snapshot: with no context left, the oldest lessons go.
                if (ledger is null || ledger.Lessons.Count == 0)
                    break;
                ledger = ledger with
                {
                    Lessons = ledger.Lessons.Take(ledger.Lessons.Count - 1).ToArray(),
                };
                truncated = true;
                continue;
            }
            var oldest = all.Where(item => !paired.Contains(item.Entry.Id))
                .DefaultIfEmpty(all[0])
                .OrderBy(item => paired.Contains(item.Entry.Id) ? 1 : 0)
                .ThenBy(item => item.Entry.ObservedAt ?? DateTimeOffset.MinValue)
                .ThenBy(item => item.Entry.Id, StringComparer.Ordinal)
                .First();
            if (paired.Contains(oldest.Entry.Id))
            {
                oldest = all.Where(item => paired.Contains(item.Entry.Id))
                    .OrderBy(item => item.Entry.ObservedAt ?? DateTimeOffset.MinValue)
                    .ThenBy(item => item.Entry.Id, StringComparer.Ordinal)
                    .First();
                kept[oldest.Kind]
                    .RemoveAll(entry =>
                        entry.Title == oldest.Entry.Title && paired.Contains(entry.Id)
                    );
            }
            else
                kept[oldest.Kind].Remove(oldest.Entry);
            truncated = true;
        }
        return new ContextSnapshot(
            now,
            truncated,
            kept.ToDictionary(
                pair => pair.Key,
                pair => (IReadOnlyList<ContextEntry>)pair.Value,
                StringComparer.Ordinal
            ),
            MaximumAgeSeconds,
            ledger
        );
    }

    private static int Size(
        Dictionary<string, List<ContextEntry>> kept,
        DateTimeOffset now,
        SnapshotLedger? ledger
    ) =>
        JsonSerializer
            .SerializeToUtf8Bytes(
                new ContextSnapshot(
                    now,
                    false,
                    kept.ToDictionary(
                        pair => pair.Key,
                        pair => (IReadOnlyList<ContextEntry>)pair.Value,
                        StringComparer.Ordinal
                    ),
                    ContextSnapshotBuilder.MaximumAgeSeconds,
                    ledger
                ),
                Web
            )
            .Length;
}
