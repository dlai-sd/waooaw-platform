// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decision 5 (WC-229)
// Constitutional basis: C-049, C-051

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Alerts;

namespace Waooaw.BusinessPlatform.Services.Autonomous;

/// <summary>
/// The owner-facing notice when autonomous work pauses at a technical safety ceiling. It uses the existing in-app professional-message alert, so the customer's mute
/// applies, nothing is sent over WhatsApp, and the same notice is folded into one per day. It says what happened in plain words and that nothing needs a decision;
/// it states no ceiling value and makes no promise.
/// </summary>
public sealed class AlertAutonomousOwnerNotice(
    AlertPolicyService alerts,
    TimeProvider clock,
    ILogger<AlertAutonomousOwnerNotice>? logger = null
) : IAutonomousOwnerNotice
{
    public const string Message =
        "Your professional paused its own follow-up work for now. It reached the safety limit set for working on its own. Nothing needs your decision, and you can still ask it anything directly.";

    public async Task SafetyCeilingReachedAsync(
        AutonomousScope scope,
        string code,
        CancellationToken ct
    )
    {
        try
        {
            await alerts.RaiseAsync(
                new AlertEvent(
                    AlertSources.GoalEngagement,
                    scope.TenantId,
                    scope.RelationshipId,
                    AlertSignals.Nudge,
                    "MEDIUM",
                    $"autonomous-limit:{clock.GetUtcNow():yyyyMMdd}",
                    Message,
                    "NUDGE"
                ),
                false,
                false,
                ct
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            // A notice that cannot be delivered never turns a refusal into a start.
            logger?.LogWarning(
                "The safety-limit notice could not be raised: {Type}.",
                error.GetType().Name
            );
        }
    }
}
