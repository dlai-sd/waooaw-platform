// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §4 (STOP), §8 (WC219-R011, WC219-R014)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063, ADR-068

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Services.Inbox;

public sealed record StopOutcome(int Revoked, int QueuedCancelled, bool ConfirmationSent);

/// <summary>
/// The consent ledger of the Contact Book. A message from an ad is consent to <b>reply to that enquiry</b> only. A STOP revokes everything
/// but a reply, cancels what marketing was queued, sends one confirmation (never a second) and records the time and the wording. The
/// suppression entry stores the hash only, so it survives erasure.
/// </summary>
public sealed class ConsentLedger(
    IInboxStore store,
    IMarketingQueueCanceller queue,
    IEnumerable<IInboxChannelSender> senders,
    InboxEventPublisher events,
    TimeProvider clock,
    ILogger<ConsentLedger>? logger = null
)
{
    /// <summary>The single confirmation a STOP gets. It names no business and offers nothing.</summary>
    public const string StopConfirmationText =
        "You will not get any more promotional messages. Reply to this chat any time if you have a question.";

    public const string CustomerInitiated = "customer_initiated";
    public const string ContactOptInBasis = "contact_opt_in";
    public const string StopBasis = "stop";

    /// <summary>Level 2 case 1: the customer started the chat. Reply to that enquiry only; never marketing.</summary>
    public ConsentRecord NewEnquiryConsent(Guid contactId, string channel, Guid enquiryRef) =>
        new(
            Guid.NewGuid(),
            contactId,
            channel,
            ConsentPurposes.Reply,
            ConsentSources.CustomerInitiatedEnquiry,
            CustomerInitiated,
            "Customer started the chat",
            enquiryRef.ToString("D"),
            clock.GetUtcNow(),
            null
        );

    /// <summary>The customer's own opt-in for a purpose, with her own wording. Only this can ever allow marketing.</summary>
    public async Task<ConsentRecord> RecordOptInAsync(
        InboxScope scope,
        Guid contactId,
        string channel,
        string purpose,
        string wording,
        CancellationToken ct
    )
    {
        if (!ConsentPurposes.All.Contains(purpose) || string.IsNullOrWhiteSpace(wording))
            throw new InboxException(InboxCodes.RequestInvalid);
        if (await store.GetContactAsync(scope, contactId, ct) is null)
            throw new InboxException(InboxCodes.ContactNotFound);
        var entry = new ConsentRecord(
            Guid.NewGuid(),
            contactId,
            channel,
            purpose,
            ConsentSources.ContactOptIn,
            ContactOptInBasis,
            InboxText.Scrub(wording, 500),
            null,
            clock.GetUtcNow(),
            null
        );
        await store.AppendConsentAsync(scope, entry, ct);
        await PublishAsync(scope, contactId, purpose, "granted", ct);
        return entry;
    }

    public async Task<StopOutcome> HandleStopAsync(
        InboxScope scope,
        Guid contactId,
        string channel,
        string identityHash,
        string keyword,
        CancellationToken ct
    )
    {
        if (await store.GetContactAsync(scope, contactId, ct) is null)
            throw new InboxException(InboxCodes.ContactNotFound);
        var now = clock.GetUtcNow();
        var firstStop = !await store.IsSuppressedAsync(scope, channel, identityHash, ct);
        // Every identity of the contact is suppressed, so a STOP on one channel holds on all of them.
        foreach (var identity in await store.ListIdentitiesAsync(scope, contactId, ct))
            await store.AddSuppressionAsync(
                scope,
                identity.Channel,
                identity.IdentityHash,
                keyword,
                now,
                ct
            );
        var revoked = await store.RevokeConsentAsync(
            scope,
            contactId,
            ConsentPurposes.RevokedByStop,
            now,
            ct
        );
        var cancelled = await queue.CancelAsync(scope, contactId, ct);
        // The ledger keeps the time and the wording as an entry that is born revoked.
        await store.AppendConsentAsync(
            scope,
            new ConsentRecord(
                Guid.NewGuid(),
                contactId,
                channel,
                ConsentPurposes.Marketing,
                ConsentSources.ContactOptIn,
                StopBasis,
                keyword,
                null,
                now,
                now
            ),
            ct
        );
        var sent = false;
        var sender = senders.FirstOrDefault(s => s.CanSend(channel));
        if (firstStop && sender is not null)
        {
            try
            {
                await sender.SendAsync(scope, channel, contactId, StopConfirmationText, ct);
                sent = true;
            }
            catch (HttpRequestException error)
            {
                logger?.LogWarning("STOP confirmation not sent: {Type}", error.GetType().Name);
            }
        }
        await PublishAsync(scope, contactId, "all_marketing", "revoked", ct);
        return new StopOutcome(revoked, cancelled, sent);
    }

    private Task PublishAsync(
        InboxScope scope,
        Guid contactId,
        string purpose,
        string change,
        CancellationToken ct
    ) =>
        events.PublishAsync(
            scope,
            InboxEventTypes.ConsentChanged,
            contactId,
            null,
            new
            {
                contactId,
                purpose,
                change,
            },
            ct
        );
}
