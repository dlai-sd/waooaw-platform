// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §6 (WC219-R002, WC219-R004, WC219-R011, WC219-R013, WC219-R015, WC219-R017)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// The Contact Book of one relationship. Every member takes the scope and answers for that relationship only: a contact, thread or
/// identity of another relationship is simply absent (<c>contact_not_found</c>), never searched for elsewhere (FD-22). Consent history,
/// lead versions and contact fields are append-only; a suppression entry holds the hash only and survives erasure.
/// </summary>
public interface IInboxStore
{
    Task<ContactRecord?> GetContactAsync(InboxScope scope, Guid contactId, CancellationToken ct);

    /// <summary>Every contact of the relationship, oldest first. Used to build audience segments; nothing about another relationship is ever returned.</summary>
    Task<IReadOnlyList<ContactRecord>> ListContactsAsync(InboxScope scope, CancellationToken ct);

    Task<ContactRecord?> FindContactByIdentityAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        CancellationToken ct
    );

    Task<IReadOnlyList<ContactIdentity>> ListIdentitiesAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    );

    /// <summary>One transaction: the contact, her first identity, her thread, the first consent entry and the lead case (version 1).</summary>
    Task CreateContactAsync(
        InboxScope scope,
        ContactRecord contact,
        ContactIdentity identity,
        ThreadRecord thread,
        ConsentRecord consent,
        LeadCaseRecord lead,
        CancellationToken ct
    );

    Task AddIdentityAsync(
        InboxScope scope,
        Guid contactId,
        ContactIdentity identity,
        CancellationToken ct
    );

    Task UpdateContactAsync(
        InboxScope scope,
        Guid contactId,
        string? displayName,
        string? language,
        string? stage,
        string? lostReason,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task<ThreadRecord?> GetThreadAsync(InboxScope scope, Guid threadId, CancellationToken ct);

    /// <summary>The newest thread of the contact on the channel, or the newest of the contact when <paramref name="channel"/> is null.</summary>
    Task<ThreadRecord?> FindThreadAsync(
        InboxScope scope,
        Guid contactId,
        string? channel,
        CancellationToken ct
    );

    Task AddThreadAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct);

    /// <summary>
    /// Changes the thread state only if it is now one of <paramref name="from"/>, atomically: of two callers racing for the same thread
    /// exactly one wins (the owner typing and the next agent reply).
    /// </summary>
    Task<bool> TryChangeThreadStateAsync(
        InboxScope scope,
        Guid threadId,
        IReadOnlyCollection<string> from,
        string to,
        string? handoverSummary,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task RecordInboundAsync(
        InboxScope scope,
        Guid threadId,
        DateTimeOffset at,
        string? summary,
        CancellationToken ct
    );

    Task MarkAssistantIntroducedAsync(InboxScope scope, Guid threadId, CancellationToken ct);

    Task AppendConsentAsync(InboxScope scope, ConsentRecord consent, CancellationToken ct);

    Task<IReadOnlyList<ConsentRecord>> ListConsentAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    );

    /// <summary>Marks every live entry of the contact for the purposes as revoked; returns how many changed.</summary>
    Task<int> RevokeConsentAsync(
        InboxScope scope,
        Guid contactId,
        IReadOnlyCollection<string> purposes,
        DateTimeOffset at,
        CancellationToken ct
    );

    /// <summary>Stores the hash and the STOP keyword only. Idempotent.</summary>
    Task AddSuppressionAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        string wording,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task<bool> IsSuppressedAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        CancellationToken ct
    );

    Task AppendFieldAsync(
        InboxScope scope,
        Guid contactId,
        ContactField field,
        CancellationToken ct
    );

    /// <summary>The newest write of every key of the contact (and of the contacts merged into it), hidden ones included.</summary>
    Task<IReadOnlyList<ContactField>> ListCurrentFieldsAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    );

    Task AddMergeProposalAsync(
        InboxScope scope,
        MergeProposalRecord proposal,
        CancellationToken ct
    );

    Task<MergeProposalRecord?> GetMergeProposalAsync(
        InboxScope scope,
        Guid proposalId,
        CancellationToken ct
    );

    Task<IReadOnlyList<MergeProposalRecord>> ListMergeProposalsAsync(
        InboxScope scope,
        string? state,
        CancellationToken ct
    );

    Task SetMergeProposalStateAsync(
        InboxScope scope,
        Guid proposalId,
        string state,
        string decidedBy,
        DateTimeOffset at,
        CancellationToken ct
    );

    /// <summary>Moves the identities, threads, consent entries and sends of <paramref name="absorbed"/> onto <paramref name="kept"/> and leaves a merge pointer.</summary>
    Task MergeContactsAsync(
        InboxScope scope,
        Guid kept,
        Guid absorbed,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task<LeadCaseRecord?> GetLeadAsync(InboxScope scope, Guid contactId, CancellationToken ct);

    /// <summary>Starts a new enquiry's lead case (version 1) for a contact whose earlier case has ended.</summary>
    Task StartLeadAsync(InboxScope scope, LeadCaseRecord lead, CancellationToken ct);

    Task<LeadCaseRecord?> GetLeadByIdAsync(InboxScope scope, Guid leadId, CancellationToken ct);

    /// <summary>Appends the next version; false when the stored version is no longer <paramref name="expectedVersion"/>.</summary>
    Task<bool> AppendLeadVersionAsync(
        InboxScope scope,
        LeadCaseRecord next,
        int expectedVersion,
        CancellationToken ct
    );

    Task<WebhookEventOutcome> RecordWebhookEventAsync(
        InboxScope scope,
        string channel,
        string eventId,
        string payloadDigest,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task AppendSendAsync(
        InboxScope scope,
        Guid contactId,
        string purpose,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task<IReadOnlyList<(string Purpose, DateTimeOffset At)>> ListSendsAsync(
        InboxScope scope,
        Guid contactId,
        DateTimeOffset since,
        CancellationToken ct
    );

    /// <summary>Removes the contact and everything of hers (and of contacts merged into her), keeps the suppression entries, writes a deletion record.</summary>
    Task<bool> EraseContactAsync(
        InboxScope scope,
        Guid contactId,
        string requestedBy,
        DateTimeOffset at,
        CancellationToken ct
    );

    Task AppendEventAsync(InboxScope scope, InboxEvent inboxEvent, CancellationToken ct);

    Task<IReadOnlyList<InboxEvent>> ListEventsAsync(
        InboxScope scope,
        bool pendingOnly,
        int take,
        CancellationToken ct
    );

    Task MarkEventDeliveredAsync(
        InboxScope scope,
        Guid eventId,
        DateTimeOffset at,
        CancellationToken ct
    );
}
