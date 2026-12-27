// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 2 (S2: proactive engagement through the existing alert machinery; the engagement record)
// Constitutional basis: C-001, C-023, C-059, C-063

using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Alerts;

public static class EngagementSwitches
{
    public const string Enabled = "ProactiveEngagement:Enabled";

    /// <summary>On only when the Founder turned proactive engagement on and the scheduler is on: engagement is a scheduled wake that may speak first.</summary>
    public static bool On(IConfiguration configuration) =>
        string.Equals(configuration[Enabled], "true", StringComparison.OrdinalIgnoreCase)
        && Waooaw
            .BusinessPlatform.Services.AgentOperation.SchedulerOptions.From(configuration)
            .Enabled;
}

/// <summary>
/// What the runtime declares when it decides to start a conversation about a goal. The text was composed and guarded by the runtime; the platform still bounds it.
/// There is no class, channel or delivery field: the message is in-app only, and it grants no authority to execute work or spend.
/// </summary>
public sealed record GoalEngagementDeclaration(
    Guid TenantId,
    Guid RelationshipId,
    string Key,
    string Severity,
    string GoalRef,
    string State,
    string? NextKind,
    string? NextSkill,
    string? EvidenceValue,
    string Body,
    string DestinationSurface
);

public static partial class GoalEngagementParser
{
    public const string Source = AlertSources.GoalEngagement;
    public const int MaximumBodyCharacters = 240;

    private static readonly IReadOnlySet<string> Allowed = new HashSet<string>(
        [
            "schemaVersion",
            "tenantId",
            "relationshipId",
            "source",
            "signal",
            "severity",
            "period",
            "destinationSurface",
            "goalRef",
            "state",
            "nextKind",
            "nextSkill",
            "evidenceValue",
            "body",
        ],
        StringComparer.Ordinal
    );

    [GeneratedRegex("^[A-Za-z0-9._:-]{8,64}$")]
    private static partial Regex KeyPattern();

    [GeneratedRegex("^[A-Za-z0-9_.:-]{1,100}$")]
    private static partial Regex RefPattern();

    [GeneratedRegex("^[A-Z][A-Z_]{2,31}$")]
    private static partial Regex SurfacePattern();

    public static bool IsGoalEngagement(JsonElement body) =>
        body.ValueKind == JsonValueKind.Object
        && body.TryGetProperty("source", out var source)
        && source.ValueKind == JsonValueKind.String
        && source.GetString() == Source;

    public static GoalEngagementDeclaration Parse(JsonElement body)
    {
        foreach (var property in body.EnumerateObject())
        {
            if (
                property.Name
                is "class"
                    or "alertClass"
                    or "channel"
                    or "channels"
                    or "delivery"
                    or "whatsappDecision"
                    or "quietHours"
                    or "mute"
            )
                throw new AlertDeclarationException(AlertDeclarationParser.ClassNotAllowed);
            if (!Allowed.Contains(property.Name))
                throw new AlertDeclarationException(AlertDeclarationParser.RequestInvalid);
        }
        if (
            Text(body, "schemaVersion") != "1.0"
            || Text(body, "signal") != AlertSignals.Nudge
            || !Guid.TryParse(Text(body, "tenantId"), out var tenantId)
            || !Guid.TryParse(Text(body, "relationshipId"), out var relationshipId)
            || tenantId == Guid.Empty
            || relationshipId == Guid.Empty
        )
            throw new AlertDeclarationException(AlertDeclarationParser.RequestInvalid);
        var key = Text(body, "period") ?? "";
        var goal = Text(body, "goalRef") ?? "";
        var state = Text(body, "state") ?? "";
        var next = Text(body, "nextKind");
        var skill = Text(body, "nextSkill");
        var evidence = Text(body, "evidenceValue");
        var text = string.Join(
            ' ',
            (Text(body, "body") ?? "").Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries)
        );
        var surface = Text(body, "destinationSurface") ?? "ALERTS";
        var severity = Text(body, "severity") ?? "INFO";
        if (
            !KeyPattern().IsMatch(key)
            || !RefPattern().IsMatch(goal)
            || !RefPattern().IsMatch(state)
            || (next is not null && !RefPattern().IsMatch(next))
            || (skill is not null && !RefPattern().IsMatch(skill))
            || (evidence is not null && evidence.Length > 100)
            || text.Length is < 3 or > MaximumBodyCharacters
            || !SurfacePattern().IsMatch(surface)
            || severity is not ("INFO" or "LOW" or "WARNING" or "MEDIUM")
            || ContextCredentialScan.LooksLikeCredential(text)
            || ContextCredentialScan.LooksLikeCredential(evidence)
        )
            throw new AlertDeclarationException(AlertDeclarationParser.RequestInvalid);
        return new GoalEngagementDeclaration(
            tenantId,
            relationshipId,
            key,
            severity,
            goal,
            state,
            next,
            skill,
            evidence,
            text,
            surface
        );
    }

    private static string? Text(JsonElement body, string name) =>
        body.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>One earlier engagement of a goal, as the runtime reads it to avoid repeating itself. Only <c>goalId</c>, <c>key</c> and <c>at</c> are always present.</summary>
