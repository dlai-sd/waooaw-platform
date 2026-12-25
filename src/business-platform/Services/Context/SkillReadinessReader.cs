// Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder direction on S2 (2026-12-25)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Context;

public static class SkillReadinessStates
{
    public const string VerifiedOutcome = "VERIFIED_OUTCOME";
    public const string ApprovedGoal = "APPROVED_GOAL";
}

/// <summary>One skill of this relationship the platform has a record for. The basis names the component whose record it is; nothing here is a verdict of its own.</summary>
public sealed record SnapshotSkillReadiness(string SkillId, string State, string Basis);

public sealed record SnapshotReadiness(
    IReadOnlyList<SnapshotSkillReadiness> Skills,
    DateTimeOffset GeneratedAt
);

public interface ISkillReadinessReader
{
    Task<IReadOnlyList<SnapshotSkillReadiness>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>
/// Skill outcome readiness read from the records that already own it, with no ledger of its own:
/// <list type="bullet">
/// <item>A verified outcome: the improvement ledger (<see cref="ILedgerStore"/>) holds a reconciliation, computed from independent result events, of a
/// prediction a skill made for this relationship. The skill is VERIFIED_OUTCOME.</item>
/// <item>An approved decision: the owner's approved goal item (<see cref="IAgentOperationStore"/>, kind GOAL) names the skill in its payload. The skill is
/// APPROVED_GOAL, which is a decision and not an outcome, and it never outranks a verified outcome.</item>
/// </list>
/// Workstream state, execution and verification records carry no skill reference in the stores that hold them today, so they are not read here and
/// nothing is inferred from them. The reasoner consumes this; it cannot write it.
/// </summary>
public sealed class SkillReadinessReader(ILedgerStore ledger, IAgentOperationStore items)
    : ISkillReadinessReader
{
    public async Task<IReadOnlyList<SnapshotSkillReadiness>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var scope = new LedgerScope(tenantId, relationshipId);
        var predictions = (await ledger.PredictionsAsync(scope, ct)).ToDictionary(
            prediction => prediction.PredictionId,
            prediction => prediction.SkillId,
            StringComparer.Ordinal
        );
        var verified = (await ledger.ReconciliationsAsync(scope, ct))
            .Select(row => predictions.GetValueOrDefault(row.PredictionId))
            .Where(skill => !string.IsNullOrEmpty(skill))
            .Select(skill => skill!)
            .ToHashSet(StringComparer.Ordinal);
        var approved = (await items.ListAsync(tenantId, relationshipId, ct))
            .Where(item =>
                item.Kind == OperationVocabulary.Kinds.Goal
                && item.State == OperationVocabulary.States.Approved
                && item.IsApproved
            )
            .Select(GoalSkill)
            .Where(skill => !string.IsNullOrEmpty(skill))
            .Select(skill => skill!)
            .ToHashSet(StringComparer.Ordinal);
        return verified
            .Select(skill => new SnapshotSkillReadiness(
                skill,
                SkillReadinessStates.VerifiedOutcome,
                "ledger.reconciliation"
            ))
            .Concat(
                approved
                    .Where(skill => !verified.Contains(skill))
                    .Select(skill => new SnapshotSkillReadiness(
                        skill,
                        SkillReadinessStates.ApprovedGoal,
                        "operation.goal.approved"
                    ))
            )
            .OrderBy(row => row.SkillId, StringComparer.Ordinal)
            .ToArray();
    }

    private static string? GoalSkill(OperationItem goal) =>
        goal.Payload.ValueKind == JsonValueKind.Object
        && goal.Payload.TryGetProperty("skillId", out var skill)
        && skill.ValueKind == JsonValueKind.String
            ? skill.GetString()
            : null;
}
