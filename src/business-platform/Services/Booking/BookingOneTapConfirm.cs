// Implements: architecture/reference/components/dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md option B (one-tap confirmation from the owner digest) (WC-219 package W1)
// Implements: architecture/reference/components/dma-executors-pack.md §6.3, §6.5 (booking.confirm after a captured payment)
// Constitutional basis: C-001, C-023, C-041, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>The codes of the one-tap confirmation. Each names a rule, never a payment detail.</summary>
public static class BookingTapCodes
{
    public const string NotFound = "BOOKING_NOT_FOUND";
    public const string NotPaid = "PAYMENT_NOT_CAPTURED";
    public const string PaymentNotVerified = "PAYMENT_NOT_VERIFIED";
    public const string PaymentAfterExpiry = "PAYMENT_AFTER_EXPIRY";
    public const string TermsChanged = "BOOKING_TERMS_CHANGED";
    public const string OwnerActRequired = "OWNER_ACT_REQUIRED";
}

/// <summary>
/// The owner's tap. The booking and the approved item version it came from are named by the digest entry; the amount, the currency, the
/// payee, the slot and the expiry are never taken from the caller, they are read from the stored hold and the approved terms.
/// </summary>
public sealed record BookingTapRequest(
    Guid BookingRef,
    Guid ItemId,
    int ItemVersion,
    int ExpectedVersion
);

/// <summary>The ids of the Constitutional Engine evidence of the owner's two acts. They are references, never content.</summary>
public sealed record BookingOwnerActEvidence(Guid ApprovalEvidenceId, Guid ScopeEvidenceId);

public sealed record BookingTapResult(
    bool Confirmed,
    string? Code,
    Guid? BookingRef,
    string? BookingState,
    int? Version,
    bool AlreadyConfirmed = false,
    bool NoticeQueued = false,
    Guid? ApprovalEvidenceId = null,
    Guid? ScopeEvidenceId = null
)
{
    public static BookingTapResult Refused(string code, Guid? bookingRef = null) =>
        new(false, code, bookingRef, null, null);
}

/// <summary>One paid hold that waits for the owner's tap, as the digest lists it.</summary>
public sealed record PaidHoldSummary(
    Guid BookingRef,
    int Version,
    string ContactRef,
    string Service,
    DateTimeOffset SlotStart,
    DateTimeOffset SlotEnd,
    DateTimeOffset HoldExpiresAt,
    long? AmountMinor,
    string? Currency
);

