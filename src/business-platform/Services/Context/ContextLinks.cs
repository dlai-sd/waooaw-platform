// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S3: the link between a workstream, its goal and its skill, read-only)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>
/// The link between a goal, a workstream and a skill, derived only from the owner's Agent Operation items of one relationship (the list given to it).
/// Nothing is stored and nothing is inferred beyond what an item names: a goal is linked to a skill by its payload <c>skillId</c>, a workstream by the
/// payload <c>workstreamId</c> (else its own item) and its <c>skillId</c>. A skill that names more than one workstream has no single workstream.
/// References are the same ids the context read serves as entry ids, so they match the entries a runtime already holds.
/// </summary>
internal sealed class ContextLinks
{
    private readonly IReadOnlyList<OperationItem> items;

    public ContextLinks(IReadOnlyList<OperationItem> items) => this.items = items;

    public static string GoalId(OperationItem goal) =>
        ContextReadService.IdOf(ContextKinds.Goals, goal.ItemId.ToString("N"));

    public static string WorkstreamId(OperationItem node) =>
        ContextReadService.IdOf(ContextKinds.Workstreams, node.ItemId.ToString("N"));

    public static string? SkillOf(OperationItem item) =>
        Text(item.Payload, "skillId") ?? Text(item.Payload, "skill");

    public static string? Text(JsonElement payload, string name) =>
        payload.ValueKind == JsonValueKind.Object
        && payload.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
        && !string.IsNullOrWhiteSpace(value.GetString())
            ? value.GetString()
            : null;

    public static string WorkstreamKeyOf(OperationItem item) =>
        Text(item.Payload, "workstreamId") ?? item.ItemId.ToString("N");

    /// <summary>The one rule for a goal the owner stands behind: CONFIRMED, or APPROVED at the approved version. The context read serves a goal's target, cadence and confirmedAt only for these, and the goal-led layer check uses the same rule.</summary>
    internal static bool IsStanding(OperationItem item) =>
        item.State == OperationVocabulary.States.Confirmed
        || (item.State == OperationVocabulary.States.Approved && item.IsApproved);

    private static bool StandingGoal(OperationItem item) =>
        item.Kind == OperationVocabulary.Kinds.Goal && IsStanding(item);

    private static bool ApprovedNode(OperationItem item) =>
        item.Kind == OperationVocabulary.Kinds.PlanNode
        && item.State == OperationVocabulary.States.Approved
        && item.IsApproved;

    /// <summary>The goal the owner holds for this skill: the latest standing goal item that names it.</summary>
    public OperationItem? GoalForSkill(string skill) =>
        items
            .Where(item => StandingGoal(item) && SkillOf(item) == skill)
            .OrderByDescending(item => item.UpdatedAt)
            .ThenBy(item => item.ItemId)
            .FirstOrDefault();

    /// <summary>The reference of the workstream with this key: the latest approved item of it, which is the entry the read serves for the workstream.</summary>
    public string? WorkstreamRefForKey(string key) =>
        items
            .Where(item => ApprovedNode(item) && WorkstreamKeyOf(item) == key)
            .OrderByDescending(item => item.UpdatedAt)
            .ThenByDescending(item => item.CreatedAt)
            .ThenBy(item => item.ItemId)
            .Select(WorkstreamId)
            .FirstOrDefault();

    /// <summary>The one workstream that names this skill, or null when none or several do.</summary>
    public string? WorkstreamRefForSkill(string skill)
    {
        var keys = items
            .Where(item => ApprovedNode(item) && SkillOf(item) == skill)
            .Select(WorkstreamKeyOf)
            .Distinct(StringComparer.Ordinal)
            .ToArray();
        return keys.Length == 1 ? WorkstreamRefForKey(keys[0]) : null;
    }

    /// <summary>A goal a payload names by item id counts only when it is a goal item of this same relationship.</summary>
    private string? GoalNamedBy(OperationItem item) =>
        GoalNamed(Text(item.Payload, "goalRef") ?? Text(item.Payload, "goalId"));

    /// <summary>
    /// The links a claim made inside a payload that is not an owner item (an artifact awaiting the owner) may carry: a goal or workstream only when one of the
    /// owner's own records of this relationship answers to what the claim names.
    /// </summary>
    public (string? GoalRef, string? WorkstreamRef) Resolve(
        string? skill,
        string? workstreamKey,
        string? goalNamed
    ) =>
        (
            GoalNamed(goalNamed)
                ?? (
                    skill is null ? null
                    : GoalForSkill(skill) is { } g ? GoalId(g)
                    : null
                ),
            workstreamKey is not null ? WorkstreamRefForKey(workstreamKey)
            : skill is not null ? WorkstreamRefForSkill(skill)
            : null
        );

    private string? GoalNamed(string? named)
    {
        if (named is null)
            return null;
        var goal = items.FirstOrDefault(other =>
            other.Kind == OperationVocabulary.Kinds.Goal
            && (other.ItemId.ToString("N") == named.Replace("-", "") || GoalId(other) == named)
        );
        return goal is null ? null : GoalId(goal);
    }

    /// <summary>What the entry built from this item may carry: its goal, its workstream and its skill, each only when a record names it.</summary>
    public (string? GoalRef, string? WorkstreamRef, string? Skill) Of(OperationItem item)
    {
        var skill = SkillOf(item);
        if (item.Kind == OperationVocabulary.Kinds.Goal)
            return (
                GoalId(item),
                Text(item.Payload, "workstreamId") is { } key ? WorkstreamRefForKey(key)
                : skill is null ? null
                : WorkstreamRefForSkill(skill),
                skill
            );
        var goal =
            GoalNamedBy(item)
            ?? (
                skill is null ? null
                : GoalForSkill(skill) is { } g ? GoalId(g)
                : null
            );
        var workstream =
            item.Kind == OperationVocabulary.Kinds.PlanNode
                ? WorkstreamRefForKey(WorkstreamKeyOf(item)) ?? WorkstreamId(item)
            : Text(item.Payload, "workstreamId") is { } named ? WorkstreamRefForKey(named)
            : null;
        return (goal, workstream, skill);
    }
}
