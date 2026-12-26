// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 2 (S2: the owner's preferences for proactive engagement, held as owner memory)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>Whether and how often the professional may start a conversation on its own initiative. Absent means off: engagement is off until the owner turns it on.</summary>
public sealed record EngagementPreferences(
    bool Enabled,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        bool? Paused = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        bool? Cancelled = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        int? MinimumHours = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        int? MaximumPerWeek = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        int? QuietFrom = null,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        int? QuietTo = null
);

/// <summary>
/// The owner's engagement preferences, kept as one owner-memory fact (a Said fact under the reserved key <see cref="Key"/>), so that the owner's own corrections
/// and retractions, the append-only history and the relationship isolation are the ones the platform already has. Only the owner's authenticated call writes it
/// (<see cref="ContextWriter.OwnerChat"/>); an agent is refused by the one fact writer, and the statement recorder cannot produce this key. A retracted or
/// absent value reads as <c>{ "enabled": false }</c>.
/// </summary>
public sealed class EngagementPreferenceService(
    ContextFactWriter writer,
    IContextFactStore store,
    TimeProvider clock
)
{
    public const string Key = "owner.engagement_preferences";
    public const int MaximumMinimumHours = 720;
    public const int MaximumWeekly = 14;

    private static readonly IReadOnlySet<string> Known = new HashSet<string>(
        [
            "enabled",
            "paused",
            "cancelled",
            "minimumHours",
            "maximumPerWeek",
            "quietFrom",
            "quietTo",
        ],
        StringComparer.Ordinal
    );

    public static readonly EngagementPreferences Off = new(false);

    public async Task<EngagementPreferences> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var latest = (await store.ListAsync(tenantId, relationshipId, clock.GetUtcNow(), ct))
            .Where(fact => fact.Provenance == ContextProvenance.Said && fact.Key == Key)
            .OrderByDescending(fact => fact.ObservedAt)
            .ThenByDescending(fact => OwnerMemoryService.IsRetraction(fact.Value))
            .FirstOrDefault();
        if (latest is null || OwnerMemoryService.IsRetraction(latest.Value))
            return Off;
        return TryParse(latest.Value, out var preferences) ? preferences! : Off;
    }

    /// <summary>Validates and stores the preferences as the owner's statement; refuses an unknown field or a value out of its bound.</summary>
    public async Task<EngagementPreferences> SetAsync(
        Guid tenantId,
        Guid relationshipId,
        JsonElement body,
        CancellationToken ct
    )
    {
        if (!TryParse(body, out var preferences))
            throw new ContextRequestException("engagement_preferences_invalid");
        await writer.RecordAsync(
            ContextWriter.OwnerChat,
            new ContextScope(tenantId, relationshipId),
            Key,
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement(preferences, Web),
            $"owner-memory:engagement-preferences:{Guid.NewGuid():N}",
            clock.GetUtcNow(),
            ct: ct
        );
        return preferences!;
    }

    public static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull,
    };

    public static bool TryParse(JsonElement body, out EngagementPreferences? preferences)
    {
        preferences = null;
        if (body.ValueKind != JsonValueKind.Object)
            return false;
        bool? enabled = null,
            paused = null,
            cancelled = null;
        int? minimum = null,
            weekly = null,
            from = null,
            to = null;
        foreach (var property in body.EnumerateObject())
        {
            if (!Known.Contains(property.Name))
                return false;
            var value = property.Value;
            switch (property.Name)
            {
                case "enabled" when IsBool(value):
                    enabled = value.GetBoolean();
                    break;
                case "paused" when IsBool(value):
                    paused = value.GetBoolean();
                    break;
                case "cancelled" when IsBool(value):
                    cancelled = value.GetBoolean();
                    break;
                case "minimumHours" when InRange(value, 1, MaximumMinimumHours):
                    minimum = value.GetInt32();
                    break;
                case "maximumPerWeek" when InRange(value, 0, MaximumWeekly):
                    weekly = value.GetInt32();
                    break;
                case "quietFrom" when InRange(value, 0, 23):
                    from = value.GetInt32();
                    break;
                case "quietTo" when InRange(value, 0, 23):
                    to = value.GetInt32();
                    break;
                default:
                    return false;
            }
        }
        if (enabled is null || (from is null) != (to is null))
            return false;
        preferences = new EngagementPreferences(
            enabled.Value,
            paused,
            cancelled,
            minimum,
            weekly,
            from,
            to
        );
        return true;
    }

    private static bool IsBool(JsonElement value) =>
        value.ValueKind is JsonValueKind.True or JsonValueKind.False;

    private static bool InRange(JsonElement value, int low, int high) =>
        value.ValueKind == JsonValueKind.Number
        && value.TryGetInt32(out var number)
        && number >= low
        && number <= high;
}
