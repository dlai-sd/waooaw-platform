// Implements: architecture/reference/components/dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md option B (one-tap confirmation from the owner digest) (WC-219 package W1)
// Constitutional basis: C-001, C-023, C-041, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.Booking;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc219W;

internal sealed class FakeSecondAct(List<string> log) : IBookingSecondAct
{
    public int Calls { get; private set; }
    public bool Refuse { get; set; }
    public bool Throws { get; set; }
    public ApprovalActor? Actor { get; private set; }
    public Guid ApprovalEvidence { get; } = Guid.NewGuid();
    public Guid ScopeEvidence { get; } = Guid.NewGuid();

    public Task<BookingOwnerActEvidence?> RecordAsync(
        ApprovalActor actor,
        ApprovedBookingTerms terms,
        Guid itemId,
        int itemVersion,
        Guid bookingRef,
        CancellationToken ct
    )
    {
        Calls++;
        Actor = actor;
        lock (log)
            log.Add("second_act");
        if (Throws)
            throw new InvalidOperationException("the engine is down");
        return Task.FromResult<BookingOwnerActEvidence?>(
            Refuse ? null : new BookingOwnerActEvidence(ApprovalEvidence, ScopeEvidence)
        );
    }
}

internal sealed class FakePaidHolds : IPaidBookingHolds
{
    public List<PaidHoldSummary> Rows { get; } = [];

    public Task<IReadOnlyList<PaidHoldSummary>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyList<PaidHoldSummary>>(Rows);
}

public sealed class Wc219WOneTapConfirmTests
{
    private static readonly ApprovalActor Owner = new(
        BookingRig.Tenant,
        BookingRig.Relationship,
        Guid.NewGuid(),
        WorkbenchAudiences.CustomerOwner,
        "TEST_PROFESSIONAL"
    );

    private sealed class Tap
    {
        public BookingRig Rig { get; }
        public FakeSecondAct Second { get; }
        public FakePaidHolds Paid { get; } = new();
        public BookingOneTapConfirm Service { get; }
        public BookingHold Hold { get; set; } = null!;

        public Tap(bool enabled = true)
        {
            Rig = new BookingRig(enabled: enabled);
            Second = new FakeSecondAct(Rig.Log);
            Service = new BookingOneTapConfirm(
                Rig.Holds,
                Paid,
                Rig.Terms,
                Rig.Payments,
                Rig.Settlement,
                Second,
                Rig.Executor,
                Rig.Options,
                Rig.Clock
            );
        }

        /// <summary>A hold with its link, then the customer's capture through the real webhook receiver: the hold is paid and still a hold.</summary>
        public async Task<BookingHold> CapturedAsync(
            long amount = BookingRig.Amount,
            string currency = BookingRig.Currency
        )
        {
            var held = await Rig.HeldWithLinkAsync();
            Rig.Payments.Statuses[held.PaymentRef!] = new PaymentStatusResult(
                ProviderPaymentStatuses.Paid,
                amount,
                currency,
                BookingRig.Start.AddMinutes(10)
            );
            await Rig.Receiver()
                .ReceiveAsync(
                    BookingRig.Event(
                        "evt-1",
                        NeutralPaymentEventParser.Paid,
                        held.PaymentRef!,
                        at: BookingRig.Start.AddMinutes(10)
                    ),
                    "valid",
                    default
                );
            Hold = (
                await Rig.Holds.GetAsync(
                    BookingRig.Tenant,
                    BookingRig.Relationship,
                    held.HoldId,
                    default
                )
            )!;
            return Hold;
        }

        public Task<BookingTapResult> TapAsync(int? version = null, Guid? item = null) =>
            Service.ConfirmAsync(
                Owner,
                new BookingTapRequest(
                    Hold.HoldId,
                    item ?? BookingRig.Item,
                    1,
                    version ?? Hold.Version
                ),
                default
            );

