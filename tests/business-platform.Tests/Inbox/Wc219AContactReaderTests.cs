// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5.1, §8, §10 GJ-R009, GJ-R010, GJ-R012 (WC219-R018, WC219-R019, WC219-R021)
// Constitutional basis: C-023, C-048, C-049, C-059, C-062, C-063, FD-22, ADR-068

using System.Text.Json;
using Moq;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Tests.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

public sealed class Wc219AContactReaderTests
{
    private const string Meera = "+91 98765 43210";

    // ───────────────────────── WC219-R018: contact.read ─────────────────────────

    [Fact]
    public async Task ContactReadReturnsOnlyThisRelationshipsContactAndAnyOtherIdIsNotFound()
    {
        var rig = new InboxRig();
        var mine = await rig.MessageAsync(Meera);
        var theirs = await rig.MessageAsync(Meera, scope: InboxRig.OtherScope);

        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, mine.ContactId, default);

        Assert.Equal(mine.ContactId, card.ContactId);
        Assert.Equal(InboxRig.Relationship, card.RelationshipId);
        foreach (var other in new[] { theirs.ContactId, Guid.NewGuid() })
            Assert.Equal(
                InboxCodes.ContactNotFound,
                (
                    await Assert.ThrowsAsync<InboxException>(() =>
                        rig.Contacts.GetCardAsync(InboxRig.Scope, other, default)
                    )
                ).Code
            );
        // The other relationship's own read still works: nothing was moved or hidden by the refusals.
        Assert.Equal(
            theirs.ContactId,
            (
                await rig.Contacts.GetCardAsync(InboxRig.OtherScope, theirs.ContactId, default)
            ).ContactId
        );
    }

    [Fact]
    public async Task TheCardHasTheShapeOfSection51AndNoFullIdentity()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, "Hello, I saw your ad", InboxChannels.WhatsApp);

        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default);

        Assert.Equal("captured", card.Stage);
        Assert.Equal("en-IN", card.Language);
        var identity = Assert.Single(card.Identities);
        Assert.Equal(InboxChannels.WhatsApp, identity.Channel);
        Assert.Equal("+xxxxxxxxxx10", identity.Masked);
        Assert.Equal(Provenances.Observed, identity.Provenance);
        Assert.Equal(new CardSource("ad", "cmp_trial_look"), card.Source);
        var consent = Assert.Single(card.Consent);
        Assert.Equal(
            (ConsentPurposes.Reply, ConsentLedger.CustomerInitiated, false),
            (consent.Purpose, consent.Basis, consent.Revoked)
        );
        Assert.Equal(("CAPTURED", 1), (card.Lead!.State, card.Lead.Version));
        Assert.Equal((inbound.ThreadId, ThreadStates.Open), (card.Thread!.Id, card.Thread.State));
        Assert.Equal("Hello, I saw your ad", card.Thread.Summary);
        var json = JsonSerializer.Serialize(card);
        Assert.DoesNotContain("9876", json, StringComparison.Ordinal);
        Assert.DoesNotContain("identityHash", json, StringComparison.OrdinalIgnoreCase);
    }

    [Fact]
    public async Task AnErasedContactIsNotFoundAndAContactWithoutALeadOrThreadStillHasACard()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.Contacts.EraseAsync(InboxRig.Scope, inbound.ContactId, "owner:1", default);
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default)
                )
            ).Code
        );

        var bare = new ContactRecord(
            Guid.NewGuid(),
            null,
            "en-IN",
            "captured",
            null,
            "direct",
            null,
            null,
            InboxRig.Start,
            InboxRig.Start
        );
        var hash = rig.Hasher.Create(
            InboxRig.Relationship,
            InboxChannels.Instagram,
            "bare.one",
            Provenances.Observed
        );
        var thread = new ThreadRecord(
            Guid.NewGuid(),
            bare.ContactId,
            InboxChannels.Instagram,
            ThreadStates.Open,
            null,
            null,
            false,
            null,
            InboxRig.Start
        );
        var lead = rig.Leads.NewCase(bare.ContactId, thread.ThreadId, "direct");
        await rig.Store.CreateContactAsync(
            InboxRig.Scope,
            bare,
            hash,
            thread,
            rig.Consent.NewEnquiryConsent(bare.ContactId, "instagram", lead.LeadId),
            lead,
            default
        );
        await rig.Store.EraseContactAsync(
            InboxRig.Scope,
            Guid.NewGuid(),
            "x",
            InboxRig.Start,
            default
        );

        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, bare.ContactId, default);
        Assert.Null(card.DisplayName);
        Assert.Null(card.Thread!.Summary);
    }

    // ───────────────────────── WC219-R021: pack I readers ─────────────────────────

    private static Task<CheckOutcome> Consent(InboxRig rig, PolicyCheckRequest request) =>
        new ConsentOptInCheck(
            new ConsentReader(rig.Configuration, rig.Store),
            new ContactThreadReader(rig.Configuration, rig.Store, rig.Clock)
        ).CheckAsync(request, PolicyFixtures.RuleSet(), default);

    private static PolicyCheckRequest Request(
        InboundResult inbound,
        Guid enquiry,
        string purpose = "reply",
        DateTimeOffset? when = null
    ) =>
        PolicyFixtures.Request(
            purpose: purpose,
            contactId: inbound.ContactId.ToString("D"),
            when: when ?? InboxRig.Start.AddHours(1),
            content: $$"""{"enquiryRef":"{{enquiry:D}}"}"""
        );

    [Fact]
    public async Task TheConsentReaderReturnsTheFactsOfTheFixtureAndOnlyThose()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;
        var reader = new ConsentReader(rig.Configuration, rig.Store);

        var entries = (
            await reader.ReadAsync(
                InboxRig.Tenant,
                InboxRig.Relationship,
                inbound.ContactId.ToString("D"),
                default
            )
        )!;

        var entry = Assert.Single(entries);
        Assert.Equal(
            (
                inbound.ContactId.ToString("D"),
                "whatsapp",
                "reply",
                ConsentSources.CustomerInitiatedEnquiry,
                true,
                lead.LeadId.ToString("D")
            ),
            (
                entry.ContactId,
                entry.Channel,
                entry.Purpose,
                entry.Source,
                entry.Live,
                entry.EnquiryRef
            )
        );
        Assert.Equal(InboxRig.Start, entry.GrantedAt);
    }

    [Fact]
    public async Task AnUnavailableSourceAnswersNullSoTheChecksHoldInsteadOfAllowing()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var off = new InboxRig(rig.Store, enabled: false);
        var broken = new Mock<IInboxStore>();
        broken
            .Setup(s =>
                s.GetContactAsync(
                    It.IsAny<InboxScope>(),
                    It.IsAny<Guid>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ThrowsAsync(new InvalidOperationException("down"));
        var id = inbound.ContactId.ToString("D");

        foreach (
            var (scope, contact, configuration, store) in new[]
            {
                (InboxRig.OtherScope, id, rig.Configuration, rig.Store),
                (InboxRig.Scope, Guid.NewGuid().ToString("D"), rig.Configuration, rig.Store),
                (InboxRig.Scope, "c_meera", rig.Configuration, rig.Store),
                (InboxRig.Scope, id, off.Configuration, rig.Store),
                (InboxRig.Scope, id, rig.Configuration, broken.Object),
            }
        )
        {
            Assert.Null(
                await new ConsentReader(configuration, store).ReadAsync(
                    scope.TenantId,
                    scope.RelationshipId,
                    contact,
                    default
                )
            );
            Assert.Null(
                await new ContactThreadReader(configuration, store, rig.Clock).ReadAsync(
                    scope.TenantId,
                    scope.RelationshipId,
                    contact,
                    default
                )
            );
        }
        // The real check then holds the item for the owner instead of allowing it.
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;
        var held = await new ConsentOptInCheck(
            new ConsentReader(off.Configuration, rig.Store),
            new ContactThreadReader(off.Configuration, rig.Store, rig.Clock)
        ).CheckAsync(Request(inbound, lead.LeadId), PolicyFixtures.RuleSet(), default);
        Assert.Equal(PolicyVerdict.HoldForOwner, held.Verdict);
    }

    [Fact]
    public async Task TheRealChecksAllowAReplyToTheEnquiryAndBlockMarketingUntilTheCustomerOptsIn()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;

        Assert.Equal(
            PolicyVerdict.Allow,
            (await Consent(rig, Request(inbound, lead.LeadId))).Verdict
        );
        // Another enquiry's reference is not this enquiry's consent.
        Assert.Equal(
            PolicyVerdict.Block,
            (await Consent(rig, Request(inbound, Guid.NewGuid()))).Verdict
        );
        var marketing = await Consent(rig, Request(inbound, lead.LeadId, "marketing"));
        Assert.Equal(PolicyVerdict.Block, marketing.Verdict);
        Assert.Equal("consent_missing", marketing.Findings.Single().Code);

        await rig.Consent.RecordOptInAsync(
            InboxRig.Scope,
            inbound.ContactId,
            InboxChannels.WhatsApp,
            ConsentPurposes.Marketing,
            "Yes, send me offers",
            default
        );
        Assert.Equal(
            PolicyVerdict.Allow,
            (await Consent(rig, Request(inbound, lead.LeadId, "marketing"))).Verdict
        );

        await rig.MessageAsync(Meera, "STOP", InboxChannels.WhatsApp);
        var stopped = await Consent(rig, Request(inbound, lead.LeadId, "marketing"));
        Assert.Equal(PolicyVerdict.Block, stopped.Verdict);
        Assert.Equal("stop_received", stopped.Findings.Single().Code);
        // The reply to the enquiry is still allowed after a STOP.
        Assert.Equal(
            PolicyVerdict.Allow,
            (await Consent(rig, Request(inbound, lead.LeadId))).Verdict
        );
    }

    [Fact]
    public async Task TheThreadReaderReturnsTheWindowIntroductionHandoverStopAndSends()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var reader = new ContactThreadReader(rig.Configuration, rig.Store, rig.Clock);
        var id = inbound.ContactId.ToString("D");

        var thread = (await reader.ReadAsync(InboxRig.Tenant, InboxRig.Relationship, id, default))!;
        Assert.Equal(InboxRig.Start, thread.LastInboundAt);
        Assert.False(thread.AssistantIntroduced);
        Assert.False(thread.InOwnerHandover);
        Assert.False(thread.StopReceived);
        Assert.Empty(thread.MarketingSends);

        await rig.Store.MarkAssistantIntroducedAsync(InboxRig.Scope, inbound.ThreadId, default);
        await rig.Store.AppendSendAsync(
            InboxRig.Scope,
            inbound.ContactId,
            ConsentPurposes.Marketing,
            InboxRig.Start.AddDays(-3),
            default
        );
        await rig.Store.AppendSendAsync(
            InboxRig.Scope,
            inbound.ContactId,
            ConsentPurposes.Marketing,
            InboxRig.Start.AddDays(-60),
            default
        );
        await rig.Threads.RecordSendAsync(
            InboxRig.Scope,
            inbound.ContactId,
            ConsentPurposes.Reminder,
            default
        );
        await rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default);
        await rig.MessageAsync(Meera, "stop", InboxChannels.WhatsApp);

        thread = (await reader.ReadAsync(InboxRig.Tenant, InboxRig.Relationship, id, default))!;
        Assert.True(thread.AssistantIntroduced);
        Assert.True(thread.InOwnerHandover);
        Assert.True(thread.StopReceived);
        Assert.Equal([InboxRig.Start.AddDays(-3)], thread.MarketingSends);
        Assert.Single(thread.ReminderSends);
    }

    [Fact]
    public async Task TheWindowCheckSeesTheLastInboundTimeFromTheRealReader()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var check = new ChannelWindowCheck(
            new ContactThreadReader(rig.Configuration, rig.Store, rig.Clock)
        );
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;

        var inside = await check.CheckAsync(
            Request(inbound, lead.LeadId, when: InboxRig.Start.AddHours(2)),
            PolicyFixtures.RuleSet(),
            default
        );
        var outside = await check.CheckAsync(
            Request(inbound, lead.LeadId, when: InboxRig.Start.AddHours(30)),
            PolicyFixtures.RuleSet(),
            default
        );

        Assert.Equal(PolicyVerdict.Allow, inside.Verdict);
        Assert.NotEqual(PolicyVerdict.Allow, outside.Verdict);
    }

    [Fact]
    public async Task RecordingASendNeedsAKnownContactAndAClosedPurpose()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);

        Assert.Equal(
            InboxCodes.RequestInvalid,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Threads.RecordSendAsync(InboxRig.Scope, inbound.ContactId, "blast", default)
                )
            ).Code
        );
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Threads.RecordSendAsync(
                        InboxRig.OtherScope,
                        inbound.ContactId,
                        "marketing",
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public async Task TheHandoverAlertCarriesNoCustomerDetailAndTheDefaultsRefuseOrCancelNothing()
    {
        var declarer = new Mock<Waooaw.BusinessPlatform.Services.Alerts.IOwnerAlertDeclarer>();
        var notifier = new DeclaredInboxOwnerNotifier(declarer.Object);
        var thread = new ThreadRecord(
            Guid.NewGuid(),
            Guid.NewGuid(),
            "fake",
            ThreadStates.WaitingOwner,
            null,
            "She asked for a discount",
            false,
            "summary",
            InboxRig.Start
        );

        await notifier.HandoverOpenedAsync(InboxRig.Scope, thread, default);
        await notifier.HandoverClosedAsync(InboxRig.Scope, thread, default);

        declarer.Verify(
            d =>
                d.DeclareAsync(
                    InboxRig.Tenant,
                    InboxRig.Relationship,
                    Waooaw.BusinessPlatform.Services.Alerts.AlertSignals.ApprovalsWaiting,
                    $"handover:{thread.ThreadId:N}",
                    thread.ThreadId.ToString("D"),
                    "A customer needs you",
                    It.IsAny<CancellationToken>()
                ),
            Times.Once
        );
        declarer.VerifyNoOtherCalls();
        Assert.Equal(
            0,
            await new NoQueuedMarketing().CancelAsync(InboxRig.Scope, Guid.NewGuid(), default)
        );
        Assert.False(
            await new UnavailableInboxOwnerAccess().IsActiveParticipantAsync(
                InboxRig.Tenant,
                Guid.NewGuid(),
                InboxRig.Relationship,
                default
            )
        );
    }

    [Fact]
    public async Task TheEventOutboxDeliversAtLeastOnceAndKeepsAFailedEventPending()
    {
        var rig = new InboxRig();
        await rig.MessageAsync(Meera);
        await rig.MessageAsync("+91 90000 33333");
        var seen = new List<Guid>();

        var failing = await rig.Events.DrainAsync(
            InboxRig.Scope,
            (e, _) => throw new HttpRequestException("runtime unreachable"),
            10,
            default
        );
        Assert.Equal(0, failing);
        Assert.Equal(2, (await rig.Store.ListEventsAsync(InboxRig.Scope, true, 10, default)).Count);

        var refused = await rig.Events.DrainAsync(
            InboxRig.Scope,
            (e, _) => Task.FromResult(false),
            10,
            default
        );
        Assert.Equal(0, refused);

        var delivered = await rig.Events.DrainAsync(
            InboxRig.Scope,
            (e, _) =>
            {
                seen.Add(e.EventId);
                return Task.FromResult(true);
            },
            10,
            default
        );

        Assert.Equal(2, delivered);
        Assert.Empty(await rig.Store.ListEventsAsync(InboxRig.Scope, true, 10, default));
        Assert.Equal(
            2,
            (await rig.Store.ListEventsAsync(InboxRig.Scope, false, 10, default)).Count
        );
        // The same event id appended twice is stored once.
        var first = (await rig.Store.ListEventsAsync(InboxRig.Scope, false, 1, default)).Single();
        await rig.Store.AppendEventAsync(InboxRig.Scope, first, default);
        Assert.Equal(
            2,
            (await rig.Store.ListEventsAsync(InboxRig.Scope, false, 10, default)).Count
        );
        Assert.Contains(first.Type, new[] { InboxEventTypes.MessageReceived });
    }
}
