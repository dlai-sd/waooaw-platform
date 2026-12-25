// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); finding H1
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>One earlier message of the relationship, in its own words, as the dispatch carries it. Conversation only: never a decision or a verified outcome.</summary>
public sealed record SnapshotExchange(
    string Id,
    long Sequence,
    string Actor,
    DateTimeOffset At,
    string Text,
    string RelationshipId,
    string? Skill,
    string? DialogueAct,
    string? ReplyTo,
    SnapshotConclusion? Conclusion,
    string? GoalRef = null,
    string? WorkstreamRef = null
);

/// <summary>What the message concluded, when it was recorded with a conclusion: the professional's recommendation is not the customer's decision.</summary>
public sealed record SnapshotConclusion(
    string? Recommendation,
    string? CustomerDecision,
    string? NextAction,
    string? OpenItems
);

public sealed record SnapshotConversation(
    IReadOnlyList<SnapshotExchange> Entries,
    DateTimeOffset GeneratedAt
);

public interface IConversationHistoryReader
{
    /// <summary>The relationship's own recent messages, oldest first. Only the tenant and relationship asked for are ever read.</summary>
    Task<IReadOnlyList<SnapshotExchange>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>
/// Reuses the conversation store. Nothing is copied or summarised here: the original wording is read at dispatch, bounded, and the runtime chooses which
/// exchanges matter for the turn. A message of another tenant or relationship cannot be returned, and system messages are not conversation.
/// </summary>
public sealed class ConversationHistoryReader(
    IDbContextFactory<ConversationStoreDbContext> factory,
    IConfiguration? configuration = null
) : IConversationHistoryReader
{
    public const int MaximumMessages = 40;
    public const int MaximumTextCharacters = 1500;
    public const int MaximumTotalCharacters = 24576;

    public async Task<IReadOnlyList<SnapshotExchange>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        var rows = await db
            .Messages.AsNoTracking()
            .Where(message =>
                message.TenantId == tenantId
                && message.RelationshipId == relationshipId
                && (message.Actor == "CUSTOMER" || message.Actor == "PROFESSIONAL")
            )
            .OrderByDescending(message => message.AcceptedAt)
            .ThenByDescending(message => message.Sequence)
            .Take(MaximumMessages)
            .ToListAsync(ct);
        var mapped = Map(
            rows.OrderBy(message => message.AcceptedAt).ThenBy(message => message.Sequence)
        );
        if (
            configuration is null
            || !MemorySwitches.On(configuration, MemorySwitches.ConversationReferences)
            || !db.Database.IsRelational()
            || mapped.Count == 0
        )
            return mapped;
        return await WithReferencesAsync(db, tenantId, relationshipId, mapped, ct);
    }

    private sealed record ReferenceRow(Guid MessageId, Guid? GoalRef, string? WorkstreamRef);

    /// <summary>
    /// The goal and workstream each message was tied to when it was written, if the prepared migration is applied and the references switch is on, as the
    /// ids the memory read serves those goals and workstreams under, so the runtime can match them. Absent references stay absent.
    /// </summary>
    private static async Task<IReadOnlyList<SnapshotExchange>> WithReferencesAsync(
        ConversationStoreDbContext db,
        Guid tenantId,
        Guid relationshipId,
        IReadOnlyList<SnapshotExchange> mapped,
        CancellationToken ct
    )
    {
        var ids = mapped.Select(entry => Guid.Parse(entry.Id)).ToArray();
        var found = await db
            .Database.SqlQuery<ReferenceRow>(
                $"""
                SELECT message_id AS "MessageId", goal_ref AS "GoalRef", workstream_ref AS "WorkstreamRef"
                FROM business.conversation_messages
                WHERE tenant_id = {tenantId}
                  AND relationship_id = {relationshipId}
                  AND message_id = ANY({ids})
                  AND (goal_ref IS NOT NULL OR workstream_ref IS NOT NULL)
                """
            )
            .ToListAsync(ct);
        var byMessage = found.ToDictionary(row => row.MessageId.ToString());
        return mapped
            .Select(entry =>
                byMessage.TryGetValue(entry.Id, out var row)
                    ? entry with
                    {
                        GoalRef = row.GoalRef is { } goal
                            ? ContextReadService.IdOf(ContextKinds.Goals, goal.ToString("N"))
                            : null,
                        WorkstreamRef = row.WorkstreamRef is { } stream
                            ? ContextReadService.IdOf(ContextKinds.Workstreams, stream)
                            : null,
                    }
                    : entry
            )
            .ToArray();
    }

