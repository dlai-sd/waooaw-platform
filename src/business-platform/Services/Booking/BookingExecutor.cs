// Implements: architecture/reference/components/dma-executors-pack.md §6.3, §6.5, §6.6, §6.7, §6.11 (WC217-R046 to WC217-R049, WC217-R052, WC217-R057, WC217-R059)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The booking and payment executor (E4). Every operation is one pass: the closed operation is checked, the shared pre-flight runs (the
/// approved version, the Constitutional Engine decision, policy, connection, the sandbox guard, the kill switch and the emergency stop),
/// the approved terms are compared field by field, the intent is recorded once, and only then is the Contact Book written or the provider
/// called. The executor never sends the customer a message: the confirmation and the link are queued to E5 or E2. It has no refund member
/// and never reverses a payment. A confirmation is only ever the result of <c>booking.confirm</c> through this pass; a captured payment
/// is recorded by the settlement and waits for the owner's confirmation.
/// </summary>
public sealed class BookingExecutor(
    IExecutorPreflight preflight,
    IPublicationIntentStore intents,
    IBookingHoldStore holds,
    IPaymentProviderClient payments,
    IApprovedBookingTermsReader terms,
    IBookingOutboundQueue outbound,
    IBookingOwnerAlerts alerts,
    BookingOptions options,
    TimeProvider clock,
    ILogger<BookingExecutor>? logger = null
) : IBookingPaymentConnection
{
    private const int Attempts = 5;

    public Task<BookingExecutorResult> ExecuteAsync(
        ExecutorRequest request,
        CancellationToken ct
    ) =>
        request.Operation switch
        {
            ExecutorOperations.BookingHold => HoldBookingAsync(request, ct),
            ExecutorOperations.BookingConfirm => ConfirmBookingAsync(request, ct),
            ExecutorOperations.BookingCancel => CancelBookingAsync(request, ct),
            ExecutorOperations.PaymentLinkCreate => CreatePaymentLinkAsync(request, ct),
            _ => Task.FromResult(
                BookingExecutorResult.Refused(PublicationCodes.OperationNotAdmitted)
            ),
        };

    public async Task<BookingExecutorResult> HoldBookingAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var (rendering, _, refusal) = await AdmitAsync(request, ExecutorOperations.BookingHold, ct);
        if (rendering is null)
            return refusal!;
        if (
            rendering.ContactRef is null
            || rendering.Service is null
            || rendering.SlotStart is not { } slotStart
            || rendering.SlotEnd is not { } slotEnd
            || rendering.HoldExpiresAt is not { } expiresAt
            || rendering.AmountMinor is not { } amount
            || rendering.Currency is null
            || slotEnd <= slotStart
            || expiresAt <= clock.GetUtcNow()
            || expiresAt > slotStart
        )
            return Refuse(PublicationCodes.InvalidRequest);

        var (approved, termsCode) = await LoadTermsAsync(request, ct);
        if (approved is null)
            return Refuse(termsCode!);
        if (!InOwnerPriceList(approved, rendering))
            return Refuse(BookingCodes.OfferTerms);
        if (
            !SamePrice(approved.Price, rendering)
            || rendering.ContactRef != approved.ContactRef
            || rendering.LeadCaseRef != approved.LeadCaseRef
            || rendering.Service != approved.Service
            || slotStart != approved.SlotStart
            || slotEnd != approved.SlotEnd
            || expiresAt != approved.HoldExpiresAt
            || rendering.PayeeAccountRef != approved.PayeeAccountRef
            || request.TargetRef != approved.PayeeAccountRef
        )
            return Refuse(PublicationCodes.DigestMismatch);

        var (intent, _, conflict) = await BeginAsync(request, ct);
        if (intent is null)
            return conflict!;
        if (await ReplayAsync(intent, request, intent.IntentId, ct) is { } replay)
            return replay;

        var now = clock.GetUtcNow();
        var inserted = await holds.TryHoldAsync(
            new BookingHold(
                intent.IntentId,
                request.TenantId,
                request.RelationshipId,
                rendering.ContactRef,
                rendering.LeadCaseRef,
                rendering.Service,
                slotStart,
                slotEnd,
                BookingStates.Held,
                expiresAt,
                null,
                null,
                amount,
                rendering.Currency,
                1,
                now,
                now
            ),
            ct
        );
        if (inserted.SlotTaken || inserted.Hold is null)
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.SlotUnavailable,
                null,
                ct
            );
        return await FinishAsync(intent, PublicationStates.Published, null, inserted.Hold, ct);
    }

    public async Task<BookingExecutorResult> ConfirmBookingAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var (rendering, _, refusal) = await AdmitAsync(
            request,
            ExecutorOperations.BookingConfirm,
            ct
        );
        if (rendering is null)
            return refusal!;
        if (rendering.BookingRef is not { } bookingRef || rendering.Version is not { } version)
            return Refuse(PublicationCodes.InvalidRequest);
        var hold = await holds.GetAsync(request.TenantId, request.RelationshipId, bookingRef, ct);
        if (hold is null)
            return Refuse(PublicationCodes.InvalidRequest);

        var (approved, termsCode) = await LoadTermsAsync(request, ct);
        if (approved is null)
            return Refuse(termsCode!);
        if (
            hold.ContactRef != approved.ContactRef
            || hold.Service != approved.Service
            || hold.SlotStart != approved.SlotStart
            || request.TargetRef != approved.PayeeAccountRef
        )
            return Refuse(PublicationCodes.DigestMismatch);

        var (intent, _, conflict) = await BeginAsync(request, ct);
        if (intent is null)
            return conflict!;
        if (await ReplayAsync(intent, request, bookingRef, ct) is { } replay)
            return replay;

        if (hold.State == BookingStates.Confirmed)
            return await FinishAsync(intent, PublicationStates.Published, null, hold, ct);
        if (hold.Version != version)
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.VersionConflict,
                hold,
                ct
            );
        var now = clock.GetUtcNow();
        var lapsed =
            hold.HoldExpiresAt <= now
            && hold.PaymentStatus is not (PaymentStatuses.Paid or PaymentStatuses.Reconciling);
        if (hold.State != BookingStates.Held || lapsed)
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.SlotUnavailable,
                hold,
                ct
            );
        var confirmed = hold with { State = BookingStates.Confirmed, UpdatedAt = now };
        if (!await holds.TrySaveAsync(confirmed, hold.Version, ct))
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.VersionConflict,
                hold,
                ct
            );
        var queued = await QueueAsync(
            new BookingNotice(
                hold.TenantId,
                hold.RelationshipId,
                BookingNoticeKinds.Confirmation,
                hold.ContactRef,
                hold.HoldId,
                null,
                null,
                request.ArtifactDigest
            ),
            ct
        );
        return await FinishAsync(
            intent,
            PublicationStates.Published,
            null,
            confirmed with
            {
                Version = hold.Version + 1,
            },
            ct,
            queued: queued
        );
    }

    public async Task<BookingExecutorResult> CancelBookingAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var (rendering, _, refusal) = await AdmitAsync(
            request,
            ExecutorOperations.BookingCancel,
            ct
        );
        if (rendering is null)
            return refusal!;
        if (rendering.BookingRef is not { } bookingRef)
            return Refuse(PublicationCodes.InvalidRequest);
        var hold = await holds.GetAsync(request.TenantId, request.RelationshipId, bookingRef, ct);
        if (hold is null)
            return Refuse(PublicationCodes.InvalidRequest);

        var (intent, _, conflict) = await BeginAsync(request, ct);
        if (intent is null)
            return conflict!;
        if (await ReplayAsync(intent, request, bookingRef, ct) is { } replay)
            return replay;

        if (hold.State == BookingStates.Cancelled)
            return await FinishAsync(intent, PublicationStates.Published, null, hold, ct);
        if (
            hold.State
            is not (BookingStates.Held or BookingStates.Confirmed or BookingStates.Requested)
        )
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                PublicationCodes.InvalidRequest,
                hold,
                ct
            );
        var cancelled = hold with
        {
            State = BookingStates.Cancelled,
            UpdatedAt = clock.GetUtcNow(),
        };
        if (!await holds.TrySaveAsync(cancelled, hold.Version, ct))
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.VersionConflict,
                hold,
                ct
            );
        // A captured payment is never reversed here: the owner is told, and refunds from her own gateway.
        if (hold.PaymentStatus == PaymentStatuses.Paid)
            await AlertAsync(hold, BookingAlertCodes.CancelledWithCapturedPayment, ct);
        return await FinishAsync(
            intent,
            PublicationStates.Published,
            null,
            cancelled with
            {
                Version = hold.Version + 1,
            },
            ct
        );
    }

    public async Task<BookingExecutorResult> CreatePaymentLinkAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var (rendering, clearance, refusal) = await AdmitAsync(
            request,
            ExecutorOperations.PaymentLinkCreate,
            ct
        );
        if (rendering is null)
            return refusal!;
        if (
            rendering.BookingRef is not { } bookingRef
            || rendering.AmountMinor is not { } amount
            || rendering.Currency is null
        )
            return Refuse(PublicationCodes.InvalidRequest);
        var hold = await holds.GetAsync(request.TenantId, request.RelationshipId, bookingRef, ct);
        if (hold is null)
            return Refuse(PublicationCodes.InvalidRequest);

        var (approved, termsCode) = await LoadTermsAsync(request, ct);
        if (approved is null)
            return Refuse(termsCode!);
        if (!InOwnerPriceList(approved, rendering))
            return Refuse(BookingCodes.OfferTerms);
        if (
            !SamePrice(approved.Price, rendering)
            || rendering.PayeeAccountRef != approved.PayeeAccountRef
            || request.TargetRef != approved.PayeeAccountRef
            || hold.ContactRef != approved.ContactRef
            || hold.Service != approved.Service
            || hold.SlotStart != approved.SlotStart
        )
            return Refuse(PublicationCodes.DigestMismatch);
        if (hold.ApprovedAmountMinor != amount || hold.ApprovedCurrency != rendering.Currency)
            return Refuse(BookingCodes.AmountMismatch);

        var (intent, created, conflict) = await BeginAsync(request, ct);
        if (intent is null)
            return conflict!;
        if (await ReplayAsync(intent, request, bookingRef, ct) is { } replay)
            return replay;
        // A request that was in flight when the host stopped may already have created the link: look it up, never create a second.
        if (!created && intent.State == PublicationStates.Dispatching)
            return await FinishAsync(
                intent,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                hold,
                ct
            );
        if (hold.PaymentRef is not null)
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.PaymentAlreadyIssued,
                hold,
                ct
            );
        var now = clock.GetUtcNow();
        if (hold.State != BookingStates.Held || hold.HoldExpiresAt <= now)
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                BookingCodes.SlotUnavailable,
                hold,
                ct
            );

        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Dispatching,
                StepRef = hold.HoldId.ToString("D"),
                UpdatedAt = now,
            },
            ct
        );
        intent = intent with { StepRef = hold.HoldId.ToString("D") };

        PaymentLinkResult link;
        try
        {
            using var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
            var remaining = request.Deadline - now;
            if (remaining > TimeSpan.Zero)
                deadline.CancelAfter(remaining);
            link = await payments.CreatePaymentLinkAsync(
                new PaymentLinkRequest(
                    request.TenantId,
                    request.RelationshipId,
                    intent.IntentId.ToString("N"),
                    amount,
                    rendering.Currency,
                    request.TargetRef,
                    hold.HoldExpiresAt,
                    clearance?.DecisionRef
                ),
                deadline.Token
            );
        }
        catch (PaymentProviderRejectedException rejected)
        {
            var code = rejected.Code
                is BookingCodes.AmountMismatch
                    or BookingCodes.PaymentAccountNotReady
                ? rejected.Code
                : PublicationCodes.ProviderUnavailable;
            return await FinishAsync(intent, PublicationStates.Failed, code, hold, ct);
        }
        catch (Exception exception)
            when (!(exception is OperationCanceledException && ct.IsCancellationRequested))
        {
            // A timeout or any failure that does not prove "nothing was created" enters RECONCILING.
            return await FinishAsync(
                intent,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                hold,
                ct
            );
        }

        if (link.AmountMinor != amount || link.Currency != rendering.Currency)
        {
            await AlertAsync(hold, BookingAlertCodes.LinkAmountMismatch, ct);
            return await FinishAsync(
                intent,
                PublicationStates.Reconciling,
                BookingCodes.AmountMismatch,
                hold,
                ct
            );
        }
        var attached = await AttachPaymentAsync(hold, link.PaymentRef, ct);
        if (attached is null)
            return await FinishAsync(
                intent,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                hold,
                ct
            );
        var queued = await QueueAsync(
            new BookingNotice(
                attached.TenantId,
                attached.RelationshipId,
                BookingNoticeKinds.PaymentLink,
                attached.ContactRef,
                attached.HoldId,
                link.LinkRef,
                link.ExpiresAt,
                request.ArtifactDigest
            ),
            ct
        );
        return await FinishAsync(
            intent,
            PublicationStates.Published,
            null,
            attached,
            ct,
            link.LinkRef,
            link.ExpiresAt,
            queued
        );
    }

    public async Task<PaymentStatusResult?> GetPaymentStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid bookingRef,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return null;
        var hold = await holds.GetAsync(tenantId, relationshipId, bookingRef, ct);
        return hold?.PaymentRef is null
            ? null
            : await payments.GetPaymentStatusAsync(tenantId, relationshipId, hold.PaymentRef, ct);
    }

    private static BookingExecutorResult Refuse(string code) => BookingExecutorResult.Refused(code);

    private async Task<(
        BookingRendering? Rendering,
        ExecutorClearance? Clearance,
        BookingExecutorResult? Refusal
    )> AdmitAsync(ExecutorRequest request, string operation, CancellationToken ct)
    {
        if (
            request.Operation != operation
            || !ExecutorOperations.IsAdmitted(request.Operation)
            || !BookingOperations.Contains(request.Operation)
            || request.Family != SandboxFamilies.Payment
        )
            return (null, null, Refuse(PublicationCodes.OperationNotAdmitted));
        if (!options.Enabled)
            return (null, null, Refuse(PublicationCodes.NotConfigured));
        if (
            PaymentGatewayModeCheck.Evaluate(
                options.Environment,
                options.GatewayMode,
                payments.Mode
            )
            is not null
        )
            return (null, null, Refuse(BookingCodes.PaymentAccountNotReady));
        var rendering = BookingRendering.TryParse(request.Rendering);
        if (rendering is null)
            return (null, null, Refuse(PublicationCodes.InvalidRequest));
        // The same request again is answered from its stored receipt; it changes nothing, so it needs no new pre-flight.
        if (await EarlyReplayAsync(request, rendering, ct) is { } replayed)
            return (null, null, replayed);
        PreflightResult verdict;
        ExecutorClearance? clearance = null;
        try
        {
            if (preflight is IClearingPreflight clearing)
            {
                var outcome = await clearing.RunWithClearanceAsync(request, ct);
                verdict = outcome.Result;
                clearance = outcome.Clearance;
            }
            else
                verdict = await preflight.RunAsync(request, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // A pre-flight that cannot answer (an unreadable kill switch, for one) refuses.
            return (null, null, Refuse(PublicationCodes.KillSwitchUnknown));
        }
        if (!verdict.Passed)
            return (null, null, Refuse(verdict.Code ?? PublicationCodes.NotApproved));
        // A chain that mints a clearance must have minted the one for this operation; a plain pass already means the engine allowed it.
        if (
            preflight is IClearingPreflight
            && (clearance is null || clearance.Operation != request.Operation)
        )
            return (null, null, Refuse(PublicationCodes.NotApproved));
        return (rendering, clearance, null);
    }

    private async Task<BookingExecutorResult?> EarlyReplayAsync(
        ExecutorRequest request,
        BookingRendering rendering,
        CancellationToken ct
    )
    {
        var existing = await intents.FindAsync(request.TenantId, request.IdempotencyKey, ct);
        if (
            existing is null
            || existing.Operation != request.Operation
            || existing.RequestDigest != request.CanonicalRequestDigest
        )
            return null;
        var holdId =
            request.Operation == ExecutorOperations.BookingHold
                ? existing.IntentId
                : rendering.BookingRef ?? Guid.Empty;
        return await ReplayAsync(existing, request, holdId, ct);
    }

    private async Task<(ApprovedBookingTerms? Terms, string? Code)> LoadTermsAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        ApprovedBookingTerms? approved;
        try
        {
            approved = await terms.ReadAsync(
                request.TenantId,
                request.RelationshipId,
                request.ItemId,
                request.ItemVersion,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return (null, PublicationCodes.NotApproved);
        }
        if (approved is null)
            return (null, PublicationCodes.NotApproved);
        return string.Equals(
            approved.ArtifactDigest,
            request.ArtifactDigest,
            StringComparison.Ordinal
        )
            ? (approved, null)
            : (null, PublicationCodes.DigestMismatch);
    }

    private static bool InOwnerPriceList(
        ApprovedBookingTerms approved,
        BookingRendering rendering
    ) => approved.OwnerPriceList.Any(price => SamePrice(price, rendering));

    private static bool SamePrice(ApprovedPrice price, BookingRendering rendering) =>
        price.PriceRef == rendering.PriceRef
        && price.AmountMinor == rendering.AmountMinor
        && price.Currency == rendering.Currency;

    private async Task<(
        PublicationIntent? Intent,
        bool Created,
        BookingExecutorResult? Refusal
    )> BeginAsync(ExecutorRequest request, CancellationToken ct)
    {
        try
        {
            var (intent, created) = await intents.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                SandboxFamilies.Payment,
                request.Operation,
                request.IdempotencyKey,
                request.CanonicalRequestDigest,
                ct
            );
            return (intent, created, null);
        }
        catch (IdempotencyConflictException)
        {
            return (null, false, Refuse(PublicationCodes.IdempotencyConflict));
        }
    }

    /// <summary>The same request again returns what the first one did, and calls nothing.</summary>
    private async Task<BookingExecutorResult?> ReplayAsync(
        PublicationIntent intent,
        ExecutorRequest request,
        Guid holdId,
        CancellationToken ct
    )
    {
        switch (intent.State)
        {
            case PublicationStates.Published:
                var hold = await holds.GetAsync(
                    request.TenantId,
                    request.RelationshipId,
                    holdId,
                    ct
                );
                return Build(PublicationStates.Published, null, hold, null, null, false);
            case PublicationStates.Failed
            or PublicationStates.Blocked
            or PublicationStates.Stopped
            or PublicationStates.OutcomeUnknown:
                return Build(intent.State, intent.Code, null, null, null, false);
            case PublicationStates.Reconciling:
                return Build(intent.State, intent.Code, null, null, null, false);
            default:
                return null;
        }
    }

    private async Task<BookingHold?> AttachPaymentAsync(
        BookingHold hold,
        string paymentRef,
        CancellationToken ct
    )
    {
        var current = hold;
        for (var attempt = 0; attempt < Attempts; attempt++)
        {
            var updated = current with
            {
                PaymentRef = paymentRef,
                PaymentStatus = PaymentStatuses.LinkIssued,
                UpdatedAt = clock.GetUtcNow(),
            };
            if (await holds.TrySaveAsync(updated, current.Version, ct))
                return updated with { Version = current.Version + 1 };
            var reloaded = await holds.GetAsync(
                hold.TenantId,
                hold.RelationshipId,
                hold.HoldId,
                ct
            );
            if (reloaded is null)
                return null;
            if (reloaded.PaymentRef == paymentRef)
                return reloaded;
            current = reloaded;
        }
        return null;
    }

    private async Task<bool> QueueAsync(BookingNotice notice, CancellationToken ct)
    {
        try
        {
            return await outbound.QueueAsync(notice, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return false;
        }
    }

    private Task AlertAsync(BookingHold hold, string code, CancellationToken ct) =>
        alerts.AlertAsync(
            new BookingAlert(hold.TenantId, hold.RelationshipId, code, hold.HoldId),
            ct
        );

    private async Task<BookingExecutorResult> FinishAsync(
        PublicationIntent intent,
        string state,
        string? code,
        BookingHold? hold,
        CancellationToken ct,
        string? linkRef = null,
        DateTimeOffset? expiresAt = null,
        bool queued = false
    )
    {
        var result = Build(state, code, hold, linkRef, expiresAt, queued);
        await intents.SaveAsync(
            intent with
            {
                State = state,
                Code = code,
                ProviderCorrelation = hold?.PaymentRef,
                PublicationRef = hold?.HoldId.ToString("D"),
                ReceiptDigest = result.Receipt.ReceiptDigest,
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
        logger?.LogInformation(
            "Booking operation {Operation} ended in state {State} with code {Code}.",
            intent.Operation,
            state,
            code ?? "none"
        );
        return result;
    }

    private BookingExecutorResult Build(
        string state,
        string? code,
        BookingHold? hold,
        string? linkRef,
        DateTimeOffset? expiresAt,
        bool queued
    )
    {
        var digest = Convert.ToHexString(
            SHA256.HashData(
                Encoding.UTF8.GetBytes(
                    $"{state}|{hold?.HoldId}|{hold?.State}|{hold?.PaymentStatus}|{hold?.PaymentRef}|{code}"
                )
            )
        );
        var verified =
            state == PublicationStates.Published ? clock.GetUtcNow() : (DateTimeOffset?)null;
        return new BookingExecutorResult(
            new ExecutorReceipt(
                state,
                hold?.PaymentRef,
                hold?.HoldId.ToString("D"),
                verified,
                digest,
                code
            ),
            hold?.HoldId,
            hold?.State,
            hold?.PaymentStatus,
            hold?.PaymentRef,
            linkRef,
            expiresAt,
            queued
        );
    }
}
