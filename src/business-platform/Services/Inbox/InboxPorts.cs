// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §4, §5, §5.2 (WC219-R005, WC219-R014, WC219-R017)
// Constitutional basis: C-001, C-023, C-048, C-049, C-059, C-063, ADR-068

using Waooaw.BusinessPlatform.Services.Alerts;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>Sends one platform notice through a channel (the single STOP confirmation). The fake channel is the only one in this pack.</summary>
public interface IInboxChannelSender
{
    bool CanSend(string channel);

    Task SendAsync(
        InboxScope scope,
        string channel,
        Guid contactId,
        string text,
        CancellationToken ct
    );
}

/// <summary>Cancels the marketing items queued for a contact when she sends STOP. The queue lives with the executors; the default cancels nothing.</summary>
public interface IMarketingQueueCanceller
{
    Task<int> CancelAsync(InboxScope scope, Guid contactId, CancellationToken ct);
}

public sealed class NoQueuedMarketing : IMarketingQueueCanceller
{
    public Task<int> CancelAsync(InboxScope scope, Guid contactId, CancellationToken ct) =>
        Task.FromResult(0);
}

/// <summary>The owner item and the alert of a hand-over (pack N). The item is the thread in <c>WAITING_OWNER</c> with its summary.</summary>
public interface IInboxOwnerNotifier
{
    Task HandoverOpenedAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct);

    Task HandoverClosedAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct);
}

/// <summary>
/// The hand-over becomes an owner alert through the declare path. The alert carries no customer detail and no message text, only that a
/// customer needs her; the period is the thread, so a repeat folds into the alert already raised.
/// </summary>
public sealed class DeclaredInboxOwnerNotifier(IOwnerAlertDeclarer declarer) : IInboxOwnerNotifier
{
    private const string Title = "A customer needs you";

    public Task HandoverOpenedAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct) =>
        declarer.DeclareAsync(
            scope.TenantId,
            scope.RelationshipId,
            AlertSignals.ApprovalsWaiting,
            $"handover:{thread.ThreadId:N}",
            thread.ThreadId.ToString("D"),
            Title,
            ct
        );

    // The item closes when the owner acts; the alert folds away with the rest of her approvals.
    public Task HandoverClosedAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct) =>
        Task.CompletedTask;
}

/// <summary>The relationship an owner may act in. The real answer comes from the relationship's active participants; the default refuses.</summary>
public interface IInboxOwnerAccess
{
    Task<bool> IsActiveParticipantAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

public sealed class UnavailableInboxOwnerAccess : IInboxOwnerAccess
{
    public Task<bool> IsActiveParticipantAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult(false);
}
