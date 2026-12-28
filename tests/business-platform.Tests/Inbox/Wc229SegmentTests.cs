// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.2 (WC229-R005)
// Constitutional basis: C-048, C-049, C-063, ADR-068
// Synthetic contacts only. CS-P12-01 segments and eligible counts include only consented records; CS-P12-02 opted-out and unconsented records are excluded from segments and
// counts; EM1-P1.2-1 a segment that would be empty is reported empty and not padded. The same scenario runs on the in-memory store and on real PostgreSQL.

using Waooaw.BusinessPlatform.Services.Inbox;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

public sealed class Wc229SegmentTests(Wc219AInboxDatabase database)
    : IClassFixture<Wc219AInboxDatabase>
{
    private static readonly InboxScope A = InboxRig.Scope;
    private static readonly InboxScope B = InboxRig.OtherScope;
    private const string WhatsApp = InboxChannels.WhatsApp;

    private static async Task<(Guid Id, string Hash)> ContactAsync(InboxRig rig, string phone)
    {
        var inbound = await rig.MessageAsync(phone, channel: WhatsApp);
        var identity = rig.Hasher.Create(A.RelationshipId, WhatsApp, phone, Provenances.Said);
        return (inbound.ContactId, identity.IdentityHash);
    }

    private static async Task<Guid[]> BuildAsync(InboxRig rig)
    {
        var eligible = await ContactAsync(rig, "+91 90000 00001");
        var enquiryOnly = await ContactAsync(rig, "+91 90000 00002");
        var revoked = await ContactAsync(rig, "+91 90000 00003");
        var optedOut = await ContactAsync(rig, "+91 90000 00004");
        var merged = await ContactAsync(rig, "+91 90000 00005");
        var reminderOnly = await ContactAsync(rig, "+91 90000 00006");
        foreach (var contact in new[] { eligible, revoked, optedOut, merged })
            await rig.Consent.RecordOptInAsync(
                A,
                contact.Id,
                WhatsApp,
                ConsentPurposes.Marketing,
                "Yes, send me offers",
                default
            );
        await rig.Consent.RecordOptInAsync(
            A,
            reminderOnly.Id,
            WhatsApp,
            ConsentPurposes.Reminder,
            "Yes, remind me",
            default
        );
        await rig.Store.RevokeConsentAsync(
            A,
            revoked.Id,
            [ConsentPurposes.Marketing],
            InboxRig.Start,
            default
        );
        await rig.Consent.HandleStopAsync(A, optedOut.Id, WhatsApp, optedOut.Hash, "STOP", default);
        await rig.Store.MergeContactsAsync(A, eligible.Id, merged.Id, InboxRig.Start, default);
        return [eligible.Id, enquiryOnly.Id, revoked.Id, optedOut.Id, merged.Id, reminderOnly.Id];
    }

    private static async Task ProveAsync(InboxRig rig)
    {
        var ids = await BuildAsync(rig);
        var segments = new AudienceSegmentService(rig.Store);

        var marketing = await segments.ResolveAsync(
            A,
            new SegmentDefinition(ConsentPurposes.Marketing, WhatsApp),
            default
        );
        Assert.Equal([ids[0]], marketing.Eligible);
        Assert.Equal(1, marketing.EligibleCount);
        Assert.Equal(
            new Dictionary<string, int>
            {
                [SegmentExclusions.NoConsent] = 2,
                [SegmentExclusions.ConsentRevoked] = 1,
                [SegmentExclusions.Suppressed] = 1,
                [SegmentExclusions.Merged] = 1,
            },
            marketing.Excluded
        );

        // A purpose is its own consent: the reminder opt-in builds a reminder segment and never a marketing one.
        var reminders = await segments.ResolveAsync(
            A,
            new SegmentDefinition(ConsentPurposes.Reminder, WhatsApp),
            default
        );
        Assert.Equal([ids[5]], reminders.Eligible);

        // A segment nobody qualifies for is empty, and the exclusions say why; it is never padded.
        var narrowed = await segments.ResolveAsync(
            A,
            new SegmentDefinition(ConsentPurposes.Marketing, WhatsApp, Languages: ["mr-IN"]),
            default
        );
        Assert.True(narrowed.Empty && narrowed.EligibleCount == 0);
        Assert.Equal(5, narrowed.Excluded[SegmentExclusions.CriteriaMismatch]);

        // A reply is to an enquiry, not an audience; another relationship's segment sees nothing of this one.
        var reply = await Assert.ThrowsAsync<InboxException>(() =>
            segments.ResolveAsync(
                A,
                new SegmentDefinition(ConsentPurposes.Reply, WhatsApp),
                default
            )
        );
        Assert.Equal(InboxCodes.RequestInvalid, reply.Code);
        var other = await segments.ResolveAsync(
            B,
            new SegmentDefinition(ConsentPurposes.Marketing, WhatsApp),
            default
        );
        Assert.True(other.Empty && other.Excluded.Count == 0);
    }

    [Fact]
    public async Task OnlyConsentedContactsAreInASegmentAndOptedOutOrUnconsentedOnesAreCountedAsLeftOut() =>
        await ProveAsync(new InboxRig());

    [Fact]
    public async Task TheSameHoldsOnRealPostgres()
    {
        await database.ResetAsync();
        await ProveAsync(new InboxRig(new PostgresInboxStore(database.App)));
    }
}
