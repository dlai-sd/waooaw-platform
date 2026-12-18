// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.6 (WC220-R034, WC220-R057)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Cryptography;
using System.Text;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

public sealed record HirePlanGoal(
    Guid GoalId,
    string Goal,
    string? Baseline,
    string Measure,
    string Status,
    string GoalVersion,
    bool Verified
);

public sealed record HireRelationshipState(string State, string WorkspaceVersion);

/// <summary>The goal reads and the one write the post-payment confirmation turn needs, over the delivered goal verification.</summary>
public interface IHireGoalPort
{
    Task<HireRelationshipState?> RelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );

    Task<IReadOnlyList<HirePlanGoal>> GoalsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );

    Task VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorParticipantId,
        Guid idempotencyKey,
        string workspaceVersion,
        HirePlanGoal goal,
        CancellationToken cancellationToken
    );
}

/// <summary>Reuses <c>RelationshipConfigurationService</c> (goals and goal verification) and <c>EmploymentRelationshipService</c>.</summary>
public sealed class ConfigurationHireGoalPort(
    RelationshipConfigurationService configuration,
    EmploymentRelationshipService relationships
) : IHireGoalPort
{
    public async Task<HireRelationshipState?> RelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var relationship = await relationships.GetAsync(
            tenantId,
            relationshipId,
            cancellationToken
        );
        return relationship is null
            ? null
            : new HireRelationshipState(
                relationship.State.ToString(),
                $"relationship-{relationship.StateVersion}"
            );
    }

    public async Task<IReadOnlyList<HirePlanGoal>> GoalsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) =>
        (await configuration.GetPortalGoalsAsync(tenantId, relationshipId, cancellationToken))
            .Where(item =>
                item.Goal.Status.ToUpperInvariant() is not ("SUPERSEDED" or "RETIRED" or "BLOCKED")
            )
            .Select(item => new HirePlanGoal(
                item.Goal.GoalId,
                item.Goal.Goal,
                item.Goal.Baseline,
                item.Goal.Measure,
                item.Goal.Status,
                RelationshipConfigurationService.GetGoalVersion(item.Goal),
                item.CurrentDecision?.Decision == "VERIFIED"
            ))
            .ToArray();

    public async Task VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorParticipantId,
        Guid idempotencyKey,
        string workspaceVersion,
        HirePlanGoal goal,
        CancellationToken cancellationToken
    ) =>
        await configuration.VerifyGoalAsync(
            tenantId,
            relationshipId,
            actorParticipantId,
            idempotencyKey,
            HirePlanDigest.Hex($"{goal.GoalId:D}|{goal.GoalVersion}|VERIFIED"),
            workspaceVersion,
            goal.GoalVersion,
            goal.GoalId,
            goal.GoalVersion,
            "VERIFIED",
            null,
            idempotencyKey,
            cancellationToken
        );
}

public static class HirePlanDigest
{
    public const string ConfirmationPhrase = "CONFIRM_PLAN";

    /// <summary>
    /// How the hire setup marks the goal it saves: the delivered setup accepts it before payment; a trial-originated hire keeps it PROPOSED
    /// until the owner's confirmation turn after payment (WC220-R057).
    /// </summary>
    public static (string EvidenceSource, string Status) SetupGoalMarks(bool waitsForPayment) =>
        waitsForPayment
            ? ("INFERRED_PENDING_CONFIRMATION", "PROPOSED")
            : ("CUSTOMER_CONFIRMED", "ACCEPTED");

    /// <summary>The plan is named by the digest of its own words, so a confirmation binds to what the owner read and not to a later edit.</summary>
    public static string Of(HirePlanGoal goal) =>
        "sha256:" + Hex($"{goal.GoalId:D}|{goal.Goal}|{goal.Baseline}|{goal.Measure}");

    public static string Hex(string value) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value))).ToLowerInvariant();

    public static Guid KeyOf(Guid relationshipId, string digest) =>
        new(SHA256.HashData(Encoding.UTF8.GetBytes($"{relationshipId:D}|{digest}"))[..16]);
}

public sealed record HirePlanView(
    Guid RelationshipId,
    bool TrialHire,
    string? RelationshipState,
    bool ReadyToConfirm,
    HirePlanGoal? Goal,
    string? PlanDigest,
    bool Confirmed,
    string PlainMessage
);

public sealed record GoalConfirmationResult(string Outcome, bool Confirmed, string PlainMessage);

