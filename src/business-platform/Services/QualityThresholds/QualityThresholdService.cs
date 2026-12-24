// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.3, §5.4
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R017, WC225-R019, WC225-R020, WC225-R021, WC225-R022, WC225-R024
// Constitutional basis: C-049, C-059, C-063

using System.Text.RegularExpressions;
using Npgsql;

namespace Waooaw.BusinessPlatform.Services.QualityThresholds;

public enum ThresholdSetStatus
{
    Applied,
    Replayed,
    Unknown,
    Locked,
    ValueNotAllowed,
    RequestInvalid,
    AcknowledgeLoosening,
    Conflict,
    StepUpRequired,
}

/// <summary>The evidence of one fresh step-up: a reference (a digest of the subject, session and sign-in time, never a token) and the sign-in time.</summary>
public sealed record ThresholdStepUp(string Ref, DateTimeOffset At)
{
    /// <summary>Null unless the person has a fresh step-up now; the reference identifies the sign-in event and carries no secret.</summary>
    public static ThresholdStepUp? From(
        System.Security.Claims.ClaimsPrincipal user,
        DateTimeOffset now
    )
    {
        if (
            !Waooaw.BusinessPlatform.Services.PlatformAccess.PlatformRoles.HasStepUp(user, now)
            || !long.TryParse(user.FindFirst("auth_time")?.Value, out var seconds)
        )
            return null;
        var subject =
            Waooaw.BusinessPlatform.Services.PlatformAccess.FounderAdminGate.Subject(user)
            ?? string.Empty;
        var session = user.FindFirst("sid")?.Value ?? user.FindFirst("jti")?.Value ?? string.Empty;
        var digest = ThresholdChain.Sha256Hex($"{subject}|{session}|{seconds}");
        return new ThresholdStepUp(
            "stepup-" + digest[..32],
            DateTimeOffset.FromUnixTimeSeconds(seconds)
        );
    }
}

public sealed record ThresholdValueView(
    string Key,
    string Label,
    string Unit,
    string Language,
    decimal Value,
    string Source,
    decimal Min,
    decimal Max,
    decimal Step,
    decimal Initial,
    string Basis,
    bool Provisional,
    bool Accepted,
    bool PerLanguage,
    string Direction,
    ThresholdEventView? LastChange
);

public sealed record ThresholdEventView(
    string Action,
    decimal? OldValue,
    decimal? NewValue,
    string Reason,
    string ChangedBy,
    DateTimeOffset ChangedAt,
    long SetVersion
);

public sealed record ThresholdFloorView(
    string Key,
    string Label,
    string Value,
    string LockedReason
);

public sealed record ThresholdTypeView(
    string ProfessionalTypeId,
    IReadOnlyList<ThresholdValueView> Values
);

public sealed record ThresholdListView(
    long SetVersion,
    string ChainHead,
    string CatalogueDigest,
    IReadOnlyList<ThresholdTypeView> Types,
    IReadOnlyList<ThresholdFloorView> Floors
);

public sealed record ThresholdSetResult(
    ThresholdSetStatus Status,
    ThresholdValueView? Value,
    string? Message
);

public sealed record ThresholdSnapshotValue(
    string ProfessionalTypeId,
    string Key,
    string Language,
    decimal Value,
    bool Accepted
);

public sealed record ThresholdSnapshotEvent(
    Guid EventId,
    Guid RequestId,
    string ProfessionalTypeId,
    string ThresholdKey,
    string Language,
    string Action,
    decimal? OldValue,
    decimal? NewValue,
    string Reason,
    string ChangedBy,
    bool Loosening,
    bool LooseningAcknowledged,
    long SetVersion,
    string PrevHash,
    string RowHash,
    DateTimeOffset ChangedAt,
    string? StepUpRef = null,
    DateTimeOffset? StepUpAt = null
);

