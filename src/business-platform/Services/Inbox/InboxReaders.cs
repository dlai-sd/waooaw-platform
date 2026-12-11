// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5 (consent is read by pack I through IConsentReader and IContactThreadReader) (WC219-R021)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063, ADR-068

using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// The consent facts for the policy checks (pack I): the live and revoked entries of one contact of this relationship. While the inbox
/// switch is off, for an unknown contact, a contact of another relationship, a malformed id or a store that fails, the answer is
/// <c>null</c> (unavailable), so the check holds the item rather than allowing it, exactly as the default reader did.
/// </summary>
public sealed class ConsentReader(IConfiguration configuration, IInboxStore store) : IConsentReader
{
    public async Task<IReadOnlyList<ConsentEntry>?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    )
    {
        if (!InboxSettings.On(configuration) || !Guid.TryParse(contactId, out var id))
            return null;
        var scope = new InboxScope(tenantId, relationshipId);
        try
        {
            if (await store.GetContactAsync(scope, id, ct) is null)
                return null;
            var entries = await store.ListConsentAsync(scope, id, ct);
            return
            [
                .. entries.Select(entry => new ConsentEntry(
                    contactId,
                    entry.Channel,
                    entry.Purpose,
                    entry.Source,
                    entry.Live,
                    entry.EnquiryRef,
                    entry.RecordedAt
                )),
            ];
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            return null;
        }
    }
}

/// <summary>
/// The thread facts for the policy checks: the last inbound time (the channel window), whether the assistant introduced itself, whether the
/// owner holds the thread, whether a STOP was received and the sends of the last 35 days (the caps look back 30). Unavailable (<c>null</c>)
/// under the same conditions as the consent reader.
/// </summary>
public sealed class ContactThreadReader(
    IConfiguration configuration,
    IInboxStore store,
    TimeProvider clock
) : IContactThreadReader
{
    private static readonly TimeSpan LookBack = TimeSpan.FromDays(35);

    public async Task<ContactThread?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    )
    {
        if (!InboxSettings.On(configuration) || !Guid.TryParse(contactId, out var id))
            return null;
        var scope = new InboxScope(tenantId, relationshipId);
        try
        {
            if (await store.GetContactAsync(scope, id, ct) is null)
                return null;
            var thread = await store.FindThreadAsync(scope, id, null, ct);
            var stop = false;
            foreach (var identity in await store.ListIdentitiesAsync(scope, id, ct))
                stop |= await store.IsSuppressedAsync(
                    scope,
                    identity.Channel,
                    identity.IdentityHash,
                    ct
                );
            var sends = await store.ListSendsAsync(scope, id, clock.GetUtcNow() - LookBack, ct);
            return new ContactThread(
                thread?.LastInboundAt,
                thread?.AssistantIntroduced ?? false,
                thread?.State is ThreadStates.WaitingOwner or ThreadStates.MutedByOwner,
                stop,
                [.. sends.Where(s => s.Purpose == ConsentPurposes.Marketing).Select(s => s.At)],
                [.. sends.Where(s => s.Purpose == ConsentPurposes.Reminder).Select(s => s.At)]
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            return null;
        }
    }
}
