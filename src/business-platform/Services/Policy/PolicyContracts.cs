// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.2, §5.1, §5.2, §7 (WC216-R013, WC216-R014)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>The four verdicts in strictness order: the strictest check result wins (pack I section 4.2).</summary>
public enum PolicyVerdict
{
    Allow = 0,
    AllowWithChanges = 1,
    HoldForOwner = 2,
    Block = 3,
}

public static class PolicyVerdicts
{
    public static string Wire(PolicyVerdict verdict) =>
        verdict switch
        {
            PolicyVerdict.Allow => "ALLOW",
            PolicyVerdict.AllowWithChanges => "ALLOW_WITH_CHANGES",
            PolicyVerdict.HoldForOwner => "HOLD_FOR_OWNER",
            _ => "BLOCK",
        };

    /// <summary>BLOCK over HOLD_FOR_OWNER over ALLOW_WITH_CHANGES over ALLOW; an empty set is Allow.</summary>
    public static PolicyVerdict Strictest(IEnumerable<PolicyVerdict> verdicts) =>
        verdicts.Aggregate(PolicyVerdict.Allow, (left, right) => left >= right ? left : right);
}

/// <summary>One finding of a check: <c>Result</c> is <c>pass</c>, <c>fail</c> or <c>unavailable</c>.</summary>
public sealed record PolicyFinding(
    string CheckId,
    string Result,
    string? Rule,
    string? Suggestion,
    string? Code
);

public sealed record RequiredChange(string From, string To);

public sealed record PolicyAlternative(string Type, string? TemplateId);

/// <summary>The one-screen summary and actions for <c>HOLD_FOR_OWNER</c>.</summary>
public sealed record PolicyHandover(string Summary, IReadOnlyList<string> Actions);

/// <summary>What one check returns. <c>NotBefore</c> is the next allowed time when the check moved the send.</summary>
public sealed record CheckOutcome(
    string CheckId,
    PolicyVerdict Verdict,
    IReadOnlyList<PolicyFinding> Findings,
    IReadOnlyList<RequiredChange> RequiredChanges,
    IReadOnlyList<PolicyAlternative> Alternatives,
    PolicyHandover? Handover = null,
    DateTimeOffset? NotBefore = null
)
{
    public static CheckOutcome Pass(string checkId) =>
        new(
            checkId,
            PolicyVerdict.Allow,
            [new PolicyFinding(checkId, "pass", null, null, null)],
            [],
            []
        );

    public static CheckOutcome Fail(
        string checkId,
        PolicyVerdict verdict,
        string rule,
        string? code = null,
        string? suggestion = null,
        IReadOnlyList<RequiredChange>? changes = null,
        IReadOnlyList<PolicyAlternative>? alternatives = null,
        PolicyHandover? handover = null,
        DateTimeOffset? notBefore = null
    ) =>
        new(
            checkId,
            verdict,
            [new PolicyFinding(checkId, "fail", rule, suggestion, code)],
            changes ?? [],
            alternatives ?? [],
            handover,
            notBefore
        );

    /// <summary>A check or its source of truth could not answer: the item is held, never allowed (pack I section 8).</summary>
    public static CheckOutcome Unavailable(string checkId, string code) =>
        new(
            checkId,
            PolicyVerdict.HoldForOwner,
            [new PolicyFinding(checkId, "unavailable", null, null, code)],
            [],
            []
        );
}

/// <summary>
/// The request of section 5.1. <c>Content</c> is the artifact's exact JSON; <c>Text</c> is the message or post text inside it.
/// <c>Purpose</c> is <c>reply</c>, <c>marketing</c>, <c>reminder</c> or <c>review_ask</c>; <c>Operation</c> names the action type for
/// <c>action.optin</c> (for example <c>GOOGLE_REVIEW_REPLY</c>). <c>RequestId</c> binds a classifier result to this request (WC216-R004).
/// </summary>
public sealed record PolicyCheckRequest(
    Guid TenantId,
    Guid RelationshipId,
    Guid ArtifactId,
    string ArtifactDigest,
    string RequestId,
    string Kind,
    string Channel,
    string? ContactId,
    string Language,
    string Text,
    string? Domain,
    string? Purpose,
    string? Operation,
    DateTimeOffset When,
    JsonElement Content
);

