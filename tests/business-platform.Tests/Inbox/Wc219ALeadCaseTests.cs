// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §5.2, §10 GJ-R007, GJ-R011, GJ-R020, GJ-R024 to GJ-R026 (WC219-R001, WC219-R005, WC219-R006, WC219-R007, WC219-R016, WC219-R020)
// Constitutional basis: C-001, C-041, C-059, C-063, C-078, ADR-068, ADR-071

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Inbox;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

public sealed class Wc219ALeadCaseTests
{
    private const string Meera = "+91 98765 43210";

    // Section 7.5 of the lead contract, written out independently of the code under test.
    private static readonly string[] ContractStates = (
        "CAPTURED ACKNOWLEDGEMENT_PENDING SPAM INVALID DUPLICATE SUPPRESSED ACKNOWLEDGED ESCALATED EXPIRED "
        + "QUALIFICATION_PENDING QUALIFIED UNQUALIFIED NEEDS_INPUT HUMAN_TAKEOVER ROUTING_PENDING NURTURE_PENDING "
        + "ROUTED BOOKING_PENDING FAILED OUTCOME_UNKNOWN BOOKED HANDED_OFF NURTURING WON LOST NO_RESPONSE UNKNOWN_OUTCOME"
    ).Split(' ');

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    // ───────────────────────── WC219-R001 ─────────────────────────

    [Fact]
    public void EveryOneOf27LeadStatesHasAThreadMapping()
    {
        Assert.Equal(27, LeadStates.All.Count);
        Assert.Equal(
            ContractStates.Order(StringComparer.Ordinal),
            LeadStates.All.Order(StringComparer.Ordinal)
        );
        foreach (var state in LeadStates.All)
        {
            Assert.True(LeadThreadMap.IsMapped(state), state);
            Assert.Contains(LeadThreadMap.ThreadStateFor(state), ThreadStates.All);
        }
        Assert.Equal(
            ThreadStates.MutedByOwner,
            LeadThreadMap.ThreadStateFor(LeadStates.HumanTakeover, ownerActive: true)
        );
        Assert.Equal(
            ThreadStates.WaitingOwner,
            LeadThreadMap.ThreadStateFor(LeadStates.HumanTakeover)
        );
        Assert.Equal(ThreadStates.Open, LeadThreadMap.ThreadStateFor(LeadStates.OutcomeUnknown));
        Assert.Equal(ThreadStates.Closed, LeadThreadMap.ThreadStateFor(LeadStates.UnknownOutcome));
        Assert.Equal(ThreadStates.Closed, LeadThreadMap.ThreadStateFor(LeadStates.Duplicate));
        // A state with no mapping is a design stop, never a default.
        Assert.Throws<InvalidOperationException>(() =>
            LeadThreadMap.ThreadStateFor("EXISTING_CUSTOMER")
        );
        Assert.False(LeadThreadMap.IsMapped("EXISTING_CUSTOMER"));
        Assert.False(LeadStates.IsKnown("EXISTING_CUSTOMER"));
    }

