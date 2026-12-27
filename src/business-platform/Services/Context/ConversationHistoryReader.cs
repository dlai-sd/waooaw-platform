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
    DateTimeOffset GeneratedAt,
    IReadOnlyList<SnapshotQuestion>? Questions = null,
    DateTimeOffset? QuestionsCoveredFrom = null
);

/// <summary>A question the professional put to the owner and whether any owner message followed it. Read from the same conversation store as the exchanges, over a wider span.</summary>
public sealed record SnapshotQuestion(string Question, DateTimeOffset AskedAt, bool Answered);

/// <summary>The questions found and, when the scan stopped before the beginning of the relationship, the time it reaches back to; null means it covers everything.</summary>
public sealed record QuestionLedger(
    IReadOnlyList<SnapshotQuestion> Questions,
    DateTimeOffset? CoveredFrom
);

public interface IConversationHistoryReader
{
    /// <summary>The relationship's own recent messages, oldest first. Only the tenant and relationship asked for are ever read.</summary>
    Task<IReadOnlyList<SnapshotExchange>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );

    /// <summary>The questions the professional asked this relationship, across its conversations and beyond the recent window, with whether each was answered.</summary>
    Task<QuestionLedger> ReadQuestionsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult(new QuestionLedger([], null));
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
    public const int MaximumQuestionScan = 400;
    public const int MaximumQuestions = 60;
    public const int MaximumQuestionCharacters = 300;

    private static readonly System.Text.RegularExpressions.Regex QuestionSentence = new(
        @"[^?\uFF1F.!\n]*[?\uFF1F]",
        System.Text.RegularExpressions.RegexOptions.Compiled
    );

    /// <summary>
    /// Every question the professional asked this relationship that the scan reaches, across all of its conversations, with whether an owner message came
    /// after it. It reads the same store as <see cref="ReadAsync"/> over a wider span (so a question does not become unanswered when it falls out of the
    /// recent window), writes nothing and keeps no state, so a restart of the runtime loses nothing.
    /// </summary>
    public async Task<QuestionLedger> ReadQuestionsAsync(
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
            .Take(MaximumQuestionScan)
            .ToListAsync(ct);
        return QuestionsOf(rows, rows.Count >= MaximumQuestionScan);
    }

    /// <summary>The questions in stored rows (any order) with their answered state; <paramref name="truncated"/> says the scan stopped before the first message.</summary>
    public static QuestionLedger QuestionsOf(
        IReadOnlyList<ConversationMessage> rows,
        bool truncated
    )
    {
        var ordered = rows.OrderBy(message => message.AcceptedAt)
            .ThenBy(message => message.Sequence)
            .ToList();
        ConversationMessage? latestCustomer = null;
        foreach (var message in ordered)
            if (message.Actor == "CUSTOMER" && TextOf(message.ContentJson).Length > 0)
                latestCustomer = message;
        var questions = new List<SnapshotQuestion>();
        foreach (var message in ordered.Where(message => message.Actor == "PROFESSIONAL"))
        {
            var answered =
                latestCustomer is not null
                && (
                    latestCustomer.AcceptedAt > message.AcceptedAt
                    || (
                        latestCustomer.AcceptedAt == message.AcceptedAt
                        && latestCustomer.Sequence > message.Sequence
                    )
                );
            foreach (
                System.Text.RegularExpressions.Match match in QuestionSentence.Matches(
                    TextOf(message.ContentJson)
                )
            )
            {
                var sentence = match.Value.Trim();
                if (sentence.Length > 4)
                    questions.Add(
                        new SnapshotQuestion(
                            sentence.Length > MaximumQuestionCharacters
                                ? sentence[..MaximumQuestionCharacters]
                                : sentence,
                            message.AcceptedAt,
                            answered
                        )
                    );
            }
        }
        var kept =
            questions.Count > MaximumQuestions
                ? questions.Skip(questions.Count - MaximumQuestions).ToList()
                : questions;
        return new QuestionLedger(
            kept,
            truncated && ordered.Count > 0 ? ordered[0].AcceptedAt : null
        );
    }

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
