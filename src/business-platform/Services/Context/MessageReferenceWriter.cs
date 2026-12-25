// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder direction on H5 (2026-12-25)
// Constitutional basis: C-023, C-059, C-063

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Context;

public sealed record MessageReferences(Guid? GoalRef, string? WorkstreamRef);

public interface IMessageReferenceWriter
{
    /// <summary>Ties the messages of one execution to the goal and workstream the relationship already has for the conversation's skill. Writes nothing when no authoritative record names one.</summary>
    Task<int> WriteAsync(
        ConversationStoreDbContext db,
        Guid tenantId,
        Guid relationshipId,
        string skillId,
        IReadOnlyCollection<Guid> messageIds,
        CancellationToken ct
    );
}

/// <summary>
/// Associates conversation messages with references that already exist, and never invents one. The goal is the owner's approved GOAL item whose
/// payload names the conversation's skill; the workstream is the workstream id of an approved PLAN_NODE whose payload names the skill, and only when exactly
/// one workstream does (two would be a guess). A conversation with neither keeps both references empty. The columns are outside the main message mapping
/// on purpose: they are read and written by SQL behind SkillEngine:ConversationReferencesEnabled, so a database without the prepared migration is not
/// touched and nothing breaks.
/// </summary>
public sealed class MessageReferenceWriter(IAgentOperationStore items, IConfiguration configuration)
    : IMessageReferenceWriter
{
    public async Task<int> WriteAsync(
        ConversationStoreDbContext db,
        Guid tenantId,
        Guid relationshipId,
        string skillId,
        IReadOnlyCollection<Guid> messageIds,
        CancellationToken ct
    )
    {
        if (
            !MemorySwitches.On(configuration, MemorySwitches.ConversationReferences)
            || string.IsNullOrWhiteSpace(skillId)
            || messageIds.Count == 0
            || !db.Database.IsRelational()
        )
            return 0;
        var references = await ResolveAsync(tenantId, relationshipId, skillId, ct);
        if (references.GoalRef is null && references.WorkstreamRef is null)
            return 0;
        var written = 0;
        foreach (var messageId in messageIds)
            written += await db.Database.ExecuteSqlInterpolatedAsync(
                $"""
                UPDATE business.conversation_messages
                SET goal_ref = {references.GoalRef}, workstream_ref = {references.WorkstreamRef}
                WHERE tenant_id = {tenantId}
                  AND relationship_id = {relationshipId}
                  AND message_id = {messageId}
                  AND goal_ref IS NULL
                  AND workstream_ref IS NULL
                """,
                ct
            );
        return written;
    }

    public async Task<MessageReferences> ResolveAsync(
        Guid tenantId,
        Guid relationshipId,
        string skillId,
        CancellationToken ct
    )
    {
        var approved = (await items.ListAsync(tenantId, relationshipId, ct))
            .Where(item =>
                item.State == OperationVocabulary.States.Approved
                && item.IsApproved
                && NamesSkill(item, skillId)
            )
            .ToArray();
        var goal = approved
            .Where(item => item.Kind == OperationVocabulary.Kinds.Goal)
            .OrderByDescending(item => item.UpdatedAt)
            .Select(item => (Guid?)item.ItemId)
            .FirstOrDefault();
        var workstreams = approved
            .Where(item => item.Kind == OperationVocabulary.Kinds.PlanNode)
            .GroupBy(WorkstreamIdOf, StringComparer.Ordinal)
            .ToArray();
        // The reference is the item id of the workstream's latest approved item: the same item the memory read serves as that workstream's entry.
        var workstream =
            workstreams.Length == 1
                ? workstreams[0]
                    .OrderByDescending(item => item.UpdatedAt)
                    .First()
                    .ItemId.ToString("N")
                : null;
        return new MessageReferences(goal, workstream);
    }

    private static bool NamesSkill(OperationItem item, string skillId) =>
        item.Payload.ValueKind == JsonValueKind.Object
        && item.Payload.TryGetProperty("skillId", out var skill)
        && skill.ValueKind == JsonValueKind.String
        && skill.GetString() == skillId;

    private static string WorkstreamIdOf(OperationItem item) =>
        item.Payload.ValueKind == JsonValueKind.Object
        && item.Payload.TryGetProperty("workstreamId", out var id)
        && id.ValueKind == JsonValueKind.String
        && !string.IsNullOrWhiteSpace(id.GetString())
            ? id.GetString()!
            : item.ItemId.ToString("N");
}
