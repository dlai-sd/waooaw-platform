// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §3, §4, §6, §9 (WC219-R001, WC219-R011 to WC219-R020)
// Constitutional basis: C-023, C-048, C-059, C-062, C-063, FD-22, ADR-068

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>The relationship every Contact Book read and write is scoped to; no query ever runs without it (no pooling, FD-22).</summary>
public readonly record struct InboxScope(Guid TenantId, Guid RelationshipId);

/// <summary>A refusal with one of <see cref="InboxCodes"/>; the code is the whole message.</summary>
public sealed class InboxException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public static class InboxCodes
{
    public const string ThreadMuted = "thread_muted";
    public const string WindowClosed = "window_closed";
    public const string ConsentMissing = "consent_missing";
    public const string MergeConflict = "merge_conflict";
    public const string ContactNotFound = "contact_not_found";
    public const string ThreadNotFound = "thread_not_found";
    public const string IdempotencyConflict = "IDEMPOTENCY_CONFLICT";
    public const string AuthorityDenied = "AUTHORITY_DENIED";
    public const string Suppressed = "SUPPRESSED";
    public const string TakeoverRequired = "takeover_required";
    public const string RequestInvalid = "request_invalid";
    public const string NotEnabled = "not_enabled";
    public const string ChannelNotConnected = "channel_not_connected";
    public const string IdentityKeyMissing = "identity_key_missing";
    public const string IllegalTransition = "illegal_transition";
    public const string ProhibitedCommitment = "prohibited_commitment";
    public const string ProposalKindUnknown = "DMA_PROPOSAL_KIND_UNKNOWN";
    public const string KindNotEnabled = "KIND_NOT_ENABLED";
    public const string RelationshipNotAccessible = "relationship_not_accessible";
}

/// <summary>The four thread states of pack J section 3. A thread state is an operational view derived from the lead state.</summary>
public static class ThreadStates
{
    public const string Open = "OPEN";
    public const string WaitingOwner = "WAITING_OWNER";
    public const string MutedByOwner = "MUTED_BY_OWNER";
    public const string Closed = "CLOSED";

    public static readonly IReadOnlySet<string> All = new HashSet<string>
    {
        Open,
        WaitingOwner,
        MutedByOwner,
        Closed,
    };
}

/// <summary>Where a contact field came from (pack B mapping): said by her, observed, inferred, or typed by the owner.</summary>
public static class Provenances
{
    public const string Said = "SAID";
    public const string Observed = "OBSERVED";
    public const string Inferred = "INFERRED";
    public const string Owner = "OWNER";

    public static readonly IReadOnlySet<string> All = new HashSet<string>
    {
        Said,
        Observed,
        Inferred,
        Owner,
    };
}

/// <summary>The closed channel list. Only <c>fake</c> has a receiver in this pack; a real channel is the Founder's connection decision.</summary>
public static class InboxChannels
{
    public const string Fake = "fake";
    public const string WhatsApp = "whatsapp";
    public const string Instagram = "instagram";
    public const string Facebook = "facebook";
    public const string Email = "email";

    public static readonly IReadOnlySet<string> All = new HashSet<string>
    {
        Fake,
        WhatsApp,
        Instagram,
        Facebook,
        Email,
    };
}

/// <summary>The consent purposes of pack I (<c>reply</c>, <c>marketing</c>, <c>reminder</c>, <c>review_ask</c>).</summary>
public static class ConsentPurposes
{
    public const string Reply = "reply";
    public const string Marketing = "marketing";
    public const string Reminder = "reminder";
    public const string ReviewAsk = "review_ask";

    /// <summary>Everything a STOP revokes. A reply to an enquiry stays allowed only while its own purpose and window hold.</summary>
    public static readonly IReadOnlyList<string> RevokedByStop = [Marketing, Reminder, ReviewAsk];

    public static readonly IReadOnlySet<string> All = new HashSet<string>
    {
        Reply,
        Marketing,
        Reminder,
        ReviewAsk,
    };
}

public static class InboxEventTypes
{
    public const string MessageReceived = "inbox.message_received";
    public const string ThreadTakenOver = "inbox.thread_taken_over";
    public const string ThreadHandedBack = "inbox.thread_handed_back";
    public const string ConsentChanged = "consent.changed";
}

public sealed record ContactIdentity(
    string Channel,
    string IdentityHash,
    string IdentityMasked,
    string Provenance
);

public sealed record ContactRecord(
    Guid ContactId,
    string? DisplayName,
    string Language,
    string Stage,
    string? LostReason,
    string SourceType,
    string? SourceRef,
    Guid? MergedInto,
    DateTimeOffset CreatedAt,
    DateTimeOffset UpdatedAt
);

/// <summary>One write of one contact field. The current value is the newest write of a key; a correction or a hide is another write.</summary>
public sealed record ContactField(
    string Key,
    string Value,
    string Provenance,
    bool Hidden,
    string? EvidenceRef,
    string WrittenBy,
    DateTimeOffset RecordedAt
);

public sealed record ThreadRecord(
    Guid ThreadId,
    Guid ContactId,
    string Channel,
    string State,
    DateTimeOffset? LastInboundAt,
    string? Summary,
    bool AssistantIntroduced,
    string? HandoverSummary,
    DateTimeOffset UpdatedAt
);

public sealed record ConsentRecord(
    Guid ConsentId,
    Guid ContactId,
    string Channel,
    string Purpose,
    string Source,
    string Basis,
    string Wording,
    string? EnquiryRef,
    DateTimeOffset RecordedAt,
    DateTimeOffset? RevokedAt
)
{
    public bool Live => RevokedAt is null;
}

public static class MergeStates
{
    public const string Proposed = "PROPOSED";
    public const string Merged = "MERGED";
    public const string Rejected = "REJECTED";
    public const string Conflict = "CONFLICT";
}

public static class MergeConfidences
{
    public const string TypedLink = "TYPED_LINK";
    public const string Weak = "WEAK";
    public const string Conflict = "CONFLICT";
}

public sealed record MergeProposalRecord(
    Guid ProposalId,
    Guid ContactA,
    Guid ContactB,
    string Evidence,
    string Confidence,
    string State,
    DateTimeOffset CreatedAt,
    DateTimeOffset? DecidedAt,
    string? DecidedBy
);

/// <summary>The current version of one enquiry's lead case; each version is also kept in the append-only history.</summary>
public sealed record LeadCaseRecord(
    Guid LeadId,
    int Version,
    Guid ContactId,
    Guid? ThreadId,
    string State,
    string? Classification,
    string SourceRef,
    DateTimeOffset RecordedAt
);

public sealed record InboxEvent(
    Guid EventId,
    string Type,
    Guid? ContactId,
    Guid? ThreadId,
    string Body,
    DateTimeOffset CreatedAt
);

public enum WebhookEventOutcome
{
    New,
    Replay,
    Conflict,
}

/// <summary>The settings of the inbox. <c>SkillEngine:InboxEnabled</c> (<c>dma_inbox_enabled</c>) is default off.</summary>
public static class InboxSettings
{
    public const string Enabled = "SkillEngine:InboxEnabled";
    public const string IdentityKey = "Inbox:IdentityHashKey";
    public const string ChannelSecretPrefix = "Inbox:Channels:";

    public static bool On(IConfiguration configuration) =>
        string.Equals(configuration[Enabled], "true", StringComparison.OrdinalIgnoreCase);
}
