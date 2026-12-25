// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder decision D1 (2026-12-25)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Context;

public interface IOwnerStatementRecorder
{
    /// <summary>Stores what the owner explicitly said that the reasoner proposed to remember. Returns how many facts were written.</summary>
    Task<int> RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid messageId,
        string ownerText,
        JsonElement completionData,
        CancellationToken ct
    );
}

/// <summary>
/// The platform's side of a reasoner proposal to remember what the owner said. The model proposes a classification (preference, constraint or
/// correction) with the owner's exact words; this class validates every point again against the owner's own message, which it is given by the caller from
/// the conversation store and never by the runtime, and persists the survivors as <c>Said</c> facts through the one fact writer. The statement is stored
/// word for word with the message as its source; the classification is in the key; a correction is a later fact under the key it corrects, so the earlier
/// statement stays on record, superseded. An inferred preference cannot pass (the quote must be the owner's words), nothing is written for the agent,
/// and no authority is created: a fact is data about what was said.
/// </summary>
public sealed partial class OwnerStatementRecorder(
    ContextFactWriter writer,
    IContextFactStore store,
    TimeProvider clock,
    IConfiguration configuration,
    ILogger<OwnerStatementRecorder>? logger = null
) : IOwnerStatementRecorder
{
    public const int MaximumPoints = 3;
    public const int MinimumQuoteCharacters = 6;
    public const int MaximumQuoteCharacters = 200;
    public const string KeyPrefix = "owner.";

    private static readonly string[] Kinds = ["PREFERENCE", "CONSTRAINT", "CORRECTION"];

    [GeneratedRegex(@"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")]
    private static partial Regex Email();

    [GeneratedRegex(@"(?<![\w])\+?\d[\d\s\-()]{6,}\d(?![\w])")]
    private static partial Regex Phone();

    [GeneratedRegex("^[a-z][a-z0-9_.]{1,63}$")]
    private static partial Regex KeyPattern();

    private static string Normal(string text) =>
        string.Join(' ', text.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));

    public async Task<int> RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid messageId,
        string ownerText,
        JsonElement completionData,
        CancellationToken ct
    )
    {
        if (
            !MemorySwitches.On(configuration, MemorySwitches.OwnerStatements)
            || completionData.ValueKind != JsonValueKind.Object
            || !completionData.TryGetProperty("ownerPoints", out var points)
            || points.ValueKind != JsonValueKind.Array
            || string.IsNullOrWhiteSpace(ownerText)
        )
            return 0;
        var said = Normal(ownerText);
        var now = clock.GetUtcNow();
        var existing = (await store.ListAsync(tenantId, relationshipId, now, ct))
            .GroupBy(fact => fact.Key, StringComparer.Ordinal)
            .Where(group =>
                !OwnerMemoryService.IsRetraction(
                    group.OrderByDescending(fact => fact.ObservedAt).First().Value
                )
            )
            .Select(group => group.Key)
            .ToHashSet(StringComparer.Ordinal);
        var scope = new ContextScope(tenantId, relationshipId);
        var written = 0;
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var point in points.EnumerateArray().Take(MaximumPoints))
        {
            if (point.ValueKind != JsonValueKind.Object)
                continue;
            var kind = Text(point, "kind");
            var quote = Text(point, "quote") is { } raw ? Normal(raw) : null;
            if (
                kind is null
                || !Kinds.Contains(kind)
                || quote is null
                || quote.Length is < MinimumQuoteCharacters or > MaximumQuoteCharacters
                || !said.Contains(quote, StringComparison.Ordinal)
                || Email().IsMatch(quote)
                || Phone().IsMatch(quote)
            )
                continue;
            string key;
            if (kind == "CORRECTION")
            {
                var target = Text(point, "targetKey");
                if (target is null || !KeyPattern().IsMatch(target) || !existing.Contains(target))
                    continue;
                key = target;
            }
            else
            {
                if (Text(point, "targetKey") is not null)
                    continue;
                key = $"{KeyPrefix}{kind.ToLowerInvariant()}.{Hash(quote)}";
            }
            if (!seen.Add($"{key}|{quote}"))
                continue;
            try
            {
                if (
                    await writer.RecordAsync(
                        ContextWriter.OwnerChat,
                        scope,
                        key,
                        ContextProvenance.Said,
                        JsonSerializer.SerializeToElement(quote),
                        $"conversation:{messageId}",
                        now,
                        ct: ct
                    )
                )
                    written++;
            }
            catch (ContextRequestException error)
            {
                logger?.LogWarning("An owner statement was not stored: {Code}.", error.Message);
            }
        }
        return written;
    }

    private static string? Text(JsonElement point, string name) =>
        point.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static string Hash(string quote) =>
        Convert
            .ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(quote)))[..10]
            .ToLowerInvariant();
}