/// <summary>The exported value set. The digest binds the values, the chain head and the catalogue; the events let the harness replay the chain.</summary>
public sealed record ThresholdSnapshot(
    string Schema,
    long SetVersion,
    string Scope,
    IReadOnlyList<ThresholdSnapshotValue> Values,
    IReadOnlyList<ThresholdSnapshotEvent> Events,
    string ChainHead,
    string CatalogueDigest,
    string ExportedBy,
    DateTimeOffset GeneratedAt,
    string? Signature,
    string Digest
);

public sealed record ThresholdReceipt(
    bool Known,
    long? SetVersion,
    string? ChainHead,
    string? ExportedBy,
    DateTimeOffset? ExportedAt
);

public interface IProfessionalTypeSource
{
    Task<IReadOnlyList<string>> ListAsync(CancellationToken ct);
}

/// <summary>The professional types the screen lists, read from the admissions table (data, never named in code).</summary>
public sealed class PostgresProfessionalTypeSource(string connectionString)
    : IProfessionalTypeSource
{
    public async Task<IReadOnlyList<string>> ListAsync(CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT DISTINCT professional_type_id FROM business.agent_admissions ORDER BY professional_type_id",
            connection
        );
        var types = new List<string>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            types.Add(reader.GetString(0));
        return types;
    }
}

public sealed class FixedProfessionalTypeSource(params string[] types) : IProfessionalTypeSource
{
    public Task<IReadOnlyList<string>> ListAsync(CancellationToken ct) =>
        Task.FromResult<IReadOnlyList<string>>(types);
}

