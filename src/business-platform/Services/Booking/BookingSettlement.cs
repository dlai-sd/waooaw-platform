// Implements: architecture/reference/components/dma-executors-pack.md §6.5 (amount check, hold expiry, sweep), §6.8 (WC217-R052, WC217-R055, WC217-R056, WC217-R057)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>What the provider reported about one payment, from a webhook event or from the sweep.</summary>
public sealed record PaymentObservation(
    string Status,
    long? AmountMinor,
    string? Currency,
    DateTimeOffset? OccurredAt
);

/// <summary>
/// Records a payment observation against its booking. It only moves the payment status up the order of <see cref="PaymentStatuses.Rank"/>,
/// so a repeat or a shuffled sequence changes nothing more. It never confirms a booking, never releases a paid hold and never reverses a
/// captured payment: a payment that does not match the approved amount and currency, or that arrives after the hold ended, goes to
/// <c>RECONCILING</c> and the owner decides (WC217-R052, WC217-R055). A kill switch or an emergency stop does not stop this recording: a
/// captured payment is evidence (WC217-R057).
/// </summary>
public sealed class BookingSettlement(
    IBookingHoldStore holds,
    IBookingOwnerAlerts alerts,
    TimeProvider clock,
    bool announcePaid = false
)
{
    private const int Attempts = 5;

    public async Task<BookingHold?> ApplyAsync(
        BookingHoldRef reference,
        PaymentObservation observation,
        CancellationToken ct
    )
    {
        for (var attempt = 0; attempt < Attempts; attempt++)
        {
            var hold = await holds.GetAsync(
                reference.TenantId,
                reference.RelationshipId,
                reference.HoldId,
                ct
            );
            if (hold is null)
                return null;
            var (status, alert) = Decide(hold, observation);
            if (
                status is null
                || PaymentStatuses.Rank(status) <= PaymentStatuses.Rank(hold.PaymentStatus)
            )
                return hold;
            var updated = hold with { PaymentStatus = status, UpdatedAt = clock.GetUtcNow() };
            if (await holds.TrySaveAsync(updated, hold.Version, ct))
            {
                // With the one-tap confirm on, the owner is told that a matching capture waits for her tap. This tells her; it confirms nothing.
                alert ??=
                    announcePaid && status == PaymentStatuses.Paid
                        ? BookingAlertCodes.PaidAwaitingConfirm
                        : null;
                if (alert is not null)
                    await alerts.AlertAsync(
                        new BookingAlert(hold.TenantId, hold.RelationshipId, alert, hold.HoldId),
                        ct
                    );
                return updated with { Version = hold.Version + 1 };
            }
        }
        return await holds.GetAsync(
            reference.TenantId,
            reference.RelationshipId,
            reference.HoldId,
            ct
        );
    }

    /// <summary>Releases one unpaid hold whose expiry has passed. A paid hold or one under reconciliation is left for the owner.</summary>
    public async Task<bool> ReleaseIfExpiredAsync(BookingHoldRef reference, CancellationToken ct)
    {
        for (var attempt = 0; attempt < Attempts; attempt++)
        {
            var hold = await holds.GetAsync(
                reference.TenantId,
                reference.RelationshipId,
                reference.HoldId,
                ct
            );
            var now = clock.GetUtcNow();
            if (
                hold is null
                || hold.State != BookingStates.Held
                || hold.HoldExpiresAt > now
                || hold.PaymentStatus is PaymentStatuses.Paid or PaymentStatuses.Reconciling
            )
                return false;
            if (
                await holds.TrySaveAsync(
                    hold with
                    {
                        State = BookingStates.Expired,
                        UpdatedAt = now,
                    },
                    hold.Version,
                    ct
                )
            )
                return true;
        }
        return false;
    }

    private (string? Status, string? Alert) Decide(
        BookingHold hold,
        PaymentObservation observation
    ) =>
        observation.Status switch
        {
            ProviderPaymentStatuses.Failed => (PaymentStatuses.Failed, null),
            ProviderPaymentStatuses.Expired => (PaymentStatuses.Expired, null),
            ProviderPaymentStatuses.Paid => DecidePaid(hold, observation),
            _ => (null, null),
        };

    // A capture with no provider time cannot be proven to be in time once the hold has ended, so the owner decides.
    private (string? Status, string? Alert) DecidePaid(
        BookingHold hold,
        PaymentObservation observation
    )
    {
        var matches =
            hold.ApprovedAmountMinor is not null
            && hold.ApprovedCurrency is not null
            && observation.AmountMinor == hold.ApprovedAmountMinor
            && string.Equals(observation.Currency, hold.ApprovedCurrency, StringComparison.Ordinal);
        if (!matches)
            return (PaymentStatuses.Reconciling, BookingAlertCodes.AmountMismatch);
        var late =
            hold.State is BookingStates.Expired or BookingStates.Cancelled or BookingStates.Failed
            || (
                hold.State == BookingStates.Held
                && (observation.OccurredAt ?? clock.GetUtcNow()) > hold.HoldExpiresAt
            );
        return late
            ? (PaymentStatuses.Reconciling, BookingAlertCodes.PaymentAfterExpiry)
            : (PaymentStatuses.Paid, null);
    }
}
