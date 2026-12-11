// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §1a U2 to U5, §4.3, §5 F3, §9 GF-R028, GF-R030, GF-R031 (WC215-R037, WC215-R039, WC215-R040)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-071

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>Where a proposal of one kind goes first (pack F section 4.3).</summary>
public enum ApprovalRoute
{
    OwnerItem,
    OwnerItemThenArtifact,
    Ledger,
    GroupJ,
}

/// <summary>How long an approval of the kind stays good: the 24-hour class, the 72-hour class or none (FD-4).</summary>
public enum ApprovalWindowClass
{
    None,
    Hours24,
    Hours72,
}

public sealed record ProposalKindClass(
    string Kind,
    ApprovalRoute Route,
    ApprovalWindowClass Window,
    bool Dormant,
    bool BothOwnerActs,
    bool WritesApprovedOffer = false
)
{
    /// <summary>The kind creates an artifact in the owner's approval act (it has an owner item and a window).</summary>
    public bool ApprovedAsArtifact =>
        !Dormant
        && Window != ApprovalWindowClass.None
        && Route is ApprovalRoute.OwnerItem or ApprovalRoute.OwnerItemThenArtifact;
}

/// <summary>
/// The closed list of 18 proposal kinds of ADR-071 with the approval class of each (pack F section 4.3). No kind is eligible for a
/// standing rule at launch (FD-3), so a skill 2 calendar post and a skill 11c rotation each need both owner acts.
/// </summary>
public static class ApprovalClasses
{
    private static readonly IReadOnlyList<ProposalKindClass> Table =
    [
        new("EVENT", ApprovalRoute.OwnerItem, ApprovalWindowClass.None, false, false),
        new("PLAN_NODE", ApprovalRoute.OwnerItem, ApprovalWindowClass.Hours72, false, false),
        new("CONTENT", ApprovalRoute.OwnerItem, ApprovalWindowClass.Hours24, false, true),
        new("PROFILE_LABEL", ApprovalRoute.OwnerItem, ApprovalWindowClass.None, false, false),
        new("FINDING", ApprovalRoute.OwnerItem, ApprovalWindowClass.None, false, false),
        new("DIGEST", ApprovalRoute.OwnerItem, ApprovalWindowClass.None, false, false),
        new("GOAL", ApprovalRoute.OwnerItem, ApprovalWindowClass.None, false, false),
        new("PREDICTION", ApprovalRoute.Ledger, ApprovalWindowClass.None, false, false),
        new("LESSON", ApprovalRoute.Ledger, ApprovalWindowClass.None, false, false),
        new(
            "MESSAGE_REPLY",
            ApprovalRoute.OwnerItemThenArtifact,
            ApprovalWindowClass.Hours24,
            false,
            true
        ),
        // Every email send is its own item with its own approval; no send inherits a sequence plan's.
        new(
            "MESSAGE_OUTBOUND",
            ApprovalRoute.OwnerItemThenArtifact,
            ApprovalWindowClass.Hours24,
            false,
            true
        ),
        new(
            "OFFER",
            ApprovalRoute.OwnerItem,
            ApprovalWindowClass.Hours24,
            false,
            false,
            WritesApprovedOffer: true
        ),
        new("CAMPAIGN_BRIEF", ApprovalRoute.OwnerItem, ApprovalWindowClass.Hours72, false, false),
        // Dormant until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4.
        new(
            "SPEND_PLAN",
            ApprovalRoute.OwnerItemThenArtifact,
            ApprovalWindowClass.None,
            true,
            true
        ),
        // Dormant until the E4 flag and the merchant-account decision.
        new(
            "BOOKING_REQUEST",
            ApprovalRoute.OwnerItemThenArtifact,
            ApprovalWindowClass.Hours24,
            true,
            true
        ),
        new("HANDOVER", ApprovalRoute.GroupJ, ApprovalWindowClass.None, false, false),
        new("LEAD_TRANSITION", ApprovalRoute.GroupJ, ApprovalWindowClass.None, false, false),
        new("CONTACT_FACT", ApprovalRoute.GroupJ, ApprovalWindowClass.None, false, false),
    ];

    private static readonly IReadOnlySet<string> NeverStandingRule = new HashSet<string>(
        ["MESSAGE_OUTBOUND", "SPEND_PLAN", "BOOKING_REQUEST"],
        StringComparer.Ordinal
    );

    public static IReadOnlyList<ProposalKindClass> All => Table;

    public static ProposalKindClass? Find(string? kind) =>
        Table.FirstOrDefault(item => string.Equals(item.Kind, kind, StringComparison.Ordinal));

    /// <summary>FD-3: no kind may be approved by a standing rule at launch, so every approval is an owner act.</summary>
    public static bool StandingRuleEligible(string kind) => false;

    /// <summary>Kinds that stay out of any later standing rule too: first messages, spend and bookings.</summary>
    public static bool NeverEligibleForStandingRule(string kind) =>
        NeverStandingRule.Contains(kind);

    public static bool NeedsBothOwnerActs(string kind) => Find(kind)?.BothOwnerActs ?? false;
}

/// <summary>What stopped an approved piece of work (pack F U5, ADR-069 decision 6).</summary>
public enum PauseCause
{
    StopRuleInApprovedArtifact,
    KillSwitch,
    EmergencyStop,
    ApprovalExpiry,
    Discretionary,
    SkillBudgetChange,
    SkillCreativeChange,
}

public enum PauseOutcome
{
    /// <summary>The pause is the execution of what the owner approved; no new approval.</summary>
    ExecutesApprovedArtifact,

    /// <summary>The change is its own item, a successor with new owner acts; it never inherits the earlier approval.</summary>
    SuccessorWithNewOwnerActs,
}

public static class PauseRules
{
    public static PauseOutcome OutcomeOf(PauseCause cause) =>
        cause switch
        {
            PauseCause.StopRuleInApprovedArtifact
            or PauseCause.KillSwitch
            or PauseCause.EmergencyStop
            or PauseCause.ApprovalExpiry => PauseOutcome.ExecutesApprovedArtifact,
            _ => PauseOutcome.SuccessorWithNewOwnerActs,
        };

    public static bool NeedsNewApproval(PauseCause cause) =>
        OutcomeOf(cause) == PauseOutcome.SuccessorWithNewOwnerActs;
}
