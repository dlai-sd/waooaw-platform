// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.1, §6.2, §6.4, §6.8 (WC220-R031, WC220-R035, WC220-R051)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.Extensions.Options;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>Whether the one step to hire is offered, and when it is not, why in plain words.</summary>
public sealed record HireStepView(
    bool Offered,
    string? Reason,
    string? PlainMessage,
    Guid? FromTrialId
);

/// <summary>What is kept after a trial ends without a hire, and until when. Nothing is charged or committed in trial.</summary>
public sealed record TrialRetentionView(
    DateTimeOffset RetainUntil,
    int RetentionDays,
    string State,
    bool CanReturn,
    bool OfferApplies,
    string PlainMessage
);

public sealed record TrialStatusView(
    Guid RelationshipId,
    Guid TrialId,
    string Status,
    bool BillingReadable,
    DateTimeOffset? StartedAt,
    DateTimeOffset? EndsAt,
    string? EndsOn,
    int? DaysLeft,
    HireStepView HireStep,
    TrialRetentionView? Retention
);

public static class HireStepReasons
{
    public const string AlreadyHired = "ALREADY_HIRED";
    public const string HiringNotOpen = "HIRING_NOT_OPEN";
    public const string StatusUnreadable = "STATUS_UNREADABLE";
    public const string RetentionEnded = "RETENTION_ENDED";
}

/// <summary>
/// The days left, the end date, the one step to hire and what is kept, for one trial relationship (WC220-R031, R035, R051). The end date
/// and the days left are billing's own; nothing here computes a trial date. The hire step is offered only while billing's profile for the
/// professional can activate a subscription, so money is never taken for a hire that cannot start.
/// </summary>
public sealed class TrialStatusService(
    ITrialBindingLookup bindings,
    ITrialBillingReader billing,
    ITrialRetentionStore retention,
    IOptions<TrialEndOptions> options,
    TimeProvider clock
)
{
    public async Task<TrialStatusView?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var binding = await bindings.ByRelationshipAsync(
            tenantId,
            relationshipId,
            cancellationToken
        );
        if (binding is null)
            return null;
        var status = await billing.GetStatusAsync(tenantId, binding.TrialId, cancellationToken);
        if (status is null)
            return Unreadable(binding);

        var retentionDays = options.Value.RetentionDays;
        TrialRetentionView? kept = null;
        if (status.Status == "EXPIRED")
        {
            var mark = await retention.GetAsync(tenantId, relationshipId, cancellationToken);
            var retainUntil = mark?.RetainUntil ?? status.EndsAt.AddDays(retentionDays);
            var state = mark?.State ?? TrialRetentionStates.Retained;
            var canReturn =
                state == TrialRetentionStates.Retained && clock.GetUtcNow() <= retainUntil;
            kept = new TrialRetentionView(
                retainUntil,
                retentionDays,
                state,
                canReturn,
                false,
                state == TrialRetentionStates.Purged
                    ? "What we prepared together has been removed, as we said it would be."
                    : $"We keep what we learned and prepared until {retainUntil:yyyy-MM-dd}. You can come back and hire me before then, and I will carry on from here."
            );
        }

        return new TrialStatusView(
            relationshipId,
            binding.TrialId,
            status.Status,
            true,
            status.StartedAt,
            status.EndsAt,
            status.EndsOn,
            status.DaysLeft,
            await HireStepAsync(binding, status, kept, cancellationToken),
            kept
        );
    }

    private async Task<HireStepView> HireStepAsync(
        TrialBinding binding,
        TrialBillingStatus status,
        TrialRetentionView? kept,
        CancellationToken cancellationToken
    )
    {
        if (status.Status == "CONVERTED")
            return new HireStepView(false, HireStepReasons.AlreadyHired, null, null);
        if (kept is { CanReturn: false })
            return new HireStepView(
                false,
                HireStepReasons.RetentionEnded,
                "Our trial has ended and what we prepared is no longer kept. You can start a new hire any time.",
                null
            );
        var readiness = await billing.GetHireReadinessAsync(
            binding.ProfessionalType,
            cancellationToken
        );
        if (readiness is null)
            return new HireStepView(
                false,
                HireStepReasons.StatusUnreadable,
                "I cannot confirm hiring right now. Please try again shortly.",
                null
            );
        return readiness.Open
            ? new HireStepView(true, null, null, binding.TrialId)
            : new HireStepView(
                false,
                HireStepReasons.HiringNotOpen,
                "Hiring is not open yet. We will tell you the moment it is.",
                null
            );
    }

    private static TrialStatusView Unreadable(TrialBinding binding) =>
        new(
            binding.RelationshipId,
            binding.TrialId,
            "UNRESOLVED",
            false,
            null,
            null,
            null,
            null,
            new HireStepView(
                false,
                HireStepReasons.StatusUnreadable,
                "I cannot read our trial dates right now. Please try again shortly.",
                null
            ),
            null
        );
}
