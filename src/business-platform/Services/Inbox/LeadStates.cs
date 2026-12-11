// Implements: architecture/reference/components/dma-demand-search-lifecycle-and-advanced-solution-contract.md §7.5; dma-group-j-inbox-contact-build-pack.md §3 (WC219-R001, WC219-R006, WC219-R016, WC219-R020)
// Constitutional basis: C-001, C-041, C-059, C-063, C-078, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>The 27 lead states of contract 7.5, written exactly as the contract names them (the Python <c>LeadState</c> carries the same list).</summary>
public static class LeadStates
{
    public const string Captured = "CAPTURED";
    public const string AcknowledgementPending = "ACKNOWLEDGEMENT_PENDING";
    public const string Spam = "SPAM";
    public const string Invalid = "INVALID";
    public const string Duplicate = "DUPLICATE";
    public const string Suppressed = "SUPPRESSED";
    public const string Acknowledged = "ACKNOWLEDGED";
    public const string Escalated = "ESCALATED";
    public const string Expired = "EXPIRED";
    public const string QualificationPending = "QUALIFICATION_PENDING";
    public const string Qualified = "QUALIFIED";
    public const string Unqualified = "UNQUALIFIED";
    public const string NeedsInput = "NEEDS_INPUT";
    public const string HumanTakeover = "HUMAN_TAKEOVER";
    public const string RoutingPending = "ROUTING_PENDING";
    public const string Routed = "ROUTED";
    public const string BookingPending = "BOOKING_PENDING";
    public const string Booked = "BOOKED";
    public const string HandedOff = "HANDED_OFF";
    public const string NurturePending = "NURTURE_PENDING";
    public const string Nurturing = "NURTURING";
    public const string Failed = "FAILED";

    /// <summary>Operational: what routing or booking did cannot be proven; reconcile, never retry blind.</summary>
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
    public const string Won = "WON";
    public const string Lost = "LOST";
    public const string NoResponse = "NO_RESPONSE";

    /// <summary>Commercial: the enquiry ended and nobody knows whether it was won.</summary>
    public const string UnknownOutcome = "UNKNOWN_OUTCOME";

    public static readonly IReadOnlyList<string> All =
    [
        Captured,
        AcknowledgementPending,
        Spam,
        Invalid,
        Duplicate,
        Suppressed,
        Acknowledged,
        Escalated,
        Expired,
        QualificationPending,
        Qualified,
        Unqualified,
        NeedsInput,
        HumanTakeover,
        RoutingPending,
        Routed,
        BookingPending,
        Booked,
        HandedOff,
        NurturePending,
        Nurturing,
        Failed,
        OutcomeUnknown,
        Won,
        Lost,
        NoResponse,
        UnknownOutcome,
    ];

    private static readonly string[] Ended = [Won, Lost, NoResponse, UnknownOutcome, Suppressed];

    /// <summary>
    /// Section 7.5 exactly. A state with no entry (<c>ESCALATED</c>, <c>EXPIRED</c>, <c>FAILED</c>, <c>HUMAN_TAKEOVER</c>,
    /// <c>NEEDS_INPUT</c>, <c>UNQUALIFIED</c>, <c>OUTCOME_UNKNOWN</c> and the terminal ones) has no exit until the contract lists one.
    /// </summary>
    public static readonly IReadOnlyDictionary<string, IReadOnlySet<string>> Transitions =
        new Dictionary<string, IReadOnlySet<string>>
        {
            [Captured] = Set(AcknowledgementPending, Spam, Invalid, Duplicate, Suppressed),
            [AcknowledgementPending] = Set(Acknowledged, Escalated, Expired),
            [Acknowledged] = Set(QualificationPending, HumanTakeover, Suppressed),
            [QualificationPending] = Set(Qualified, Unqualified, NeedsInput, HumanTakeover),
            [Qualified] = Set(RoutingPending, NurturePending, HumanTakeover),
            [RoutingPending] = Set(Routed, BookingPending, Failed, OutcomeUnknown),
            [BookingPending] = Set(Booked, HandedOff, Failed, OutcomeUnknown),
            [NurturePending] = Set(Nurturing, Suppressed, Expired),
            [Routed] = Set(Ended),
            [Booked] = Set(Ended),
            [HandedOff] = Set(Ended),
            [Nurturing] = Set(Ended),
        };

