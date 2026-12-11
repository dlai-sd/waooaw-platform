// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §4 (provenance, no pooling, erasure), §5.1 (contact card), §5.2 CONTACT_FACT (WC219-R007, WC219-R015, WC219-R018, WC219-R019)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

public sealed record CardIdentity(string Channel, string Masked, string Provenance);

public sealed record CardSource(string Type, string? Campaign);

public sealed record CardConsent(
    string Channel,
    string Purpose,
    string Basis,
    DateTimeOffset RecordedAt,
    bool Revoked
);

public sealed record CardLead(string State, int Version);

public sealed record CardThread(
    Guid Id,
    string State,
    DateTimeOffset? LastInboundAt,
    string? Summary
);

public sealed record CardField(string Key, string Value, string Provenance);

/// <summary>The response of <c>contact.read</c> (pack J section 5.1). No full identity, no message body beyond the last summary.</summary>
public sealed record ContactCard(
    Guid ContactId,
    Guid RelationshipId,
    string Stage,
    string Language,
    string? DisplayName,
    IReadOnlyList<CardIdentity> Identities,
    CardSource Source,
    IReadOnlyList<CardConsent> Consent,
    CardLead? Lead,
    CardThread? Thread,
    IReadOnlyList<CardField> Fields
);

/// <summary>
/// The only writer of contact fields. A CONTACT_FACT proposal is written here by the platform with its provenance; the owner can correct a
/// field (provenance <c>OWNER</c>) or hide it, and neither deletes the history. Nothing else in the platform appends a contact field.
/// </summary>
public sealed class ContactAggregate(IInboxStore store, TimeProvider clock)
{
    /// <summary>The closed keys of a contact fact (the LEAD_CONTACT_FACT schema).</summary>
    public static readonly IReadOnlySet<string> FactKeys = new HashSet<string>
    {
        "service",
        "event_date",
        "place",
        "guests",
        "language",
        "source",
    };

    private static readonly IReadOnlySet<string> FactProvenances = new HashSet<string>
    {
        Provenances.Said,
        Provenances.Observed,
    };

    private async Task<ContactRecord> RequireAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        await store.GetContactAsync(scope, contactId, ct)
        ?? throw new InboxException(InboxCodes.ContactNotFound);

    /// <summary>A fact the contact said or the platform observed, with the evidence it came from.</summary>
    public async Task WriteFactAsync(
        InboxScope scope,
        Guid contactId,
        string key,
        string value,
        string provenance,
        string evidenceRef,
        string writtenBy,
        CancellationToken ct
    )
    {
        if (
            !FactKeys.Contains(key)
            || !FactProvenances.Contains(provenance)
            || string.IsNullOrWhiteSpace(value)
            || value.Length > 80
            || string.IsNullOrWhiteSpace(evidenceRef)
        )
            throw new InboxException(InboxCodes.RequestInvalid);
        var contact = await RequireAsync(scope, contactId, ct);
        await WriteAsync(
            scope,
            contact.ContactId,
            key,
            value.Trim(),
            provenance,
            false,
            evidenceRef,
            writtenBy,
            ct
        );
    }

    /// <summary>The owner corrects a field: the new value is a new write with provenance <c>OWNER</c>.</summary>
    public async Task CorrectAsync(
        InboxScope scope,
        Guid contactId,
        string key,
        string value,
        string ownerRef,
        CancellationToken ct
    )
    {
        if (!FactKeys.Contains(key) || string.IsNullOrWhiteSpace(value) || value.Length > 80)
            throw new InboxException(InboxCodes.RequestInvalid);
        var contact = await RequireAsync(scope, contactId, ct);
        await WriteAsync(
            scope,
            contact.ContactId,
            key,
            value.Trim(),
            Provenances.Owner,
            false,
            null,
            ownerRef,
            ct
        );
    }

    /// <summary>The owner hides a field: it stays in the history and leaves the card and every tool result.</summary>
    public async Task SetHiddenAsync(
        InboxScope scope,
        Guid contactId,
        string key,
        bool hidden,
        string ownerRef,
        CancellationToken ct
    )
    {
        var contact = await RequireAsync(scope, contactId, ct);
        var current =
            (await store.ListCurrentFieldsAsync(scope, contact.ContactId, ct)).FirstOrDefault(f =>
                f.Key == key
            ) ?? throw new InboxException(InboxCodes.RequestInvalid);
        await WriteAsync(
            scope,
            contact.ContactId,
            key,
            current.Value,
            Provenances.Owner,
            hidden,
            null,
            ownerRef,
            ct
        );
    }

    private async Task WriteAsync(
        InboxScope scope,
        Guid contactId,
        string key,
        string value,
        string provenance,
        bool hidden,
        string? evidenceRef,
        string writtenBy,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        await store.AppendFieldAsync(
            scope,
            contactId,
            new ContactField(key, value, provenance, hidden, evidenceRef, writtenBy, now),
            ct
        );
        if (key == "language" && !hidden)
            await store.UpdateContactAsync(scope, contactId, null, value, null, null, now, ct);
    }

    /// <summary>
    /// The card of one contact of this relationship. A contact of another relationship, an erased one or an unknown id is
    /// <c>contact_not_found</c>; the store never looks anywhere else.
    /// </summary>
    public async Task<ContactCard> GetCardAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    )
    {
        var contact = await RequireAsync(scope, contactId, ct);
        if (contact.MergedInto is { } kept)
            contact = await RequireAsync(scope, kept, ct);
        var identities = await store.ListIdentitiesAsync(scope, contact.ContactId, ct);
        var consent = await store.ListConsentAsync(scope, contact.ContactId, ct);
        var lead = await store.GetLeadAsync(scope, contact.ContactId, ct);
        var thread = await store.FindThreadAsync(scope, contact.ContactId, null, ct);
        var fields = await store.ListCurrentFieldsAsync(scope, contact.ContactId, ct);
        return new ContactCard(
            contact.ContactId,
            scope.RelationshipId,
            contact.Stage,
            contact.Language,
            contact.DisplayName,
            [
                .. identities.Select(i => new CardIdentity(
                    i.Channel,
                    i.IdentityMasked,
                    i.Provenance
                )),
            ],
            new CardSource(contact.SourceType, contact.SourceRef),
            [
                .. consent.Select(c => new CardConsent(
                    c.Channel,
                    c.Purpose,
                    c.Basis,
                    c.RecordedAt,
                    !c.Live
                )),
            ],
            lead is null ? null : new CardLead(lead.State, lead.Version),
            thread is null
                ? null
                : new CardThread(
                    thread.ThreadId,
                    thread.State,
                    thread.LastInboundAt,
                    thread.Summary is null ? null : InboxText.Scrub(thread.Summary, 500)
                ),
            [
                .. fields
                    .Where(f => !f.Hidden)
                    .Select(f => new CardField(
                        f.Key,
                        f.Key == "event_date" ? f.Value : InboxText.Scrub(f.Value, 80),
                        f.Provenance
                    )),
            ]
        );
    }

    /// <summary>Erasure (level 2 case 5): the contact and her data go, the suppression entry stays, a deletion record is written.</summary>
    public async Task<bool> EraseAsync(
        InboxScope scope,
        Guid contactId,
        string requestedBy,
        CancellationToken ct
    ) => await store.EraseContactAsync(scope, contactId, requestedBy, clock.GetUtcNow(), ct);
}
