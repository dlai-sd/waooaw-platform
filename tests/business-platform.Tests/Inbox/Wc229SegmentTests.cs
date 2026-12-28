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

public sealed class Wc229AudienceEligibilityTests
{
    [Fact]
    public async Task TheProfessionalIsServedTheEligibleCountAsAPlatformObservedFactEqualToTheSharedFixture()
    {
        var rig = new InboxRig();
        var phones = new[]
        {
            "+91 91000 00001",
            "+91 91000 00002",
            "+91 91000 00003",
            "+91 91000 00004",
            "+91 91000 00005",
        };
        var contacts = new List<(Guid Id, string Hash)>();
        foreach (var phone in phones)
        {
            var inbound = await rig.MessageAsync(phone, channel: InboxChannels.WhatsApp);
            contacts.Add(
                (
                    inbound.ContactId,
                    rig.Hasher.Create(
                        InboxRig.Relationship,
                        InboxChannels.WhatsApp,
                        phone,
                        Provenances.Said
                    ).IdentityHash
                )
            );
        }
        // One consented, one enquiry only, one revoked, one opted out, one merged away.
        foreach (var index in new[] { 0, 2, 3, 4 })
            await rig.Consent.RecordOptInAsync(
                InboxRig.Scope,
                contacts[index].Id,
                InboxChannels.WhatsApp,
                ConsentPurposes.Marketing,
                "Yes",
                default
            );
        await rig.Store.RevokeConsentAsync(
            InboxRig.Scope,
            contacts[2].Id,
            [ConsentPurposes.Marketing],
            InboxRig.Start,
            default
        );
        await rig.Consent.HandleStopAsync(
            InboxRig.Scope,
            contacts[3].Id,
            InboxChannels.WhatsApp,
            contacts[3].Hash,
            "STOP",
            default
        );
        await rig.Store.MergeContactsAsync(
            InboxRig.Scope,
            contacts[0].Id,
            contacts[4].Id,
            InboxRig.Start,
            default
        );

        var clock = new InboxClock(InboxRig.Start);
        var factStore = new Waooaw.BusinessPlatform.Services.Context.InMemoryContextFactStore();
        var publisher = new AudienceEligibilityPublisher(
            new AudienceSegmentService(rig.Store),
            new Waooaw.BusinessPlatform.Services.Context.ContextFactWriter(factStore, clock),
            clock
        );
        var result = await publisher.PublishAsync(
            InboxRig.Scope,
            new SegmentDefinition(ConsentPurposes.Marketing, InboxChannels.WhatsApp),
            "seg_bridal_2026",
            default
        );
        Assert.Equal(1, result.EligibleCount);

        var scope = new Waooaw.BusinessPlatform.Services.Context.ContextScope(
            InboxRig.Tenant,
            InboxRig.Relationship
        );
        var stored = await factStore.ListAsync(
            scope.TenantId,
            scope.RelationshipId,
            InboxRig.Start,
            default
        );
        var fact = Assert.Single(stored);
        Assert.Equal(
            (AudienceEligibilityPublisher.FactKey, "OBSERVED"),
            (fact.Key, fact.Provenance)
        );
        using var fixture = System.Text.Json.JsonDocument.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "tests/fixtures/wc229/audience-eligibility-served-entry.json"
                )
            )
        );
        var expected = fixture.RootElement.GetProperty("entry").GetProperty("value");
        Assert.True(
            System.Text.Json.Nodes.JsonNode.DeepEquals(
                System.Text.Json.Nodes.JsonNode.Parse(expected.GetRawText()),
                System.Text.Json.Nodes.JsonNode.Parse(fact.Value.GetRawText())
            )
        );
        // Counts and closed reasons only: no contact, identifier or name appears in the served fact.
        var text = fact.Value.GetRawText();
        Assert.DoesNotContain("9100000", text);
        Assert.DoesNotContain(contacts[0].Id.ToString(), text);
    }
}