    private static HashSet<string> Set(params string[] values) => [.. values];

    public static bool IsKnown(string state) => All.Contains(state);

    public static bool IsLegal(string from, string to) =>
        Transitions.TryGetValue(from, out var targets) && targets.Contains(to);
}

/// <summary>The seven takeover classes and the prohibited commitments of contract 7.5 (the Python module carries the same lists).</summary>
public static class LeadRules
{
    public static readonly IReadOnlySet<string> TakeoverClasses = new HashSet<string>
    {
        "SENSITIVE",
        "DISPUTED",
        "HIGH_VALUE",
        "COMPLAINT",
        "APPARENT_MINOR",
        "UNSUPPORTED_DOMAIN",
        "OUTSIDE_AUTHORITY",
    };

    public static readonly IReadOnlySet<string> ProhibitedCommitments = new HashSet<string>
    {
        "PRICE",
        "LEGAL",
        "CLINICAL",
        "INVENTORY",
        "ELIGIBILITY",
        "CREDIT",
        "SERVICE_GUARANTEE",
    };

    /// <summary>The states a takeover-class case may still move to: the hand-over itself, the acknowledgement that must not be skipped, and suppression.</summary>
    public static readonly IReadOnlySet<string> TakeoverSafeTargets = new HashSet<string>
    {
        LeadStates.AcknowledgementPending,
        LeadStates.Acknowledged,
        LeadStates.HumanTakeover,
        LeadStates.Suppressed,
    };
}

/// <summary>
/// The table of pack J section 3: the thread state is derived from the lead state and adds no transition. Every one of the 27 states is
/// mapped; <c>HUMAN_TAKEOVER</c> is <c>MUTED_BY_OWNER</c> once the owner is active and <c>WAITING_OWNER</c> while her decision is pending.
/// </summary>
public static class LeadThreadMap
{
    private static readonly IReadOnlyDictionary<string, string> Map = BuildMap();

    private static Dictionary<string, string> BuildMap()
    {
        var map = new Dictionary<string, string>();
        foreach (
            var state in new[]
            {
                LeadStates.Captured,
                LeadStates.AcknowledgementPending,
                LeadStates.Acknowledged,
                LeadStates.QualificationPending,
                LeadStates.NeedsInput,
                LeadStates.Qualified,
                LeadStates.Unqualified,
                LeadStates.RoutingPending,
                LeadStates.Routed,
                LeadStates.BookingPending,
                LeadStates.Booked,
                LeadStates.HandedOff,
                LeadStates.NurturePending,
                LeadStates.Nurturing,
                LeadStates.OutcomeUnknown,
            }
        )
            map[state] = ThreadStates.Open;
        foreach (
            var state in new[] { LeadStates.HumanTakeover, LeadStates.Escalated, LeadStates.Failed }
        )
            map[state] = ThreadStates.WaitingOwner;
        foreach (
            var state in new[]
            {
                LeadStates.Won,
                LeadStates.Lost,
                LeadStates.NoResponse,
                LeadStates.UnknownOutcome,
                LeadStates.Suppressed,
                LeadStates.Expired,
                LeadStates.Spam,
                LeadStates.Invalid,
                LeadStates.Duplicate,
            }
        )
            map[state] = ThreadStates.Closed;
        return map;
    }

    /// <summary>The thread state for a lead state. A state with no mapping is a design stop, never a default (U1).</summary>
    public static string ThreadStateFor(string leadState, bool ownerActive = false) =>
        leadState == LeadStates.HumanTakeover && ownerActive ? ThreadStates.MutedByOwner
        : Map.TryGetValue(leadState, out var thread) ? thread
        : throw new InvalidOperationException($"lead state {leadState} has no thread mapping");

    public static bool IsMapped(string leadState) => Map.ContainsKey(leadState);
}
