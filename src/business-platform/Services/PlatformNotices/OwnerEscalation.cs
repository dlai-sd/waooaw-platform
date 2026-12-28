// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 (WC229-R051; CT-K03 and CT-F11, customer-initiated escalation)
// Constitutional basis: C-001, C-049, C-059, C-063, C-088

using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;

namespace Waooaw.BusinessPlatform.Services.PlatformNotices;

/// <summary>The outcome of a customer's explicit request for help. Raised is true when the alert reached the alert policy (a second request on the same day is folded into it).</summary>
public sealed record OwnerEscalationReceipt(bool Raised);

public interface IOwnerEscalation
{
    Task<OwnerEscalationReceipt> RequestAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>
/// The customer's own, explicit request for help: a deterministic option that needs no model and no professional capacity, so it works when the allowance is
/// spent. It raises a floor-class alert through the existing alert sink and nothing else: it is the existing alert policy that shows it in the portal, repeats it
/// and, if nobody acknowledges it, puts it on the operator page. It does not reserve or settle anything, does not lift any economic ceiling, does not approve,
/// authorise or run any work, and does not promise that a person will contact the customer. The authority of the caller is checked before this is called (the
/// signed-in participant of the relationship, or the participant bound to the WhatsApp number).
/// </summary>
public sealed class OwnerEscalationService(IOperationAlertSink alerts, TimeProvider clock)
    : IOwnerEscalation
{
    public const string Meaning = "The owner asked for help";

    public async Task<OwnerEscalationReceipt> RequestAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        await alerts.RaiseAsync(
            tenantId,
            relationshipId,
            AlertSignals.EscalationRequested,
            "HIGH",
            clock.GetUtcNow().UtcDateTime.ToString("yyyy-MM-dd"),
            Meaning,
            ct
        );
        return new OwnerEscalationReceipt(true);
    }
}
