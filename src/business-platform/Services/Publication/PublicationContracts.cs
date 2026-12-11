// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §3, §4.1, §4.2, §6 (WC217-R001, WC217-R014, WC217-R023 to WC217-R026)
// Implements: architecture/reference/components/dma-executors-pack.md §2, §2.2 (operations, effect classes, one SandboxGuard, one CE action type)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>The closed effect classes of ADR-069 decision 1 (executors pack section 2.2).</summary>
public static class EffectClasses
{
    public const string PublicPost = "PUBLIC_POST";
    public const string PublicRecordEdit = "PUBLIC_RECORD_EDIT";
    public const string PublicReply = "PUBLIC_REPLY";
    public const string DirectMessage = "DIRECT_MESSAGE";
    public const string Spend = "SPEND";
    public const string MoneyRequest = "MONEY_REQUEST";
    public const string Reservation = "RESERVATION";
}

/// <summary>
/// The closed <c>operation</c> values of the admitted set, each mapped to exactly one effect class. Anything outside the set is refused
/// before any provider call (WC217-R025). <c>instagram.delete_content</c> stays specified and is not admitted (ADR-069). WC-218 adds the
/// four paid advertising operations of the executors pack section 2.2, all <c>SPEND</c>; <c>meta.ads.boost.pause</c> is the one operation
/// with a name of a pause, admitted under the ordinary decision rule: the safe-direction exception of ADR-069 decision 6 is a separate,
/// default-off path in the advertising executor, not a property of the operation.
/// </summary>
public static class ExecutorOperations
{
    public const string InstagramPostContent = "instagram.post_content";
    public const string FacebookPostText = "facebook.post_text";
    public const string GbpPostCreate = "gbp.post.create";
    public const string GbpProfileUpdate = "gbp.profile.update";
    public const string GbpReviewReply = "gbp.review.reply";
    public const string BookingHold = "booking.hold";
    public const string BookingConfirm = "booking.confirm";
    public const string BookingCancel = "booking.cancel";
    public const string PaymentLinkCreate = "payment.link.create";
    public const string AdsBoostCreate = "meta.ads.boost.create";
    public const string AdsBoostActivate = "meta.ads.boost.activate";
    public const string AdsBoostPause = "meta.ads.boost.pause";
    public const string AdsBudgetUpdate = "meta.ads.budget.update";
    public const string EmailSend = "email.send";
    public const string InstagramCommentReply = "instagram.comment.reply";
    public const string FacebookCommentReply = "facebook.comment.reply";
    public const string MetaPrivateReplySend = "meta.private_reply.send";
    public const string InstagramDmReply = "instagram.dm.reply";
    public const string FacebookMessengerReply = "facebook.messenger.reply";
    public const string WhatsAppSessionReply = "whatsapp.session.reply";
    public const string WhatsAppTemplateSend = "whatsapp.template.send";

    public static readonly IReadOnlyDictionary<string, string> EffectClassOf = new Dictionary<
        string,
        string
    >
    {
        [InstagramPostContent] = EffectClasses.PublicPost,
        [FacebookPostText] = EffectClasses.PublicPost,
        [GbpPostCreate] = EffectClasses.PublicPost,
        [GbpProfileUpdate] = EffectClasses.PublicRecordEdit,
        [GbpReviewReply] = EffectClasses.PublicReply,
        [BookingHold] = EffectClasses.Reservation,
        [BookingConfirm] = EffectClasses.Reservation,
        [BookingCancel] = EffectClasses.Reservation,
        [PaymentLinkCreate] = EffectClasses.MoneyRequest,
        [AdsBoostCreate] = EffectClasses.Spend,
        [AdsBoostActivate] = EffectClasses.Spend,
        [AdsBoostPause] = EffectClasses.Spend,
        [AdsBudgetUpdate] = EffectClasses.Spend,
        [EmailSend] = EffectClasses.DirectMessage,
        [InstagramCommentReply] = EffectClasses.PublicReply,
        [FacebookCommentReply] = EffectClasses.PublicReply,
        [MetaPrivateReplySend] = EffectClasses.DirectMessage,
        [InstagramDmReply] = EffectClasses.DirectMessage,
        [FacebookMessengerReply] = EffectClasses.DirectMessage,
        [WhatsAppSessionReply] = EffectClasses.DirectMessage,
        [WhatsAppTemplateSend] = EffectClasses.DirectMessage,
    };

