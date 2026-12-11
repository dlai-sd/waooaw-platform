// Implements: architecture/reference/components/dma-executors-pack.md §6.8 (the owner is told when a booking needs her decision) and dma-group-n-owner-notifications-build-pack.md §5 N1 (WC-218 package I; replaces the silent default)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.Alerts;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// A booking that needs the owner's decision becomes an owner alert through the declare path. The policy picks the class and the channels;
/// the alert carries no amount, no payment reference and no customer detail, only that a booking needs her. The period is the rule and the
/// booking, so a repeat folds into the alert already raised. The declare path has no signal made for bookings yet, so the closest one,
/// an item that did not go as approved, is used.
/// </summary>
public sealed class DeclaredBookingOwnerAlerts(IOwnerAlertDeclarer declarer) : IBookingOwnerAlerts
{
    private const string Title = "Booking";

    public Task AlertAsync(BookingAlert alert, CancellationToken ct) =>
        declarer.DeclareAsync(
            alert.TenantId,
            alert.RelationshipId,
            AlertSignals.ExecutionSlipped,
            $"{alert.Code}:{alert.BookingRef:N}",
            alert.BookingRef.ToString("D"),
            Title,
            ct
        );
}
