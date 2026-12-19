// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061, WC220-R060)
// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R029, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.AiNativeTrial;

/// <summary>The three tab states, computed from server facts only (WC220-R060).</summary>
public sealed record WorkspaceTabFacts(string Induct, string Goals, string Operations)
{
    public const string InductOpen = "OPEN";
    public const string InductApproved = "APPROVED";
    public const string GoalsOpen = "OPEN";
    public const string GoalsConfirmed = "CONFIRMED";
    public const string OperationsLocked = "LOCKED";
    public const string OperationsReady = "READY";

    /// <summary>Operations opens only when the induction is approved and the goals are confirmed.</summary>
    public static WorkspaceTabFacts Of(bool inductionApproved, bool goalsConfirmed) =>
        new(
            inductionApproved ? InductApproved : InductOpen,
            goalsConfirmed ? GoalsConfirmed : GoalsOpen,
            inductionApproved && goalsConfirmed ? OperationsReady : OperationsLocked
        );
}

/// <summary>
/// What one client may draw: the declarations it negotiated, the fallback blocks for the ones it did not, and the tab states. <c>Sources</c> says where
/// the agent has looked (null when none is known) and <c>OfferConnection</c> is the one closed word <c>google</c> when the latest turn offered the
/// connection card (WC220-R067).
/// </summary>
public sealed record WorkspaceOutputsView(
    IReadOnlyList<JsonElement> Outputs,
    IReadOnlyList<JsonElement> Fallback,
    WorkspaceTabFacts Tabs,
    DateTimeOffset AsOf,
    IReadOnlyList<TrialSource>? Sources = null,
    string? OfferConnection = null
);

