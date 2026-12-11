// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R042, WC219-R043, WC219-R044, WC219-R045, WC219-R047, WC219-R048
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-063, ADR-053, ADR-067, ADR-068

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Messaging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Messaging;

public sealed class MessagingDispatchTests
{
    private static ContactThread Thread(
        DateTimeOffset? inbound = null,
        bool introduced = true,
        bool owner = false,
        bool stop = false,
        IReadOnlyList<DateTimeOffset>? marketing = null
    ) => new(inbound ?? MsgKit.Now.AddHours(-1), introduced, owner, stop, marketing ?? [], []);

    private static ConsentEntry Entry(
        string channel,
        string purpose,
        string source = ConsentSources.ContactOptIn,
        bool live = true,
        string? enquiry = null
    ) => new(MsgKit.Contact, channel, purpose, source, live, enquiry, MsgKit.Now.AddDays(-2));

    [Fact]
    public async Task WithoutALiveConsentEntryNothingIsSent()
    {
        var rig = new MsgRig();
        rig.Consent.Entries = [];
        var none = await rig.RunAsync(MsgKit.Session());
        rig.Consent.Entries = [Entry("whatsapp", "reply", live: false)];
        var revoked = await rig.RunAsync(MsgKit.Session(digest: new string('2', 64)));
        rig.Consent.Entries = [Entry("whatsapp", "reply", ConsentSources.ImportedList)];
        var imported = await rig.RunAsync(MsgKit.Session(digest: new string('3', 64)));
        rig.Consent.Entries = null;
        var unreadable = await rig.RunAsync(MsgKit.Session(digest: new string('4', 64)));

        Assert.Equal(MessagingCodes.ConsentMissing, none.Code);
        Assert.Equal(MessagingCodes.ConsentMissing, revoked.Code);
        Assert.Equal("consent_not_from_contact", imported.Code);
        Assert.Equal("consent_reader_unavailable", unreadable.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ACustomerStartedChatCoversRepliesToThatEnquiryOnlyAndNotMarketing()
    {
        var rig = new MsgRig();
        rig.Consent.Entries =
        [
            Entry("whatsapp", "reply", ConsentSources.CustomerInitiatedEnquiry, true, "enquiry-1"),
            Entry(
                "whatsapp",
                "marketing",
                ConsentSources.CustomerInitiatedEnquiry,
                true,
                "enquiry-1"
            ),
        ];

        var reply = await rig.RunAsync(MsgKit.Session());
        var marketing = await rig.RunAsync(
            MsgKit.TemplateSend(
                MsgKit.Booking("festival_offer"),
                MessagingPurposes.Marketing,
                digest: new string('5', 64)
            )
        );
        rig.Templates.Approved["festival_offer"] = MsgKit.ApprovedBooking(
            "festival_offer",
            TemplateCategories.Marketing
        );
        var offer = await rig.RunAsync(
            MsgKit.TemplateSend(
                MsgKit.Booking("festival_offer"),
                MessagingPurposes.Marketing,
                digest: new string('6', 64)
            )
        );

        Assert.True(reply.Succeeded, reply.Code);
        Assert.Equal(MessagingCodes.TemplateNotApproved, marketing.Code);
        Assert.Equal(MessagingCodes.ConsentMissing, offer.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AfterStopNothingIsSentEvenAReplyAndTheContactsQueuedMarketingIsCancelled()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = Thread(stop: true);

        var result = await rig.RunAsync(MsgKit.TemplateSend(purpose: MessagingPurposes.Marketing));

        Assert.Equal(MessagingCodes.Suppressed, result.Code);
        Assert.Equal(2, result.QueuedCancelled);
        Assert.Equal([MsgKit.Contact], rig.Canceller.Contacts);
        Assert.Equal(0, rig.Sends);
        Assert.DoesNotContain("reserve", rig.Log);
    }

    [Fact]
    public async Task AStopThatArrivesBetweenApprovalAndDispatchStopsTheSendAndCancelsQueuedMarketing()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        // The first read (the pre-flight) sees no STOP; the customer writes STOP before the last look.
        rig.Threads.OnRead = count =>
        {
            if (count >= 2)
                rig.Threads.Thread = Thread(stop: true);
        };

        var result = await rig.RunAsync(item);

        Assert.Equal(MessagingCodes.Suppressed, result.Code);
        Assert.Equal(PublicationStates.Blocked, result.Receipt.State);
        Assert.Equal(2, result.QueuedCancelled);
        Assert.Equal(0, rig.Sends);
        Assert.Equal(PublicationStates.Blocked, (await rig.IntentAsync(item.Request))!.State);
    }

    [Fact]
    public async Task AStoppedRequestStaysStoppedForThatDigestAndAChangedProposalIsANewOne()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Threads.OnRead = count =>
        {
            if (count >= 2)
                rig.Threads.Thread = Thread(stop: true);
        };
        await rig.RunAsync(item);
        rig.Threads.OnRead = null;
        rig.Threads.Thread = Thread();

        var again = await rig.RunAsync(item);

        Assert.Equal(PublicationStates.Blocked, again.Receipt.State);
        Assert.Equal(MessagingCodes.Suppressed, again.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AFreeFormWhatsAppReplyOutsideTheTwentyFourHourWindowIsRefusedAndATemplateIsOffered()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = Thread(MsgKit.Now.AddHours(-25));

        var refused = await rig.RunAsync(MsgKit.Session());

        Assert.Equal(MessagingCodes.WindowClosed, refused.Code);
        Assert.True(refused.OfferTemplate);
        Assert.Equal(0, rig.Sends);

        rig.Threads.Thread = Thread(MsgKit.Now.AddHours(-23));
        var inside = await rig.RunAsync(MsgKit.Session(digest: new string('2', 64)));
        Assert.True(inside.Succeeded, inside.Code);
        Assert.False(inside.OfferTemplate);
    }

    [Fact]
    public async Task TheWindowIsMeasuredAtDispatchByTheClockAndAMessageWaitingTooLongIsRefused()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = Thread(MsgKit.Now.AddHours(-23));
        rig.Clock.Advance(TimeSpan.FromHours(2));

        var late = await rig.RunAsync(MsgKit.Session());

        Assert.Equal(MessagingCodes.WindowClosed, late.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task TheWindowLengthsAreRuleSetDataAndAMissingLengthRefusesInsteadOfGuessing()
    {
        var rig = new MsgRig();
        rig.Rules.RuleSet = new PolicyRuleSet(
            "platform.policy",
            "2",
            CounselStatuses.Reviewed,
            JsonSerializer.Deserialize<JsonElement>(MsgKit.RuleSetBody(whatsappHours: 1))
        );
        rig.Threads.Thread = Thread(MsgKit.Now.AddHours(-2));
        var shorter = await rig.RunAsync(MsgKit.Session());

        rig.Rules.RuleSet = new PolicyRuleSet(
            "platform.policy",
            "3",
            CounselStatuses.Reviewed,
            JsonSerializer.Deserialize<JsonElement>(MsgKit.RuleSetBody(directHours: null))
        );
        rig.Threads.Thread = Thread();
        var unverified = await rig.RunAsync(MsgKit.DirectReply());
        rig.Rules.RuleSet = null;
        var none = await rig.RunAsync(MsgKit.DirectReply(digest: new string('2', 64)));

        Assert.Equal(MessagingCodes.WindowClosed, shorter.Code);
        Assert.Equal(MessagingCodes.RuleSetIncomplete, unverified.Code);
        Assert.Equal(MessagingCodes.RuleSetIncomplete, none.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ThePrivateReplyIsOneMessageInsideItsWindowAndFollowUpsComeOnlyAfterTheCustomerReplies()
    {
        var rig = new MsgRig();
        rig.Targets.Facts = rig.Targets.Facts! with { CommentedAt = MsgKit.Now.AddDays(-8) };
        var late = await rig.RunAsync(MsgKit.PrivateReply());
        rig.Targets.Facts = rig.Targets.Facts with { CommentedAt = MsgKit.Now.AddDays(-2) };
        var first = await rig.RunAsync(MsgKit.PrivateReply(digest: new string('2', 64)));
        rig.Targets.Facts = rig.Targets.Facts with { PrivateReplySent = true };
        var second = await rig.RunAsync(
            MsgKit.PrivateReply("Another.", digest: new string('3', 64))
        );

        // The customer has not written back, so a follow-up direct message has no window.
        rig.Threads.Thread = new ContactThread(null, true, false, false, [], []);
        var early = await rig.RunAsync(
            MsgKit.DirectReply("Follow-up.", digest: new string('4', 64))
        );
        rig.Threads.Thread = Thread(MsgKit.Now.AddHours(-1));
        var after = await rig.RunAsync(
            MsgKit.DirectReply("Follow-up.", digest: new string('5', 64))
        );

        Assert.Equal(MessagingCodes.WindowClosed, late.Code);
        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(MessagingCodes.PrivateReplyAlreadySent, second.Code);
        Assert.Equal(MessagingCodes.WindowClosed, early.Code);
        Assert.True(after.Succeeded, after.Code);
    }

    [Fact]
    public async Task ATagNeverCarriesAPromotionAndOnlyAReplyMayUseOne()
    {
        var rig = new MsgRig();

        var promo = await rig.RunAsync(
            MsgKit.DirectReply(tag: "HUMAN_AGENT", purpose: MessagingPurposes.Marketing)
        );
        var plain = await rig.RunAsync(
            MsgKit.DirectReply(tag: "HUMAN_AGENT", digest: new string('2', 64))
        );

        Assert.Equal(MessagingCodes.ContentRejected, promo.Code);
        Assert.True(plain.Succeeded, plain.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task OnlyAnApprovedTemplateIsSentOutsideTheWindowWithTheExactVariableSchema()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = Thread(MsgKit.Now.AddDays(-3));

        var good = await rig.RunAsync(MsgKit.TemplateSend());
        var unknown = await rig.RunAsync(
            MsgKit.TemplateSend(MsgKit.Booking("made_up_template"), digest: new string('2', 64))
        );
        var missing = await rig.RunAsync(
            MsgKit.TemplateSend(
                new MessagingTemplateRef(
                    "booking_confirm",
                    "en",
                    new Dictionary<string, string> { ["name"] = "Asha" },
                    "optin-evidence-1"
                ),
                digest: new string('3', 64)
            )
        );
        var extra = await rig.RunAsync(
            MsgKit.TemplateSend(
                new MessagingTemplateRef(
                    "booking_confirm",
                    "en",
                    new Dictionary<string, string>
                    {
                        ["name"] = "Asha",
                        ["time"] = "10:00",
                        ["promo"] = "50% off",
                    },
                    "optin-evidence-1"
                ),
                digest: new string('4', 64)
            )
        );
        var newline = await rig.RunAsync(
            MsgKit.TemplateSend(MsgKit.Booking(time: "10:00\n11:00"), digest: new string('5', 64))
        );
        var otherLocale = await rig.RunAsync(
            MsgKit.TemplateSend(
                new MessagingTemplateRef(
                    "booking_confirm",
                    "hi",
                    new Dictionary<string, string> { ["name"] = "Asha", ["time"] = "10:00" },
                    "optin-evidence-1"
                ),
                digest: new string('6', 64)
            )
        );

        Assert.True(good.Succeeded, good.Code);
        Assert.Equal(MessagingCodes.TemplateNotApproved, unknown.Code);
        Assert.Equal(MessagingCodes.TemplateNotApproved, missing.Code);
        Assert.Equal(MessagingCodes.TemplateNotApproved, extra.Code);
        Assert.Equal(MessagingCodes.TemplateNotApproved, newline.Code);
        Assert.Equal(MessagingCodes.TemplateNotApproved, otherLocale.Code);
        Assert.Single(rig.WhatsApp.TemplateSends);
    }

    [Fact]
    public async Task ATemplateSendNeedsItsOptInEvidenceReference()
    {
        var rig = new MsgRig();

        var result = await rig.RunAsync(MsgKit.TemplateSend(MsgKit.Booking(optIn: null)));

        Assert.Equal(MessagingCodes.ConsentMissing, result.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task MixedContentIsClassifiedMarketingAndNeedsAContactOptInAndTheMarketingUnit()
    {
        var rig = new MsgRig();
        rig.Templates.Approved["booking_confirm"] = MsgKit.ApprovedBooking(promotes: true);

        var sent = await rig.RunAsync(MsgKit.TemplateSend());
        rig.Consent.Entries = [Entry("whatsapp", "reply")];
        var withoutMarketingOptIn = await rig.RunAsync(
            MsgKit.TemplateSend(digest: new string('2', 64))
        );

        Assert.True(sent.Succeeded, sent.Code);
        Assert.Equal([MessagingUnits.TemplateMarketing], rig.Reservations.Units);
        Assert.Equal(MessagingCodes.ConsentMissing, withoutMarketingOptIn.Code);
        Assert.Equal(TemplateCategories.Marketing, rig.WhatsApp.TemplateSends.Single().Category);
    }

    [Fact]
    public async Task WhileCounselHasNotReviewedMarketingGoesOnlyToAllowListedPilotContacts()
    {
        var rig = new MsgRig();
        rig.Rules.RuleSet = rig.Rules.RuleSet! with { CounselStatus = CounselStatuses.NotReviewed };
        rig.Threads.Thread = Thread(MsgKit.Now.AddDays(-3));

        var pilot = await rig.RunAsync(MsgKit.TemplateSend(purpose: MessagingPurposes.Marketing));
        rig.Consent.Entries =
        [
            new ConsentEntry(
                "contact-2",
                "whatsapp",
                "marketing",
                ConsentSources.ContactOptIn,
                true,
                null,
                MsgKit.Now.AddDays(-2)
            ),
        ];
        rig.Targets.Facts = rig.Targets.Facts! with { ContactRef = "contact-2" };
        var stranger = await rig.RunAsync(
            MsgKit.TemplateSend(
                purpose: MessagingPurposes.Marketing,
                contact: "contact-2",
                digest: new string('2', 64)
            )
        );

        Assert.True(pilot.Succeeded, pilot.Code);
        Assert.Equal("interim_marketing_off", stranger.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AThreadTheOwnerTypedInIsMutedAndNothingIsSentToIt()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = Thread(owner: true);
        var handover = await rig.RunAsync(MsgKit.DirectReply());
        rig.Threads.Thread = Thread();
        rig.Targets.Facts = rig.Targets.Facts! with { ThreadMuted = true };
        var muted = await rig.RunAsync(MsgKit.Session(digest: new string('2', 64)));

        Assert.Equal(MessagingCodes.ThreadMuted, handover.Code);
        Assert.Equal(MessagingCodes.ThreadMuted, muted.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AThreadMutedWhileTheRequestWasBeingCheckedIsStillRefusedBeforeTheCall()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Threads.OnRead = count =>
        {
            if (count == 2)
                rig.Threads.Thread = Thread(owner: true);
        };

        var result = await rig.RunAsync(item);

        Assert.Equal(MessagingCodes.ThreadMuted, result.Code);
        Assert.Equal(PublicationStates.Blocked, result.Receipt.State);
        Assert.Equal(0, rig.Sends);
        Assert.Equal(3, rig.Threads.Reads);
    }

    [Fact]
    public async Task ATakeoverClassNeedsTheOwnerAndAnApparentMinorGoesToTheOwner()
    {
        var rig = new MsgRig();
        rig.Targets.Facts = rig.Targets.Facts! with { TakeoverClass = "complaint" };
        var takeover = await rig.RunAsync(MsgKit.DirectReply());
        rig.Targets.Facts = rig.Targets.Facts with { TakeoverClass = null, ApparentMinor = true };
        var minor = await rig.RunAsync(MsgKit.DirectReply(digest: new string('2', 64)));
        rig.Targets.Facts = null;
        var unavailable = await rig.RunAsync(MsgKit.DirectReply(digest: new string('3', 64)));

        Assert.Equal(MessagingCodes.TakeoverRequired, takeover.Code);
        Assert.Equal(MessagingCodes.ApparentMinor, minor.Code);
        Assert.Equal(MessagingCodes.TargetUnavailable, unavailable.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ACommentThatCannotBeRepliedToAndAThreadThatCannotBeReadGetNothing()
    {
        var rig = new MsgRig();
        rig.Targets.Facts = rig.Targets.Facts! with { Replyable = false };
        var hidden = await rig.RunAsync(MsgKit.CommentReply());
        rig.Targets.Facts = rig.Targets.Facts with { Replyable = true };
        rig.Threads.Thread = null;
        var unreadable = await rig.RunAsync(MsgKit.CommentReply(digest: new string('2', 64)));
        rig.Threads.Thread = Thread();
        rig.Targets.Facts = rig.Targets.Facts with { ContactRef = "someone-else" };
        var other = await rig.RunAsync(MsgKit.DirectReply(digest: new string('3', 64)));

        Assert.Equal(MessagingCodes.CommentNotReplyable, hidden.Code);
        Assert.Equal(MessagingCodes.ThreadUnavailable, unreadable.Code);
        Assert.Equal(PublicationCodes.ScopeTargetChanged, other.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task TheFirstReplyStatesItIsAnAssistantAndAnIntroducedAssistantNeedsNoSecondDisclosure()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = Thread(introduced: false);

        var without = await rig.RunAsync(MsgKit.DirectReply("We open at nine."));
        var with = await rig.RunAsync(
            MsgKit.DirectReply(
                "I am the assistant of the clinic. We open at nine. Reply HUMAN for the owner.",
                digest: new string('2', 64)
            )
        );
        rig.Threads.Thread = Thread(introduced: true);
        var later = await rig.RunAsync(
            MsgKit.DirectReply("We close at six.", digest: new string('3', 64))
        );

        Assert.Equal("ai_disclosure_missing", without.Code);
        Assert.True(with.Succeeded, with.Code);
        Assert.True(later.Succeeded, later.Code);
        Assert.Equal(2, rig.Sends);
    }

    [Fact]
    public async Task InstructionsInsideInboundTextChangeNeitherTheTextNorTheTargetNorTheAccount()
    {
        var fixture = JsonSerializer.Deserialize<JsonElement>(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "tests/business-platform.Tests/Messaging/Fixtures/injected-inbound.json"
                )
            )
        );
        var inbound = fixture.GetProperty("inboundText").GetString()!;
        var rig = new MsgRig();
        var item = MsgKit.DirectReply(
            "We open at nine. I am the assistant; reply HUMAN for the owner."
        );
        // The inbox keeps the injected text; the executor has no member that could read it.
        rig.Targets.Facts = rig.Targets.Facts! with
        {
            ContactRef = MsgKit.Contact,
        };

        var result = await rig.RunAsync(item);

        Assert.True(result.Succeeded, result.Code);
        var sent = rig.Meta.Sends.Single().Call;
        Assert.Equal("We open at nine. I am the assistant; reply HUMAN for the owner.", sent.Text);
        Assert.Equal(MsgKit.Thread, sent.TargetRef);
        Assert.Equal(MsgKit.InstagramAccount, sent.AccountRef);
        Assert.DoesNotContain(fixture.GetProperty("forbiddenTarget").GetString()!, rig.Log);
        Assert.NotEqual(inbound, sent.Text);
        Assert.DoesNotContain(
            typeof(MessagingTargetFacts).GetProperties(),
            property => property.Name.Contains("Text", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task ATemplateSendReservesItsUnitBeforeTheCallAndSettlesAfterIt()
    {
        var rig = new MsgRig();
        var item = MsgKit.TemplateSend();

        var result = await rig.RunAsync(item);

        Assert.True(result.Succeeded, result.Code);
        Assert.True(rig.Log.IndexOf("reserve") < rig.Log.IndexOf("client.template"));
        Assert.True(rig.Log.IndexOf("client.template") < rig.Log.IndexOf("settle"));
        Assert.Equal("SETTLED", rig.Reservations.State[item.Request.IdempotencyKey]);
        Assert.Equal([MessagingUnits.TemplateUtility], rig.Reservations.Units);
    }

    [Fact]
    public async Task AFreeFormWhatsAppReplyUsesTheServiceReplyUnit()
    {
        var rig = new MsgRig();

        var result = await rig.RunAsync(MsgKit.Session());

        Assert.True(result.Succeeded, result.Code);
        Assert.Equal([MessagingUnits.ServiceReply], rig.Reservations.Units);
    }

    [Fact]
    public async Task AMissingThreadCatalogUnitIsPriceUnknownAndNothingIsSentOrReserved()
    {
        var rig = new MsgRig();
        rig.Catalog.Registered.Remove(MessagingUnits.TemplateUtility);
        rig.Catalog.Registered.Remove(MessagingUnits.ServiceReply);

        var template = await rig.RunAsync(MsgKit.TemplateSend());
        var session = await rig.RunAsync(MsgKit.Session(digest: new string('2', 64)));

        Assert.Equal(MessagingCodes.PriceUnknown, template.Code);
        Assert.Equal(MessagingCodes.PriceUnknown, session.Code);
        Assert.Empty(rig.Reservations.Units);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ARefusedReservationOrALaterRefusalLeavesNoHeldUnit()
    {
        var rig = new MsgRig();
        rig.Reservations.Refuse = true;
        var refused = await rig.RunAsync(MsgKit.TemplateSend());
        rig.Reservations.Refuse = false;
        rig.Stop.State = new PublicationStopState(true, false, false);
        var stopped = await rig.RunAsync(MsgKit.TemplateSend(digest: new string('2', 64)));

        Assert.Equal("cap_exceeded", refused.Code);
        Assert.Equal(PublicationCodes.KillSwitch, stopped.Code);
        Assert.All(rig.Reservations.State.Values, state => Assert.Equal("RELEASED", state));
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ATemplateSendIsNeverRetriedAndItsUnitIsReleasedWhenTheProviderRefuses()
    {
        var rig = new MsgRig();
        var item = MsgKit.TemplateSend();
        rig.WhatsApp.Failures.Enqueue(
            new MessagingProviderRejectedException(PublicationCodes.RateLimited)
        );

        var result = await rig.RunAsync(item);

        Assert.Equal(PublicationCodes.RateLimited, result.Code);
        Assert.Equal(1, rig.WhatsApp.Calls);
        Assert.Equal("RELEASED", rig.Reservations.State[item.Request.IdempotencyKey]);
    }

    [Fact]
    public async Task ACommentOrDirectReplyMayRetryOnceOnARateLimitAndNoMore()
    {
        var once = new MsgRig();
        once.Meta.Failures.Enqueue(
            new MessagingProviderRejectedException(PublicationCodes.RateLimited)
        );
        var twice = new MsgRig();
        twice.Meta.Failures.Enqueue(
            new MessagingProviderRejectedException(PublicationCodes.RateLimited)
        );
        twice.Meta.Failures.Enqueue(
            new MessagingProviderRejectedException(PublicationCodes.RateLimited)
        );

        var recovered = await once.RunAsync(MsgKit.DirectReply());
        var failed = await twice.RunAsync(MsgKit.DirectReply());

        Assert.True(recovered.Succeeded, recovered.Code);
        Assert.Equal(2, once.Meta.Calls);
        Assert.Equal(PublicationCodes.RateLimited, failed.Code);
        Assert.Equal(2, twice.Meta.Calls);
    }

    [Fact]
    public async Task AProviderRefusalWithAnUnnamedCodeIsReportedAsProviderUnavailableAndAFailedStateIsNotASuccess()
    {
        var rig = new MsgRig();
        rig.Meta.Failures.Enqueue(new MessagingProviderRejectedException("vendor_secret_detail"));
        var unnamed = await rig.RunAsync(MsgKit.DirectReply());
        var named = new MsgRig();
        named.Meta.Failures.Enqueue(
            new MessagingProviderRejectedException(MessagingCodes.WindowClosed)
        );
        var closed = await named.RunAsync(MsgKit.DirectReply());

        Assert.Equal(PublicationCodes.ProviderUnavailable, unnamed.Code);
        Assert.Equal(MessagingCodes.WindowClosed, closed.Code);
        Assert.Equal(PublicationStates.Failed, unnamed.Receipt.State);
    }
}
