// Implements: architecture/reference/components/dma-executors-pack.md §3.5, §3.7, §3.8 (the plain Business Profile notices) and dma-group-n-owner-notifications-build-pack.md §5 N1 (WC-218 package I; replaces the logging default)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Alerts;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// The Business Profile notices as owner alerts. Each is declared once per cause and item: the period is the cause and the item, so a
/// repeat folds into the alert already raised. A connection that needs repair is a connection action; every other cause is a scheduled
/// item that did not go as approved. The members without a relationship cannot reach an owner, so they only log the cause with ids.
/// </summary>
public sealed class DeclaredGbpOwnerNotifier(
    IOwnerAlertDeclarer declarer,
    ILogger<DeclaredGbpOwnerNotifier>? logger = null
) : IGbpOwnerNotifier
{
    private const string Title = "Google Business Profile";

    public Task NotifyRateSlippedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) =>
        Declare(
            AlertSignals.ExecutionSlipped,
            "rate_slipped",
            tenantId,
            relationshipId,
            itemId,
            ct
        );

    public Task NotifyReviewAlreadyRepliedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) =>
        Declare(
            AlertSignals.ExecutionSlipped,
            "review_replied",
            tenantId,
            relationshipId,
            itemId,
            ct
        );

    public Task NotifyNeedsRepairAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) =>
        Declare(
            AlertSignals.ConnectionAction,
            "needs_repair",
            tenantId,
            relationshipId,
            itemId,
            ct
        );

    public Task NotifyBeforeValueChangedAsync(GbpBeforeValueNotice notice, CancellationToken ct) =>
        notice.RelationshipId is { } relationshipId
            ? Declare(
                AlertSignals.ExecutionSlipped,
                "before_changed",
                notice.TenantId,
                relationshipId,
                notice.ItemId,
                ct
            )
            : NotReachable("before_value_changed", notice.TenantId, notice.ItemId);

    public Task NotifyRateSlippedAsync(Guid tenantId, Guid itemId, CancellationToken ct) =>
        NotReachable("rate_slipped", tenantId, itemId);

    public Task NotifyReviewAlreadyRepliedAsync(Guid tenantId, Guid itemId, CancellationToken ct) =>
        NotReachable("review_already_replied", tenantId, itemId);

    public Task NotifyNeedsRepairAsync(Guid tenantId, Guid itemId, CancellationToken ct) =>
        NotReachable("needs_repair", tenantId, itemId);

    private Task Declare(
        string signal,
        string cause,
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        CancellationToken ct
    ) =>
        declarer.DeclareAsync(
            tenantId,
            relationshipId,
            signal,
            $"gbp.{cause}:{itemId:N}",
            itemId.ToString("D"),
            Title,
            ct
        );

    private Task NotReachable(string cause, Guid tenantId, Guid itemId)
    {
        logger?.LogInformation(
            "gbp_owner_notice_without_relationship cause={Cause} tenant={TenantId} item={ItemId}",
            cause,
            tenantId,
            itemId
        );
        return Task.CompletedTask;
    }
}
