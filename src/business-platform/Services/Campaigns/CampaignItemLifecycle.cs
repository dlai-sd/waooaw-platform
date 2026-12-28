// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.5 (WC229-R046: each projected item state has an entry, an exit, an owner, evidence and a failure path; an exception during dispatch stops dispatch and tells the owner)
// Constitutional basis: C-001, C-023, C-049, C-059

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Campaigns;

public static class ItemStates
{
    public const string None = "NONE";
    public const string Briefed = "BRIEFED";
    public const string Drafted = "DRAFTED";
    public const string Approved = "APPROVED";
    public const string Scheduled = "SCHEDULED";
    public const string Dispatching = "DISPATCHING";
    public const string Published = "PUBLISHED";
    public const string Failed = "FAILED";
    public const string Closed = "CLOSED";
}

public static class ItemActors
{
    public const string Professional = "PROFESSIONAL";
    public const string Owner = "OWNER";
    public const string Platform = "PLATFORM";
}

/// <summary>One allowed move of a campaign item: who may make it, what evidence it needs, and where an item goes when the step fails.</summary>
public sealed record ItemTransition(
    string From,
    string To,
    string Actor,
    string Evidence,
    string? FailurePath
);

public static class CampaignItemRules
{
    /// <summary>The whole lifecycle as data. A state with no row here has no way in; a move not in the table is refused.</summary>
    public static readonly IReadOnlyList<ItemTransition> Transitions =
    [
        new(ItemStates.None, ItemStates.Briefed, ItemActors.Professional, "brief", null),
        new(
            ItemStates.Briefed,
            ItemStates.Drafted,
            ItemActors.Professional,
            "draft",
            ItemStates.Closed
        ),
        new(
            ItemStates.Drafted,
            ItemStates.Approved,
            ItemActors.Owner,
            "approval",
            ItemStates.Closed
        ),
        new(
            ItemStates.Approved,
            ItemStates.Scheduled,
            ItemActors.Platform,
            "schedule",
            ItemStates.Failed
        ),
        new(
            ItemStates.Scheduled,
            ItemStates.Dispatching,
            ItemActors.Platform,
            "dispatch",
            ItemStates.Failed
        ),
        new(
            ItemStates.Dispatching,
            ItemStates.Published,
            ItemActors.Platform,
            "receipt",
            ItemStates.Failed
        ),
        new(ItemStates.Dispatching, ItemStates.Failed, ItemActors.Platform, "error", null),
        new(ItemStates.Scheduled, ItemStates.Failed, ItemActors.Platform, "error", null),
        new(ItemStates.Approved, ItemStates.Failed, ItemActors.Platform, "error", null),
        new(
            ItemStates.Failed,
            ItemStates.Scheduled,
            ItemActors.Owner,
            "retry_decision",
            ItemStates.Closed
        ),
        new(ItemStates.Failed, ItemStates.Closed, ItemActors.Owner, "close_decision", null),
        new(ItemStates.Published, ItemStates.Closed, ItemActors.Platform, "close", null),
        new(ItemStates.Briefed, ItemStates.Closed, ItemActors.Owner, "close_decision", null),
        new(ItemStates.Drafted, ItemStates.Closed, ItemActors.Owner, "close_decision", null),
    ];

    public static ItemTransition? Find(string from, string to) =>
        Transitions.FirstOrDefault(t => t.From == from && t.To == to);
}

public sealed record ItemView(string ItemId, string State, string? PromiseId, string? LastEvidence);

/// <summary>Tells the owner something about their campaign through the platform's governed channels (their consent and mute apply).</summary>
public interface ICampaignOwnerNotice
{
    Task DispatchStoppedAsync(
        CampaignScope scope,
        string campaignId,
        string itemId,
        string errorCode,
        CancellationToken ct
    );
}

