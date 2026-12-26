// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6: owner memory is listed, correctable, retractable and isolated)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>One thing the platform holds from the owner's own words, as the owner sees it.</summary>
public sealed record OwnerMemoryItem(
    string Key,
    string Classification,
    string Text,
    string Source,
    DateTimeOffset RecordedAt,
    string State,
    IReadOnlyList<OwnerMemoryRevision> Earlier,
    // True when the owner said this again, in a later message of their own, after they had asked for it to be forgotten.
    bool Restated = false
);

/// <summary>An earlier wording of the same item, kept on record: what was said, when, and whether it was later corrected or retracted.</summary>
public sealed record OwnerMemoryRevision(string Text, string Source, DateTimeOffset RecordedAt);

public interface IOwnerMemoryService
{
    Task<IReadOnlyList<OwnerMemoryItem>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );

    Task CorrectAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        string text,
        CancellationToken ct
    );

    Task RetractAsync(Guid tenantId, Guid relationshipId, string key, CancellationToken ct);

    /// <summary>The conversation messages whose wording the owner later withdrew or corrected: the runtime must not be shown them as if they still stood.</summary>
    Task<IReadOnlySet<string>> WithdrawnMessageIdsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>
/// The owner's controls over what the platform remembers of what they said. It reuses the append-only fact store and the one fact writer: a
/// correction is a newer statement under the same key (the earlier one stays on record), and a retraction is a newer statement under the same key that
/// says so, after which the runtime never reads that key again. Only the owner's own statements (keys the owner-statement recorder wrote) are
/// reachable here; an observed or platform fact cannot be edited. Nothing is written for an agent and no authority is created.
/// </summary>
public sealed partial class OwnerMemoryService(
    ContextFactWriter writer,
    IContextFactStore store,
    TimeProvider clock
) : IOwnerMemoryService
{
    public const int MinimumTextCharacters = 6;
    public const int MaximumTextCharacters = 200;
    public const string RetractedProperty = "retracted";

    [GeneratedRegex(@"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")]
    private static partial Regex Email();

    [GeneratedRegex(@"(?<![\w])\+?\d[\d\s\-()]{6,}\d(?![\w])")]
    private static partial Regex Phone();

    /// <summary>Whether a stored value is a retraction marker rather than a statement.</summary>
    public static bool IsRetraction(JsonElement value) =>
        value.ValueKind == JsonValueKind.Object
        && value.TryGetProperty(RetractedProperty, out var flag)
        && flag.ValueKind == JsonValueKind.True;

    public static bool IsOwnerKey(string key) =>
        key.StartsWith(OwnerStatementRecorder.KeyPrefix, StringComparison.Ordinal);

    private static string Classification(string key)
    {
        var parts = key.Split('.');
        return parts.Length > 1 ? parts[1].ToUpperInvariant() : "STATEMENT";
    }

    public async Task<IReadOnlyList<OwnerMemoryItem>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var facts = await store.ListAsync(tenantId, relationshipId, clock.GetUtcNow(), ct);
        return facts
            .Where(fact => fact.Provenance == ContextProvenance.Said && IsOwnerKey(fact.Key))
            .GroupBy(fact => fact.Key, StringComparer.Ordinal)
            .Select(group =>
            {
                var ordered = group.OrderByDescending(fact => fact.ObservedAt).ToList();
                var current = ordered[0];
                var retracted = IsRetraction(current.Value);
                var statements = ordered.Where(fact => !IsRetraction(fact.Value)).ToList();
                var shown = statements.Count > 0 ? statements[0] : current;
                return new OwnerMemoryItem(
                    group.Key,
                    Classification(group.Key),
                    shown.Value.ValueKind == JsonValueKind.String ? shown.Value.GetString() ?? ""
                        : shown.Value.ValueKind == JsonValueKind.Object && !retracted
                            ? shown.Value.GetRawText()
                        : "",
                    shown.Source,
                    shown.ObservedAt,
                    retracted ? "RETRACTED" : "ACTIVE",
                    statements
                        .Skip(retracted ? 0 : 1)
                        .Select(fact => new OwnerMemoryRevision(
                            fact.Value.ValueKind == JsonValueKind.String
                                ? fact.Value.GetString() ?? ""
                                : "",
                            fact.Source,
                            fact.ObservedAt
                        ))
                        .ToList(),
                    !retracted
                        && shown.Source.StartsWith("conversation:", StringComparison.Ordinal)
                        && ordered.Any(fact =>
                            IsRetraction(fact.Value) && fact.ObservedAt < shown.ObservedAt
                        )
                );
            })
            .OrderByDescending(item => item.RecordedAt)
            .ToList();
    }

    public async Task<IReadOnlySet<string>> WithdrawnMessageIdsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        const string prefix = "conversation:";
        var facts = await store.ListAsync(tenantId, relationshipId, clock.GetUtcNow(), ct);
        var withdrawn = new HashSet<string>(StringComparer.Ordinal);
        foreach (
            var group in facts
                .Where(fact => fact.Provenance == ContextProvenance.Said && IsOwnerKey(fact.Key))
                .GroupBy(fact => fact.Key, StringComparer.Ordinal)
        )
        {
            var ordered = group.OrderByDescending(fact => fact.ObservedAt).ToList();
            // the wording that still stands is the newest statement unless the key was retracted since
            var standing = IsRetraction(ordered[0].Value) ? null : ordered[0];
            foreach (var fact in ordered)
                if (
                    !ReferenceEquals(fact, standing)
                    && !IsRetraction(fact.Value)
                    && fact.Source.StartsWith(prefix, StringComparison.Ordinal)
                )
                    withdrawn.Add(fact.Source[prefix.Length..]);
        }
        return withdrawn;
    }

    public async Task CorrectAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        string text,
        CancellationToken ct
    )
    {
        if (key == EngagementPreferenceService.Key)
            throw new ContextRequestException("owner_memory_key_invalid");
        var normal = string.Join(
            ' ',
            (text ?? "").Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries)
        );
        if (
            normal.Length is < MinimumTextCharacters or > MaximumTextCharacters
            || Email().IsMatch(normal)
            || Phone().IsMatch(normal)
        )
            throw new ContextRequestException("owner_memory_text_invalid");
        await RequireActiveAsync(tenantId, relationshipId, key, ct);
        await writer.RecordAsync(
            ContextWriter.OwnerChat,
            new ContextScope(tenantId, relationshipId),
            key,
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement(normal),
            $"owner-memory:correction:{Guid.NewGuid():N}",
            clock.GetUtcNow(),
            ct: ct
        );
    }

    public async Task RetractAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        CancellationToken ct
    )
    {
        await RequireActiveAsync(tenantId, relationshipId, key, ct);
        await writer.RecordAsync(
            ContextWriter.OwnerChat,
            new ContextScope(tenantId, relationshipId),
            key,
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement(
                new Dictionary<string, bool> { [RetractedProperty] = true }
            ),
            $"owner-memory:retraction:{Guid.NewGuid():N}",
            clock.GetUtcNow(),
            ct: ct
        );
    }

    private async Task RequireActiveAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        CancellationToken ct
    )
    {
        if (!IsOwnerKey(key))
            throw new ContextRequestException("owner_memory_key_invalid");
        var items = await ListAsync(tenantId, relationshipId, ct);
        var item = items.FirstOrDefault(candidate => candidate.Key == key);
        if (item is null)
            throw new ContextRequestException("owner_memory_not_found");
        if (item.State == "RETRACTED")
            throw new ContextRequestException("owner_memory_retracted");
    }
}