/// <summary>
/// The Founder's quality thresholds: reads every value with its source, applies a change only inside its range and step, asks for an
/// acknowledgement before a loosening, keeps floors locked, audits every change in a hash chain, and exports a snapshot the evaluation
/// harness can replay. Reuses the Founder gate, the request-id idempotency and the reason rules of the Founder switches.
/// </summary>
public sealed partial class QualityThresholdService(
    IQualityThresholdStore store,
    QualityThresholdCatalogue catalogue,
    IProfessionalTypeSource types,
    TimeProvider clock
)
{
    public const string SnapshotSchema = "waooaw.quality-threshold-snapshot/v1";

    [GeneratedRegex("^[a-z][a-z0-9_]{1,99}$")]
    private static partial Regex TypeIdPattern();

    public async Task<ThresholdListView> ListAsync(CancellationToken ct)
    {
        var events = await store.ListEventsAsync(ct);
        var overrides = await store.ListOverridesAsync(ct);
        var typeIds = new List<string> { QualityThresholdCatalogue.AllTypes };
        typeIds.AddRange((await types.ListAsync(ct)).Where(id => TypeIdPattern().IsMatch(id)));
        var views = typeIds
            .Select(id => new ThresholdTypeView(id, ValuesFor(id, overrides, events)))
            .ToList();
        return new ThresholdListView(
            events.Count == 0 ? 0 : events[^1].SetVersion,
            events.Count == 0 ? string.Empty : events[^1].RowHash,
            catalogue.Digest,
            views,
            [
                .. catalogue.Floors.Select(f => new ThresholdFloorView(
                    f.Key,
                    f.Label,
                    f.Value,
                    f.LockedReason
                )),
            ]
        );
    }

    private List<ThresholdValueView> ValuesFor(
        string typeId,
        IReadOnlyList<ThresholdOverride> overrides,
        IReadOnlyList<ThresholdEvent> events
    )
    {
        var rows = new List<ThresholdValueView>();
        foreach (var tunable in catalogue.Tunables)
        {
            rows.Add(
                View(tunable, typeId, QualityThresholdCatalogue.AllLanguages, overrides, events)
            );
            if (tunable.PerLanguage)
                foreach (var language in QualityThresholdCatalogue.Languages)
                    rows.Add(View(tunable, typeId, language, overrides, events));
        }

        return rows;
    }

    private ThresholdValueView View(
        ThresholdTunable tunable,
        string typeId,
        string language,
        IReadOnlyList<ThresholdOverride> overrides,
        IReadOnlyList<ThresholdEvent> events
    )
    {
        var own = overrides.FirstOrDefault(o =>
            o.ProfessionalTypeId == typeId
            && o.ThresholdKey == tunable.Key
            && o.Language == language
        );
        var (value, source) = Effective(tunable, typeId, language, overrides);
        var last = events.LastOrDefault(e =>
            e.ProfessionalTypeId == typeId
            && e.ThresholdKey == tunable.Key
            && e.Language == language
        );
        return new ThresholdValueView(
            tunable.Key,
            tunable.Label,
            tunable.Unit,
            language,
            value,
            own is not null ? "override" : source,
            tunable.Min,
            tunable.Max,
            tunable.Step,
            tunable.Initial,
            tunable.Basis,
            tunable.Provisional && own?.Accepted != true,
            own?.Accepted == true,
            tunable.PerLanguage,
            tunable.Direction,
            last is null
                ? null
                : new ThresholdEventView(
                    last.Action,
                    last.OldValue,
                    last.NewValue,
                    last.Reason,
                    last.ChangedBy,
                    last.ChangedAt,
                    last.SetVersion
                )
        );
    }

    /// <summary>Language row, else the type row, else the default language of the default type, else the catalogue initial.</summary>
    public static (decimal Value, string Source) Effective(
        ThresholdTunable tunable,
        string typeId,
        string language,
        IReadOnlyList<ThresholdOverride> overrides
    )
    {
        foreach (
            var (t, l, source) in new[]
            {
                (typeId, language, "override"),
                (typeId, QualityThresholdCatalogue.AllLanguages, "type"),
                (QualityThresholdCatalogue.AllTypes, language, "default-language"),
                (
                    QualityThresholdCatalogue.AllTypes,
                    QualityThresholdCatalogue.AllLanguages,
                    "default"
                ),
            }
        )
            if (
                overrides.FirstOrDefault(o =>
                    o.ProfessionalTypeId == t && o.ThresholdKey == tunable.Key && o.Language == l
                ) is
                { } found
            )
                return (found.Value, source);
        return (tunable.Initial, "initial");
    }

    public Task<ThresholdSetResult> SetAsync(
        string founder,
        string typeId,
        string key,
        string language,
        decimal? value,
        string? reason,
        Guid? requestId,
        bool acknowledgeLoosening,
        ThresholdStepUp? stepUp,
        CancellationToken ct
    ) =>
        ChangeAsync(
            founder,
            typeId,
            key,
            language,
            ThresholdActions.Set,
            value,
            reason,
            requestId,
            acknowledgeLoosening,
            stepUp,
            ct
        );

    public Task<ThresholdSetResult> ClearAsync(
        string founder,
        string typeId,
        string key,
        string language,
        string? reason,
        Guid? requestId,
        ThresholdStepUp? stepUp,
        CancellationToken ct
    ) =>
        ChangeAsync(
            founder,
            typeId,
            key,
            language,
            ThresholdActions.Clear,
            null,
            reason,
            requestId,
            true,
            stepUp,
            ct
        );

    public Task<ThresholdSetResult> AcceptAsync(
        string founder,
        string typeId,
        string key,
        string language,
        string? reason,
        Guid? requestId,
        ThresholdStepUp? stepUp,
        CancellationToken ct
    ) =>
        ChangeAsync(
            founder,
            typeId,
            key,
            language,
            ThresholdActions.Accept,
            null,
            reason,
            requestId,
            true,
            stepUp,
            ct
        );

    private async Task<ThresholdSetResult> ChangeAsync(
        string founder,
        string typeId,
        string key,
        string language,
        string action,
        decimal? value,
        string? reason,
        Guid? requestId,
        bool acknowledged,
        ThresholdStepUp? stepUp,
        CancellationToken ct
    )
    {
        if (stepUp is null || string.IsNullOrWhiteSpace(stepUp.Ref))
            return new ThresholdSetResult(ThresholdSetStatus.StepUpRequired, null, null);
        if (catalogue.Floor(key) is { } floor)
            return new ThresholdSetResult(ThresholdSetStatus.Locked, null, floor.LockedReason);
        if (
            catalogue.Tunable(key) is not { } tunable
            || !await KnownTypeAsync(typeId, ct)
            || !KnownLanguage(tunable, language)
        )
            return new ThresholdSetResult(ThresholdSetStatus.Unknown, null, null);
        var trimmed = reason?.Trim() ?? string.Empty;
        if (trimmed.Length is < 3 or > 300 || requestId is null || requestId == Guid.Empty)
            return new ThresholdSetResult(ThresholdSetStatus.RequestInvalid, null, null);
        var overrides = await store.ListOverridesAsync(ct);
        var (current, _) = Effective(tunable, typeId, language, overrides);
        var newValue = action switch
        {
            ThresholdActions.Set => value,
            ThresholdActions.Accept => current,
            _ => null,
        };
        if (action == ThresholdActions.Set && (newValue is null || !tunable.Allows(newValue.Value)))
            return new ThresholdSetResult(ThresholdSetStatus.ValueNotAllowed, null, null);
        var proposed = newValue ?? current;
        var loosening =
            action == ThresholdActions.Set
            && (
                tunable.IsLooserThan(proposed, current)
                || tunable.IsLooserThan(proposed, tunable.Initial)
            );
        if (loosening && !acknowledged)
            return new ThresholdSetResult(ThresholdSetStatus.AcknowledgeLoosening, null, null);
        var applied = await store.ApplyAsync(
            new ThresholdChange(
                requestId.Value,
                typeId,
                key,
                language,
                action,
                newValue,
                trimmed,
                founder,
                loosening,
                acknowledged && loosening,
                clock.GetUtcNow(),
                stepUp.Ref,
                stepUp.At
            ),
            ct
        );
        var after = await ListAsync(ct);
        var view = after
            .Types.First(t => t.ProfessionalTypeId == typeId)
            .Values.First(v => v.Key == key && v.Language == language);
        return new ThresholdSetResult(
            applied.Outcome switch
            {
                ThresholdApplyOutcome.Applied => ThresholdSetStatus.Applied,
                ThresholdApplyOutcome.Replayed => ThresholdSetStatus.Replayed,
                _ => ThresholdSetStatus.Conflict,
            },
            view,
            null
        );
    }

    private async Task<bool> KnownTypeAsync(string typeId, CancellationToken ct) =>
        typeId == QualityThresholdCatalogue.AllTypes
        || (TypeIdPattern().IsMatch(typeId) && (await types.ListAsync(ct)).Contains(typeId));

    private static bool KnownLanguage(ThresholdTunable tunable, string language) =>
        language == QualityThresholdCatalogue.AllLanguages
        || (tunable.PerLanguage && QualityThresholdCatalogue.Languages.Contains(language));

    /// <summary>Builds the export: every effective value, the full event extract, the chain head and a digest; records it for verification.</summary>
    public async Task<ThresholdSnapshot> ExportAsync(string founder, CancellationToken ct)
    {
        var events = await store.ListEventsAsync(ct);
        var replayed = ThresholdChain.Replay(events);
        var values = new List<ThresholdSnapshotValue>();
        foreach (var tunable in catalogue.Tunables)
            values.Add(
                replayed.TryGetValue(
                    (
                        QualityThresholdCatalogue.AllTypes,
                        tunable.Key,
                        QualityThresholdCatalogue.AllLanguages
                    ),
                    out var d
                )
                    ? new ThresholdSnapshotValue(
                        QualityThresholdCatalogue.AllTypes,
                        tunable.Key,
                        QualityThresholdCatalogue.AllLanguages,
                        d.Value,
                        d.Accepted
                    )
                    : new ThresholdSnapshotValue(
                        QualityThresholdCatalogue.AllTypes,
                        tunable.Key,
                        QualityThresholdCatalogue.AllLanguages,
                        tunable.Initial,
                        false
                    )
            );
        values.AddRange(
            replayed
                .Where(pair =>
                    !(
                        pair.Key.Type == QualityThresholdCatalogue.AllTypes
                        && pair.Key.Language == QualityThresholdCatalogue.AllLanguages
                    )
                )
                .Select(pair => new ThresholdSnapshotValue(
                    pair.Key.Type,
                    pair.Key.Key,
                    pair.Key.Language,
                    pair.Value.Value,
                    pair.Value.Accepted
                ))
        );
        var head = events.Count == 0 ? string.Empty : events[^1].RowHash;
        var version = events.Count == 0 ? 0 : events[^1].SetVersion;
        var now = clock.GetUtcNow();
        var snapshot = new ThresholdSnapshot(
            SnapshotSchema,
            version,
            "all",
            values,
            [
                .. events.Select(e => new ThresholdSnapshotEvent(
                    e.EventId,
                    e.RequestId,
                    e.ProfessionalTypeId,
                    e.ThresholdKey,
                    e.Language,
                    e.Action,
                    e.OldValue,
                    e.NewValue,
                    e.Reason,
                    e.ChangedBy,
                    e.Loosening,
                    e.LooseningAcknowledged,
                    e.SetVersion,
                    e.PrevHash,
                    e.RowHash,
                    e.ChangedAt,
                    e.StepUpRef,
                    e.StepUpAt
                )),
            ],
            head,
            catalogue.Digest,
            founder,
            now,
            null,
            string.Empty
        );
        var digest = Digest(snapshot);
        snapshot = snapshot with { Digest = digest };
        await store.RecordSnapshotAsync(
            new ThresholdSnapshotRecord(Guid.NewGuid(), version, head, digest, "all", founder, now),
            ct
        );
        return snapshot;
    }

    /// <summary>The digest text is fixed so the harness recomputes the same bytes: see <c>scripts/professional_evaluation/snapshot.py</c>.</summary>
    public static string Digest(ThresholdSnapshot snapshot)
    {
        var lines = new List<string>
        {
            $"schema={snapshot.Schema}",
            $"setVersion={snapshot.SetVersion}",
            $"scope={snapshot.Scope}",
            $"chainHead={snapshot.ChainHead}",
            $"catalogueDigest={snapshot.CatalogueDigest}",
        };
        lines.AddRange(
            snapshot
                .Values.OrderBy(v => v.ProfessionalTypeId, StringComparer.Ordinal)
                .ThenBy(v => v.Key, StringComparer.Ordinal)
                .ThenBy(v => v.Language, StringComparer.Ordinal)
                .Select(v =>
                    $"value|{v.ProfessionalTypeId}|{v.Key}|{v.Language}|{QualityThresholdCatalogue.CanonicalNumber(v.Value)}|{(v.Accepted ? "true" : "false")}"
                )
        );
        return ThresholdChain.Sha256Hex(string.Join('\n', lines));
    }

    public async Task<ThresholdReceipt> VerifyAsync(string? digest, CancellationToken ct)
    {
        if (string.IsNullOrWhiteSpace(digest) || !Regex.IsMatch(digest, "^[0-9a-f]{64}$"))
            return new ThresholdReceipt(false, null, null, null, null);
        var found = await store.FindSnapshotAsync(digest, ct);
        return found is null
            ? new ThresholdReceipt(false, null, null, null, null)
            : new ThresholdReceipt(
                true,
                found.SetVersion,
                found.ChainHead,
                found.ExportedBy,
                found.ExportedAt
            );
    }
}
