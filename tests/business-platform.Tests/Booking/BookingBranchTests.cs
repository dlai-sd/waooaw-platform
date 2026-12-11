// Implements: architecture/reference/components/dma-executors-pack.md §6.3, §6.5, §6.11 (branch coverage for WC217-R046 to WC217-R060)
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

internal sealed class PassPreflight : IExecutorPreflight
{
    public Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(PreflightResult.Pass);
}

internal sealed class ClearanceStub(Func<ExecutorRequest, ExecutorClearance?> clearance)
    : IClearingPreflight
{
    public async Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
        (await RunWithClearanceAsync(request, ct)).Result;

    public Task<PreflightOutcome> RunWithClearanceAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) => Task.FromResult(new PreflightOutcome(PreflightResult.Pass, clearance(request)));
}

internal sealed class ThrowingTerms : IApprovedBookingTermsReader
{
    public Task<ApprovedBookingTerms?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) => throw new InvalidOperationException("the approval store is down");
}

internal sealed class ThrowingOutbound : IBookingOutboundQueue
{
    public Task<bool> QueueAsync(BookingNotice notice, CancellationToken ct) =>
        throw new InvalidOperationException("the queue is down");
}

internal sealed class ThrowingReadiness : IPaymentAccountReadiness
{
    public Task<string> GetStateAsync(
        Guid tenantId,
        Guid relationshipId,
        string payeeAccountRef,
        string operation,
        CancellationToken ct
    ) => throw new InvalidOperationException("the connection store is down");
}

internal sealed class ThrowingVerifier : IPaymentWebhookVerifier
{
    public bool Verify(byte[] rawBody, string? signature) =>
        throw new InvalidOperationException("the signing material is unreadable");
}

/// <summary>Reads through to a real store but refuses every versioned save, as a competing writer would.</summary>
internal sealed class FlakyHoldStore(IBookingHoldStore inner) : IBookingHoldStore
{
    public bool SaveFails { get; set; } = true;

    public Task<HoldInsertResult> TryHoldAsync(BookingHold hold, CancellationToken ct) =>
        inner.TryHoldAsync(hold, ct);

    public Task<BookingHold?> GetAsync(Guid t, Guid r, Guid id, CancellationToken ct) =>
        inner.GetAsync(t, r, id, ct);

    public Task<bool> IsSlotFreeAsync(Guid t, Guid r, DateTimeOffset slot, CancellationToken ct) =>
        inner.IsSlotFreeAsync(t, r, slot, ct);

    public Task<bool> TrySaveAsync(
        BookingHold updated,
        int expectedVersion,
        CancellationToken ct
    ) => SaveFails ? Task.FromResult(false) : inner.TrySaveAsync(updated, expectedVersion, ct);

    public Task<BookingHoldRef?> FindByPaymentRefAsync(string paymentRef, CancellationToken ct) =>
        inner.FindByPaymentRefAsync(paymentRef, ct);

    public Task<IReadOnlyList<BookingHoldRef>> ListOpenPaymentsAsync(CancellationToken ct) =>
        inner.ListOpenPaymentsAsync(ct);

    public Task<IReadOnlyList<BookingHoldRef>> ListExpiredUnpaidAsync(
        DateTimeOffset asOf,
        CancellationToken ct
    ) => inner.ListExpiredUnpaidAsync(asOf, ct);
}

internal sealed class ThrowingIntents : IPublicationIntentStore
{
    public Task<(PublicationIntent Intent, bool Created)> BeginAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        string idempotencyKey,
        string requestDigest,
        CancellationToken ct
    ) => throw new NotSupportedException();

    public Task SaveAsync(PublicationIntent intent, CancellationToken ct) =>
        throw new NotSupportedException();

    public Task<PublicationIntent?> FindAsync(
        Guid tenantId,
        string idempotencyKey,
        CancellationToken ct
    ) => throw new NotSupportedException();

    public Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
        string family,
        CancellationToken ct
    ) => throw new InvalidOperationException("the intent store is down");
}

public sealed class BookingBranchTests
{
    private static BookingExecutor Build(
        BookingRig rig,
        IExecutorPreflight? preflight = null,
        IBookingHoldStore? holds = null,
        IApprovedBookingTermsReader? terms = null,
        IBookingOutboundQueue? outbound = null
    ) =>
        new(
            preflight ?? rig.Chain,
            rig.Intents,
            holds ?? rig.Holds,
            rig.Payments,
            terms ?? rig.Terms,
            outbound ?? rig.Outbound,
            rig.Alerts,
            rig.Options,
            rig.Clock
        );

    private static async Task<Guid> HeldAsync(BookingRig rig)
    {
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        Assert.True(held.Succeeded, held.Code);
        return held.BookingRef!.Value;
    }

