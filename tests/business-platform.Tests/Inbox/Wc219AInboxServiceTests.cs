// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §4, §10 GJ-R002 to GJ-R006, GJ-R008, GJ-R010 (WC219-R011, WC219-R012, WC219-R013, WC219-R014, WC219-R015, WC219-R017, WC219-R019)
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-068

using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Policy;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

public sealed class Wc219AInboxServiceTests
{
    private const string Meera = "+91 98765 43210";
    private const string MeeraDigits = "919876543210";

    private static (byte[] Body, string Signature) Inbound(
        string eventId,
        string from = Meera,
        string text = "Hi",
        string secret = InboxRig.ChannelSecret
    ) => FakeChannel.Inbound(secret, InboxRig.Scope, eventId, from, text, "ad", "cmp_trial_look");

    // ───────────────────────── WC219-R011: created on the first message ─────────────────────────

    [Fact]
    public async Task AMessageFromAnAdCreatesAContactAndAThreadWithTheCampaignAndAReplyOnlyConsent()
    {
        var rig = new InboxRig();

        var result = await rig.MessageAsync(Meera, "Hello, I saw your ad");

        Assert.True(result.NewContact);
        var contact = await rig.Store.GetContactAsync(InboxRig.Scope, result.ContactId, default);
        Assert.NotNull(contact);
        Assert.Equal("ad", contact.SourceType);
        Assert.Equal("cmp_trial_look", contact.SourceRef);
        var thread = await rig.Store.GetThreadAsync(InboxRig.Scope, result.ThreadId, default);
        Assert.Equal(ThreadStates.Open, thread!.State);
        Assert.Equal(InboxChannels.Fake, thread.Channel);
        var lead = await rig.Store.GetLeadAsync(InboxRig.Scope, result.ContactId, default);
        Assert.Equal(LeadStates.Captured, lead!.State);
        var consent = Assert.Single(
            await rig.Store.ListConsentAsync(InboxRig.Scope, result.ContactId, default)
        );
        Assert.Equal(ConsentPurposes.Reply, consent.Purpose);
        Assert.Equal(ConsentSources.CustomerInitiatedEnquiry, consent.Source);
        Assert.Equal(lead.LeadId.ToString("D"), consent.EnquiryRef);
        Assert.True(consent.Live);
        Assert.DoesNotContain(
            await rig.Store.ListConsentAsync(InboxRig.Scope, result.ContactId, default),
            entry => entry.Purpose == ConsentPurposes.Marketing
        );
    }

    [Fact]
    public async Task ASecondMessageOfTheSamePersonReusesHerContactAndThread()
    {
        var rig = new InboxRig();
        var first = await rig.MessageAsync(Meera);

        var second = await rig.MessageAsync("0091 98765-43210", "Are you free on Friday?");

        Assert.False(second.NewContact);
        Assert.Equal(first.ContactId, second.ContactId);
        Assert.Equal(first.ThreadId, second.ThreadId);
        var thread = await rig.Store.GetThreadAsync(InboxRig.Scope, first.ThreadId, default);
        Assert.Equal("Are you free on Friday?", thread!.Summary);
    }

    [Fact]
    public async Task AnUnknownSourceIsDirectAndAMessageNeedsAChannelAndText()
    {
        var rig = new InboxRig();

        var result = await rig.MessageAsync(Meera, sourceType: "friend", campaign: null);

        var contact = await rig.Store.GetContactAsync(InboxRig.Scope, result.ContactId, default);
        Assert.Equal("direct", contact!.SourceType);
        Assert.Null(contact.SourceRef);
        await Assert.ThrowsAsync<InboxException>(() => rig.MessageAsync(Meera, text: " "));
        await Assert.ThrowsAsync<InboxException>(() => rig.MessageAsync(Meera, channel: "sms"));
    }

    [Fact]
    public async Task AClosedThreadReopensWithANewLeadCaseAndANewReplyConsent()
    {
        var rig = new InboxRig();
        var first = await rig.MessageAsync(Meera);
        await rig.Threads.CloseAsync(InboxRig.Scope, first.ThreadId, default);

        var again = await rig.MessageAsync(Meera, "One more question");

        var thread = await rig.Store.GetThreadAsync(InboxRig.Scope, first.ThreadId, default);
        Assert.Equal(ThreadStates.Open, thread!.State);
        var lead = await rig.Store.GetLeadAsync(InboxRig.Scope, again.ContactId, default);
        Assert.Equal(1, lead!.Version);
        Assert.Equal(
            2,
            (await rig.Store.ListConsentAsync(InboxRig.Scope, again.ContactId, default)).Count
        );
    }

    [Fact]
    public async Task APersonOnANewChannelGetsHerOwnThreadWhenTheContactHasNone()
    {
        var rig = new InboxRig();
        var first = await rig.MessageAsync(Meera);
        // The same contact later writes on a second channel with the identity added to her record.
        var hash = rig.Hasher.Create(
            InboxRig.Relationship,
            InboxChannels.Instagram,
            "meera.k",
            Provenances.Observed
        );
        await rig.Store.AddIdentityAsync(InboxRig.Scope, first.ContactId, hash, default);

        var viaInstagram = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);