/// <summary>The paid holds of one relationship that are still holds (state <c>HELD</c>, payment <c>PAID</c>).</summary>
public interface IPaidBookingHolds
{
    Task<IReadOnlyList<PaidHoldSummary>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>
/// Records the owner's second act for the booking (the confirmation of the account and the slot) as Constitutional Engine evidence and
/// returns the evidence ids of both owner acts. It is the owner's own act: an actor who may not decide records nothing and gets null.
/// </summary>
public interface IBookingSecondAct
{
    Task<BookingOwnerActEvidence?> RecordAsync(
        ApprovalActor actor,
        ApprovedBookingTerms terms,
        Guid itemId,
        int itemVersion,
        Guid bookingRef,
        CancellationToken ct
    );
}

/// <summary>
/// The one-tap confirmation of a paid hold (option B of the Enterprise Architect request: no rule change). A captured payment alone never
/// confirms a booking. The owner's tap is her existing second act: it is recorded as evidence and only then does the normal
/// <c>booking.confirm</c> run, through the same pre-flight and executor as any other confirmation, with both owner acts behind it. Before
/// anything is recorded the stored hold and the approved terms are compared again: the hold is still a paid hold at the version the owner
/// saw, the provider still reports exactly the approved amount and currency captured in time, the contact, service, slot and price still
/// equal the approved terms, and the slot has not passed. The payee is the approved terms' payee, read here and compared again by the
/// executor. A mismatch goes to reconciliation and the owner is told; nothing is confirmed.
/// </summary>
public sealed class BookingOneTapConfirm(
    IBookingHoldStore holds,
    IPaidBookingHolds paid,
    IApprovedBookingTermsReader terms,
    IPaymentProviderClient payments,
    BookingSettlement settlement,
    IBookingSecondAct secondAct,
    IBookingPaymentConnection executor,
    BookingOptions options,
    TimeProvider clock,
    ILogger<BookingOneTapConfirm>? logger = null
)
{
    private static readonly TimeSpan ConfirmWithin = TimeSpan.FromMinutes(2);

    public async Task<IReadOnlyList<PaidHoldSummary>> ListAwaitingAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => options.Enabled ? await paid.ListAsync(tenantId, relationshipId, ct) : [];

    public async Task<BookingTapResult> ConfirmAsync(
        ApprovalActor actor,
        BookingTapRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return BookingTapResult.Refused(PublicationCodes.NotConfigured, request.BookingRef);
        var hold = await holds.GetAsync(
            actor.TenantId,
            actor.RelationshipId,
            request.BookingRef,
            ct
        );
        if (hold is null)
            return BookingTapResult.Refused(BookingTapCodes.NotFound, request.BookingRef);
        if (hold.State == BookingStates.Confirmed)
            return new BookingTapResult(
                true,
                null,
                hold.HoldId,
                hold.State,
                hold.Version,
                AlreadyConfirmed: true
            );
        if (hold.State != BookingStates.Held)
            return BookingTapResult.Refused(BookingCodes.SlotUnavailable, hold.HoldId);
        if (hold.Version != request.ExpectedVersion)
            return BookingTapResult.Refused(BookingCodes.VersionConflict, hold.HoldId);
        if (hold.PaymentStatus != PaymentStatuses.Paid || hold.PaymentRef is null)
            return BookingTapResult.Refused(BookingTapCodes.NotPaid, hold.HoldId);

        var (approved, refusal) = await LoadTermsAsync(actor, request, ct);
        if (approved is null)
            return BookingTapResult.Refused(refusal!, hold.HoldId);
        if (!SameAsHold(hold, approved))
            return BookingTapResult.Refused(BookingTapCodes.TermsChanged, hold.HoldId);
        var now = clock.GetUtcNow();
        if (hold.SlotEnd <= now)
            return BookingTapResult.Refused(BookingCodes.SlotUnavailable, hold.HoldId);

        if (await CheckPaymentAsync(hold, ct) is { } paymentCode)
            return BookingTapResult.Refused(paymentCode, hold.HoldId);

        var evidence = await RecordSecondActAsync(actor, approved, request, ct);
        if (evidence is null)
            return BookingTapResult.Refused(BookingTapCodes.OwnerActRequired, hold.HoldId);

        var result = await executor.ConfirmBookingAsync(
            ConfirmRequest(actor, request, hold, approved, now),
            ct
        );
        if (!result.Succeeded)
            return BookingTapResult.Refused(
                result.Code ?? PublicationCodes.NotApproved,
                hold.HoldId
            );
        var confirmed = await holds.GetAsync(
            actor.TenantId,
            actor.RelationshipId,
            request.BookingRef,
            ct
        );
        logger?.LogInformation("booking_tap_confirmed state={State}", result.BookingState);
        return new BookingTapResult(
            true,
            null,
            hold.HoldId,
            result.BookingState,
            confirmed?.Version,
            NoticeQueued: result.NoticeQueued,
            ApprovalEvidenceId: evidence.ApprovalEvidenceId,
            ScopeEvidenceId: evidence.ScopeEvidenceId
        );
    }

    private async Task<(ApprovedBookingTerms? Terms, string? Code)> LoadTermsAsync(
        ApprovalActor actor,
        BookingTapRequest request,
        CancellationToken ct
    )
    {
        try
        {
            var read = await terms.ReadAsync(
                actor.TenantId,
                actor.RelationshipId,
                request.ItemId,
                request.ItemVersion,
                ct
            );
            return read is null ? (null, PublicationCodes.NotApproved) : (read, null);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return (null, PublicationCodes.NotApproved);
        }
    }

    private static bool SameAsHold(BookingHold hold, ApprovedBookingTerms approved) =>
        hold.ContactRef == approved.ContactRef
        && hold.LeadCaseRef == approved.LeadCaseRef
        && hold.Service == approved.Service
        && hold.SlotStart == approved.SlotStart
        && hold.SlotEnd == approved.SlotEnd
        && hold.HoldExpiresAt == approved.HoldExpiresAt
        && hold.ApprovedAmountMinor == approved.Price.AmountMinor
        && hold.ApprovedCurrency == approved.Price.Currency;

    /// <summary>
    /// The provider is asked again: it must still report the payment captured, for the approved amount and currency, and captured by the end
    /// of the hold. Anything else is not confirmed here; an amount or timing that disagrees is recorded so the owner decides.
    /// </summary>
    private async Task<string?> CheckPaymentAsync(BookingHold hold, CancellationToken ct)
    {
        PaymentStatusResult status;
        try
        {
            status = await payments.GetPaymentStatusAsync(
                hold.TenantId,
                hold.RelationshipId,
                hold.PaymentRef!,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return BookingTapCodes.PaymentNotVerified;
        }
        if (status.Status != ProviderPaymentStatuses.Paid)
            return BookingTapCodes.PaymentNotVerified;
        var reference = new BookingHoldRef(hold.TenantId, hold.RelationshipId, hold.HoldId);
        var observation = new PaymentObservation(
            status.Status,
            status.AmountMinor,
            status.Currency,
            status.OccurredAt
        );
        if (
            status.AmountMinor != hold.ApprovedAmountMinor
            || !string.Equals(status.Currency, hold.ApprovedCurrency, StringComparison.Ordinal)
        )
        {
            await settlement.ApplyAsync(reference, observation, ct);
            return BookingCodes.AmountMismatch;
        }
        if ((status.OccurredAt ?? clock.GetUtcNow()) > hold.HoldExpiresAt)
        {
            await settlement.ApplyAsync(reference, observation, ct);
            return BookingTapCodes.PaymentAfterExpiry;
        }
        return null;
    }

    private async Task<BookingOwnerActEvidence?> RecordSecondActAsync(
        ApprovalActor actor,
        ApprovedBookingTerms approved,
        BookingTapRequest request,
        CancellationToken ct
    )
    {
        try
        {
            return await secondAct.RecordAsync(
                actor,
                approved,
                request.ItemId,
                request.ItemVersion,
                request.BookingRef,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "booking_tap_second_act_failed reason={Reason}",
                exception.GetType().Name
            );
            return null;
        }
    }

    private static ExecutorRequest ConfirmRequest(
        ApprovalActor actor,
        BookingTapRequest request,
        BookingHold hold,
        ApprovedBookingTerms approved,
        DateTimeOffset now
    )
    {
        var rendering = JsonSerializer.SerializeToElement(
            new
            {
                bookingRef = hold.HoldId.ToString("D"),
                version = hold.Version,
                payeeAccountRef = approved.PayeeAccountRef,
            }
        );
        var digest = Convert.ToHexStringLower(
            SHA256.HashData(
                Encoding.UTF8.GetBytes(
                    $"{ExecutorOperations.BookingConfirm}|{hold.HoldId:N}|{hold.Version}|{approved.ArtifactDigest}|{approved.PayeeAccountRef}"
                )
            )
        );
        return new ExecutorRequest(
            actor.TenantId,
            actor.RelationshipId,
            actor.ParticipantId,
            request.ItemId,
            request.ItemVersion,
            SandboxFamilies.Payment,
            ExecutorOperations.BookingConfirm,
            SandboxTargetKinds.PayeeAccount,
            approved.PayeeAccountRef,
            approved.ArtifactDigest,
            $"booking-confirm:{hold.HoldId:N}:v{hold.Version}",
            digest,
            now + ConfirmWithin,
            rendering
        );
    }
}