    private static async Task<BookingHold> ReadAsync(BookingRig rig, Guid booking) =>
        (await rig.Holds.GetAsync(BookingRig.Tenant, BookingRig.Relationship, booking, default))!;

    private static async Task<PublicationIntent> SeedLinkIntentAsync(
        BookingRig rig,
        string? stepRef,
        string operation = ExecutorOperations.PaymentLinkCreate,
        string key = "seed"
    )
    {
        var (intent, _) = await rig.Intents.BeginAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            SandboxFamilies.Payment,
            operation,
            key,
            "digest",
            default
        );
        var saved = intent with { State = PublicationStates.Reconciling, StepRef = stepRef };
        await rig.Intents.SaveAsync(saved, default);
        return saved;
    }

    private static async Task<string> IntentStateAsync(BookingRig rig, string key) =>
        (await rig.Intents.FindAsync(BookingRig.Tenant, key, default))!.State;

    [Theory]
    [InlineData("contactRef")]
    [InlineData("service")]
    [InlineData("amountMinor")]
    [InlineData("currency")]
    [InlineData("slotEnd")]
    [InlineData("expiryPast")]
    [InlineData("expiryAfterSlot")]
    public async Task HoldWithAnIncompleteOrImpossibleRenderingIsInvalid(string field)
    {
        var rig = new BookingRig();

        var result = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(change: body =>
            {
                switch (field)
                {
                    case "slotEnd":
                        body["slotEnd"] = body["slotStart"];
                        break;
                    case "expiryPast":
                        body["holdExpiresAt"] = BookingRig.Start.AddMinutes(-5).ToString("O");
                        break;
                    case "expiryAfterSlot":
                        body["holdExpiresAt"] = BookingRig.Start.AddDays(3).ToString("O");
                        break;
                    default:
                        body[field] = null;
                        break;
                }
            }),
            default
        );

        Assert.Equal(PublicationCodes.InvalidRequest, result.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task ARequestWithNoRenderingIsInvalidBeforeThePreflight()
    {
        var rig = new BookingRig();

        var result = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest() with
            {
                Rendering = default,
            },
            default
        );

        Assert.Equal(PublicationCodes.InvalidRequest, result.Code);
        Assert.Equal(0, rig.Chain.Runs);
    }

    [Fact]
    public async Task AnApprovalStoreThatCannotAnswerIsNotApproved()
    {
        var rig = new BookingRig();
        var executor = Build(rig, terms: new ThrowingTerms());

        var result = await executor.HoldBookingAsync(rig.HoldRequest(), default);

        Assert.Equal(PublicationCodes.NotApproved, result.Code);
    }

    [Fact]
    public async Task ASlotLostAtInsertIsRecordedAndReplayedWithoutANewIntent()
    {
        var rig = new BookingRig();
        var plain = Build(rig, new PassPreflight());
        Assert.True((await plain.HoldBookingAsync(rig.HoldRequest(key: "a"), default)).Succeeded);
        var request = rig.HoldRequest(key: "b");

        var first = await plain.HoldBookingAsync(request, default);
        var again = await plain.HoldBookingAsync(request, default);

        Assert.Equal(PublicationStates.Failed, first.Receipt.State);
        Assert.Equal(BookingCodes.SlotUnavailable, first.Code);
        Assert.Equal(BookingCodes.SlotUnavailable, again.Code);
        Assert.Equal(2, rig.Intents.All.Count);
    }

    [Fact]
    public async Task TheSameKeyWithAnotherDigestIsAConflictWhenThePreflightLetsItThrough()
    {
        var rig = new BookingRig();
        var plain = Build(rig, new PassPreflight());
        var request = rig.HoldRequest();
        Assert.True((await plain.HoldBookingAsync(request, default)).Succeeded);

        var hold = await plain.HoldBookingAsync(
            request with
            {
                CanonicalRequestDigest = "other",
            },
            default
        );

        Assert.Equal(PublicationCodes.IdempotencyConflict, hold.Code);
    }

    [Fact]
    public async Task AReconcilingLinkIsReplayedAsReconcilingAndNotCreatedAgain()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        rig.Payments.TimeoutAfterCreating = true;
        var request = rig.LinkRequest(booking);

        var first = await rig.Executor.CreatePaymentLinkAsync(request, default);
        var again = await rig.Executor.CreatePaymentLinkAsync(request, default);

        Assert.Equal(PublicationStates.Reconciling, first.Receipt.State);
        Assert.Equal(PublicationStates.Reconciling, again.Receipt.State);
        Assert.Equal(1, rig.Payments.CreateCalls);
    }

    [Fact]
    public async Task AConfirmationNeedsABookingAVersionAndAKnownHold()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);

        var noVersion = await rig.Executor.ConfirmBookingAsync(
            rig.Request(
                ExecutorOperations.BookingConfirm,
                new { bookingRef = booking.ToString("D") }
            ),
            default
        );
        var unknown = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(Guid.NewGuid(), 1),
            default
        );

        Assert.Equal(PublicationCodes.InvalidRequest, noVersion.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, unknown.Code);
    }

    [Fact]
    public async Task AConfirmationIsRefusedWithoutApprovedTermsOrWithTermsOfAnotherCustomer()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        rig.Terms.Terms = BookingRig.DefaultTerms() with { ContactRef = "contact_9" };
        var other = await rig.Executor.ConfirmBookingAsync(rig.ConfirmRequest(booking, 1), default);
        rig.Terms.Terms = null;

        var none = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(booking, 1, "second"),
            default
        );

        Assert.Equal(PublicationCodes.DigestMismatch, other.Code);
        Assert.Equal(PublicationCodes.NotApproved, none.Code);
    }

    [Fact]
    public async Task AStaleConfirmationReusedUnderTheSameKeyIsAnIdempotencyConflict()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var plain = Build(rig, new PassPreflight());
        var stale = await plain.ConfirmBookingAsync(rig.ConfirmRequest(booking, 99, "c"), default);

        var reused = await plain.ConfirmBookingAsync(rig.ConfirmRequest(booking, 1, "c"), default);

        Assert.Equal(BookingCodes.VersionConflict, stale.Code);
        Assert.Equal(PublicationCodes.IdempotencyConflict, reused.Code);
    }

    [Fact]
    public async Task AConfirmedBookingConfirmedAgainStaysConfirmedAndReplaysItsReceipt()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var request = rig.ConfirmRequest(booking, 1);
        var first = await rig.Executor.ConfirmBookingAsync(request, default);

        var second = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(booking, 7, "another"),
            default
        );
        var replay = await rig.Executor.ConfirmBookingAsync(request, default);

        Assert.Equal(BookingStates.Confirmed, first.BookingState);
        Assert.True(second.Succeeded, second.Code);
        Assert.Equal(BookingStates.Confirmed, second.BookingState);
        Assert.Equal(BookingStates.Confirmed, replay.BookingState);
        Assert.Single(rig.Outbound.Queued);
    }

    [Fact]
    public async Task ACancelledOrLapsedHoldCannotBeConfirmed()
    {
        var cancelledRig = new BookingRig();
        var cancelled = await HeldAsync(cancelledRig);
        await cancelledRig.Executor.CancelBookingAsync(
            cancelledRig.CancelRequest(cancelled),
            default
        );
        var lapsedRig = new BookingRig();
        var lapsed = await HeldAsync(lapsedRig);
        lapsedRig.Clock.Advance(TimeSpan.FromHours(2));

        var afterCancel = await cancelledRig.Executor.ConfirmBookingAsync(
            cancelledRig.ConfirmRequest(cancelled, 2),
            default
        );
        var afterExpiry = await lapsedRig.Executor.ConfirmBookingAsync(
            lapsedRig.ConfirmRequest(lapsed, 1),
            default
        );

        Assert.Equal(BookingCodes.SlotUnavailable, afterCancel.Code);
        Assert.Equal(BookingCodes.SlotUnavailable, afterExpiry.Code);
    }

    [Fact]
    public async Task ACompetingWriterTurnsAConfirmationAndACancellationIntoAVersionConflict()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var flaky = Build(rig, holds: new FlakyHoldStore(rig.Holds));

        var confirm = await flaky.ConfirmBookingAsync(rig.ConfirmRequest(booking, 1), default);
        var cancel = await flaky.CancelBookingAsync(rig.CancelRequest(booking), default);

        Assert.Equal(BookingCodes.VersionConflict, confirm.Code);
        Assert.Equal(BookingCodes.VersionConflict, cancel.Code);
        Assert.Equal(BookingStates.Held, (await ReadAsync(rig, booking)).State);
    }

    [Fact]
    public async Task AQueueThatCannotAcceptTheNoticeDoesNotUndoTheConfirmation()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var executor = Build(rig, outbound: new ThrowingOutbound());

        var confirmed = await executor.ConfirmBookingAsync(rig.ConfirmRequest(booking, 1), default);

        Assert.True(confirmed.Succeeded, confirmed.Code);
        Assert.False(confirmed.NoticeQueued);
    }

    [Fact]
    public async Task ACancellationNeedsAKnownBookingAndAKeyThatIsNotReusedForAnotherRequest()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var plain = Build(rig, new PassPreflight());
        var request = rig.CancelRequest(booking);

        var noBooking = await rig.Executor.CancelBookingAsync(
            rig.Request(ExecutorOperations.BookingCancel, new { reason = "x" }),
            default
        );
        var unknown = await rig.Executor.CancelBookingAsync(
            rig.CancelRequest(Guid.NewGuid()),
            default
        );
        Assert.True((await plain.CancelBookingAsync(request, default)).Succeeded);
        var reused = await plain.CancelBookingAsync(
            request with
            {
                CanonicalRequestDigest = "other",
            },
            default
        );

        Assert.Equal(PublicationCodes.InvalidRequest, noBooking.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, unknown.Code);
        Assert.Equal(PublicationCodes.IdempotencyConflict, reused.Code);
    }

    [Fact]
    public async Task CancellingTwiceSucceedsAndCancellingAnExpiredHoldIsInvalid()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        await rig.Executor.CancelBookingAsync(rig.CancelRequest(booking), default);
        var twice = await rig.Executor.CancelBookingAsync(
            rig.CancelRequest(booking, "again"),
            default
        );
        var expiredRig = new BookingRig();
        var expired = await HeldAsync(expiredRig);
        expiredRig.Clock.Advance(TimeSpan.FromHours(2));
        await expiredRig.Reconciler.SweepAsync(default);

        var late = await expiredRig.Executor.CancelBookingAsync(
            expiredRig.CancelRequest(expired),
            default
        );

        Assert.True(twice.Succeeded, twice.Code);
        Assert.Equal(BookingStates.Cancelled, twice.BookingState);
        Assert.Equal(PublicationCodes.InvalidRequest, late.Code);
        Assert.Equal(PublicationStates.Failed, late.Receipt.State);
    }

    [Fact]
    public async Task CancellingABookingWithACapturedPaymentAlertsTheOwnerAndReversesNothing()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        await rig.Receiver()
            .ReceiveAsync(
                BookingRig.Event("evt-1", NeutralPaymentEventParser.Paid, "pay_1"),
                "valid",
                default
            );

        var cancelled = await rig.Executor.CancelBookingAsync(
            rig.CancelRequest(held.HoldId),
            default
        );

        Assert.True(cancelled.Succeeded, cancelled.Code);
        Assert.Contains(
            rig.Alerts.Sent,
            alert => alert.Code == BookingAlertCodes.CancelledWithCapturedPayment
        );
        Assert.Equal(PaymentStatuses.Paid, (await ReadAsync(rig, held.HoldId)).PaymentStatus);
    }

    [Fact]
    public async Task ALinkRequestNeedsItsFieldsAKnownHoldAndApprovedTerms()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);

        var noAmount = await rig.Executor.CreatePaymentLinkAsync(
            rig.Request(
                ExecutorOperations.PaymentLinkCreate,
                new { bookingRef = booking.ToString("D") },
                payee: BookingRig.Payee
            ),
            default
        );
        var unknown = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(Guid.NewGuid()),
            default
        );
        rig.Terms.Terms = BookingRig.DefaultTerms() with { ContactRef = "contact_9" };
        var other = await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);
        var second = rig.LinkRequest(booking, "second");
        rig.Terms.Terms = null;
        var none = await rig.Executor.CreatePaymentLinkAsync(second, default);

        Assert.Equal(PublicationCodes.InvalidRequest, noAmount.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, unknown.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, other.Code);
        Assert.Equal(PublicationCodes.NotApproved, none.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task ALinkForAnotherApprovedPriceThanTheHeldOneIsAnAmountMismatch()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        rig.Terms.Terms = BookingRig.DefaultTerms() with
        {
            Price = new ApprovedPrice("price_long", BookingRig.Amount * 2, BookingRig.Currency),
        };

        var result = await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        Assert.Equal(BookingCodes.AmountMismatch, result.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task AReusedLinkKeyIsAConflictAndASecondLinkForOneHoldIsRefused()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var plain = Build(rig, new PassPreflight());
        var request = rig.LinkRequest(booking, "L");
        var first = await plain.CreatePaymentLinkAsync(request, default);

        var reused = await plain.CreatePaymentLinkAsync(
            request with
            {
                CanonicalRequestDigest = "other",
            },
            default
        );
        var second = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(booking, "M"),
            default
        );

        Assert.True(first.Succeeded, first.Code);
        Assert.Null(rig.Payments.Requests[0].DecisionRef);
        Assert.Equal(PublicationCodes.IdempotencyConflict, reused.Code);
        Assert.Equal(BookingCodes.PaymentAlreadyIssued, second.Code);
        Assert.Equal(1, rig.Payments.CreateCalls);
    }

    [Fact]
    public async Task ALinkForAHoldThatHasEndedIsSlotUnavailable()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        rig.Clock.Advance(TimeSpan.FromHours(2));

        var result = await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        Assert.Equal(BookingCodes.SlotUnavailable, result.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Theory]
    [InlineData(BookingCodes.AmountMismatch, BookingCodes.AmountMismatch)]
    [InlineData(BookingCodes.PaymentAccountNotReady, BookingCodes.PaymentAccountNotReady)]
    [InlineData("anything_else", PublicationCodes.ProviderUnavailable)]
    public async Task ARejectedLinkFailsWithTheProvidersKnownCodeOrProviderUnavailable(
        string rejected,
        string expected
    )
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        rig.Payments.RejectWith = rejected;

        var result = await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        Assert.Equal(PublicationStates.Failed, result.Receipt.State);
        Assert.Equal(expected, result.Code);
    }

    [Fact]
    public async Task ALinkCreatedForTheWrongAmountIsNotAttachedAndAlertsTheOwner()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        rig.Payments.CreatedAmountOverride = 1;

        var result = await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        Assert.Equal(PublicationStates.Reconciling, result.Receipt.State);
        Assert.Equal(BookingCodes.AmountMismatch, result.Code);
        Assert.Null((await ReadAsync(rig, booking)).PaymentRef);
        Assert.Contains(
            rig.Alerts.Sent,
            alert => alert.Code == BookingAlertCodes.LinkAmountMismatch
        );
    }

    [Fact]
    public async Task ALinkThatCannotBeRecordedOnTheHoldIsLeftForReconciliation()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var flaky = Build(rig, holds: new FlakyHoldStore(rig.Holds));

        var result = await flaky.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        Assert.Equal(PublicationStates.Reconciling, result.Receipt.State);
        Assert.Equal(1, rig.Payments.CreateCalls);
    }

    [Fact]
    public async Task ARequestFoundInFlightIsReconciledNeverCreatedBlind()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var request = rig.LinkRequest(booking);
        var (intent, _) = await rig.Intents.BeginAsync(
            request.TenantId,
            request.RelationshipId,
            SandboxFamilies.Payment,
            request.Operation,
            request.IdempotencyKey,
            request.CanonicalRequestDigest,
            default
        );
        await rig.Intents.SaveAsync(intent with { State = PublicationStates.Dispatching }, default);

        var result = await rig.Executor.CreatePaymentLinkAsync(request, default);

        Assert.Equal(PublicationStates.Reconciling, result.Receipt.State);
        Assert.Equal(0, rig.Payments.CreateCalls);
    }

    [Fact]
    public async Task AChainThatMintsAClearanceMustMintTheOneForThisOperation()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var decision = Guid.NewGuid();
        var missing = Build(rig, new ClearanceStub(_ => null));
        var wrong = Build(
            rig,
            new ClearanceStub(_ => new ExecutorClearance(decision, "gbp.post.create"))
        );
        var right = Build(
            rig,
            new ClearanceStub(request => new ExecutorClearance(decision, request.Operation))
        );

        var none = await missing.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);
        var other = await wrong.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);
        var ok = await right.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        Assert.Equal(PublicationCodes.NotApproved, none.Code);
        Assert.Equal(PublicationCodes.NotApproved, other.Code);
        Assert.True(ok.Succeeded, ok.Code);
        Assert.Equal(decision, Assert.Single(rig.Payments.Requests).DecisionRef);
    }

    [Fact]
    public async Task EveryAdmittedOperationRunsThroughTheDispatcher()
    {
        var rig = new BookingRig();

        var held = await rig.Executor.ExecuteAsync(rig.HoldRequest(), default);
        var booking = held.BookingRef!.Value;
        var link = await rig.Executor.ExecuteAsync(rig.LinkRequest(booking), default);
        var confirmed = await rig.Executor.ExecuteAsync(rig.ConfirmRequest(booking, 2), default);
        var cancelled = await rig.Executor.ExecuteAsync(rig.CancelRequest(booking), default);

        Assert.Equal(BookingStates.Held, held.BookingState);
        Assert.Equal(PaymentStatuses.LinkIssued, link.PaymentStatus);
        Assert.Equal(BookingStates.Confirmed, confirmed.BookingState);
        Assert.Equal(BookingStates.Cancelled, cancelled.BookingState);
    }

    [Fact]
    public async Task APaymentStatusIsReadOnlyForAnEnabledExecutorAndABookingWithAPayment()
    {
        var rig = new BookingRig();
        var off = new BookingRig(enabled: false);
        var booking = await HeldAsync(rig);
        var unpaid = await rig.Executor.GetPaymentStatusAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            booking,
            default
        );
        await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);

        var status = await rig.Executor.GetPaymentStatusAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            booking,
            default
        );
        var disabled = await off.Executor.GetPaymentStatusAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            booking,
            default
        );

        Assert.Null(unpaid);
        Assert.Equal(ProviderPaymentStatuses.Pending, status!.Status);
        Assert.Null(disabled);
    }

    [Fact]
    public async Task TheFamilyPreflightMapsEveryConnectionStateAndRefusesAnUnreadableOne()
    {
        var rig = new BookingRig();
        var request = rig.HoldRequest();
        var off = new PaymentFamilyPreflight(
            rig.Guard,
            rig.Readiness,
            rig.Payments,
            rig.Holds,
            rig.Options with
            {
                Enabled = false,
            }
        );
        var broken = new PaymentFamilyPreflight(
            rig.Guard,
            new ThrowingReadiness(),
            rig.Payments,
            rig.Holds,
            rig.Options
        );

        rig.Readiness.State = PaymentAccountStates.NeedsRepair;
        var repair = await rig.Family.CheckConnectionAsync(request, default);
        rig.Readiness.State = PaymentAccountStates.ScopeMissing;
        var scope = await rig.Family.CheckConnectionAsync(request, default);
        rig.Readiness.State = PaymentAccountStates.NeedsConnection;
        var connect = await rig.Family.CheckConnectionAsync(request, default);
        rig.Readiness.State = PaymentAccountStates.Ready;

        Assert.Equal(PublicationCodes.NeedsRepair, repair.Code);
        Assert.Equal(PublicationCodes.ScopeMissing, scope.Code);
        Assert.Equal(PublicationCodes.NeedsConnection, connect.Code);
        Assert.Equal(
            PublicationCodes.NotConfigured,
            (await off.CheckConnectionAsync(request, default)).Code
        );
        Assert.Equal(
            PublicationCodes.NeedsConnection,
            (await broken.CheckConnectionAsync(request, default)).Code
        );
        Assert.True((await rig.Family.CheckConnectionAsync(request, default)).Passed);
    }

    [Fact]
    public async Task TheFamilyPreflightRefusesAWrongTargetKindAnEmptyTargetAndAnUnreadableRendering()
    {
        var rig = new BookingRig();
        var request = rig.HoldRequest();

        var kind = await rig.Family.CheckTargetAsync(
            request with
            {
                TargetKind = "ACCOUNT",
            },
            default
        );
        var empty = await rig.Family.CheckTargetAsync(request with { TargetRef = " " }, default);
        var rendering = await rig.Family.CheckTargetAsync(
            request with
            {
                Rendering = default,
            },
            default
        );

        Assert.Equal(PublicationCodes.ScopeTargetChanged, kind.Code);
        Assert.Equal(PublicationCodes.ScopeTargetChanged, empty.Code);
        Assert.Equal(PublicationCodes.InvalidRequest, rendering.Code);
    }

    [Fact]
    public async Task TheReceiverRefusesWhenOffOrWhenTheVerifierCannotAnswerAndIgnoresWhatItDoesNotUnderstand()
    {
        var rig = new BookingRig();
        await rig.HeldWithLinkAsync();
        var off = new PaymentWebhookReceiver(
            new AcceptingVerifier(),
            new NeutralPaymentEventParser(),
            rig.Holds,
            rig.Intents,
            rig.Settlement,
            rig.Options with
            {
                Enabled = false,
            },
            rig.Clock
        );
        var broken = rig.Receiver(new ThrowingVerifier());
        var body = BookingRig.Event("evt-1", NeutralPaymentEventParser.Paid, "pay_1");

        var disabled = await off.ReceiveAsync(body, "valid", default);
        var unreadable = await broken.ReceiveAsync(body, "valid", default);
        var garbage = await rig.Receiver().ReceiveAsync("not json"u8.ToArray(), "valid", default);
        var array = await rig.Receiver().ReceiveAsync("[]"u8.ToArray(), "valid", default);
        var unknownType = await rig.Receiver()
            .ReceiveAsync(BookingRig.Event("evt-2", "refund.processed", "pay_1"), "valid", default);

        Assert.Equal(PublicationCodes.NotConfigured, disabled.Code);
        Assert.Equal(BookingCodes.AuthorityDenied, unreadable.Code);
        Assert.Equal(WebhookStatuses.Invalid, garbage.Status);
        Assert.Equal(WebhookStatuses.Invalid, array.Status);
        Assert.Equal(WebhookStatuses.Ignored, unknownType.Status);
    }

    [Fact]
    public async Task TheSweepSkipsIntentsThatAreNotLinkCreatesAndFailsOnesWhoseHoldIsGone()
    {
        var rig = new BookingRig();
        await SeedLinkIntentAsync(
            rig,
            Guid.NewGuid().ToString("D"),
            ExecutorOperations.BookingHold,
            "not-a-link"
        );
        await SeedLinkIntentAsync(rig, "not-a-guid", key: "bad-ref");
        await SeedLinkIntentAsync(rig, Guid.NewGuid().ToString("D"), key: "no-hold");

        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PublicationStates.Reconciling, await IntentStateAsync(rig, "not-a-link"));
        Assert.Equal(PublicationStates.Reconciling, await IntentStateAsync(rig, "bad-ref"));
        Assert.Equal(PublicationStates.Failed, await IntentStateAsync(rig, "no-hold"));
    }

    [Fact]
    public async Task AProviderLinkOfAnotherAmountIsNotAttachedAndAProviderThatIsDownIsRetried()
    {
        var rig = new BookingRig();
        var booking = await HeldAsync(rig);
        var intent = await SeedLinkIntentAsync(rig, booking.ToString("D"));
        rig.Payments.Orders[intent.IntentId.ToString("N")] = new PaymentLinkResult(
            "pay_9",
            "link_9",
            BookingRig.Start.AddHours(1),
            1,
            BookingRig.Currency
        );

        await rig.Reconciler.SweepAsync(default);
        rig.Payments.ThrowOnLookup = true;
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PublicationStates.Reconciling, await IntentStateAsync(rig, "seed"));
        Assert.Contains(
            rig.Alerts.Sent,
            alert => alert.Code == BookingAlertCodes.LinkAmountMismatch
        );
        Assert.Null((await ReadAsync(rig, booking)).PaymentRef);
    }

    [Fact]
    public async Task AnOpenPaymentThatCannotBeFetchedStaysOpenForTheNextPass()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        rig.Payments.ThrowOnLookup = true;

        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PaymentStatuses.LinkIssued, (await ReadAsync(rig, held.HoldId)).PaymentStatus);
    }

    [Fact]
    public async Task TheSettlementIgnoresUnknownHoldsAndGivesUpAfterRepeatedVersionConflicts()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        var flaky = new FlakyHoldStore(rig.Holds);
        var settlement = new BookingSettlement(flaky, rig.Alerts, rig.Clock);
        var reference = new BookingHoldRef(BookingRig.Tenant, BookingRig.Relationship, held.HoldId);
        var paid = new PaymentObservation(
            ProviderPaymentStatuses.Paid,
            BookingRig.Amount,
            BookingRig.Currency,
            BookingRig.Start.AddMinutes(5)
        );

        var unknown = await settlement.ApplyAsync(
            new BookingHoldRef(BookingRig.Tenant, BookingRig.Relationship, Guid.NewGuid()),
            paid,
            default
        );
        var unchanged = await settlement.ApplyAsync(reference, paid, default);
        rig.Clock.Advance(TimeSpan.FromHours(2));
        var notReleased = await settlement.ReleaseIfExpiredAsync(reference, default);
        var pending = await settlement.ApplyAsync(
            reference,
            new PaymentObservation(ProviderPaymentStatuses.Pending, null, null, null),
            default
        );

        Assert.Null(unknown);
        Assert.Equal(PaymentStatuses.LinkIssued, unchanged!.PaymentStatus);
        Assert.False(notReleased);
        Assert.Equal(PaymentStatuses.LinkIssued, pending!.PaymentStatus);
        Assert.False(
            await rig.Settlement.ReleaseIfExpiredAsync(
                new BookingHoldRef(BookingRig.Tenant, BookingRig.Relationship, Guid.NewGuid()),
                default
            )
        );
    }

    [Fact]
    public async Task TheSweepWorkerIsIdleWhileOffAndRunsAndSurvivesFailuresWhileOn()
    {
        var rig = new BookingRig();
        await rig.HeldWithLinkAsync();
        var fast = rig.Options with { SweepInterval = TimeSpan.FromMilliseconds(10) };
        var off = new BookingSweepWorker(
            rig.Reconciler,
            rig.Options with
            {
                Enabled = false,
            },
            new CollectingLogger<BookingSweepWorker>()
        );
        var on = new BookingSweepWorker(
            new BookingReconciler(
                rig.Intents,
                rig.Holds,
                rig.Payments,
                rig.Settlement,
                rig.Outbound,
                rig.Alerts,
                fast,
                rig.Clock
            ),
            fast,
            new CollectingLogger<BookingSweepWorker>()
        );
        var failingLog = new CollectingLogger<BookingSweepWorker>();
        var failing = new BookingSweepWorker(
            new BookingReconciler(
                new ThrowingIntents(),
                rig.Holds,
                rig.Payments,
                rig.Settlement,
                rig.Outbound,
                rig.Alerts,
                fast,
                rig.Clock
            ),
            fast,
            failingLog
        );

        await off.StartAsync(default);
        await off.StopAsync(default);
        await on.StartAsync(default);
        await failing.StartAsync(default);
        await Task.Delay(300);
        await on.StopAsync(default);
        await failing.StopAsync(default);

        Assert.Contains("client.status", rig.Log);
        Assert.Contains(failingLog.Messages, message => message.Contains("sweep failed"));
    }

    [Fact]
    public async Task TheInMemoryStoreAnswersLikeTheDatabaseForRepeatsWrongScopesAndStaleVersions()
    {
        var store = new InMemoryBookingHoldStore();
        var hold = new BookingHold(
            Guid.NewGuid(),
            BookingRig.Tenant,
            BookingRig.Relationship,
            "contact_1",
            null,
            "svc",
            BookingRig.Start.AddDays(2),
            BookingRig.Start.AddDays(2).AddHours(1),
            BookingStates.Held,
            BookingRig.Start.AddHours(1),
            "pay_1",
            PaymentStatuses.LinkIssued,
            BookingRig.Amount,
            BookingRig.Currency,
            1,
            BookingRig.Start,
            BookingRig.Start
        );
        await store.TryHoldAsync(hold, default);

        var repeat = await store.TryHoldAsync(hold, default);

        Assert.False(repeat.Created);
        Assert.False(repeat.SlotTaken);
        Assert.Null(
            await store.GetAsync(
                BookingRig.OtherTenant,
                BookingRig.Relationship,
                hold.HoldId,
                default
            )
        );
        Assert.False(
            await store.TrySaveAsync(hold with { TenantId = BookingRig.OtherTenant }, 1, default)
        );
        Assert.False(await store.TrySaveAsync(hold, 5, default));
        Assert.Null(await store.FindByPaymentRefAsync("nope", default));
        Assert.Equal(hold.HoldId, (await store.FindByPaymentRefAsync("pay_1", default))!.HoldId);
        Assert.Single(await store.ListOpenPaymentsAsync(default));
        Assert.Single(await store.ListExpiredUnpaidAsync(BookingRig.Start.AddHours(2), default));
        Assert.Empty(await store.ListExpiredUnpaidAsync(BookingRig.Start, default));
    }

    [Fact]
    public async Task TheUnconfiguredPortsFailClosed()
    {
        var client = new UnconfiguredPaymentProviderClient();

        await Assert.ThrowsAsync<PaymentProviderNotConfiguredException>(() =>
            client.CreatePaymentLinkAsync(
                new PaymentLinkRequest(
                    Guid.NewGuid(),
                    Guid.NewGuid(),
                    "i",
                    1,
                    "XTS",
                    "p",
                    BookingRig.Start
                ),
                default
            )
        );
        await Assert.ThrowsAsync<PaymentProviderNotConfiguredException>(() =>
            client.FindPaymentLinkByIntentAsync(Guid.NewGuid(), Guid.NewGuid(), "i", default)
        );
        await Assert.ThrowsAsync<PaymentProviderNotConfiguredException>(() =>
            client.GetPaymentStatusAsync(Guid.NewGuid(), Guid.NewGuid(), "p", default)
        );
        Assert.Null(
            await new UnconfiguredApprovedBookingTermsReader().ReadAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                1,
                default
            )
        );
        Assert.Equal(
            PaymentAccountStates.NeedsConnection,
            await new UnconfiguredPaymentAccountReadiness().GetStateAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "p",
                "o",
                default
            )
        );
        Assert.False(
            await new UnconfiguredBookingOutboundQueue().QueueAsync(
                new BookingNotice(
                    Guid.NewGuid(),
                    Guid.NewGuid(),
                    BookingNoticeKinds.PaymentLink,
                    "c",
                    Guid.NewGuid(),
                    null,
                    null
                ),
                default
            )
        );
        await new UnconfiguredBookingOwnerAlerts().AlertAsync(
            new BookingAlert(Guid.NewGuid(), Guid.NewGuid(), "code", Guid.NewGuid()),
            default
        );
    }

    [Fact]
    public void RenderingsOfTheWrongShapeAreRejectedAndTheSmallHelpersAnswerAsDocumented()
    {
        Assert.Null(BookingRendering.TryParse(JsonSerializer.SerializeToElement(new[] { 1 })));
        Assert.Null(
            BookingRendering.TryParse(
                JsonSerializer.SerializeToElement(new { slotStart = "not a date" })
            )
        );
        Assert.Null(
            BookingRendering.TryParse(
                JsonSerializer.SerializeToElement(new { bookingRef = "not a guid" })
            )
        );
        Assert.Null(
            BookingRendering.TryParse(
                JsonSerializer.SerializeToElement(new { amountMinor = "ten" })
            )
        );
        Assert.True(BookingStates.IsLive(BookingStates.OutcomeUnknown));
        Assert.False(BookingStates.IsLive(BookingStates.Expired));
        Assert.Equal(0, PaymentStatuses.Rank("UNKNOWN"));
        Assert.False(BookingOperations.Contains(null));
        Assert.False(BookingExecutorResult.Refused("x").Succeeded);
        var odd = new Microsoft.Extensions.Configuration.ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { [BookingOptions.SweepSecondsKey] = "5" }
            )
            .Build();
        Assert.Equal(TimeSpan.FromSeconds(5), BookingOptions.From(odd, null).SweepInterval);
        Assert.Equal(
            TimeSpan.FromSeconds(60),
            BookingOptions
                .From(new Microsoft.Extensions.Configuration.ConfigurationBuilder().Build(), null)
                .SweepInterval
        );
    }
}