        Assert.Equal(first.ContactId, viaInstagram.ContactId);
        Assert.NotEqual(first.ThreadId, viaInstagram.ThreadId);
    }

    // ───────────────────────── WC219-R012: merge ─────────────────────────

    [Fact]
    public async Task HerOwnTypedLinkMergesTheTwoContactsAutomatically()
    {
        var rig = new InboxRig();
        var onWhatsApp = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);

        var onInstagram = await rig.MessageAsync(
            "meera.k",
            "My number is the one you have",
            InboxChannels.Instagram,
            typedChannel: InboxChannels.WhatsApp,
            typedIdentity: Meera
        );

        Assert.True(onInstagram.Merged);
        Assert.Equal(onWhatsApp.ContactId, onInstagram.ContactId);
        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, onInstagram.ContactId, default);
        Assert.Equal(2, card.Identities.Count);
        var proposal = (
            await rig.Store.GetMergeProposalAsync(
                InboxRig.Scope,
                onInstagram.MergeProposalId!.Value,
                default
            )
        )!;
        Assert.Equal(MergeStates.Merged, proposal.State);
        Assert.Equal(MergeConfidences.TypedLink, proposal.Confidence);
        // The absorbed contact is a pointer now and reads as the kept one.
        var absorbed =
            proposal.ContactA == onWhatsApp.ContactId ? proposal.ContactB : proposal.ContactA;
        Assert.Equal(
            onWhatsApp.ContactId,
            (await rig.Contacts.GetCardAsync(InboxRig.Scope, absorbed, default)).ContactId
        );
    }

    [Fact]
    public async Task WeakEvidenceOnlyProducesAProposalTheOwnerConfirms()
    {
        var rig = new InboxRig();
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);

        var outcome = await rig.Merges.ProposeAsync(
            InboxRig.Scope,
            a.ContactId,
            b.ContactId,
            [
                new MergeEvidence(MergeProposalService.SameDate),
                new MergeEvidence(MergeProposalService.SimilarName),
            ],
            default
        );

        Assert.Null(outcome.MergedInto);
        Assert.Equal(MergeStates.Proposed, outcome.Proposal.State);
        Assert.Single(await rig.Merges.ListOpenAsync(InboxRig.Scope, default));
        Assert.Null(
            (await rig.Store.GetContactAsync(InboxRig.Scope, b.ContactId, default))!.MergedInto
        );

        var decided = await rig.Merges.DecideAsync(
            InboxRig.Scope,
            outcome.Proposal.ProposalId,
            true,
            "owner:1",
            default
        );

        Assert.NotNull(decided.MergedInto);
        Assert.Equal(MergeStates.Merged, decided.Proposal.State);
        Assert.Empty(await rig.Merges.ListOpenAsync(InboxRig.Scope, default));
        // A decided proposal stays as it was.
        var again = await rig.Merges.DecideAsync(
            InboxRig.Scope,
            outcome.Proposal.ProposalId,
            false,
            "owner:1",
            default
        );
        Assert.Equal(MergeStates.Merged, again.Proposal.State);
    }

    [Fact]
    public async Task TheOwnerCanRejectAProposalAndTheContactsStayApart()
    {
        var rig = new InboxRig();
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);
        var outcome = await rig.Merges.ProposeAsync(
            InboxRig.Scope,
            a.ContactId,
            b.ContactId,
            [new MergeEvidence(MergeProposalService.SimilarName)],
            default
        );

        var decided = await rig.Merges.DecideAsync(
            InboxRig.Scope,
            outcome.Proposal.ProposalId,
            false,
            "owner:1",
            default
        );

        Assert.Equal(MergeStates.Rejected, decided.Proposal.State);
        Assert.Null(
            (await rig.Store.GetContactAsync(InboxRig.Scope, a.ContactId, default))!.MergedInto
        );
        Assert.Null(
            (await rig.Store.GetContactAsync(InboxRig.Scope, b.ContactId, default))!.MergedInto
        );
    }

    [Fact]
    public async Task ATypedLinkThatDoesNotMatchBothContactsIsOnlyAProposal()
    {
        var rig = new InboxRig();
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);

        var outcome = await rig.Merges.ProposeAsync(
            InboxRig.Scope,
            a.ContactId,
            b.ContactId,
            [
                // Typed in the chat of the contact that owns it: not a link between the two.
                new MergeEvidence(
                    MergeProposalService.TypedLink,
                    InboxChannels.WhatsApp,
                    Meera,
                    a.ContactId
                ),
                new MergeEvidence(
                    MergeProposalService.TypedLink,
                    InboxChannels.WhatsApp,
                    "+91 99999 00000",
                    b.ContactId
                ),
                new MergeEvidence(MergeProposalService.TypedLink, null, null, b.ContactId),
            ],
            default
        );

        Assert.Equal(MergeStates.Proposed, outcome.Proposal.State);
        Assert.Null(outcome.MergedInto);
    }

    [Fact]
    public async Task AConflictBetweenEvidencesKeepsTheContactsApart()
    {
        var rig = new InboxRig();
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);

        var error = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Merges.ProposeAsync(
                InboxRig.Scope,
                a.ContactId,
                b.ContactId,
                [
                    new MergeEvidence(
                        MergeProposalService.TypedLink,
                        InboxChannels.WhatsApp,
                        Meera,
                        b.ContactId
                    ),
                    new MergeEvidence(MergeProposalService.Contradiction),
                ],
                default
            )
        );

        Assert.Equal(InboxCodes.MergeConflict, error.Code);
        Assert.Null(
            (await rig.Store.GetContactAsync(InboxRig.Scope, a.ContactId, default))!.MergedInto
        );
        Assert.Null(
            (await rig.Store.GetContactAsync(InboxRig.Scope, b.ContactId, default))!.MergedInto
        );
        var conflict = Assert.Single(
            await rig.Store.ListMergeProposalsAsync(InboxRig.Scope, MergeStates.Conflict, default)
        );
        Assert.Equal(MergeConfidences.Conflict, conflict.Confidence);
    }

    [Fact]
    public async Task AMergeNeverReachesAContactOfAnotherRelationshipOrAMalformedRequest()
    {
        var rig = new InboxRig();
        var mine = await rig.MessageAsync(Meera);
        var theirs = await rig.MessageAsync("+91 90000 11111", scope: InboxRig.OtherScope);
        var evidence = new[] { new MergeEvidence(MergeProposalService.SimilarName) };

        var notFound = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Merges.ProposeAsync(
                InboxRig.Scope,
                mine.ContactId,
                theirs.ContactId,
                evidence,
                default
            )
        );
        Assert.Equal(InboxCodes.ContactNotFound, notFound.Code);
        foreach (
            var bad in new (Guid, Guid, MergeEvidence[])[]
            {
                (mine.ContactId, mine.ContactId, evidence),
                (mine.ContactId, theirs.ContactId, []),
                (mine.ContactId, theirs.ContactId, [new MergeEvidence("guess")]),
            }
        )
        {
            var invalid = await Assert.ThrowsAsync<InboxException>(() =>
                rig.Merges.ProposeAsync(InboxRig.Scope, bad.Item1, bad.Item2, bad.Item3, default)
            );
            Assert.Equal(InboxCodes.RequestInvalid, invalid.Code);
        }
        var unknown = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Merges.DecideAsync(InboxRig.Scope, Guid.NewGuid(), true, "owner:1", default)
        );
        Assert.Equal(InboxCodes.RequestInvalid, unknown.Code);
    }

    [Fact]
    public async Task AContactAlreadyMergedCannotBeProposedAgain()
    {
        var rig = new InboxRig();
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync(
            "meera.k",
            channel: InboxChannels.Instagram,
            typedChannel: InboxChannels.WhatsApp,
            typedIdentity: Meera
        );
        var c = await rig.MessageAsync("+91 90000 22222", channel: InboxChannels.WhatsApp);
        var merged = await rig.Store.GetMergeProposalAsync(
            InboxRig.Scope,
            b.MergeProposalId!.Value,
            default
        );
        var absorbed = merged!.ContactA == a.ContactId ? merged.ContactB : merged.ContactA;

        var error = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Merges.ProposeAsync(
                InboxRig.Scope,
                absorbed,
                c.ContactId,
                [new MergeEvidence(MergeProposalService.SameDate)],
                default
            )
        );

        Assert.Equal(InboxCodes.RequestInvalid, error.Code);
    }

    // ───────────────────────── WC219-R013: the owner types ─────────────────────────

    [Fact]
    public async Task WhenTheOwnerTypesTheThreadIsMutedAndTheNextAgentReplyIsRefused()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var accepted = await rig.Threads.AcceptAgentReplyAsync(
            InboxRig.Scope,
            inbound.ThreadId,
            null,
            default
        );
        Assert.Equal(inbound.ThreadId, accepted.ThreadId);

        var muted = await rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default);

        Assert.Equal(ThreadStates.MutedByOwner, muted.State);
        var refused = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
        );
        Assert.Equal(InboxCodes.ThreadMuted, refused.Code);
        var events = await rig.Store.ListEventsAsync(InboxRig.Scope, false, 20, default);
        Assert.Contains(events, e => e.Type == InboxEventTypes.ThreadTakenOver);
        // A second take-over is idempotent and raises no second event.
        await rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default);
        Assert.Single(
            await rig.Store.ListEventsAsync(InboxRig.Scope, false, 20, default),
            e => e.Type == InboxEventTypes.ThreadTakenOver
        );
    }

    [Fact]
    public async Task NoAgentReplyIsAcceptedAfterTheTakeOverReturnsEvenWhenTheyRace()
    {
        for (var round = 0; round < 25; round++)
        {
            var rig = new InboxRig();
            var inbound = await rig.MessageAsync(Meera);
            var replies = Enumerable
                .Range(0, 8)
                .Select(_ =>
                    Task.Run(async () =>
                    {
                        try
                        {
                            await rig.Threads.AcceptAgentReplyAsync(
                                InboxRig.Scope,
                                inbound.ThreadId,
                                null,
                                default
                            );
                            return true;
                        }
                        catch (InboxException error) when (error.Code == InboxCodes.ThreadMuted)
                        {
                            return false;
                        }
                    })
                )
                .ToList();
            var takeover = Task.Run(() =>
                rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default)
            );
            await takeover;

            // Once the take-over has returned, every later reply is refused: the mute came first.
            var late = await Assert.ThrowsAsync<InboxException>(() =>
                rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
            );
            Assert.Equal(InboxCodes.ThreadMuted, late.Code);
            var accepted = (await Task.WhenAll(replies)).Count(ok => ok);
            // Each accepted reply is recorded as one send; a refused one is never recorded.
            var sends = await rig.Store.ListSendsAsync(
                InboxRig.Scope,
                inbound.ContactId,
                InboxRig.Start.AddDays(-1),
                default
            );
            Assert.Equal(accepted, sends.Count);
        }
    }

    [Fact]
    public async Task OnlyTheOwnerHandsTheThreadBackAndItCanBeClosed()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default);

        var back = await rig.Threads.HandBackAsync(InboxRig.Scope, inbound.ThreadId, default);

        Assert.Equal(ThreadStates.Open, back.State);
        Assert.Equal(
            inbound.ThreadId,
            (
                await rig.Threads.AcceptAgentReplyAsync(
                    InboxRig.Scope,
                    inbound.ThreadId,
                    null,
                    default
                )
            ).ThreadId
        );
        Assert.Equal(
            ThreadStates.Open,
            (await rig.Threads.HandBackAsync(InboxRig.Scope, inbound.ThreadId, default)).State
        );
        Assert.Contains(
            await rig.Store.ListEventsAsync(InboxRig.Scope, false, 20, default),
            e => e.Type == InboxEventTypes.ThreadHandedBack
        );

        var closed = await rig.Threads.CloseAsync(InboxRig.Scope, inbound.ThreadId, default);
        Assert.Equal(ThreadStates.Closed, closed.State);
        Assert.Equal(
            ThreadStates.Closed,
            (await rig.Threads.CloseAsync(InboxRig.Scope, inbound.ThreadId, default)).State
        );
        var afterClose = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
        );
        Assert.Equal(InboxCodes.WindowClosed, afterClose.Code);
        var cannotTakeOver = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default)
        );
        Assert.Equal(InboxCodes.WindowClosed, cannotTakeOver.Code);
        var cannotHandBack = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.HandBackAsync(InboxRig.Scope, inbound.ThreadId, default)
        );
        Assert.Equal(InboxCodes.WindowClosed, cannotHandBack.Code);
    }

    [Fact]
    public async Task AThreadOfAnotherRelationshipIsNotFound()
    {
        var rig = new InboxRig();
        var theirs = await rig.MessageAsync(Meera, scope: InboxRig.OtherScope);

        foreach (
            var act in new Func<Task>[]
            {
                () => rig.Threads.TakeOverAsync(InboxRig.Scope, theirs.ThreadId, default),
                () => rig.Threads.HandBackAsync(InboxRig.Scope, theirs.ThreadId, default),
                () => rig.Threads.CloseAsync(InboxRig.Scope, theirs.ThreadId, default),
                () =>
                    rig.Threads.AcceptAgentReplyAsync(
                        InboxRig.Scope,
                        theirs.ThreadId,
                        null,
                        default
                    ),
                () =>
                    rig.Threads.HandoverAsync(InboxRig.Scope, theirs.ThreadId, "x", null, default),
            }
        )
            Assert.Equal(
                InboxCodes.ThreadNotFound,
                (await Assert.ThrowsAsync<InboxException>(act)).Code
            );
    }

    // ───────────────────────── WC219-R014: STOP ─────────────────────────

    [Fact]
    public async Task StopRevokesAllMarketingCancelsTheQueueSendsOneConfirmationAndRecordsTimeAndWording()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.Consent.RecordOptInAsync(
            InboxRig.Scope,
            inbound.ContactId,
            InboxChannels.Fake,
            ConsentPurposes.Marketing,
            "Yes, send me offers",
            default
        );
        await rig.Consent.RecordOptInAsync(
            InboxRig.Scope,
            inbound.ContactId,
            InboxChannels.Fake,
            ConsentPurposes.Reminder,
            "Remind me",
            default
        );
        rig.Clock.Advance(TimeSpan.FromMinutes(5));

        var stop = await rig.MessageAsync(Meera, "  stop. ");

        Assert.True(stop.StopHandled);
        var entries = await rig.Store.ListConsentAsync(InboxRig.Scope, inbound.ContactId, default);
        Assert.DoesNotContain(entries, e => e.Live && e.Purpose != ConsentPurposes.Reply);
        // The reply consent for the enquiry stays.
        Assert.Contains(entries, e => e.Live && e.Purpose == ConsentPurposes.Reply);
        var record = Assert.Single(entries, e => e.Basis == ConsentLedger.StopBasis);
        Assert.Equal("STOP", record.Wording);
        Assert.Equal(InboxRig.Start.AddMinutes(5).AddSeconds(1), record.RecordedAt);
        Assert.Equal(record.RecordedAt, record.RevokedAt);
        Assert.Equal([inbound.ContactId], rig.Queue.Cancelled);
        var confirmation = Assert.Single(rig.Channel.Sent);
        Assert.Equal(ConsentLedger.StopConfirmationText, confirmation.Text);
        Assert.Contains(
            await rig.Store.ListEventsAsync(InboxRig.Scope, false, 20, default),
            e => e.Type == InboxEventTypes.ConsentChanged
        );

        // A second STOP changes nothing more and sends no second confirmation.
        await rig.MessageAsync(Meera, "STOP");
        Assert.Single(rig.Channel.Sent);
    }

    [Fact]
    public async Task StopOnOneChannelSuppressesEveryIdentityOfTheContact()
    {
        var rig = new InboxRig();
        var first = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var hash = rig.Hasher.Create(
            InboxRig.Relationship,
            InboxChannels.Instagram,
            "meera.k",
            Provenances.Observed
        );
        await rig.Store.AddIdentityAsync(InboxRig.Scope, first.ContactId, hash, default);

        var outcome = await rig.Consent.HandleStopAsync(
            InboxRig.Scope,
            first.ContactId,
            InboxChannels.WhatsApp,
            rig.Hasher.Create(
                InboxRig.Relationship,
                InboxChannels.WhatsApp,
                Meera,
                Provenances.Said
            ).IdentityHash,
            "STOP",
            default
        );

        Assert.Equal(2, outcome.QueuedCancelled);
        Assert.False(outcome.ConfirmationSent);
        Assert.True(
            await rig.Store.IsSuppressedAsync(
                InboxRig.Scope,
                InboxChannels.Instagram,
                hash.IdentityHash,
                default
            )
        );
    }

    [Fact]
    public async Task AFailedConfirmationIsLoggedWithoutAnyIdentityAndStillRevokes()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var logger = new CapturingLogger<ConsentLedger>();
        var ledger = new ConsentLedger(
            rig.Store,
            rig.Queue,
            [new ThrowingSender()],
            rig.Events,
            rig.Clock,
            logger
        );
        var hash = rig
            .Hasher.Create(InboxRig.Relationship, InboxChannels.Fake, Meera, Provenances.Said)
            .IdentityHash;

        var outcome = await ledger.HandleStopAsync(
            InboxRig.Scope,
            inbound.ContactId,
            InboxChannels.Fake,
            hash,
            "STOP",
            default
        );

        Assert.False(outcome.ConfirmationSent);
        Assert.True(
            await rig.Store.IsSuppressedAsync(InboxRig.Scope, InboxChannels.Fake, hash, default)
        );
        var line = Assert.Single(logger.Lines);
        Assert.DoesNotContain(MeeraDigits, line, StringComparison.Ordinal);
        Assert.DoesNotContain("9876", line, StringComparison.Ordinal);
    }

    [Fact]
    public async Task OnlyTheCustomersOwnWordsGrantMarketingAndOnlyForAKnownContact()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);

        var entry = await rig.Consent.RecordOptInAsync(
            InboxRig.Scope,
            inbound.ContactId,
            InboxChannels.Fake,
            ConsentPurposes.Marketing,
            "Yes please, call 9876543210",
            default
        );

        Assert.Equal(ConsentSources.ContactOptIn, entry.Source);
        Assert.DoesNotContain("9876543210", entry.Wording, StringComparison.Ordinal);
        foreach (
            var invalid in new Func<Task>[]
            {
                () =>
                    rig.Consent.RecordOptInAsync(
                        InboxRig.Scope,
                        inbound.ContactId,
                        InboxChannels.Fake,
                        "spam",
                        "x",
                        default
                    ),
                () =>
                    rig.Consent.RecordOptInAsync(
                        InboxRig.Scope,
                        inbound.ContactId,
                        InboxChannels.Fake,
                        ConsentPurposes.Marketing,
                        " ",
                        default
                    ),
            }
        )
            Assert.Equal(
                InboxCodes.RequestInvalid,
                (await Assert.ThrowsAsync<InboxException>(invalid)).Code
            );
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Consent.RecordOptInAsync(
                        InboxRig.Scope,
                        Guid.NewGuid(),
                        InboxChannels.Fake,
                        ConsentPurposes.Marketing,
                        "yes",
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Consent.HandleStopAsync(
                        InboxRig.Scope,
                        Guid.NewGuid(),
                        InboxChannels.Fake,
                        new string('a', 64),
                        "STOP",
                        default
                    )
                )
            ).Code
        );
    }

    // ───────────────────────── WC219-R015: erasure ─────────────────────────

    [Fact]
    public async Task ErasureRemovesTheContactAndKeepsTheSuppressionEntry()
    {
        var store = new InMemoryInboxStore();
        var rig = new InboxRig(store);
        var inbound = await rig.MessageAsync(Meera);
        await rig.Contacts.WriteFactAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "service",
            "bridal",
            Provenances.Said,
            "msg-1",
            "platform",
            default
        );
        await rig.MessageAsync(Meera, "STOP");
        var hash = rig
            .Hasher.Create(InboxRig.Relationship, InboxChannels.Fake, Meera, Provenances.Said)
            .IdentityHash;

        Assert.True(
            await rig.Contacts.EraseAsync(InboxRig.Scope, inbound.ContactId, "owner:1", default)
        );

        Assert.Null(await store.GetContactAsync(InboxRig.Scope, inbound.ContactId, default));
        Assert.Null(await store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default));
        Assert.Null(await store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default));
        Assert.Empty(await store.ListConsentAsync(InboxRig.Scope, inbound.ContactId, default));
        Assert.Empty(await store.ListIdentitiesAsync(InboxRig.Scope, inbound.ContactId, default));
        Assert.Empty(
            await store.ListCurrentFieldsAsync(InboxRig.Scope, inbound.ContactId, default)
        );
        Assert.True(
            await store.IsSuppressedAsync(InboxRig.Scope, InboxChannels.Fake, hash, default)
        );
        var deletion = Assert.Single(store.Deletions);
        Assert.Equal("owner:1", deletion.RequestedBy);
        // Erasing again, or a contact of another relationship, finds nothing.
        Assert.False(
            await rig.Contacts.EraseAsync(InboxRig.Scope, inbound.ContactId, "owner:1", default)
        );
        // Her suppression holds when she writes again: the new contact is born suppressed for marketing.
        var again = await rig.MessageAsync(Meera, "Hello again");
        Assert.NotEqual(inbound.ContactId, again.ContactId);
        var reader = new ContactThreadReader(rig.Configuration, store, rig.Clock);
        Assert.True(
            (
                await reader.ReadAsync(
                    InboxRig.Tenant,
                    InboxRig.Relationship,
                    again.ContactId.ToString("D"),
                    default
                )
            )!.StopReceived
        );
    }

    [Fact]
    public async Task ErasureOfAMergedContactRemovesTheContactsMergedIntoIt()
    {
        var store = new InMemoryInboxStore();
        var rig = new InboxRig(store);
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync(
            "meera.k",
            channel: InboxChannels.Instagram,
            typedChannel: InboxChannels.WhatsApp,
            typedIdentity: Meera
        );
        Assert.True(b.Merged);

        Assert.True(await rig.Contacts.EraseAsync(InboxRig.Scope, a.ContactId, "owner:1", default));

        Assert.Null(await store.GetContactAsync(InboxRig.Scope, a.ContactId, default));
        Assert.Null(await store.GetThreadAsync(InboxRig.Scope, b.ThreadId, default));
        Assert.Empty(await store.ListMergeProposalsAsync(InboxRig.Scope, null, default));
    }

    // ───────────────────────── WC219-R017: the receiver ─────────────────────────

    [Fact]
    public async Task ASignedMessageIsAcceptedAndARepeatIsIgnored()
    {
        var rig = new InboxRig();
        var (body, signature) = Inbound("evt-1");

        var first = await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);
        var repeat = await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);

        Assert.Equal("accepted", first.Status);
        Assert.NotNull(first.Result);
        Assert.Equal(("ignored", (InboundResult?)null), repeat);
        // Only one contact, one inbound event.
        Assert.Single(
            await rig.Store.ListEventsAsync(InboxRig.Scope, false, 20, default),
            e => e.Type == InboxEventTypes.MessageReceived
        );
    }

    [Fact]
    public async Task ABadSignatureIsRefusedAndChangesNothing()
    {
        var rig = new InboxRig();
        var (body, _) = Inbound("evt-2");
        var wrong = ChannelWebhookReceiver.Sign("another-secret", body);

        foreach (var signature in new string?[] { wrong, "", null, "00", new string('a', 64) })
            Assert.Equal(
                InboxCodes.AuthorityDenied,
                (
                    await Assert.ThrowsAsync<InboxException>(() =>
                        rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default)
                    )
                ).Code
            );
        Assert.Empty(await rig.Store.ListEventsAsync(InboxRig.Scope, false, 20, default));
        Assert.Equal(
            InboxCodes.AuthorityDenied,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Receiver.ReceiveAsync(InboxChannels.Fake, [], "x", default)
                )
            ).Code
        );
        Assert.Equal(
            InboxCodes.AuthorityDenied,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Receiver.ReceiveAsync(
                        InboxChannels.Fake,
                        new byte[ChannelWebhookReceiver.MaxBodyBytes + 1],
                        "x",
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public async Task TheSameEventIdWithADifferentDigestIsAnIdempotencyConflict()
    {
        var rig = new InboxRig();
        var (body, signature) = Inbound("evt-3", text: "Hello");
        await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);
        var (changed, changedSignature) = Inbound("evt-3", text: "Hello, different");

        var error = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Receiver.ReceiveAsync(InboxChannels.Fake, changed, changedSignature, default)
        );

        Assert.Equal(InboxCodes.IdempotencyConflict, error.Code);
    }

    [Fact]
    public async Task ADisabledInboxAndAnUnconnectedChannelAreRefusedBeforeAnythingIsRead()
    {
        var off = new InboxRig(enabled: false);
        var (body, signature) = Inbound("evt-4");
        Assert.Equal(
            InboxCodes.NotEnabled,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    off.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default)
                )
            ).Code
        );
        var on = new InboxRig();
        foreach (
            var channel in new[]
            {
                InboxChannels.WhatsApp,
                InboxChannels.Instagram,
                "carrier-pigeon",
            }
        )
            Assert.Equal(
                InboxCodes.ChannelNotConnected,
                (
                    await Assert.ThrowsAsync<InboxException>(() =>
                        on.Receiver.ReceiveAsync(channel, body, signature, default)
                    )
                ).Code
            );
    }

    [Fact]
    public async Task AMalformedSignedBodyIsRequestInvalid()
    {
        var rig = new InboxRig();
        var bodies = new[]
        {
            "not json",
            "[]",
            """{"eventId":"e","tenantId":"nope","relationshipId":"nope","from":"a","text":"b"}""",
            $$"""{"eventId":"e","tenantId":"{{Guid.Empty}}","relationshipId":"{{InboxRig.Relationship}}","from":"a","text":"b"}""",
            $$"""{"tenantId":"{{InboxRig.Tenant}}","relationshipId":"{{InboxRig.Relationship}}","from":"a","text":"b"}""",
            $$"""{"eventId":"{{new string('e', 129)}}","tenantId":"{{InboxRig.Tenant}}","relationshipId":"{{InboxRig.Relationship}}","from":"a","text":"b"}""",
        };
        foreach (var json in bodies)
        {
            var body = Encoding.UTF8.GetBytes(json);
            var signature = ChannelWebhookReceiver.Sign(InboxRig.ChannelSecret, body);
            Assert.Equal(
                InboxCodes.RequestInvalid,
                (
                    await Assert.ThrowsAsync<InboxException>(() =>
                        rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default)
                    )
                ).Code
            );
        }
    }

    [Fact]
    public async Task ATypedLinkTravelsThroughTheReceiver()
    {
        var rig = new InboxRig();
        await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var (body, signature) = FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            InboxRig.Scope,
            "evt-5",
            "meera.k",
            "This is my number",
            typedLink: (InboxChannels.WhatsApp, Meera),
            displayName: "Meera"
        );

        var result = await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);

        Assert.NotNull(result.Result);
        Assert.NotNull(result.Result.MergeProposalId);
    }

    // ───────────────────────── WC219-R019: no full number anywhere ─────────────────────────

    [Fact]
    public async Task IdentitiesAreStoredAsKeyedHashesAndMaskedFormsAndNeverShownInFull()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(
            Meera,
            "Call me on +91 98765 43210 or meera@example.com"
        );
        await rig.Contacts.WriteFactAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "place",
            "Call 98765 43210",
            Provenances.Said,
            "m1",
            "p",
            default
        );
        await rig.Threads.HandoverAsync(
            InboxRig.Scope,
            inbound.ThreadId,
            "She wrote from 9876543210 and meera@example.com",
            null,
            default
        );

        var identities = await rig.Store.ListIdentitiesAsync(
            InboxRig.Scope,
            inbound.ContactId,
            default
        );
        var identity = Assert.Single(identities);
        Assert.Matches("^[0-9a-f]{64}$", identity.IdentityHash);
        Assert.DoesNotContain("98765", identity.IdentityMasked, StringComparison.Ordinal);
        Assert.EndsWith("10", identity.IdentityMasked, StringComparison.Ordinal);

        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default);
        var outputs = new List<string>
        {
            JsonSerializer.Serialize(card),
            JsonSerializer.Serialize(
                await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default)
            ),
            JsonSerializer.Serialize(
                await rig.Store.ListEventsAsync(InboxRig.Scope, false, 50, default)
            ),
            JsonSerializer.Serialize(
                await rig.Store.ListConsentAsync(InboxRig.Scope, inbound.ContactId, default)
            ),
        };
        foreach (var output in outputs)
        {
            Assert.DoesNotContain("98765", output, StringComparison.Ordinal);
            Assert.DoesNotContain(MeeraDigits, output, StringComparison.Ordinal);
            Assert.DoesNotContain("meera@example.com", output, StringComparison.Ordinal);
        }
    }

    [Fact]
    public void TheSamePersonInTwoRelationshipsHasTwoDifferentHashes()
    {
        var rig = new InboxRig();

        var mine = rig.Hasher.Create(
            InboxRig.Relationship,
            InboxChannels.WhatsApp,
            Meera,
            Provenances.Said
        );
        var theirs = rig.Hasher.Create(
            InboxRig.OtherRelationship,
            InboxChannels.WhatsApp,
            "0091-98765-43210",
            Provenances.Said
        );
        var again = rig.Hasher.Create(
            InboxRig.Relationship,
            InboxChannels.WhatsApp,
            "+919876543210",
            Provenances.Said
        );

        Assert.NotEqual(mine.IdentityHash, theirs.IdentityHash);
        Assert.Equal(mine.IdentityHash, again.IdentityHash);
        Assert.NotEqual(
            mine.IdentityHash,
            rig.Hasher.Create(
                InboxRig.Relationship,
                InboxChannels.Fake,
                Meera,
                Provenances.Said
            ).IdentityHash
        );
    }

    [Fact]
    public async Task WithoutTheKeyNothingIsHashedOrStored()
    {
        foreach (var key in new string?[] { null, "", "short" })
        {
            var rig = new InboxRig(identityKey: key);
            var error = await Assert.ThrowsAsync<InboxException>(() => rig.MessageAsync(Meera));
            Assert.Equal(InboxCodes.IdentityKeyMissing, error.Code);
            Assert.Empty(await rig.Store.ListEventsAsync(InboxRig.Scope, false, 5, default));
        }
    }

    [Theory]
    [InlineData(InboxChannels.WhatsApp, "+91 98765 43210", "919876543210", "+xxxxxxxxxx10")]
    [InlineData(InboxChannels.Instagram, "  Meera.K ", "meera.k", "xxxxx.k")]
    [InlineData(InboxChannels.Email, "Meera@Example.com", "meera@example.com", "mxxxx@example.com")]
    [InlineData(InboxChannels.Fake, "ab", "ab", "xx")]
    public void NormalisationAndMasksAreStable(
        string channel,
        string raw,
        string normalized,
        string masked
    )
    {
        Assert.Equal(normalized, IdentityHasher.Normalize(channel, raw));
        Assert.Equal(masked, IdentityHasher.Mask(channel, normalized));
    }

    [Fact]
    public void ANumberThatCannotBeANumberIsRefused()
    {
        foreach (
            var raw in new[]
            {
                "12345",
                "",
                "   ",
                new string('9', 300),
                "+1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6",
            }
        )
            Assert.Equal(
                InboxCodes.RequestInvalid,
                Assert
                    .Throws<InboxException>(() =>
                        IdentityHasher.Normalize(InboxChannels.WhatsApp, raw)
                    )
                    .Code
            );
        Assert.Equal(
            "919876543210",
            IdentityHasher.Normalize(InboxChannels.WhatsApp, "00919876543210")
        );
    }

    [Fact]
    public void ScrubbingMasksNumbersAndAddressesAndCuts()
    {
        Assert.Equal("call [number xx10] now", InboxText.Scrub("call +91 98765 43210 now", 100));
        Assert.Equal("write [address]", InboxText.Scrub("write a.b@c.in", 100));
        Assert.Equal("abc", InboxText.Scrub("abcdef", 3));
        Assert.Equal("on 25 Dec", InboxText.Scrub("on 25 Dec", 100));
        Assert.Equal("STOP", InboxText.StopKeyword("stop"));
        Assert.Equal("STOP ALL", InboxText.StopKeyword(" Stop  all! "));
        Assert.Null(InboxText.StopKeyword("please do not stop"));
    }

    private sealed class ThrowingSender : IInboxChannelSender
    {
        public bool CanSend(string channel) => true;

        public Task SendAsync(
            InboxScope scope,
            string channel,
            Guid contactId,
            string text,
            CancellationToken ct
        ) => throw new HttpRequestException("provider down for +919876543210");
    }

    private sealed class CapturingLogger<T> : Microsoft.Extensions.Logging.ILogger<T>
    {
        public List<string> Lines { get; } = [];

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(Microsoft.Extensions.Logging.LogLevel logLevel) => true;

        public void Log<TState>(
            Microsoft.Extensions.Logging.LogLevel logLevel,
            Microsoft.Extensions.Logging.EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) => Lines.Add(formatter(state, exception));
    }
}
