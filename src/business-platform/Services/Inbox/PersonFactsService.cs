// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.2 (WC229-R037; person facts for lead qualification)
// Constitutional basis: C-023, C-049, C-059, C-063, FD-22

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>A channel the platform holds for the person, with how it came to be held. The identity itself is not disclosed (masked form only); holding it is not proof of identity.</summary>
public sealed record PersonChannelFact(string Channel, string Masked, string Provenance);

/// <summary>One consent record in closed words: for which channel and purpose, whether it is live or was revoked, where it came from and on what basis. The wording the person saw is not disclosed.</summary>
public sealed record PersonConsentFact(
    string Channel,
    string Purpose,
    string State,
    string Source,
    string Basis,
    DateTimeOffset RecordedAt,
    DateTimeOffset? RevokedAt
);

/// <summary>
/// What the platform records about one person (contact) of a relationship, as facts and nothing more. There is no verdict: no "contactable", no "consented", no "verified".
/// A channel held is a channel held; a consent is a consent for its own channel and purpose and only while live; a person with no record of a kind has no fact of that kind, which a
/// reader must treat as unknown, never as permission. A merged contact is reported as merged and carries no facts of its own.
/// </summary>
public sealed record PersonFacts(
    Guid ContactId,
    bool Known,
    bool Merged,
    IReadOnlyList<PersonChannelFact> Channels,
    IReadOnlyList<PersonConsentFact> Consents
);

public sealed class PersonFactsService(IInboxStore store)
{
    public const string Live = "LIVE";
    public const string Revoked = "REVOKED";

    public async Task<PersonFacts> ReadAsync(InboxScope scope, Guid contactId, CancellationToken ct)
    {
        var contact = await store.GetContactAsync(scope, contactId, ct);
        if (contact is null)
            return new PersonFacts(contactId, false, false, [], []);
        if (contact.MergedInto is not null)
            return new PersonFacts(contactId, true, true, [], []);
        var channels = (await store.ListIdentitiesAsync(scope, contactId, ct))
            .Select(identity => new PersonChannelFact(
                identity.Channel,
                identity.IdentityMasked,
                identity.Provenance
            ))
            .ToArray();
        var consents = (await store.ListConsentAsync(scope, contactId, ct))
            .OrderBy(consent => consent.RecordedAt)
            .Select(consent => new PersonConsentFact(
                consent.Channel,
                consent.Purpose,
                consent.Live ? Live : Revoked,
                consent.Source,
                consent.Basis,
                consent.RecordedAt,
                consent.RevokedAt
            ))
            .ToArray();
        return new PersonFacts(contactId, true, false, channels, consents);
    }
}
