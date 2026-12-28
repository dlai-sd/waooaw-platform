// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.2 (WC229-R005: segments and eligible counts include only consented records)
// Constitutional basis: C-048, C-049, C-062, C-063, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>What a segment is for and who may be in it: a purpose that needs the customer's own opt-in, the channel it would be used on, and optional narrowing.</summary>
public sealed record SegmentDefinition(
    string Purpose,
    string Channel,
    IReadOnlyCollection<string>? Stages = null,
    IReadOnlyCollection<string>? Languages = null,
    IReadOnlyCollection<string>? SourceTypes = null
);

/// <summary>
/// The eligible contacts and, apart, how many were left out and why, by closed reason. Contact data is never part of the exclusion counts. A segment with nobody eligible is
/// reported empty: it is never padded with contacts that are not eligible.
/// </summary>
public sealed record SegmentResult(
    IReadOnlyList<Guid> Eligible,
    IReadOnlyDictionary<string, int> Excluded
)
{
    public int EligibleCount => Eligible.Count;
    public bool Empty => Eligible.Count == 0;
}

public static class SegmentExclusions
{
    public const string Merged = "MERGED";
    public const string CriteriaMismatch = "CRITERIA_MISMATCH";
    public const string NoIdentityOnChannel = "NO_IDENTITY_ON_CHANNEL";
    public const string Suppressed = "SUPPRESSED";
    public const string NoConsent = "NO_CONSENT";
    public const string ConsentRevoked = "CONSENT_REVOKED";
}

/// <summary>
/// Builds an audience segment from the Contact Book of one relationship. A contact is eligible only with a live consent entry for the segment's purpose on its channel,
/// the contact's own opt-in being the only thing that can grant marketing; an enquiry's consent covers a reply to that enquiry and never an audience. A contact that opted
/// out (STOP), whose consent was revoked, that was merged into another, that has no identity on the channel, or that is outside the criteria is left out and counted.
/// </summary>
public sealed class AudienceSegmentService(IInboxStore store)
{
    private static readonly IReadOnlySet<string> SegmentPurposes = new HashSet<string>
    {
        ConsentPurposes.Marketing,
        ConsentPurposes.Reminder,
        ConsentPurposes.ReviewAsk,
    };

    public async Task<SegmentResult> ResolveAsync(
        InboxScope scope,
        SegmentDefinition definition,
        CancellationToken ct
    )
    {
        if (
            !SegmentPurposes.Contains(definition.Purpose)
            || string.IsNullOrWhiteSpace(definition.Channel)
        )
            throw new InboxException(InboxCodes.RequestInvalid);
        var eligible = new List<Guid>();
        var excluded = new Dictionary<string, int>();

        void Leave(string reason) => excluded[reason] = excluded.GetValueOrDefault(reason) + 1;

        foreach (var contact in await store.ListContactsAsync(scope, ct))
        {
            if (contact.MergedInto is not null)
            {
                Leave(SegmentExclusions.Merged);
                continue;
            }
            if (!Matches(definition, contact))
            {
                Leave(SegmentExclusions.CriteriaMismatch);
                continue;
            }
            var identity = (
                await store.ListIdentitiesAsync(scope, contact.ContactId, ct)
            ).FirstOrDefault(i => i.Channel == definition.Channel);
            if (identity is null)
            {
                Leave(SegmentExclusions.NoIdentityOnChannel);
                continue;
            }
            if (await store.IsSuppressedAsync(scope, definition.Channel, identity.IdentityHash, ct))
            {
                Leave(SegmentExclusions.Suppressed);
                continue;
            }
            var entries = (await store.ListConsentAsync(scope, contact.ContactId, ct))
                .Where(entry =>
                    entry.Purpose == definition.Purpose && entry.Channel == definition.Channel
                )
                .ToArray();
            if (entries.Any(entry => entry.Live && entry.Basis != ConsentLedger.StopBasis))
                eligible.Add(contact.ContactId);
            else
                Leave(
                    entries.Length == 0
                        ? SegmentExclusions.NoConsent
                        : SegmentExclusions.ConsentRevoked
                );
        }
        return new SegmentResult(eligible, excluded);
    }

    private static bool Matches(SegmentDefinition definition, ContactRecord contact) =>
        (definition.Stages is not { Count: > 0 } || definition.Stages.Contains(contact.Stage))
        && (
            definition.Languages is not { Count: > 0 }
            || definition.Languages.Contains(contact.Language)
        )
        && (
            definition.SourceTypes is not { Count: > 0 }
            || definition.SourceTypes.Contains(contact.SourceType)
        );
}