public sealed class WorkspaceOutputsService(
    IDbContextFactory<ConversationStoreDbContext> conversations,
    TimeProvider clock,
    ConversationalEmploymentService? employment = null,
    RelationshipConfigurationService? configuration = null,
    TrialSourcesReader? sources = null
)
{
    private const int MaximumComponents = 32;

    /// <summary>What the route answers while the Founder switch is off, and when no delivered state exists: open, open, locked.</summary>
    public WorkspaceOutputsView Closed() =>
        new([], [], WorkspaceTabFacts.Of(false, false), clock.GetUtcNow());

    public async Task<WorkspaceOutputsView> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        ChannelCapabilities capabilities,
        CancellationToken cancellationToken
    )
    {
        var latest = await LatestAsync(tenantId, relationshipId, cancellationToken);
        var outputs = new List<JsonElement>();
        var fallback = new List<JsonElement>();
        foreach (var row in latest)
        {
            if (capabilities.SupportsOutput(row.ComponentKind, row.KindVersion))
                outputs.Add(Parse(row.DeclarationJson));
            else
                fallback.AddRange(Parse(row.FallbackJson).EnumerateArray());
        }
        var puzzleDone = latest.Any(row => PhaseIsDone(row.DeclarationJson));
        // In a trial no goal is locked (WC220-R029), so no verified decision exists: the agent's GOALS declaration says when the owner confirmed.
        var goalsConfirmed =
            latest.Any(row => GoalsStageIsConfirmed(row.DeclarationJson))
            || await GoalsConfirmedAsync(tenantId, relationshipId, cancellationToken);
        return new WorkspaceOutputsView(
            outputs,
            fallback,
            WorkspaceTabFacts.Of(
                puzzleDone || InductionReady(tenantId, relationshipId),
                goalsConfirmed
            ),
            clock.GetUtcNow(),
            sources is null
                ? null
                : await sources.ReadAsync(tenantId, relationshipId, cancellationToken),
            await OfferedConnectionAsync(tenantId, relationshipId, cancellationToken)
        );
    }

    // The offer belongs to the latest turn only: the newest declaration names its execution, and an offer on any declaration of that execution counts.
    private async Task<string?> OfferedConnectionAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var rows = db
            .OutputDeclarations.AsNoTracking()
            .Where(row => row.TenantId == tenantId && row.RelationshipId == relationshipId);
        var newest = await rows.OrderByDescending(row => row.DeclaredAt)
            .ThenByDescending(row => row.Sequence)
            .Select(row => (Guid?)row.ExecutionId)
            .FirstOrDefaultAsync(cancellationToken);
        if (newest is null)
            return null;
        var offer = await rows.Where(row =>
                row.ExecutionId == newest && row.OfferConnection != null
            )
            .Select(row => row.OfferConnection)
            .FirstOrDefaultAsync(cancellationToken);
        return offer == "google" ? offer : null;
    }

    // A newer declaration for the same component replaces the older one; an older one is never edited. The latest row of each component
    // (the puzzle, the goals, the profile, the 90 days and the first week) is read on its own, so a busy component never pushes another out.
    private async Task<IReadOnlyList<ConversationOutputDeclaration>> LatestAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var rows = db
            .OutputDeclarations.AsNoTracking()
            .Where(row => row.TenantId == tenantId && row.RelationshipId == relationshipId);
        var components = await rows.Select(row => row.ComponentId)
            .Distinct()
            .Take(MaximumComponents)
            .ToListAsync(cancellationToken);
        var latest = new List<ConversationOutputDeclaration>();
        foreach (var component in components)
        {
            var row = await rows.Where(candidate => candidate.ComponentId == component)
                .OrderByDescending(candidate => candidate.DeclaredAt)
                .ThenByDescending(candidate => candidate.Sequence)
                .FirstOrDefaultAsync(cancellationToken);
            if (row is not null)
                latest.Add(row);
        }
        return latest.OrderBy(row => row.DeclaredAt).ToList();
    }

    private bool InductionReady(Guid tenantId, Guid relationshipId) =>
        InductionIsReady(employment, tenantId, relationshipId);

    /// <summary>The induction is approved when the employment workspace reads it READY (the same fact the tab states use).</summary>
    public static bool InductionIsReady(
        ConversationalEmploymentService? employment,
        Guid tenantId,
        Guid relationshipId
    ) =>
        employment?.GetWorkspace(tenantId, relationshipId) is { } workspace
        && workspace.Readiness.ValueKind == JsonValueKind.Object
        && workspace.Readiness.TryGetProperty("induction", out var induction)
        && induction.ValueKind == JsonValueKind.String
        && induction.GetString() is "READY" or "READY_WITH_DEFERRED_ITEMS";

    private async Task<bool> GoalsConfirmedAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (configuration is null)
            return false;
        try
        {
            var active = (
                await configuration.GetPortalGoalsAsync(tenantId, relationshipId, cancellationToken)
            )
                .Where(item =>
                    item.Goal.Status.ToUpperInvariant()
                        is not ("SUPERSEDED" or "RETIRED" or "BLOCKED")
                )
                .ToArray();
            return active.Length > 0
                && active.All(item => item.CurrentDecision?.Decision == "VERIFIED");
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return false;
        }
    }

    // The agent declares phase DONE only after the owner approved the induction; no other state in the platform carries that fact yet.
    private static bool PhaseIsDone(string declarationJson)
    {
        using var document = JsonDocument.Parse(declarationJson);
        return document.RootElement.TryGetProperty("componentKind", out var kind)
            && kind.GetString() == "PUZZLE"
            && document.RootElement.TryGetProperty("data", out var data)
            && data.ValueKind == JsonValueKind.Object
            && data.TryGetProperty("phase", out var phase)
            && phase.ValueKind == JsonValueKind.String
            && phase.GetString() == "DONE";
    }

    private static bool GoalsStageIsConfirmed(string declarationJson)
    {
        using var document = JsonDocument.Parse(declarationJson);
        return document.RootElement.TryGetProperty("componentKind", out var kind)
            && kind.GetString() == "GOALS"
            && document.RootElement.TryGetProperty("data", out var data)
            && data.ValueKind == JsonValueKind.Object
            && data.TryGetProperty("stage", out var stage)
            && stage.ValueKind == JsonValueKind.String
            && stage.GetString() == "CONFIRMED"
            && data.TryGetProperty("goals", out var goals)
            && goals.ValueKind == JsonValueKind.Array
            && goals.GetArrayLength() > 0;
    }

    private static JsonElement Parse(string json)
    {
        using var document = JsonDocument.Parse(json);
        return document.RootElement.Clone();
    }
}
