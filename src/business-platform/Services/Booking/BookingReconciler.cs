// Implements: architecture/reference/components/dma-executors-pack.md §6.5 (create idempotency, hold expiry, sweep), §6.11 GX-BKP-R004, GX-BKP-R010, GX-BKP-R011 (WC217-R049, WC217-R055, WC217-R056)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The scheduled reconciliation of E4, one pass in this order: (1) a payment-link create that timed out is looked up at the provider by
/// its intent reference, and only found, never created again; (2) every open payment is fetched and settled, so a lost webhook cannot
/// leave a booking stuck; (3) an unpaid hold past its expiry is released. A paid hold and a hold whose payment is under reconciliation are
/// never released: the owner decides. The pass does nothing while the executor is off or the gateway mode disagrees with the environment.
/// </summary>
public sealed class BookingReconciler(
    IPublicationIntentStore intents,
    IBookingHoldStore holds,
    IPaymentProviderClient payments,
    BookingSettlement settlement,
    IBookingOutboundQueue outbound,
    IBookingOwnerAlerts alerts,
    BookingOptions options,
    TimeProvider clock,
    ILogger<BookingReconciler>? logger = null
)
{
    public async Task SweepAsync(CancellationToken ct)
    {
        if (
            !options.Enabled
            || PaymentGatewayModeCheck.Evaluate(
                options.Environment,
                options.GatewayMode,
                payments.Mode
            )
                is not null
        )
            return;
        await ReconcileLinkIntentsAsync(ct);
        await SettleOpenPaymentsAsync(ct);
        await ReleaseExpiredHoldsAsync(ct);
    }

    public async Task ReconcileLinkIntentsAsync(CancellationToken ct)
    {
        foreach (var intent in await intents.ListReconcilingAsync(SandboxFamilies.Payment, ct))
        {
            if (
                intent.Operation != ExecutorOperations.PaymentLinkCreate
                || !Guid.TryParse(intent.StepRef, out var holdId)
            )
                continue;
            try
            {
                await ReconcileLinkIntentAsync(intent, holdId, ct);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "A payment-link reconciliation failed and is retried: {Type}.",
                    exception.GetType().Name
                );
            }
        }
    }

    private async Task ReconcileLinkIntentAsync(
        PublicationIntent intent,
        Guid holdId,
        CancellationToken ct
    )
    {
        var hold = await holds.GetAsync(intent.TenantId, intent.RelationshipId, holdId, ct);
        if (hold is null)
        {
            await intents.SaveAsync(
                intent with
                {
                    State = PublicationStates.Failed,
                    Code = PublicationCodes.InvalidRequest,
                    UpdatedAt = clock.GetUtcNow(),
                },
                ct
            );
            return;
        }
        var found = await payments.FindPaymentLinkByIntentAsync(
            intent.TenantId,
            intent.RelationshipId,
            intent.IntentId.ToString("N"),
            ct
        );
        if (found is null)
        {
            // Not found is not proof of absence: wait until the hold has ended, then call the outcome unknown for the owner.
            if (hold.State != BookingStates.Held || hold.HoldExpiresAt <= clock.GetUtcNow())
            {
                await alerts.AlertAsync(
                    new BookingAlert(
                        hold.TenantId,
                        hold.RelationshipId,
                        BookingAlertCodes.LinkOutcomeUnknown,
                        hold.HoldId
                    ),
                    ct
                );
                await intents.SaveAsync(
                    intent with
                    {
                        State = PublicationStates.OutcomeUnknown,
                        Code = PublicationCodes.OutcomeUnknown,
                        UpdatedAt = clock.GetUtcNow(),
                    },
                    ct
                );
            }
            return;
        }
        if (
            hold.ApprovedAmountMinor != found.AmountMinor
            || hold.ApprovedCurrency != found.Currency
        )
        {
            await alerts.AlertAsync(
                new BookingAlert(
                    hold.TenantId,
                    hold.RelationshipId,
                    BookingAlertCodes.LinkAmountMismatch,
                    hold.HoldId
                ),
                ct
            );
            return;
        }
        var current = hold;
        for (var attempt = 0; attempt < 5 && current.PaymentRef is null; attempt++)
        {
            var updated = current with
            {
                PaymentRef = found.PaymentRef,
                PaymentStatus = PaymentStatuses.LinkIssued,
                UpdatedAt = clock.GetUtcNow(),
            };
            if (await holds.TrySaveAsync(updated, current.Version, ct))
            {
                current = updated with { Version = current.Version + 1 };
                break;
            }
            current =
                await holds.GetAsync(hold.TenantId, hold.RelationshipId, hold.HoldId, ct)
                ?? current;
        }
        if (current.PaymentRef != found.PaymentRef)
            return;
        var queued = await outbound.QueueAsync(
            new BookingNotice(
                current.TenantId,
                current.RelationshipId,
                BookingNoticeKinds.PaymentLink,
                current.ContactRef,
                current.HoldId,
                found.LinkRef,
                found.ExpiresAt
            ),
            ct
        );
        logger?.LogInformation(
            "A payment-link create was reconciled; notice queued: {Queued}.",
            queued
        );
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Published,
                Code = null,
                ProviderCorrelation = found.PaymentRef,
                PublicationRef = current.HoldId.ToString("D"),
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
    }

    public async Task SettleOpenPaymentsAsync(CancellationToken ct)
    {
        foreach (var reference in await holds.ListOpenPaymentsAsync(ct))
        {
            try
            {
                var hold = await holds.GetAsync(
                    reference.TenantId,
                    reference.RelationshipId,
                    reference.HoldId,
                    ct
                );
                if (hold?.PaymentRef is null)
                    continue;
                var status = await payments.GetPaymentStatusAsync(
                    reference.TenantId,
                    reference.RelationshipId,
                    hold.PaymentRef,
                    ct
                );
                await settlement.ApplyAsync(
                    reference,
                    new PaymentObservation(
                        status.Status,
                        status.AmountMinor,
                        status.Currency,
                        status.OccurredAt
                    ),
                    ct
                );
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "An open payment could not be settled and is retried: {Type}.",
                    exception.GetType().Name
                );
            }
        }
    }

    public async Task ReleaseExpiredHoldsAsync(CancellationToken ct)
    {
        foreach (var reference in await holds.ListExpiredUnpaidAsync(clock.GetUtcNow(), ct))
            await settlement.ReleaseIfExpiredAsync(reference, ct);
    }
}

/// <summary>Runs the sweep on a timer while <c>BookingExecutor:Enabled</c> is on; a failed pass is logged and retried on the next tick.</summary>
public sealed class BookingSweepWorker(
    BookingReconciler reconciler,
    BookingOptions options,
    ILogger<BookingSweepWorker> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.Enabled)
            return;
        try
        {
            using var timer = new PeriodicTimer(options.SweepInterval);
            do
            {
                try
                {
                    await reconciler.SweepAsync(stoppingToken);
                }
                catch (Exception exception) when (exception is not OperationCanceledException)
                {
                    logger.LogError(
                        "The booking sweep failed and is retried: {Type}.",
                        exception.GetType().Name
                    );
                }
            } while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { }
    }
}