    public static bool IsAdmitted(string? operation) =>
        operation is not null && EffectClassOf.ContainsKey(operation);
}

/// <summary>One sandbox family per connector family and its target kind (executors pack section 2.2).</summary>
public static class SandboxFamilies
{
    public const string MetaPublish = "META_PUBLISH";
    public const string GoogleProfile = "GOOGLE_PROFILE";
    public const string Email = "EMAIL";
    public const string Ads = "ADS";
    public const string Payment = "PAYMENT";
    public const string Messaging = "MESSAGING";
}

public static class SandboxTargetKinds
{
    public const string Account = "ACCOUNT";
    public const string GbpLocation = "GBP_LOCATION";
    public const string PayeeAccount = "PAYEE_ACCOUNT";
    public const string AdAccount = "AD_ACCOUNT";
    public const string RecipientDomain = "RECIPIENT_DOMAIN";
    public const string AddressHash = "ADDRESS_HASH";
    public const string Number = "NUMBER";
}

public sealed record SandboxVerdict(bool Allowed, string? Code);

/// <summary>
/// <c>SandboxGuard.Check(family, targetKind, targetRef)</c>: on by default for every family in every environment; an absent or
/// unreadable setting means on; refuses with <c>SANDBOX_ONLY</c> for a target outside the family's allow-list (WC217-R024).
/// </summary>
public interface ISandboxGuard
{
    Task<SandboxVerdict> CheckAsync(
        string family,
        string targetKind,
        string targetRef,
        CancellationToken ct
    );
}

/// <summary>The publication state machine of pack G section 6.</summary>
public static class PublicationStates
{
    public const string Requested = "REQUESTED";
    public const string Validating = "VALIDATING";
    public const string Blocked = "BLOCKED";
    public const string Accepted = "ACCEPTED";
    public const string Dispatching = "DISPATCHING";
    public const string Reconciling = "RECONCILING";
    public const string Published = "PUBLISHED";
    public const string Failed = "FAILED";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
    public const string Stopped = "STOPPED";
    public const string CorrectionRequired = "CORRECTION_REQUIRED";
    public const string DeletePending = "DELETE_PENDING";
    public const string Deleted = "DELETED";
}

/// <summary>The closed publication error set and the pre-flight codes (pack G sections 3 and 9; executors pack section 2).</summary>
public static class PublicationCodes
{
    public const string InvalidRequest = "INVALID_REQUEST";
    public const string IdempotencyConflict = "IDEMPOTENCY_CONFLICT";
    public const string NotConfigured = "NOT_CONFIGURED";
    public const string CredentialExpired = "CREDENTIAL_EXPIRED";
    public const string ScopeInsufficient = "SCOPE_INSUFFICIENT";
    public const string AccountUnsupported = "ACCOUNT_UNSUPPORTED";
    public const string CapabilityStale = "CAPABILITY_STALE";
    public const string RateLimited = "RATE_LIMITED";
    public const string ProviderUnavailable = "PROVIDER_UNAVAILABLE";
    public const string OutcomeUnknown = "OUTCOME_UNKNOWN";
    public const string Stopped = "STOPPED";
    public const string NotApproved = "NOT_APPROVED";
    public const string DigestMismatch = "DIGEST_MISMATCH";
    public const string SandboxOnly = "SANDBOX_ONLY";
    public const string ScopeTargetChanged = "SCOPE_TARGET_CHANGED";
    public const string PublishAuthorityMissing = "PUBLISH_AUTHORITY_MISSING";
    public const string KillSwitch = "kill_switch";
    public const string KillSwitchUnknown = "kill_switch_unknown";
    public const string NeedsConnection = "needs_connection";
    public const string NeedsRepair = "needs_repair";
    public const string ScopeMissing = "scope_missing";
    public const string PolicyBlocked = "policy_blocked";
    public const string OperationNotAdmitted = "OPERATION_NOT_ADMITTED";
}