    [Fact]
    public void TheStateListAndTheTransitionsAreTheOnesTheDmaLeadModuleHas()
    {
        var python = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/digital-marketing-agent/digital_marketing/lead_management.py"
            )
        );
        var enumBody = python[
            python.IndexOf("class LeadState(StrEnum):", StringComparison.Ordinal)..
        ];
        enumBody = enumBody[..enumBody.IndexOf("_ENDED", StringComparison.Ordinal)];
        var names = Regex
            .Matches(enumBody, @"^\s+([A-Z_]+) = ""\1""", RegexOptions.Multiline)
            .Select(m => m.Groups[1].Value)
            .ToArray();
        Assert.Equal(
            LeadStates.All.Order(StringComparer.Ordinal),
            names.Order(StringComparer.Ordinal)
        );
        foreach (var takeoverClass in LeadRules.TakeoverClasses)
            Assert.Contains($"\"{takeoverClass}\"", python, StringComparison.Ordinal);
        foreach (var commitment in LeadRules.ProhibitedCommitments)
            Assert.Contains($"\"{commitment}\"", python, StringComparison.Ordinal);
    }

    [Fact]
    public void TheTransitionTableIsSection75Exactly()
    {
        var expected = new Dictionary<string, string>
        {
            ["CAPTURED"] = "ACKNOWLEDGEMENT_PENDING SPAM INVALID DUPLICATE SUPPRESSED",
            ["ACKNOWLEDGEMENT_PENDING"] = "ACKNOWLEDGED ESCALATED EXPIRED",
            ["ACKNOWLEDGED"] = "QUALIFICATION_PENDING HUMAN_TAKEOVER SUPPRESSED",
            ["QUALIFICATION_PENDING"] = "QUALIFIED UNQUALIFIED NEEDS_INPUT HUMAN_TAKEOVER",
            ["QUALIFIED"] = "ROUTING_PENDING NURTURE_PENDING HUMAN_TAKEOVER",
            ["ROUTING_PENDING"] = "ROUTED BOOKING_PENDING FAILED OUTCOME_UNKNOWN",
            ["BOOKING_PENDING"] = "BOOKED HANDED_OFF FAILED OUTCOME_UNKNOWN",
            ["NURTURE_PENDING"] = "NURTURING SUPPRESSED EXPIRED",
            ["ROUTED"] = "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
            ["BOOKED"] = "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
            ["HANDED_OFF"] = "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
            ["NURTURING"] = "WON LOST NO_RESPONSE UNKNOWN_OUTCOME SUPPRESSED",
        };
        Assert.Equal(
            expected.Keys.Order(StringComparer.Ordinal),
            LeadStates.Transitions.Keys.Order(StringComparer.Ordinal)
        );
        foreach (var (state, targets) in expected)
            Assert.Equal(
                targets.Split(' ').Order(StringComparer.Ordinal),
                LeadStates.Transitions[state].Order(StringComparer.Ordinal)
            );
        foreach (
            var state in new[]
            {
                "ESCALATED",
                "EXPIRED",
                "FAILED",
                "HUMAN_TAKEOVER",
                "NEEDS_INPUT",
                "UNQUALIFIED",
                "OUTCOME_UNKNOWN",
            }
        )
            Assert.False(LeadStates.Transitions.ContainsKey(state), state);
        Assert.False(LeadStates.IsLegal("CAPTURED", "ACKNOWLEDGED"));
        Assert.False(LeadStates.IsLegal("QUALIFIED", "BOOKING_PENDING"));
        Assert.False(LeadStates.IsLegal("QUALIFIED", "NURTURING"));
    }

    // ───────────────────────── WC219-R006: LEAD_TRANSITION ─────────────────────────

    [Fact]
    public async Task ALegalTargetIsAppliedAndAnIllegalOneIsRefusedWithInternalStateOnly()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;

        var applied = await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.LeadTransition,
            Json(
                new
                {
                    type = "LEAD_STATE_MOVE",
                    leadId = lead.LeadId.ToString("D"),
                    fromState = "CAPTURED",
                    toState = "ACKNOWLEDGEMENT_PENDING",
                    reason = "first_reply",
                }
            ),
            "platform:inbox",
            default
        );

        Assert.Equal("ACKNOWLEDGEMENT_PENDING", applied.Applied);
        var after = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;
        Assert.Equal(2, after.Version);
        Assert.Equal(
            "acknowledgement_pending",
            (await rig.Store.GetContactAsync(InboxRig.Scope, inbound.ContactId, default))!.Stage
        );
        foreach (
            var (from, to) in new[]
            {
                ("ACKNOWLEDGEMENT_PENDING", "QUALIFIED"),
                ("ACKNOWLEDGEMENT_PENDING", "SPAM"),
            }
        )
        {
            var error = await Assert.ThrowsAsync<InboxException>(() =>
                rig.Proposals.ApplyAsync(
                    InboxRig.Scope,
                    InboxProposalService.LeadTransition,
                    Json(
                        new
                        {
                            type = "LEAD_STATE_MOVE",
                            leadId = lead.LeadId.ToString("D"),
                            fromState = from,
                            toState = to,
                            reason = "x_y",
                        }
                    ),
                    "platform:inbox",
                    default
                )
            );
            Assert.Equal(InboxCodes.IllegalTransition, error.Code);
        }
        // The route sent nothing and recorded no send.
        Assert.Empty(rig.Channel.Sent);
        Assert.Empty(
            await rig.Store.ListSendsAsync(
                InboxRig.Scope,
                inbound.ContactId,
                InboxRig.Start.AddDays(-1),
                default
            )
        );
        Assert.Equal(
            2,
            (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!.Version
        );
    }

    [Fact]
    public async Task AStaleOrForeignOrUnknownTransitionIsRefused()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var theirs = await rig.MessageAsync(Meera, scope: InboxRig.OtherScope);
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;
        var theirLead = (
            await rig.Store.GetLeadAsync(InboxRig.OtherScope, theirs.ContactId, default)
        )!;

        // fromState no longer the current state.
        var stale = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Leads.TransitionAsync(
                InboxRig.Scope,
                inbound.ContactId,
                "ACKNOWLEDGEMENT_PENDING",
                "ACKNOWLEDGED",
                default
            )
        );
        Assert.Equal(InboxCodes.IllegalTransition, stale.Code);
        // Not a state of the contract.
        var unknown = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Leads.TransitionAsync(
                InboxRig.Scope,
                inbound.ContactId,
                "EXISTING_CUSTOMER",
                null,
                default
            )
        );
        Assert.Equal(InboxCodes.RequestInvalid, unknown.Code);
        // A lead of another relationship is not found, and so is a contact with no lead.
        var foreign = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Proposals.ApplyAsync(
                InboxRig.Scope,
                InboxProposalService.LeadTransition,
                Json(
                    new
                    {
                        type = "LEAD_STATE_MOVE",
                        leadId = theirLead.LeadId.ToString("D"),
                        fromState = "CAPTURED",
                        toState = "SPAM",
                        reason = "x_y",
                    }
                ),
                "platform:inbox",
                default
            )
        );
        Assert.Equal(InboxCodes.ContactNotFound, foreign.Code);
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Leads.RequireAsync(InboxRig.Scope, Guid.NewGuid(), default)
                )
            ).Code
        );
        // A lead that is no longer the contact's current case cannot be moved.
        await rig.Threads.CloseAsync(InboxRig.Scope, inbound.ThreadId, default);
        await rig.MessageAsync(Meera, "Again");
        var old = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Proposals.ApplyAsync(
                InboxRig.Scope,
                InboxProposalService.LeadTransition,
                Json(
                    new
                    {
                        type = "LEAD_STATE_MOVE",
                        leadId = lead.LeadId.ToString("D"),
                        fromState = "CAPTURED",
                        toState = "SPAM",
                        reason = "x_y",
                    }
                ),
                "platform:inbox",
                default
            )
        );
        Assert.Equal(InboxCodes.IllegalTransition, old.Code);
    }

    [Fact]
    public async Task SuppressedNeedsARealSuppressionEntry()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var error = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Leads.TransitionAsync(
                InboxRig.Scope,
                inbound.ContactId,
                "SUPPRESSED",
                null,
                default
            )
        );
        Assert.Equal(InboxCodes.IllegalTransition, error.Code);

        await rig.MessageAsync(Meera, "STOP");

        Assert.Equal(
            "SUPPRESSED",
            (
                await rig.Leads.TransitionAsync(
                    InboxRig.Scope,
                    inbound.ContactId,
                    "SUPPRESSED",
                    null,
                    default
                )
            ).State
        );
        Assert.Equal(
            ThreadStates.Closed,
            (await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default))!.State
        );
    }

    // ───────────────────────── WC219-R016: takeover classes and prohibited commitments ─────────────────────────

    [Theory]
    [InlineData("SENSITIVE")]
    [InlineData("DISPUTED")]
    [InlineData("HIGH_VALUE")]
    [InlineData("COMPLAINT")]
    [InlineData("APPARENT_MINOR")]
    [InlineData("UNSUPPORTED_DOMAIN")]
    [InlineData("OUTSIDE_AUTHORITY")]
    public async Task ATakeoverClassForcesHumanTakeoverAndNoAutonomousReply(string takeoverClass)
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);

        var thread = await rig.Threads.HandoverAsync(
            InboxRig.Scope,
            inbound.ThreadId,
            "She is asking something sensitive",
            takeoverClass,
            default
        );

        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;
        Assert.Equal(LeadStates.HumanTakeover, lead.State);
        Assert.Equal(takeoverClass, lead.Classification);
        Assert.Equal(ThreadStates.WaitingOwner, thread.State);
        var reply = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
        );
        Assert.Equal(InboxCodes.TakeoverRequired, reply.Code);
        var back = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.HandBackAsync(InboxRig.Scope, inbound.ThreadId, default)
        );
        Assert.Equal(InboxCodes.TakeoverRequired, back.Code);
        // The contract lists no exit from HUMAN_TAKEOVER, so nothing moves it on.
        var move = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Leads.TransitionAsync(InboxRig.Scope, inbound.ContactId, "QUALIFIED", null, default)
        );
        Assert.Equal(InboxCodes.IllegalTransition, move.Code);
    }

    [Fact]
    public async Task ATakeoverClassOnACaseWithNoPathStillWaitsForTheOwner()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.WalkAsync(
            inbound.ContactId,
            "ACKNOWLEDGEMENT_PENDING",
            "ACKNOWLEDGED",
            "QUALIFICATION_PENDING",
            "QUALIFIED",
            "ROUTING_PENDING",
            "ROUTED"
        );

        var thread = await rig.Threads.HandoverAsync(
            InboxRig.Scope,
            inbound.ThreadId,
            "A complaint",
            "COMPLAINT",
            default
        );

        Assert.Equal(ThreadStates.WaitingOwner, thread.State);
        Assert.Equal(
            LeadStates.Routed,
            (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!.State
        );
        var reply = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
        );
        Assert.Equal(InboxCodes.TakeoverRequired, reply.Code);
    }

    [Fact]
    public async Task ATakeoverClassCaseCannotLeaveTheHandoverOrTheContractsSafeTargets()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.WalkAsync(
            inbound.ContactId,
            "ACKNOWLEDGEMENT_PENDING",
            "ACKNOWLEDGED",
            "QUALIFICATION_PENDING",
            "QUALIFIED",
            "ROUTING_PENDING",
            "ROUTED"
        );
        await rig.Leads.ApplyTakeoverClassAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "OUTSIDE_AUTHORITY",
            default
        );

        // A case the contract gives no way to the hand-over may still only be suppressed, never closed as won.
        var refused = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Leads.TransitionAsync(InboxRig.Scope, inbound.ContactId, "WON", null, default)
        );
        Assert.Equal(InboxCodes.TakeoverRequired, refused.Code);
        var unknownClass = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Leads.ApplyTakeoverClassAsync(InboxRig.Scope, inbound.ContactId, "ANNOYED", default)
        );
        Assert.Equal(InboxCodes.RequestInvalid, unknownClass.Code);

        var rig2 = new InboxRig();
        var second = await rig2.MessageAsync(Meera);
        var lead = await rig2.Leads.ApplyTakeoverClassAsync(
            InboxRig.Scope,
            second.ContactId,
            "COMPLAINT",
            default
        );
        Assert.Equal(LeadStates.HumanTakeover, lead.State);
        var noExit = await Assert.ThrowsAsync<InboxException>(() =>
            rig2.Leads.TransitionAsync(InboxRig.Scope, second.ContactId, "SPAM", null, default)
        );
        Assert.Equal(InboxCodes.IllegalTransition, noExit.Code);
    }

    [Fact]
    public void ThePathToTheHandoverIsTheContractsOwnPath()
    {
        Assert.Equal(
            ["ACKNOWLEDGEMENT_PENDING", "ACKNOWLEDGED", "HUMAN_TAKEOVER"],
            LeadCaseService.PathToTakeover("CAPTURED")
        );
        Assert.Equal(
            ["ACKNOWLEDGED", "HUMAN_TAKEOVER"],
            LeadCaseService.PathToTakeover("ACKNOWLEDGEMENT_PENDING")
        );
        Assert.Equal(["HUMAN_TAKEOVER"], LeadCaseService.PathToTakeover("QUALIFIED"));
        Assert.Empty(LeadCaseService.PathToTakeover("HUMAN_TAKEOVER"));
        Assert.Empty(LeadCaseService.PathToTakeover("ROUTED"));
        Assert.Empty(LeadCaseService.PathToTakeover("SPAM"));
    }

    [Theory]
    [InlineData("PRICE")]
    [InlineData("LEGAL")]
    [InlineData("CLINICAL")]
    [InlineData("INVENTORY")]
    [InlineData("ELIGIBILITY")]
    [InlineData("CREDIT")]
    [InlineData("SERVICE_GUARANTEE")]
    public async Task AProhibitedCommitmentIsNeverAccepted(string commitment)
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);

        var error = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, commitment, default)
        );

        Assert.Equal(InboxCodes.ProhibitedCommitment, error.Code);
        Assert.Empty(
            await rig.Store.ListSendsAsync(
                InboxRig.Scope,
                inbound.ContactId,
                InboxRig.Start.AddDays(-1),
                default
            )
        );
        LeadCaseService.RequireCommitmentAllowed(null);
        LeadCaseService.RequireCommitmentAllowed("GREETING");
    }

    // ───────────────────────── WC219-R020: lead state and thread state stay consistent ─────────────────────────

    private static List<string> PathTo(string target)
    {
        var previous = new Dictionary<string, string>();
        var queue = new Queue<string>([LeadStates.Captured]);
        while (queue.Count > 0)
        {
            var node = queue.Dequeue();
            if (!LeadStates.Transitions.TryGetValue(node, out var targets))
                continue;
            foreach (
                var next in targets.Where(t => !previous.ContainsKey(t) && t != LeadStates.Captured)
            )
            {
                previous[next] = node;
                queue.Enqueue(next);
            }
        }
        var path = new List<string>();
        for (var node = target; node != LeadStates.Captured; node = previous[node])
            path.Insert(0, node);
        return path;
    }

    private static bool Consistent(string leadState, string threadState)
    {
        var mapped = LeadThreadMap.ThreadStateFor(leadState);
        // An owner overlay (waiting for or holding the thread) may sit on a case the table calls OPEN; every other pair is exact.
        return threadState == mapped
            || (
                mapped == ThreadStates.Open
                && threadState is ThreadStates.WaitingOwner or ThreadStates.MutedByOwner
            )
            || (mapped == ThreadStates.WaitingOwner && threadState == ThreadStates.MutedByOwner);
    }

    [Fact]
    public async Task ALeadStateAndItsThreadStateStayConsistentAlongEveryLegalPath()
    {
        foreach (var target in LeadStates.All.Where(s => s != LeadStates.Captured))
        {
            var rig = new InboxRig();
            var inbound = await rig.MessageAsync(Meera);
            foreach (var step in PathTo(target))
            {
                if (step == LeadStates.Suppressed)
                    await rig.MessageAsync(Meera, "STOP");
                var lead = await rig.Leads.TransitionAsync(
                    InboxRig.Scope,
                    inbound.ContactId,
                    step,
                    null,
                    default
                );
                var thread = (
                    await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default)
                )!;
                Assert.True(
                    Consistent(lead.State, thread.State),
                    $"{lead.State} with thread {thread.State}"
                );
                Assert.Equal(
                    step.ToLowerInvariant(),
                    (
                        await rig.Store.GetContactAsync(InboxRig.Scope, inbound.ContactId, default)
                    )!.Stage
                );
            }
        }
    }

    [Fact]
    public async Task AnOwnerHoldingTheThreadSurvivesALeadStepAndAClosedLeadClosesIt()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default);

        await rig.Leads.TransitionAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "ACKNOWLEDGEMENT_PENDING",
            null,
            default
        );

        Assert.Equal(
            ThreadStates.MutedByOwner,
            (await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default))!.State
        );
        await rig.Leads.TransitionAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "ESCALATED",
            null,
            default
        );
        Assert.Equal(
            ThreadStates.MutedByOwner,
            (await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default))!.State
        );

        Assert.Equal(
            ThreadStates.Closed,
            LeadCaseService.ThreadStateAfter(LeadStates.Won, ThreadStates.MutedByOwner)
        );
        Assert.Equal(
            ThreadStates.Open,
            LeadCaseService.ThreadStateAfter(LeadStates.Qualified, ThreadStates.Closed)
        );
        Assert.Equal(
            ThreadStates.WaitingOwner,
            LeadCaseService.ThreadStateAfter(LeadStates.Failed, ThreadStates.Open)
        );
    }

    // ───────────────────────── WC219-R005: HANDOVER ─────────────────────────

    private static JsonElement HandoverPayload(
        Guid contactId,
        Guid threadId,
        string takeoverClass = "HIGH_VALUE",
        string? commitment = "PRICE"
    ) =>
        Json(
            new
            {
                type = "LEAD_HANDOVER",
                takeoverClass,
                commitment,
                reason = "discount_asked",
                understood = new[] { "wants_bridal_package" },
                undecided = new[] { "discount_amount" },
                quotedWords = new
                {
                    text = "Can you do it for 5000? Call 9876543210",
                    untrusted = true,
                    evidenceId = "m-1",
                },
                options = new[] { "approve_as_asked", "answer", "call", "decline" },
                contactRef = contactId.ToString("D"),
                threadRef = threadId.ToString("D"),
                channel = "whatsapp",
                evidence = new[]
                {
                    new
                    {
                        id = "m-1",
                        provenance = "SAID",
                        observedAt = "2026-12-14T09:00:00Z",
                    },
                },
                ownerException = (string?)null,
                counsel_status = "NOT_REVIEWED",
                limitations = Array.Empty<string>(),
            }
        );

    [Fact]
    public async Task AHandoverMutesTheThreadRaisesTheOwnerItemAndIsClosedWhenTheOwnerActs()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, "Can you do the package for 5000?");

        var result = await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.Handover,
            HandoverPayload(inbound.ContactId, inbound.ThreadId),
            "platform:inbox",
            default
        );

        Assert.Equal(ThreadStates.WaitingOwner, result.Applied);
        Assert.Equal([inbound.ThreadId], rig.Notifier.Opened);
        var thread = (await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default))!;
        Assert.Contains("class high_value", thread.HandoverSummary, StringComparison.Ordinal);
        Assert.Contains("asked for price", thread.HandoverSummary, StringComparison.Ordinal);
        Assert.Contains("said (untrusted)", thread.HandoverSummary, StringComparison.Ordinal);
        Assert.DoesNotContain("9876543210", thread.HandoverSummary, StringComparison.Ordinal);
        var refused = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
        );
        // The class forces the hand-over, so the answer is takeover_required; the thread is not open either way.
        Assert.Equal(InboxCodes.TakeoverRequired, refused.Code);
        // A repeat of the same hand-over raises no second item.
        await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.Handover,
            HandoverPayload(inbound.ContactId, inbound.ThreadId),
            "platform:inbox",
            default
        );
        Assert.Single(rig.Notifier.Opened);

        await rig.Threads.TakeOverAsync(InboxRig.Scope, inbound.ThreadId, default);

        Assert.Equal([inbound.ThreadId], rig.Notifier.Closed);
    }

    [Fact]
    public async Task APlainHandoverWithoutAClassMutesTheThreadBeforeTheNextReplyIsAccepted()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.WalkAsync(
            inbound.ContactId,
            "ACKNOWLEDGEMENT_PENDING",
            "ACKNOWLEDGED",
            "QUALIFICATION_PENDING",
            "QUALIFIED"
        );

        var thread = await rig.Threads.HandoverAsync(
            InboxRig.Scope,
            inbound.ThreadId,
            "She wants a discount",
            null,
            default
        );

        Assert.Equal(ThreadStates.WaitingOwner, thread.State);
        Assert.Equal(
            LeadStates.HumanTakeover,
            (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!.State
        );
        var refused = await Assert.ThrowsAsync<InboxException>(() =>
            rig.Threads.AcceptAgentReplyAsync(InboxRig.Scope, inbound.ThreadId, null, default)
        );
        Assert.Equal(InboxCodes.ThreadMuted, refused.Code);
        Assert.Equal(
            InboxCodes.RequestInvalid,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Threads.HandoverAsync(InboxRig.Scope, inbound.ThreadId, " ", null, default)
                )
            ).Code
        );
    }

    [Fact]
    public async Task AHandoverWhereTheContractAllowsNoTakeoverStillMutesTheThread()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        await rig.WalkAsync(
            inbound.ContactId,
            "ACKNOWLEDGEMENT_PENDING",
            "ACKNOWLEDGED",
            "QUALIFICATION_PENDING",
            "QUALIFIED",
            "ROUTING_PENDING",
            "ROUTED"
        );

        var thread = await rig.Threads.HandoverAsync(
            InboxRig.Scope,
            inbound.ThreadId,
            "She asks to change the time",
            null,
            default
        );

        Assert.Equal(ThreadStates.WaitingOwner, thread.State);
        Assert.Equal(
            LeadStates.Routed,
            (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!.State
        );
    }

    [Fact]
    public async Task AnUnknownOrDisabledOrMalformedProposalIsRefusedWithItsOwnCode()
    {
        var rig = new InboxRig();
        var off = new InboxRig(enabled: false);
        var inbound = await rig.MessageAsync(Meera);
        var payload = HandoverPayload(inbound.ContactId, inbound.ThreadId);

        Assert.Equal(
            InboxCodes.ProposalKindUnknown,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Proposals.ApplyAsync(InboxRig.Scope, "SEND_MESSAGE", payload, "p", default)
                )
            ).Code
        );
        Assert.Equal(
            InboxCodes.KindNotEnabled,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    off.Proposals.ApplyAsync(
                        InboxRig.Scope,
                        InboxProposalService.Handover,
                        payload,
                        "p",
                        default
                    )
                )
            ).Code
        );
        foreach (
            var bad in new[]
            {
                Json("text"),
                Json(new { type = "LEAD_STATE_MOVE" }),
                Json(new { type = "LEAD_HANDOVER", takeoverClass = "HIGH_VALUE" }),
                Json(
                    new
                    {
                        type = "LEAD_HANDOVER",
                        takeoverClass = "HIGH_VALUE",
                        threadRef = "not-a-guid",
                    }
                ),
                Json(
                    new
                    {
                        type = "LEAD_CONTACT_FACT",
                        contactRef = inbound.ContactId.ToString("D"),
                        key = "service",
                        value = "x",
                        provenance = "SAID",
                        evidence = Array.Empty<string>(),
                    }
                ),
            }
        )
            Assert.Equal(
                InboxCodes.RequestInvalid,
                (
                    await Assert.ThrowsAsync<InboxException>(() =>
                        rig.Proposals.ApplyAsync(
                            InboxRig.Scope,
                            InboxProposalService.Handover,
                            bad,
                            "p",
                            default
                        )
                    )
                ).Code
            );
        Assert.Equal(
            InboxCodes.RequestInvalid,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Proposals.ApplyAsync(
                        InboxRig.Scope,
                        InboxProposalService.ContactFact,
                        payload,
                        "p",
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(
            InboxCodes.RequestInvalid,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Proposals.ApplyAsync(
                        InboxRig.Scope,
                        InboxProposalService.ContactFact,
                        Json(new { type = "LEAD_CONTACT_FACT" }),
                        "p",
                        default
                    )
                )
            ).Code
        );
    }

    // ───────────────────────── WC219-R007: CONTACT_FACT ─────────────────────────

    [Fact]
    public async Task AContactFactIsWrittenByThePlatformWithProvenanceAndTheOwnerCanCorrectOrHideIt()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        JsonElement Fact(string key, string value) =>
            Json(
                new
                {
                    type = "LEAD_CONTACT_FACT",
                    contactRef = inbound.ContactId.ToString("D"),
                    key,
                    value,
                    provenance = "SAID",
                    evidence = new[]
                    {
                        new
                        {
                            id = "m-7",
                            provenance = "SAID",
                            observedAt = "2026-12-14T09:00:00Z",
                        },
                    },
                }
            );

        var result = await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.ContactFact,
            Fact("service", "bridal makeup"),
            "platform:inbox",
            default
        );
        await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.ContactFact,
            Fact("language", "hi-IN"),
            "platform:inbox",
            default
        );
        await rig.Proposals.ApplyAsync(
            InboxRig.Scope,
            InboxProposalService.ContactFact,
            Fact("event_date", "2026-12-25"),
            "platform:inbox",
            default
        );

        Assert.Equal("written", result.Applied);
        var card = await rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default);
        var service = Assert.Single(card.Fields, f => f.Key == "service");
        Assert.Equal(("bridal makeup", "SAID"), (service.Value, service.Provenance));
        Assert.Equal("hi-IN", card.Language);
        // A date is a date, not a number to mask.
        Assert.Equal("2026-12-25", Assert.Single(card.Fields, f => f.Key == "event_date").Value);
        var stored = (
            await rig.Store.ListCurrentFieldsAsync(InboxRig.Scope, inbound.ContactId, default)
        ).First(f => f.Key == "service");
        Assert.Equal("m-7", stored.EvidenceRef);
        Assert.Equal("platform:inbox", stored.WrittenBy);

        rig.Clock.Advance(TimeSpan.FromMinutes(1));
        await rig.Contacts.CorrectAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "service",
            "party makeup",
            "owner:1",
            default
        );
        var corrected = Assert.Single(
            (await rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default)).Fields,
            f => f.Key == "service"
        );
        Assert.Equal(("party makeup", "OWNER"), (corrected.Value, corrected.Provenance));

        rig.Clock.Advance(TimeSpan.FromMinutes(1));
        await rig.Contacts.SetHiddenAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "service",
            true,
            "owner:1",
            default
        );
        Assert.DoesNotContain(
            (await rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default)).Fields,
            f => f.Key == "service"
        );
        // Hiding keeps the history: the field is still stored, hidden.
        Assert.True(
            (await rig.Store.ListCurrentFieldsAsync(InboxRig.Scope, inbound.ContactId, default))
                .First(f => f.Key == "service")
                .Hidden
        );
        rig.Clock.Advance(TimeSpan.FromMinutes(1));
        await rig.Contacts.SetHiddenAsync(
            InboxRig.Scope,
            inbound.ContactId,
            "service",
            false,
            "owner:1",
            default
        );
        Assert.Contains(
            (await rig.Contacts.GetCardAsync(InboxRig.Scope, inbound.ContactId, default)).Fields,
            f => f.Key == "service"
        );
    }

    [Fact]
    public async Task AContactFactOutsideTheClosedListOrWithoutEvidenceIsRefused()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var id = inbound.ContactId;
        foreach (
            var act in new Func<Task>[]
            {
                () =>
                    rig.Contacts.WriteFactAsync(
                        InboxRig.Scope,
                        id,
                        "password",
                        "x",
                        Provenances.Said,
                        "m",
                        "p",
                        default
                    ),
                () =>
                    rig.Contacts.WriteFactAsync(
                        InboxRig.Scope,
                        id,
                        "service",
                        "x",
                        Provenances.Inferred,
                        "m",
                        "p",
                        default
                    ),
                () =>
                    rig.Contacts.WriteFactAsync(
                        InboxRig.Scope,
                        id,
                        "service",
                        " ",
                        Provenances.Said,
                        "m",
                        "p",
                        default
                    ),
                () =>
                    rig.Contacts.WriteFactAsync(
                        InboxRig.Scope,
                        id,
                        "service",
                        new string('x', 81),
                        Provenances.Said,
                        "m",
                        "p",
                        default
                    ),
                () =>
                    rig.Contacts.WriteFactAsync(
                        InboxRig.Scope,
                        id,
                        "service",
                        "x",
                        Provenances.Said,
                        " ",
                        "p",
                        default
                    ),
                () =>
                    rig.Contacts.CorrectAsync(
                        InboxRig.Scope,
                        id,
                        "password",
                        "x",
                        "owner:1",
                        default
                    ),
                () =>
                    rig.Contacts.CorrectAsync(
                        InboxRig.Scope,
                        id,
                        "service",
                        "",
                        "owner:1",
                        default
                    ),
                () =>
                    rig.Contacts.SetHiddenAsync(
                        InboxRig.Scope,
                        id,
                        "place",
                        true,
                        "owner:1",
                        default
                    ),
            }
        )
            Assert.Equal(
                InboxCodes.RequestInvalid,
                (await Assert.ThrowsAsync<InboxException>(act)).Code
            );
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Contacts.WriteFactAsync(
                        InboxRig.OtherScope,
                        id,
                        "service",
                        "x",
                        Provenances.Said,
                        "m",
                        "p",
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public void NoOtherRouteWritesAContactField()
    {
        var root = Path.Combine(RepositoryPaths.Root(), "src", "business-platform");
        var writers = Directory
            .EnumerateFiles(root, "*.cs", SearchOption.AllDirectories)
            .Where(path =>
                !path.Contains(
                    $"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}",
                    StringComparison.Ordinal
                )
            )
            .Where(path =>
                !path.Contains(
                    $"{Path.DirectorySeparatorChar}bin{Path.DirectorySeparatorChar}",
                    StringComparison.Ordinal
                )
            )
            .Where(path =>
                File.ReadAllText(path).Contains("AppendFieldAsync(", StringComparison.Ordinal)
            )
            .Select(path => Path.GetFileName(path)!)
            .Order(StringComparer.Ordinal)
            .ToArray();

        // The store interface and its two implementations declare it; ContactAggregate is the only caller.
        Assert.Equal(
            [
                "ContactAggregate.cs",
                "IInboxStore.cs",
                "InMemoryInboxStore.cs",
                "PostgresInboxStore.cs",
            ],
            writers
        );
    }
}