        public async Task<BookingHold> StoredAsync() =>
            (
                await Rig.Holds.GetAsync(
                    BookingRig.Tenant,
                    BookingRig.Relationship,
                    Hold.HoldId,
                    default
                )
            )!;
    }

    [Fact]
    public async Task APaymentCaptureLeavesTheHoldUnconfirmedAndOnlyTheOwnersTapConfirms()
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();
        await tap.Rig.Reconciler.SweepAsync(default);

        // The customer's payment is recorded and the sweep has run: nothing has confirmed the booking and no confirmation is queued.
        Assert.Equal(BookingStates.Held, paid.State);
        Assert.Equal(PaymentStatuses.Paid, paid.PaymentStatus);
        Assert.Equal(BookingStates.Held, (await tap.StoredAsync()).State);
        Assert.DoesNotContain(
            tap.Rig.Outbound.Queued,
            notice => notice.Kind == BookingNoticeKinds.Confirmation
        );
        Assert.Equal(0, tap.Second.Calls);

        var result = await tap.TapAsync();

        Assert.True(result.Confirmed, result.Code);
        Assert.Equal(BookingStates.Confirmed, result.BookingState);
        Assert.Equal(BookingStates.Confirmed, (await tap.StoredAsync()).State);
        Assert.Equal(paid.Version + 1, result.Version);
        Assert.True(result.NoticeQueued);
        Assert.Contains(
            tap.Rig.Outbound.Queued,
            notice => notice.Kind == BookingNoticeKinds.Confirmation
        );
        Assert.Equal(tap.Second.ApprovalEvidence, result.ApprovalEvidenceId);
        Assert.Equal(tap.Second.ScopeEvidence, result.ScopeEvidenceId);
    }

    [Fact]
    public async Task TheSecondActIsRecordedByTheOwnerAfterTheRecheckAndBeforeTheNormalConfirmationRuns()
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        tap.Rig.Log.Clear();
        var runsBefore = tap.Rig.Chain.Runs;

        var result = await tap.TapAsync();

        Assert.True(result.Confirmed, result.Code);
        Assert.Equal(
            ["client.status", "second_act", "preflight.passed"],
            tap.Rig.Log.Where(line => line is "client.status" or "second_act" or "preflight.passed")
                .ToList()
        );
        Assert.Equal(Owner, tap.Second.Actor);
        Assert.Equal(runsBefore + 1, tap.Rig.Chain.Runs);
        var intent = Assert.Single(
            tap.Rig.Intents.All,
            row => row.Operation == ExecutorOperations.BookingConfirm
        );
        Assert.Equal(PublicationStates.Published, intent.State);
        Assert.StartsWith("booking-confirm:", intent.IdempotencyKey);
    }

    [Theory]
    [InlineData(PaymentStatuses.LinkIssued)]
    [InlineData(PaymentStatuses.Reconciling)]
    public async Task AHoldThatIsNotAPaidHoldCannotBeTapped(string status)
    {
        var tap = new Tap();
        var held = await tap.Rig.HeldWithLinkAsync();
        if (status == PaymentStatuses.Reconciling)
            await tap.Rig.Settlement.ApplyAsync(
                new BookingHoldRef(held.TenantId, held.RelationshipId, held.HoldId),
                new PaymentObservation(ProviderPaymentStatuses.Paid, 1, BookingRig.Currency, null),
                default
            );
        tap.Hold = (
            await tap.Rig.Holds.GetAsync(held.TenantId, held.RelationshipId, held.HoldId, default)
        )!;

        var result = await tap.TapAsync();

        Assert.False(result.Confirmed);
        Assert.Equal(BookingTapCodes.NotPaid, result.Code);
        Assert.Equal(0, tap.Second.Calls);
        Assert.Equal(BookingStates.Held, (await tap.StoredAsync()).State);
    }

    [Fact]
    public async Task AStaleTapIsRefusedAsAVersionConflict()
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();

        var result = await tap.TapAsync(version: paid.Version - 1);

        Assert.Equal(BookingCodes.VersionConflict, result.Code);
        Assert.Equal(0, tap.Second.Calls);
    }

    [Theory]
    [InlineData("amount")]
    [InlineData("currency")]
    public async Task AnAmountOrCurrencyThatDiffersAtTheTapGoesToReconciliationAndConfirmsNothing(
        string field
    )
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();
        tap.Rig.Payments.Statuses[paid.PaymentRef!] = new PaymentStatusResult(
            ProviderPaymentStatuses.Paid,
            field == "amount" ? BookingRig.Amount - 1 : BookingRig.Amount,
            field == "currency" ? "XXX" : BookingRig.Currency,
            BookingRig.Start.AddMinutes(10)
        );

        var result = await tap.TapAsync();

        Assert.Equal(BookingCodes.AmountMismatch, result.Code);
        Assert.Equal(0, tap.Second.Calls);
        var stored = await tap.StoredAsync();
        Assert.Equal(BookingStates.Held, stored.State);
        Assert.Equal(PaymentStatuses.Reconciling, stored.PaymentStatus);
        Assert.Contains(
            tap.Rig.Alerts.Sent,
            alert => alert.Code == BookingAlertCodes.AmountMismatch
        );
    }

    [Fact]
    public async Task ACaptureAfterTheHoldEndedIsNotConfirmedByATapAndTheOwnerDecides()
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();
        tap.Rig.Payments.Statuses[paid.PaymentRef!] = new PaymentStatusResult(
            ProviderPaymentStatuses.Paid,
            BookingRig.Amount,
            BookingRig.Currency,
            paid.HoldExpiresAt.AddMinutes(1)
        );

        var result = await tap.TapAsync();

        Assert.Equal(BookingTapCodes.PaymentAfterExpiry, result.Code);
        Assert.Equal(0, tap.Second.Calls);
        Assert.Equal(PaymentStatuses.Reconciling, (await tap.StoredAsync()).PaymentStatus);
    }

    [Theory]
    [InlineData("unreachable")]
    [InlineData("pending")]
    public async Task AProviderThatDoesNotStillReportThePaymentCapturedIsNotConfirmed(
        string scenario
    )
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();
        if (scenario == "unreachable")
            tap.Rig.Payments.ThrowOnLookup = true;
        else
            tap.Rig.Payments.Statuses[paid.PaymentRef!] = new PaymentStatusResult(
                ProviderPaymentStatuses.Pending,
                null,
                null,
                null
            );

        var result = await tap.TapAsync();

        Assert.Equal(BookingTapCodes.PaymentNotVerified, result.Code);
        Assert.Equal(0, tap.Second.Calls);
        Assert.Equal(BookingStates.Held, (await tap.StoredAsync()).State);
    }

    [Theory]
    [InlineData("slot")]
    [InlineData("price")]
    [InlineData("contact")]
    [InlineData("service")]
    [InlineData("expiry")]
    public async Task ATermsRecordThatNoLongerMatchesTheHoldIsRefusedBeforeAnyActIsRecorded(
        string change
    )
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        var approved = tap.Rig.Terms.Terms!;
        tap.Rig.Terms.Terms = change switch
        {
            "slot" => approved with { SlotStart = approved.SlotStart.AddHours(1) },
            "price" => approved with { Price = approved.Price with { AmountMinor = 1 } },
            "contact" => approved with { ContactRef = "contact_2" },
            "service" => approved with { Service = "svc_other" },
            _ => approved with { HoldExpiresAt = approved.HoldExpiresAt.AddHours(1) },
        };

        var result = await tap.TapAsync();

        Assert.Equal(BookingTapCodes.TermsChanged, result.Code);
        Assert.Equal(0, tap.Second.Calls);
        Assert.Equal(BookingStates.Held, (await tap.StoredAsync()).State);
    }

    [Theory]
    [InlineData("none")]
    [InlineData("throws")]
    public async Task TermsThatAreNotApprovedAnymoreRefuseTheTap(string scenario)
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        tap.Rig.Terms.Terms = scenario == "none" ? null : tap.Rig.Terms.Terms;
        var service = new BookingOneTapConfirm(
            tap.Rig.Holds,
            tap.Paid,
            scenario == "throws" ? new ThrowingTerms() : tap.Rig.Terms,
            tap.Rig.Payments,
            tap.Rig.Settlement,
            tap.Second,
            tap.Rig.Executor,
            tap.Rig.Options,
            tap.Rig.Clock
        );

        var result = await service.ConfirmAsync(
            Owner,
            new BookingTapRequest(tap.Hold.HoldId, BookingRig.Item, 1, tap.Hold.Version),
            default
        );

        Assert.Equal(PublicationCodes.NotApproved, result.Code);
        Assert.Equal(0, tap.Second.Calls);
    }

    private sealed class ThrowingTerms : IApprovedBookingTermsReader
    {
        public Task<ApprovedBookingTerms?> ReadAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int itemVersion,
            CancellationToken ct
        ) => Task.FromException<ApprovedBookingTerms?>(new InvalidOperationException("down"));
    }

    [Fact]
    public async Task ASlotThatHasPassedCannotBeConfirmed()
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        tap.Rig.Clock.Advance(TimeSpan.FromDays(3));

        var result = await tap.TapAsync();

        Assert.Equal(BookingCodes.SlotUnavailable, result.Code);
        Assert.Equal(0, tap.Second.Calls);
    }

    [Theory]
    [InlineData("refused")]
    [InlineData("throws")]
    public async Task WithoutTheOwnersSecondActNothingIsConfirmed(string scenario)
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        tap.Second.Refuse = scenario == "refused";
        tap.Second.Throws = scenario == "throws";
        var runsBefore = tap.Rig.Chain.Runs;

        var result = await tap.TapAsync();

        Assert.Equal(BookingTapCodes.OwnerActRequired, result.Code);
        Assert.Equal(runsBefore, tap.Rig.Chain.Runs);
        Assert.Equal(BookingStates.Held, (await tap.StoredAsync()).State);
    }

    [Fact]
    public async Task TheNormalPreFlightStillRunsAndARefusalLeavesTheHoldAsItWas()
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        tap.Rig.Chain.KillSwitchHeld = true;

        var result = await tap.TapAsync();

        Assert.False(result.Confirmed);
        Assert.Equal(PublicationCodes.KillSwitch, result.Code);
        Assert.Equal(BookingStates.Held, (await tap.StoredAsync()).State);
        Assert.DoesNotContain(
            tap.Rig.Outbound.Queued,
            notice => notice.Kind == BookingNoticeKinds.Confirmation
        );
    }

    [Fact]
    public async Task ASecondTapAfterTheConfirmationChangesNothingAndRunsNothing()
    {
        var tap = new Tap();
        await tap.CapturedAsync();
        var first = await tap.TapAsync();
        var runs = tap.Rig.Chain.Runs;

        var again = await tap.TapAsync(version: first.Version);

        Assert.True(again.Confirmed);
        Assert.True(again.AlreadyConfirmed);
        Assert.Equal(runs, tap.Rig.Chain.Runs);
        Assert.Equal(1, tap.Second.Calls);
        Assert.Single(
            tap.Rig.Outbound.Queued,
            notice => notice.Kind == BookingNoticeKinds.Confirmation
        );
    }

    [Fact]
    public async Task AnUnknownBookingAnotherRelationshipsBookingAndADisabledExecutorAreRefused()
    {
        var tap = new Tap();
        await tap.CapturedAsync();

        var unknown = await tap.Service.ConfirmAsync(
            Owner,
            new BookingTapRequest(Guid.NewGuid(), BookingRig.Item, 1, 1),
            default
        );
        var other = await tap.Service.ConfirmAsync(
            Owner with
            {
                RelationshipId = BookingRig.OtherRelationship,
            },
            new BookingTapRequest(tap.Hold.HoldId, BookingRig.Item, 1, tap.Hold.Version),
            default
        );
        var off = new Tap(enabled: false);
        var disabled = await off.Service.ConfirmAsync(
            Owner,
            new BookingTapRequest(Guid.NewGuid(), BookingRig.Item, 1, 1),
            default
        );

        Assert.Equal(BookingTapCodes.NotFound, unknown.Code);
        Assert.Equal(BookingTapCodes.NotFound, other.Code);
        Assert.Equal(PublicationCodes.NotConfigured, disabled.Code);
        Assert.Empty(
            await off.Service.ListAwaitingAsync(BookingRig.Tenant, BookingRig.Relationship, default)
        );
        Assert.Equal(0, tap.Second.Calls);
    }

    [Theory]
    [InlineData(BookingStates.Cancelled)]
    [InlineData(BookingStates.Expired)]
    public async Task AHoldThatIsNoLongerHeldIsRefused(string state)
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();
        Assert.True(
            await tap.Rig.Holds.TrySaveAsync(paid with { State = state }, paid.Version, default)
        );
        tap.Hold = (await tap.StoredAsync());

        var result = await tap.TapAsync();

        Assert.Equal(BookingCodes.SlotUnavailable, result.Code);
        Assert.Equal(0, tap.Second.Calls);
    }

    [Fact]
    public async Task TheDigestListsOnlyWhatThePaidHoldsReaderReturnsAndOnlyWhileEnabled()
    {
        var tap = new Tap();
        var paid = await tap.CapturedAsync();
        tap.Paid.Rows.Add(
            new PaidHoldSummary(
                paid.HoldId,
                paid.Version,
                paid.ContactRef,
                paid.Service,
                paid.SlotStart,
                paid.SlotEnd,
                paid.HoldExpiresAt,
                paid.ApprovedAmountMinor,
                paid.ApprovedCurrency
            )
        );

        var listed = await tap.Service.ListAwaitingAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            default
        );

        Assert.Equal(paid.HoldId, Assert.Single(listed).BookingRef);
    }

    [Fact]
    public async Task WithTheOneTapOnTheSettlementTellsTheOwnerAMatchingCaptureWaitsAndConfirmsNothing()
    {
        var rig = new BookingRig();
        var announcing = new BookingSettlement(rig.Holds, rig.Alerts, rig.Clock, true);
        var held = await rig.HeldWithLinkAsync();
        var reference = new BookingHoldRef(held.TenantId, held.RelationshipId, held.HoldId);

        await announcing.ApplyAsync(
            reference,
            new PaymentObservation(
                ProviderPaymentStatuses.Paid,
                BookingRig.Amount,
                BookingRig.Currency,
                BookingRig.Start.AddMinutes(5)
            ),
            default
        );

        var alert = Assert.Single(rig.Alerts.Sent);
        Assert.Equal(BookingAlertCodes.PaidAwaitingConfirm, alert.Code);
        Assert.Equal(held.HoldId, alert.BookingRef);
        var stored = await rig.Holds.GetAsync(
            held.TenantId,
            held.RelationshipId,
            held.HoldId,
            default
        );
        Assert.Equal(BookingStates.Held, stored!.State);
        Assert.Equal(PaymentStatuses.Paid, stored.PaymentStatus);
    }

    [Fact]
    public async Task ASettlementWithoutTheOneTapRaisesNoNoticeForAMatchingCapture()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();

        await rig.Settlement.ApplyAsync(
            new BookingHoldRef(held.TenantId, held.RelationshipId, held.HoldId),
            new PaymentObservation(
                ProviderPaymentStatuses.Paid,
                BookingRig.Amount,
                BookingRig.Currency,
                BookingRig.Start.AddMinutes(5)
            ),
            default
        );

        Assert.Empty(rig.Alerts.Sent);
    }
}