public sealed class CampaignItemService(
    ICampaignEventStore store,
    CampaignAccountabilityService campaigns,
    ICampaignOwnerNotice? notice = null
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public static IReadOnlyDictionary<string, ItemView> Project(IReadOnlyList<CampaignEvent> events)
    {
        var items = new Dictionary<string, ItemView>();
        foreach (var entry in events.Where(e => e.Type == "ITEM"))
        {
            var id = entry.Payload.GetProperty("itemId").GetString()!;
            var promise =
                entry.Payload.TryGetProperty("promiseId", out var found)
                && found.ValueKind == JsonValueKind.String
                    ? found.GetString()
                    : items.GetValueOrDefault(id)?.PromiseId;
            items[id] = new ItemView(
                id,
                entry.Payload.GetProperty("to").GetString()!,
                promise,
                entry.Payload.GetProperty("evidenceRef").GetString()
            );
        }
        return items;
    }

    private static bool DispatchStopped(IReadOnlyList<CampaignEvent> events)
    {
        var control = events.LastOrDefault(e => e.Type == "DISPATCH_CONTROL");
        return control is not null && control.Payload.GetProperty("action").GetString() == "STOP";
    }

    public async Task<bool> BriefAsync(
        CampaignScope scope,
        string campaignId,
        string itemId,
        string promiseId,
        string evidenceRef,
        CancellationToken ct
    ) =>
        await MoveAsync(
            scope,
            campaignId,
            itemId,
            ItemStates.Briefed,
            ItemActors.Professional,
            evidenceRef,
            promiseId,
            ct
        );

    public async Task<bool> MoveAsync(
        CampaignScope scope,
        string campaignId,
        string itemId,
        string to,
        string actor,
        string evidenceRef,
        string? promiseId,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(evidenceRef) || evidenceRef.Length > 200)
            throw new CampaignRefusedException("TRANSITION_NEEDS_EVIDENCE");
        string? Guard(IReadOnlyList<CampaignEvent> events)
        {
            if (events.All(e => e.Type != "OPENED"))
                return "CAMPAIGN_UNKNOWN";
            var items = Project(events);
            var from = items.TryGetValue(itemId, out var current) ? current.State : ItemStates.None;
            var rule = CampaignItemRules.Find(from, to);
            if (rule is null)
                return "TRANSITION_NOT_ALLOWED";
            if (rule.Actor != actor)
                return "TRANSITION_WRONG_ACTOR";
            if (
                from == ItemStates.None
                && !Campaign(events).Promises.Any(p => p.PromiseId == promiseId)
            )
                return "PROMISE_UNKNOWN";
            if (to is ItemStates.Dispatching && DispatchStopped(events))
                return "DISPATCH_STOPPED";
            return null;
        }

        var written = await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent(
                "ITEM",
                JsonSerializer.SerializeToElement(
                    new
                    {
                        itemId,
                        to,
                        actor,
                        evidenceRef,
                        promiseId,
                    },
                    Json
                ),
                $"item:{itemId}:{to}:{evidenceRef}"
            ),
            Guard,
            ct
        );
        // A published item with its receipt is the only thing that delivers a promise; a planned item never does.
        if (written && to == ItemStates.Published)
        {
            var view = Project(await store.ListAsync(scope, campaignId, ct))[itemId];
            await campaigns.RecordDeliveryAsync(
                scope,
                campaignId,
                view.PromiseId!,
                1,
                evidenceRef,
                ct
            );
        }
        return written;
    }

    /// <summary>An exception while dispatching: the item fails (its failure path), dispatch for the campaign stops until the owner decides, and the owner is told.</summary>
    public async Task ReportDispatchExceptionAsync(
        CampaignScope scope,
        string campaignId,
        string itemId,
        string errorCode,
        CancellationToken ct
    )
    {
        await MoveAsync(
            scope,
            campaignId,
            itemId,
            ItemStates.Failed,
            ItemActors.Platform,
            $"exception:{errorCode}",
            null,
            ct
        );
        await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent(
                "DISPATCH_CONTROL",
                JsonSerializer.SerializeToElement(
                    new
                    {
                        action = "STOP",
                        itemId,
                        errorCode,
                    },
                    Json
                ),
                $"stop:{itemId}:{errorCode}"
            ),
            null,
            ct
        );
        if (notice is not null)
            await notice.DispatchStoppedAsync(scope, campaignId, itemId, errorCode, ct);
    }

    /// <summary>Only the owner resumes dispatch after a stop.</summary>
    public async Task ResumeDispatchAsync(
        CampaignScope scope,
        string campaignId,
        string actor,
        string decisionRef,
        CancellationToken ct
    )
    {
        if (actor != ItemActors.Owner || string.IsNullOrWhiteSpace(decisionRef))
            throw new CampaignRefusedException("TRANSITION_WRONG_ACTOR");
        await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent(
                "DISPATCH_CONTROL",
                JsonSerializer.SerializeToElement(new { action = "RESUME", decisionRef }, Json),
                $"resume:{decisionRef}"
            ),
            null,
            ct
        );
    }

    public async Task<IReadOnlyDictionary<string, ItemView>> ItemsAsync(
        CampaignScope scope,
        string campaignId,
        CancellationToken ct
    ) => Project(await store.ListAsync(scope, campaignId, ct));

    private static CampaignReport Campaign(IReadOnlyList<CampaignEvent> events) =>
        CampaignAccountabilityService.Fold("c", events);
}
