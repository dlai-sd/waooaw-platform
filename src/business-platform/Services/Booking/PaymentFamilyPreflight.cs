// Implements: architecture/reference/components/dma-executors-pack.md §6.6 checks 4 and 5, §6.11 GX-BKP-R013 (WC217-R054, WC217-R058)
// Constitutional basis: C-023, C-041, C-059, C-063

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The family part of the pre-flight for E4. Check 4: the owner's merchant account is ready and the gateway mode matches the environment.
/// Check 5: the target is the confirmed payee account, <c>SandboxGuard.Check(PAYMENT, PAYEE_ACCOUNT, ref)</c> allows it, and the slot is
/// still free. The guard runs before any provider call; a guard that cannot answer refuses.
/// </summary>
public sealed class PaymentFamilyPreflight(
    ISandboxGuard guard,
    IPaymentAccountReadiness readiness,
    IPaymentProviderClient client,
    IBookingHoldStore holds,
    BookingOptions options
) : IFamilyPreflight
{
    public string Family => SandboxFamilies.Payment;

    public async Task<PreflightResult> CheckConnectionAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        if (
            PaymentGatewayModeCheck.Evaluate(options.Environment, options.GatewayMode, client.Mode)
            is not null
        )
            return PreflightResult.Refuse(BookingCodes.PaymentAccountNotReady);
        string state;
        try
        {
            state = await readiness.GetStateAsync(
                request.TenantId,
                request.RelationshipId,
                request.TargetRef,
                request.Operation,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        }
        return state switch
        {
            PaymentAccountStates.Ready => PreflightResult.Pass,
            PaymentAccountStates.NeedsRepair => PreflightResult.Refuse(
                PublicationCodes.NeedsRepair
            ),
            PaymentAccountStates.ScopeMissing => PreflightResult.Refuse(
                PublicationCodes.ScopeMissing
            ),
            _ => PreflightResult.Refuse(PublicationCodes.NeedsConnection),
        };
    }

    public async Task<PreflightResult> CheckTargetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (
            request.TargetKind != SandboxTargetKinds.PayeeAccount
            || string.IsNullOrWhiteSpace(request.TargetRef)
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        var rendering = BookingRendering.TryParse(request.Rendering);
        if (rendering is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (
            rendering.PayeeAccountRef is not null
            && !string.Equals(
                rendering.PayeeAccountRef,
                request.TargetRef,
                StringComparison.Ordinal
            )
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);

        SandboxVerdict verdict;
        try
        {
            verdict = await guard.CheckAsync(
                SandboxFamilies.Payment,
                SandboxTargetKinds.PayeeAccount,
                request.TargetRef,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.SandboxOnly);
        }
        if (!verdict.Allowed)
            return PreflightResult.Refuse(verdict.Code ?? PublicationCodes.SandboxOnly);

        if (
            request.Operation == ExecutorOperations.BookingHold
            && rendering.SlotStart is { } slotStart
            && !await holds.IsSlotFreeAsync(request.TenantId, request.RelationshipId, slotStart, ct)
        )
            return PreflightResult.Refuse(BookingCodes.SlotUnavailable);
        return PreflightResult.Pass;
    }
}
