// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5 (events inbox.message_received, inbox.thread_taken_over, inbox.thread_handed_back, consent.changed; WC219-R011, WC219-R013, WC219-R014)
// Constitutional basis: C-023, C-059, C-063, ADR-068

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// The outbox of inbox events to the Professional Runtime: at-least-once, idempotent by <c>eventId</c>. A body holds identifiers and codes
/// only: never an identity, a number or a message.
/// </summary>
public sealed class InboxEventPublisher(IInboxStore store, TimeProvider clock)
{
    public async Task PublishAsync(
        InboxScope scope,
        string type,
        Guid? contactId,
        Guid? threadId,
        object body,
        CancellationToken ct
    ) =>
        await store.AppendEventAsync(
            scope,
            new InboxEvent(
                Guid.NewGuid(),
                type,
                contactId,
                threadId,
                JsonSerializer.Serialize(body),
                clock.GetUtcNow()
            ),
            ct
        );

    /// <summary>Hands every pending event to <paramref name="deliver"/> and marks as delivered the ones it accepted; a failure leaves the event pending.</summary>
    public async Task<int> DrainAsync(
        InboxScope scope,
        Func<InboxEvent, CancellationToken, Task<bool>> deliver,
        int take,
        CancellationToken ct
    )
    {
        var delivered = 0;
        foreach (var pending in await store.ListEventsAsync(scope, true, take, ct))
        {
            bool ok;
            try
            {
                ok = await deliver(pending, ct);
            }
            catch (HttpRequestException)
            {
                ok = false;
            }
            if (!ok)
                continue;
            await store.MarkEventDeliveredAsync(scope, pending.EventId, clock.GetUtcNow(), ct);
            delivered++;
        }
        return delivered;
    }
}
