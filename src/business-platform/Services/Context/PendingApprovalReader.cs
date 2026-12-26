// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S3: deliverables awaiting the owner's decision, by skill, workstream and goal, read-only)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>A deliverable of this relationship the owner has not yet decided: the artifact the proposal was registered as, and when it was proposed.</summary>
public sealed record SnapshotPendingApproval(
    Guid ArtifactId,
    string Kind,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? Skill,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? WorkstreamRef,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? GoalRef,
    DateTimeOffset ProposedAt
);

public interface IPendingApprovalReader
{
    Task<IReadOnlyList<SnapshotPendingApproval>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>
/// The relationship's artifacts still in the PROPOSED state (registered by a proposal and not yet locked by the owner's approval, withdrawn or superseded),
/// newest first and bounded, from the real-work ledger as it is; nothing is stored. Only the artifact id, its kind and the time are the platform's own words.
/// A skill the proposal's content names is carried as named, and a workstream or goal is added only when the owner's own approved plan nodes and goals of
/// this relationship answer to what the content names (or to its skill); nothing of the content itself is served.
/// </summary>
public sealed partial class PendingApprovalReader(
    IRealWorkLedger ledger,
    IAgentOperationStore items,
    TimeProvider clock
) : IPendingApprovalReader
{
    public const int Maximum = 20;

    [GeneratedRegex("^[A-Za-z0-9_.-]{1,100}$")]
    private static partial Regex SkillPattern();

    public async Task<IReadOnlyList<SnapshotPendingApproval>> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var records = ledger.List(tenantId, relationshipId);
        var proposedAt = records
            .Where(record => record.Kind == RealWorkKinds.Artifact)
            .Select(record => (Id: ArtifactIdOf(record.Payload), record.CreatedAt))
            .Where(row => row.Id is not null)
            .GroupBy(row => row.Id!.Value)
            .ToDictionary(group => group.Key, group => group.Min(row => row.CreatedAt));
        var pending = RealWorkArtifactService
            .Fold(records)
            .Where(view => view.Status == ArtifactStatus.Proposed)
            .ToArray();
        if (pending.Length == 0)
            return [];
        var links = new ContextLinks(
            (await items.ListAsync(tenantId, relationshipId, ct)).ToArray()
        );
        return pending
            .Select(view =>
            {
                var skill =
                    ContextLinks.Text(view.Content, "skillId") is { } named
                    && SkillPattern().IsMatch(named)
                        ? named
                        : null;
                var (goal, workstream) = links.Resolve(
                    skill,
                    ContextLinks.Text(view.Content, "workstreamId"),
                    ContextLinks.Text(view.Content, "goalRef")
                );
                return new SnapshotPendingApproval(
                    view.ArtifactId,
                    view.ArtifactType,
                    skill,
                    workstream,
                    goal,
                    proposedAt.GetValueOrDefault(view.ArtifactId, clock.GetUtcNow())
                );
            })
            .OrderByDescending(row => row.ProposedAt)
            .ThenBy(row => row.ArtifactId)
            .Take(Maximum)
            .ToArray();
    }

    private static Guid? ArtifactIdOf(JsonElement payload) =>
        payload.ValueKind == JsonValueKind.Object
        && (
            payload.TryGetProperty("ArtifactId", out var id)
            || payload.TryGetProperty("artifactId", out id)
        )
        && id.ValueKind == JsonValueKind.String
        && Guid.TryParse(id.GetString(), out var parsed)
            ? parsed
            : null;
}
