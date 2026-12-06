// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009, R015 (a chat answer reaches its field)
// Constitutional basis: C-048, C-049, C-059, C-063

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// When a customer answers the question the agent just asked, the answer becomes a proposed line against that question's field
/// on the shared profile list. It waits for the customer's own confirmation like every other line (C-048), no model reads it,
/// and a failure here never stops the conversation. The operation service is resolved when needed, because it posts into the
/// conversation and the conversation resolves this class.
/// </summary>
public sealed class ChatFieldCapture(
    IServiceProvider services,
    ILogger<ChatFieldCapture>? logger = null
)
{
    private const int MaximumValueLength = OperationVocabulary.MaximumTitleLength - 40;

    /// <summary>The field the agent's latest reply asked about, when that reply directly precedes this customer message.</summary>
    public static async Task<ProfileField?> AskedFieldAsync(
        ConversationStoreDbContext store,
        Guid conversationId,
        long sequence,
        CancellationToken ct
    )
    {
        var previous = await store
            .Messages.AsNoTracking()
            .Where(value => value.ConversationId == conversationId && value.Sequence < sequence)
            .OrderByDescending(value => value.Sequence)
            .Select(value => new { value.Actor, value.ContentJson })
            .FirstOrDefaultAsync(ct);
        return previous is { Actor: "PROFESSIONAL" }
            ? ProfileFieldCatalog.ByAgentQuestion(TextOf(previous.ContentJson))
            : null;
    }

    public async Task CaptureAsync(
        IDbContextFactory<ConversationStoreDbContext> stores,
        Guid conversationId,
        Guid messageId,
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        string text,
        CancellationToken ct
    )
    {
        try
        {
            var value = text.Trim();
            // Only an answer is saved to a field; a greeting, a question or a request is answered in words and saves nothing.
            if (value.Length == 0 || ChatIntent.Classify(value) != ChatIntentKind.Answer)
                return;
            ProfileField? field;
            await using (var store = await stores.CreateDbContextAsync(ct))
            {
                var sequence = await store
                    .Messages.AsNoTracking()
                    .Where(item =>
                        item.MessageId == messageId && item.ConversationId == conversationId
                    )
                    .Select(item => (long?)item.Sequence)
                    .SingleOrDefaultAsync(ct);
                if (sequence is null)
                    return;
                field = await AskedFieldAsync(store, conversationId, sequence.Value, ct);
            }
            if (field is null)
                return;
            var caller = await services
                .GetRequiredService<IOperationCallerFactory>()
                .CreateAsync(tenantId, relationshipId, participantId, ct);
            if (caller is null)
                return;
            if (value.Length > MaximumValueLength)
                value = value[..MaximumValueLength];
            await services
                .GetRequiredService<AgentOperationService>()
                .CreateItemAsync(
                    caller,
                    messageId,
                    new CreateItemRequest(
                        OperationVocabulary.Kinds.ProfileLabel,
                        null,
                        null,
                        null,
                        $"{field.Label}: {value}",
                        null,
                        null,
                        null,
                        null,
                        null,
                        OperationVocabulary.Routes.Asked,
                        field.FieldId
                    ),
                    ct
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "Chat answer was not saved to its field: {ExceptionType}",
                exception.GetType().Name
            );
        }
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
}
