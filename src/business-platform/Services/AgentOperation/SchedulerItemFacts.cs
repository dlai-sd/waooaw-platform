// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9, §12 GK-R006 (the item-facts read of the scheduler; WC217-R200)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046, FD-22

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// What the platform holds about one calendar item at this moment, as the scheduler needs it before a publish. Read only:
/// <c>LockedDigest</c> is the digest of the exact approved version that has both its APPROVAL and its SCOPE_CONFIRMATION, and is null
/// when it has not (or when <c>version</c> is not the approved one). Nothing here is a credential.
/// </summary>
public sealed record SchedulerItemFactsView(
    Guid ItemId,
    int ItemVersion,
    string? LockedDigest,
    string Channel,
    string PlatformId,
    bool ChannelReady,
    int ApprovedVersionNo,
    string State
);

public interface ISchedulerItemFacts
{
    Task<SchedulerItemFactsView> ReadAsync(
        OperationCaller caller,
        Guid itemId,
        int version,
        CancellationToken ct
    );
}

/// <summary>Reads through the existing item store, the approval records and the connection interface; it writes nothing.</summary>
public sealed class SchedulerItemFacts(
    IAgentOperationStore store,
    ICustomerConnectionInterface connections,
    ApprovalArtifactService? approvals = null
) : ISchedulerItemFacts
{
    private static readonly IReadOnlyDictionary<string, string> ConnectorOfChannel = new Dictionary<
        string,
        string
    >(StringComparer.Ordinal)
    {
        ["facebook"] = "META_FACEBOOK",
        ["instagram"] = "META_INSTAGRAM",
        ["linkedin"] = "LINKEDIN",
    };

    public async Task<SchedulerItemFactsView> ReadAsync(
        OperationCaller caller,
        Guid itemId,
        int version,
        CancellationToken ct
    )
    {
        if (!SchedulerActor.Is(caller))
            throw new AgentOperationException(
                403,
                AgentOperationCodes.ActNotPermitted,
                "Only the scheduler can do this."
            );
        var item = await RequireAsync(caller, itemId, ct);
        var slot = item.Kind == OperationVocabulary.Kinds.Slot ? item : null;
        var content = slot is null
            ? item
            : await RequireAsync(caller, slot.ParentId ?? Guid.Empty, ct);
        if (content.Kind != OperationVocabulary.Kinds.Content)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That is not a scheduled post."
            );
        var platformId = slot?.PlatformId ?? content.PlatformId ?? "";
        var channel = platformId.ToLowerInvariant();
        var slotVersion = slot is null ? version : ScheduledVersionOf(slot);
        var locked =
            content.IsApproved && content.ApprovedVersionNo == version && slotVersion == version
                ? await LockedDigestAsync(caller, content, ct)
                : null;
        return new SchedulerItemFactsView(
            itemId,
            content.IsApproved ? content.ApprovedVersionNo : content.VersionNo,
            locked,
            channel,
            platformId,
            await ChannelReadyAsync(caller.TenantId, channel, ct),
            content.ApprovedVersionNo,
            item.State
        );
    }

    private async Task<string?> LockedDigestAsync(
        OperationCaller caller,
        OperationItem content,
        CancellationToken ct
    )
    {
        if (approvals is not { Enabled: true })
            return null;
        var link = await approvals.FindLinkAsync(
            caller.TenantId,
            caller.RelationshipId,
            content.ItemId,
            content.ApprovedVersionNo,
            ct
        );
        if (link is null)
            return null;
        var steps = await approvals.StepsAsync(
            caller.TenantId,
            caller.RelationshipId,
            content.ItemId,
            content.ApprovedVersionNo,
            ct
        );
        return steps.Approved && steps.ConfirmedTo is not null ? link.ArtifactDigest : null;
    }

    // A channel the platform does not know, or a connection that cannot be read, is not ready.
    private async Task<bool> ChannelReadyAsync(Guid tenantId, string channel, CancellationToken ct)
    {
        if (!ConnectorOfChannel.TryGetValue(channel, out var connector))
            return false;
        try
        {
            return (await connections.ListAsync(tenantId, ct)).Any(fact =>
                fact.Connector == connector && fact.Status == "CONNECTED"
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return false;
        }
    }

    private async Task<OperationItem> RequireAsync(
        OperationCaller caller,
        Guid itemId,
        CancellationToken ct
    ) =>
        await store.GetAsync(caller.TenantId, caller.RelationshipId, itemId, ct)
        ?? throw new AgentOperationException(
            404,
            AgentOperationCodes.NotFound,
            "That item was not found."
        );

    private static int ScheduledVersionOf(OperationItem slot) =>
        slot.Payload.ValueKind == JsonValueKind.Object
        && slot.Payload.TryGetProperty("contentVersion", out var version)
        && version.TryGetInt32(out var number)
            ? number
            : -1;
}
