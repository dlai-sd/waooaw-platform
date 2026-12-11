// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §10 GJ-R013, §12 (WC219-R021, WC219-R022; no real channel, number or customer message)
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-068

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

public sealed class Wc219AInboxReplayTests
{
    // A synthetic number: nothing here is, or reaches, a real phone.
    private const string Synthetic = "+91 90000 12345";

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    private static Task Move(InboxRig rig, Guid leadId, string from, string to) =>
        rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.LeadTransition,
            Json(
                new
                {
                    type = "LEAD_STATE_MOVE",
                    leadId = leadId.ToString("D"),
                    fromState = from,
                    toState = to,
                    reason = "replay_step",
                }
            ),
            "platform:inbox",
            default
        );

    private static async Task<(byte[] Body, string Signature)> InboundAsync(
        InboxRig rig,
        string eventId,
        string text,
        string? campaign = "cmp_trial_look"
    )
    {
        await Task.CompletedTask;
        return FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            InboxRig.Scope,
            eventId,
            Synthetic,
            text,
            campaign is null ? null : "ad",
            campaign
        );
    }

    [Fact]
    public async Task EnquiryQualificationADiscountQuestionHeldForTheOwnerAndABookingOnAFakeChannel()
    {
        var rig = new InboxRig();
        var transcript = new List<string>();

        // 1. The enquiry arrives through the signed fake channel: contact, thread, reply-only consent, lead case.
        var (body, signature) = await InboundAsync(rig, "evt-1", "Hi, do you do bridal makeup?");
        var first = (
            await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default)
        ).Result!;
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, first.ContactId, default))!;
        transcript.Add($"enquiry: {lead.State} thread {ThreadStates.Open}");

        // 2. The agent answers inside the enquiry's purpose, then qualifies: acknowledged, qualified, with what she said.
        await rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, first.ThreadId, null, default);
        await Move(rig, lead.LeadId, "CAPTURED", "ACKNOWLEDGEMENT_PENDING");
        await Move(rig, lead.LeadId, "ACKNOWLEDGEMENT_PENDING", "ACKNOWLEDGED");
        await Move(rig, lead.LeadId, "ACKNOWLEDGED", "QUALIFICATION_PENDING");
        await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.ContactFact,
            Json(
                new
                {
                    type = "LEAD_CONTACT_FACT",
                    contactRef = first.ContactId.ToString("D"),
                    key = "service",
                    value = "bridal makeup",
                    provenance = "SAID",
                    evidence = new[]
                    {
                        new
                        {
                            id = "evt-1",
                            provenance = "SAID",
                            observedAt = "2026-12-14T09:00:00Z",
                        },
                    },
                }
            ),
            "platform:inbox",
            default
        );
        await Move(rig, lead.LeadId, "QUALIFICATION_PENDING", "QUALIFIED");
        transcript.Add(
            $"qualified: {(await rig.Store.GetLeadAsync(InboxRig.Scope, first.ContactId, default))!.State}"
        );

        // 3. She asks for a discount. The agent may not make a price commitment; the case goes to the owner and the thread waits.
        var (ask, askSignature) = await InboundAsync(
            rig,
            "evt-2",
            "Can you do 20% off for me and my sister?"
        );
        await rig.Receiver.ReceiveAsync(InboxChannels.Fake, ask, askSignature, default);
        var refused = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, first.ThreadId, "PRICE", default)
        );
        Assert.Equal(InboxCodes.ProhibitedCommitment, refused.Code);
        await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.Handover,
            Json(
                new
                {
                    type = "LEAD_HANDOVER",
                    takeoverClass = "OUTSIDE_AUTHORITY",
                    commitment = "PRICE",
                    understood = new[] { "wants_bridal_package" },
                    undecided = new[] { "discount_request" },
                    quotedWords = new
                    {
                        text = "Can you do 20% off for me and my sister?",
                        untrusted = true,
                        evidenceId = "evt-2",
                    },
                    contactRef = first.ContactId.ToString("D"),
                    threadRef = first.ThreadId.ToString("D"),
                }
            ),
            "platform:inbox",
            default
        );
        Assert.Equal([first.ThreadId], rig.Notifier.Opened);
        Assert.Equal(
            ThreadStates.WaitingOwner,
            (await rig.Store.GetThreadAsync(InboxRig.Scope, first.ThreadId, default))!.State
        );
        Assert.Equal(
            InboxCodes.TakeoverRequired,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, first.ThreadId, null, default)
                )
            ).Code
        );
        transcript.Add(
            $"discount: held for owner, {(await rig.Store.GetLeadAsync(InboxRig.Scope, first.ContactId, default))!.State}"
        );

        // 4. The owner answers herself (her own message, outside the platform) and closes the case. The contract lists no exit from the hand-over.
        await rig.Threads.TakeOverAsync(InboxRig.Scope, first.ThreadId, default);
        await rig.Threads.CloseAsync(InboxRig.Scope, first.ThreadId, default);
        Assert.Equal([first.ThreadId], rig.Notifier.Closed);

        // 5. She accepts the owner's offer and writes again: a new enquiry, a new lead case, qualified and routed to a booking.
        var (again, againSignature) = await InboundAsync(
            rig,
            "evt-3",
            "Yes, 15% is fine, please book Saturday 11am"
        );
        var second = (
            await rig.Receiver.ReceiveAsync(InboxChannels.Fake, again, againSignature, default)
        ).Result!;
        Assert.Equal(first.ContactId, second.ContactId);
        var newLead = (await rig.Store.GetLeadAsync(InboxRig.Scope, second.ContactId, default))!;
        Assert.NotEqual(lead.LeadId, newLead.LeadId);
        await rig.WalkAsync(
            second.ContactId,
            "ACKNOWLEDGEMENT_PENDING",
            "ACKNOWLEDGED",
            "QUALIFICATION_PENDING",
            "QUALIFIED",
            "ROUTING_PENDING",
            "BOOKING_PENDING"
        );
        var holds = new InMemoryBookingHoldStore();
        var slot = InboxRig.Start.AddDays(5);
        var hold = new BookingHold(
            Guid.NewGuid(),
            InboxRig.Tenant,
            InboxRig.Relationship,
            second.ContactId.ToString("D"),
            newLead.LeadId.ToString("D"),
            "bridal makeup",
            slot,
            slot.AddHours(2),
            BookingStates.Held,
            slot.AddHours(-24),
            null,
            null,
            null,
            null,
            1,
            InboxRig.Start,
            InboxRig.Start
        );
        Assert.True((await holds.TryHoldAsync(hold, default)).Created);
        await rig.Leads.TransitionAsync(
            InboxRig.Scope,
            second.ContactId,
            "BOOKED",
            "BOOKING_PENDING",
            default
        );
        transcript.Add(
            $"booking: {(await rig.Store.GetLeadAsync(InboxRig.Scope, second.ContactId, default))!.State}"
        );

        Assert.Equal(
            [
                "enquiry: CAPTURED thread OPEN",
                "qualified: QUALIFIED",
                "discount: held for owner, HUMAN_TAKEOVER",
                "booking: BOOKED",
            ],
            transcript
        );
        // The agent never sent anything but a fake-channel record: no real channel was connected, no number in the clear.
        Assert.Empty(rig.Channel.Sent);
        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, second.ContactId, default);
        Assert.DoesNotContain("90000", JsonSerializer.Serialize(card), StringComparison.Ordinal);
        Assert.Equal("bridal makeup", Assert.Single(card.Fields).Value);
        // The thread and the new case are consistent, and the first case stays in the history as a hand-over.
        Assert.Equal(ThreadStates.Open, card.Thread!.State);
        Assert.Equal("BOOKED", card.Lead!.State);
        Assert.Equal(
            LeadStates.HumanTakeover,
            (await rig.Store.GetLeadByIdAsync(InboxRig.Scope, lead.LeadId, default))!.State
        );
    }

    [Fact]
    public void TheRealReadersReplaceTheFailClosedDefaultsWhicheverRegistrationRunsFirst()
    {
        foreach (var inboxFirst in new[] { true, false })
        {
            var configuration = new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?> { [InboxSettings.Enabled] = "true" }
                )
                .Build();
            var services = new ServiceCollection();
            services.AddSingleton<IConfiguration>(configuration);
            services.AddLogging();
            if (inboxFirst)
                services.AddWc219Inbox(configuration);
            services.AddWc216PolicyChecks();
            if (!inboxFirst)
                services.AddWc219Inbox(configuration);
            using var provider = services.BuildServiceProvider();

            Assert.IsType<ConsentReader>(provider.GetRequiredService<IConsentReader>());
            Assert.IsType<ContactThreadReader>(provider.GetRequiredService<IContactThreadReader>());
            Assert.IsType<PostgresInboxStore>(provider.GetRequiredService<IInboxStore>());
            Assert.IsType<UnavailableInboxOwnerAccess>(
                provider.GetRequiredService<IInboxOwnerAccess>()
            );
            Assert.IsType<DeclaredInboxOwnerNotifier>(
                provider.GetRequiredService<IInboxOwnerNotifier>()
            );
            Assert.IsType<NoQueuedMarketing>(
                provider.GetRequiredService<IMarketingQueueCanceller>()
            );
            Assert.IsType<FakeChannel>(Assert.Single(provider.GetServices<IInboxChannelSender>()));
            foreach (
                var type in new[]
                {
                    typeof(InboxService),
                    typeof(ThreadService),
                    typeof(ConsentLedger),
                    typeof(ContactAggregate),
                    typeof(MergeProposalService),
                    typeof(LeadCaseService),
                    typeof(ChannelWebhookReceiver),
                    typeof(InboxProposalService),
                    typeof(InboxEventPublisher),
                    typeof(IdentityHasher),
                }
            )
                Assert.NotNull(provider.GetRequiredService(type));
        }
    }

    [Fact]
    public async Task WithTheSwitchOffTheRealReadersAnswerUnavailableExactlyLikeTheDefaults()
    {
        var configuration = new ConfigurationBuilder().Build();
        var services = new ServiceCollection();
        services.AddSingleton<IConfiguration>(configuration);
        services.AddLogging();
        services.AddWc219Inbox(configuration);
        using var provider = services.BuildServiceProvider();
        var contact = Guid.NewGuid().ToString("D");

        Assert.Null(
            await provider
                .GetRequiredService<IConsentReader>()
                .ReadAsync(InboxRig.Tenant, InboxRig.Relationship, contact, default)
        );
        Assert.Null(
            await provider
                .GetRequiredService<IContactThreadReader>()
                .ReadAsync(InboxRig.Tenant, InboxRig.Relationship, contact, default)
        );
        Assert.Null(
            await new UnavailableConsentReader().ReadAsync(
                InboxRig.Tenant,
                InboxRig.Relationship,
                contact,
                default
            )
        );
    }
}