public static class GoalConfirmationOutcomes
{
    public const string Confirmed = "CONFIRMED";
    public const string AlreadyConfirmed = "ALREADY_CONFIRMED";
    public const string NotATrialHire = "NOT_A_TRIAL_HIRE";
    public const string PaymentNotConfirmedYet = "PAYMENT_NOT_CONFIRMED_YET";
    public const string NoProposedGoal = "NO_PROPOSED_GOAL";
    public const string ConfirmationInvalid = "CONFIRMATION_INVALID";
    public const string DigestMismatch = "PLAN_DIGEST_MISMATCH";
}

/// <summary>
/// "Approve our 90 days": the post-payment confirmation turn (WC220-R034, R057, FR-15). The hire setup of a trial-originated hire keeps the
/// proposed goal as PROPOSED; only this turn, after the relationship is Active and naming the plan by its digest with the exact confirmation
/// phrase, moves the goal to confirmed through the delivered goal verification. A casual reply is not a confirmation, and Operations opens
/// from the confirmed goal as the workspace already derives it.
/// </summary>
public sealed class HireGoalConfirmationService(
    IHireGoalPort goals,
    ITrialHireLinkStore links,
    TrialFunnelService funnel
)
{
    private const string ActiveState = "Active";

    public async Task<HirePlanView> PlanAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var trialHire =
            await links.ByHireAsync(tenantId, relationshipId, cancellationToken) is not null;
        var state = await goals.RelationshipAsync(tenantId, relationshipId, cancellationToken);
        var goal = trialHire
            ? await CurrentGoalAsync(tenantId, relationshipId, cancellationToken)
            : null;
        var ready = trialHire && state?.State == ActiveState && goal is not null;
        return new HirePlanView(
            relationshipId,
            trialHire,
            state?.State,
            ready && !goal!.Verified,
            goal,
            goal is null ? null : HirePlanDigest.Of(goal),
            goal?.Verified == true,
            goal is null || !trialHire ? "There is no plan waiting for you to approve."
                : goal.Verified ? "You approved our plan. We are working from it."
                : state?.State == ActiveState
                    ? "Please read our plan and tell me when you approve it. Nothing is locked until you do."
                : "Our plan is ready. You will approve it here as soon as your payment is confirmed."
        );
    }

    public async Task<GoalConfirmationResult> ConfirmAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        string? planDigest,
        string? confirmation,
        CancellationToken cancellationToken
    )
    {
        if (await links.ByHireAsync(tenantId, relationshipId, cancellationToken) is null)
            return Refused(
                GoalConfirmationOutcomes.NotATrialHire,
                "This hire did not come from a trial, so its goal is confirmed the usual way."
            );
        var state = await goals.RelationshipAsync(tenantId, relationshipId, cancellationToken);
        if (state?.State != ActiveState)
            return Refused(
                GoalConfirmationOutcomes.PaymentNotConfirmedYet,
                "We can approve our plan once your payment is confirmed."
            );
        var goal = await CurrentGoalAsync(tenantId, relationshipId, cancellationToken);
        if (goal is null)
            return Refused(
                GoalConfirmationOutcomes.NoProposedGoal,
                "There is no plan waiting for you to approve."
            );
        if (goal.Verified)
            return new GoalConfirmationResult(
                GoalConfirmationOutcomes.AlreadyConfirmed,
                true,
                "You approved our plan. We are working from it."
            );
        if (
            !string.Equals(
                confirmation,
                HirePlanDigest.ConfirmationPhrase,
                StringComparison.Ordinal
            )
        )
            return Refused(
                GoalConfirmationOutcomes.ConfirmationInvalid,
                "Please approve our plan with the approve button so I know it is what you mean."
            );
        var digest = HirePlanDigest.Of(goal);
        if (!string.Equals(planDigest, digest, StringComparison.Ordinal))
            return Refused(
                GoalConfirmationOutcomes.DigestMismatch,
                "Our plan has changed since you read it. Please read it again before you approve."
            );
        await goals.VerifyAsync(
            tenantId,
            relationshipId,
            participantId,
            HirePlanDigest.KeyOf(relationshipId, digest),
            state.WorkspaceVersion,
            goal,
            cancellationToken
        );
        await funnel.TryRecordAsync("goal_confirmed", null, null, cancellationToken);
        return new GoalConfirmationResult(
            GoalConfirmationOutcomes.Confirmed,
            true,
            "Thank you. Our plan is approved and we can begin."
        );
    }

    private async Task<HirePlanGoal?> CurrentGoalAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) => (await goals.GoalsAsync(tenantId, relationshipId, cancellationToken)).LastOrDefault();

    private static GoalConfirmationResult Refused(string outcome, string message) =>
        new(outcome, false, message);
}