/// <summary>
/// A published rule set (pack I section 4.3). <c>CounselStatus</c> is <c>NOT_REVIEWED</c> or <c>REVIEWED</c>; a rule set without it is
/// refused at load and <c>NOT_REVIEWED</c> applies the stricter interim defaults. <c>Body</c> sections the checks read (all data, never code):
/// <c>channelWindows</c> {whatsappHours, instagramPrivateReplyHours}; <c>sendWindows</c> {marketing{start,end}, reminder{start,end},
/// timeZone}; <c>frequencyCaps</c> {marketingPer7Days, marketingPer30Days, remindersPerBooking, reviewAsksPerService,
/// reviewRemindersPerService}; <c>pilotAllowList</c> [contactId]; <c>claims</c> {&lt;domain&gt;: {prohibited[], rewrites[]}};
/// <c>aiLabel</c>; <c>voice</c>; <c>email</c> {ownAuthenticatedDomains[]}.
/// </summary>
public sealed record PolicyRuleSet(
    string Name,
    string Version,
    string? CounselStatus,
    JsonElement Body
)
{
    public bool Reviewed => string.Equals(CounselStatus, "REVIEWED", StringComparison.Ordinal);
}

/// <summary>One check. <c>Dynamic</c> checks depend on time or a revocable grant and are re-run at dispatch (section 4.4).</summary>
public interface IPolicyCheck
{
    string Id { get; }
    bool Dynamic { get; }
    Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    );
}

/// <summary>Where a consent entry came from; an imported list or the owner's declaration never yields one (interim rule 4).</summary>
public static class ConsentSources
{
    public const string ContactOptIn = "CONTACT_OPT_IN";
    public const string CustomerInitiatedEnquiry = "CUSTOMER_INITIATED_ENQUIRY";
    public const string ImportedList = "IMPORTED_LIST";
    public const string OwnerDeclaration = "OWNER_DECLARATION";
}

public sealed record ConsentEntry(
    string ContactId,
    string Channel,
    string Purpose,
    string Source,
    bool Live,
    string? EnquiryRef,
    DateTimeOffset GrantedAt
);

/// <summary>Implemented by group J (WC-219); fakes until then. A <c>null</c> answer means the source is unavailable.</summary>
public interface IConsentReader
{
    Task<IReadOnlyList<ConsentEntry>?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    );
}

public sealed record ContactThread(
    DateTimeOffset? LastInboundAt,
    bool AssistantIntroduced,
    bool InOwnerHandover,
    bool StopReceived,
    IReadOnlyList<DateTimeOffset> MarketingSends,
    IReadOnlyList<DateTimeOffset> ReminderSends
);

/// <summary>Implemented by group J; <c>null</c> means unavailable.</summary>
public interface IContactThreadReader
{
    Task<ContactThread?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    );
}

/// <summary>The owner's grants and revocations of an operation, from CE evidence <c>EXECUTOR_PERMISSION_GRANT</c> and <c>_REVOKE</c>.</summary>
public interface IActionPermissionReader
{
    /// <summary>True granted, false never granted or revoked, null unavailable.</summary>
    Task<bool?> IsGrantedAsync(
        Guid tenantId,
        Guid relationshipId,
        string operation,
        CancellationToken ct
    );
}

/// <summary>A written, revocable likeness consent reference for a real person's face, voice or words; none exists before group J.</summary>
public interface ILikenessConsentReader
{
    /// <summary>True only for a live reference; false none or revoked; null unavailable.</summary>
    Task<bool?> HasLiveConsentAsync(
        Guid tenantId,
        Guid relationshipId,
        string consentRef,
        CancellationToken ct
    );
}
