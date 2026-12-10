// Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §4 Existing Seams Extended, §6 GO-R004, GO-R016 (WC213-R060, WC213-R061)
// Constitutional basis: C-001, C-049, C-059, C-063

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>What a router may look at: the skills pinned to the relationship (already limited to her plan and to what is ready) and the last one she spoke to.</summary>
public sealed record ConversationRoutingRequest(
    Guid TenantId,
    Guid RelationshipId,
    IReadOnlyList<string> PinnedSkills,
    string? LastSpokenSkill
);

/// <summary>
/// Chooses the skill of a conversation turn when several are pinned. A choice outside the pinned set is never used: routing
/// cannot reach a skill that is not in her plan, not ready or held by the kill switch.
/// </summary>
public interface IConversationSkillRouter
{
    bool Enabled { get; }

    Task<string?> ChooseAsync(
        ConversationRoutingRequest request,
        CancellationToken cancellationToken
    );
}

/// <summary>
/// The platform-side default: stay with the skill she last spoke to while it is still pinned, otherwise take the first pinned
/// skill in the catalogue's own order. It is deterministic and makes no model call; the governed classification of the
/// runtime's router replaces it behind the same seam. Switched by <c>SkillEngine:ConversationLayerEnabled</c>, off by default.
/// </summary>
public sealed class ConfigurationConversationSkillRouter(IConfiguration configuration)
    : IConversationSkillRouter
{
    public bool Enabled => InferenceKindAdmission.ConversationLayerEnabled(configuration);

    public Task<string?> ChooseAsync(
        ConversationRoutingRequest request,
        CancellationToken cancellationToken
    )
    {
        var pinned = request
            .PinnedSkills.Where(skill => !string.IsNullOrWhiteSpace(skill))
            .ToList();
        if (request.LastSpokenSkill is { } last && pinned.Contains(last, StringComparer.Ordinal))
            return Task.FromResult<string?>(last);
        return Task.FromResult(pinned.FirstOrDefault());
    }
}