/// <summary>
/// What every executor hands to the pre-flight and to its provider client. <c>Rendering</c> is the exact approved content the artifact
/// digest covers. <c>IdempotencyKey</c> and <c>CanonicalRequestDigest</c> make the request repeatable.
/// </summary>
public sealed record ExecutorRequest(
    Guid TenantId,
    Guid RelationshipId,
    Guid ActorId,
    Guid ItemId,
    int ItemVersion,
    string Family,
    string Operation,
    string TargetKind,
    string TargetRef,
    string ArtifactDigest,
    string IdempotencyKey,
    string CanonicalRequestDigest,
    DateTimeOffset Deadline,
    JsonElement Rendering
);

/// <summary>A receipt carries only state, an opaque provider correlation, an opaque reference, a verified time and a digest.</summary>
public sealed record ExecutorReceipt(
    string State,
    string? ProviderCorrelation,
    string? PublicationRef,
    DateTimeOffset? VerifiedAt,
    string? ReceiptDigest,
    string? Code
);

public sealed record PreflightResult(bool Passed, string? Code)
{
    public static PreflightResult Pass { get; } = new(true, null);

    public static PreflightResult Refuse(string code) => new(false, code);
}

/// <summary>
/// The seven checks in order (pack G section 3): 1 approved version and both owner records and the CE step, 2 policy verdict and dynamic
/// rechecks, 3 cost reservation, 4 connection readiness, 5 slot, sandbox guard, scope target and publish authority, 6 kill switch and
/// emergency stop, 7 idempotency. The first failure stops with its code. Checks 4 and 5 differ per family through
/// <see cref="IFamilyPreflight"/>.
/// </summary>
public interface IExecutorPreflight
{
    Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct);
}

/// <summary>The family-specific part of checks 4 and 5; one registration per family.</summary>
public interface IFamilyPreflight
{
    string Family { get; }

    /// <summary>Check 4: the connection is ready for this operation with the scopes it needs.</summary>
    Task<PreflightResult> CheckConnectionAsync(ExecutorRequest request, CancellationToken ct);

    /// <summary>Check 5 for the family: the target is the confirmed one and the family's <see cref="ISandboxGuard"/> allows it.</summary>
    Task<PreflightResult> CheckTargetAsync(ExecutorRequest request, CancellationToken ct);
}

public sealed record PublicationIntent(
    Guid IntentId,
    Guid TenantId,
    Guid RelationshipId,
    string Family,
    string Operation,
    string IdempotencyKey,
    string RequestDigest,
    string State,
    string? StepRef,
    string? ProviderCorrelation,
    string? PublicationRef,
    string? ReceiptDigest,
    string? Code,
    DateTimeOffset CreatedAt,
    DateTimeOffset UpdatedAt
);

public sealed class IdempotencyConflictException()
    : Exception(PublicationCodes.IdempotencyConflict);

/// <summary>
/// The one intent store for every executor, unique on <c>(tenant, idempotency key)</c>. <c>BeginAsync</c> returns the existing intent when
/// the same key and digest come again, and throws <see cref="IdempotencyConflictException"/> for the same key with another digest, before
/// any provider call. <c>StepRef</c> holds the provider step already created (for example an Instagram container id) so a resume never
/// repeats it.
/// </summary>
public interface IPublicationIntentStore
{
    Task<(PublicationIntent Intent, bool Created)> BeginAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        string idempotencyKey,
        string requestDigest,
        CancellationToken ct
    );

    Task SaveAsync(PublicationIntent intent, CancellationToken ct);

    Task<PublicationIntent?> FindAsync(Guid tenantId, string idempotencyKey, CancellationToken ct);

    Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
        string family,
        CancellationToken ct
    );
}