public sealed record EngagementRecordEntry(
    string GoalId,
    string Key,
    DateTimeOffset At,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? State,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? NextKind,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? NextSkill,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? EvidenceValue
);

public static class EngagementRecord
{
    public const string KeyPrefix = "engagement.";
    public const int RetentionDays = 90;

    public static string FactKey(string key) =>
        KeyPrefix + key.ToLowerInvariant().Replace('-', '_').Replace(':', '_');
}

/// <summary>
/// The engagement record of one relationship, derived from its GOAL_ENGAGEMENT alerts (the alert's dedup key is the engagement key, its subject the goal, its time
/// the time). An alert carries no structured detail, so the state, next move and evidence are read from the platform's own observed fact written with the alert
/// under the same key; an alert without one is still listed by goal, key and time. Nothing of another relationship is read.
/// </summary>
public sealed class EngagementRecordReader(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
    IContextFactStore facts,
    TimeProvider clock
)
{
    public const int Maximum = 50;

    public async Task<IReadOnlyList<EngagementRecordEntry>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var prefix = AlertSources.GoalEngagementKeyPrefix + relationshipId.ToString("N") + ":";
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var alerts = (
            await db
                .CustomerAlerts.AsNoTracking()
                .Where(alert =>
                    alert.TenantId == tenantId
                    && alert.RelationshipId == relationshipId
                    && alert.Source == AlertSources.AgentDeclared
                    && alert.DedupKey != null
                    && alert.DedupKey.StartsWith(prefix)
                )
                .ToListAsync(ct)
        )
            .OrderByDescending(alert => alert.OccurredAt)
            .Take(Maximum)
            .ToList();
        if (alerts.Count == 0)
            return [];
        var details = (await facts.ListAsync(tenantId, relationshipId, clock.GetUtcNow(), ct))
            .Where(fact =>
                fact.Provenance == ContextProvenance.Observed
                && fact.Key.StartsWith(EngagementRecord.KeyPrefix, StringComparison.Ordinal)
            )
            .GroupBy(fact => fact.Key, StringComparer.Ordinal)
            .ToDictionary(group => group.Key, group => group.First().Value, StringComparer.Ordinal);
        return alerts
            .Where(alert => alert.DedupKey is not null)
            .Select(alert =>
            {
                var dedupKey = alert.DedupKey ?? string.Empty;
                var key = dedupKey[..Math.Min(dedupKey.Length, 200)];
                key = key.StartsWith(prefix, StringComparison.Ordinal) ? key[prefix.Length..] : key;
                details.TryGetValue(EngagementRecord.FactKey(key), out var detail);
                return new EngagementRecordEntry(
                    alert.DestinationSubjectId ?? Field(detail, "goalId") ?? "",
                    key,
                    alert.OccurredAt,
                    Field(detail, "state"),
                    Field(detail, "nextKind"),
                    Field(detail, "nextSkill"),
                    Field(detail, "evidenceValue")
                );
            })
            .ToArray();
    }

    private static string? Field(JsonElement detail, string name) =>
        detail.ValueKind == JsonValueKind.Object
        && detail.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}