    /// <summary>Maps stored rows to exchanges, oldest first: text from the stored blocks, a professional message answering the customer message before it in the same conversation, and the oldest dropped until the total is within its bound.</summary>
    public static IReadOnlyList<SnapshotExchange> Map(IEnumerable<ConversationMessage> ordered)
    {
        var result = new List<SnapshotExchange>();
        var lastCustomer = new Dictionary<Guid, string>();
        foreach (var message in ordered)
        {
            var text = TextOf(message.ContentJson);
            if (text.Length == 0)
                continue;
            var id = message.MessageId.ToString();
            var customer = message.Actor == "CUSTOMER";
            result.Add(
                new SnapshotExchange(
                    id,
                    message.Sequence,
                    message.Actor,
                    message.AcceptedAt,
                    text.Length > MaximumTextCharacters ? text[..MaximumTextCharacters] : text,
                    message.RelationshipId.ToString(),
                    string.IsNullOrEmpty(message.SkillId) ? null : message.SkillId,
                    message.DialogueAct,
                    !customer && lastCustomer.TryGetValue(message.ConversationId, out var answered)
                        ? answered
                        : null,
                    ConclusionOf(message.ConclusionJson)
                )
            );
            if (customer)
                lastCustomer[message.ConversationId] = id;
        }
        while (result.Count > 1 && result.Sum(item => item.Text.Length) > MaximumTotalCharacters)
            result.RemoveAt(0);
        return result;
    }

    internal static string TextOf(string contentJson)
    {
        try
        {
            using var document = JsonDocument.Parse(contentJson);
            return string.Join(
                "\n",
                document
                    .RootElement.EnumerateArray()
                    .Select(block =>
                        block.TryGetProperty("text", out var lower) ? lower.GetString() ?? ""
                        : block.TryGetProperty("Text", out var upper) ? upper.GetString() ?? ""
                        : ""
                    )
                    .Where(text => text.Length > 0)
            );
        }
        catch (JsonException)
        {
            return string.Empty;
        }
    }

    private static SnapshotConclusion? ConclusionOf(string? conclusionJson)
    {
        if (string.IsNullOrWhiteSpace(conclusionJson))
            return null;
        try
        {
            using var document = JsonDocument.Parse(conclusionJson);
            var root = document.RootElement;
            string? Read(string name) =>
                root.TryGetProperty(name, out var camel) && camel.ValueKind == JsonValueKind.String
                    ? camel.GetString()
                : root.TryGetProperty(char.ToUpperInvariant(name[0]) + name[1..], out var pascal)
                && pascal.ValueKind == JsonValueKind.String
                    ? pascal.GetString()
                : null;
            var open =
                root.TryGetProperty("openItems", out var items)
                || root.TryGetProperty("OpenItems", out items)
                    ? items.ValueKind == JsonValueKind.Array
                        ? string.Join("; ", items.EnumerateArray().Select(item => item.GetString()))
                        : items.ToString()
                    : null;
            return new SnapshotConclusion(
                Read("recommendation"),
                Read("customerDecision"),
                Read("nextAction"),
                string.IsNullOrEmpty(open) ? null : open
            );
        }
        catch (JsonException)
        {
            return null;
        }
    }
}
