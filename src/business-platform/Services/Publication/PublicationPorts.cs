// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §3, §6, §7 (WC217-R001, WC217-R012, WC217-R014, WC217-R017, WC217-R018)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>
/// The Constitutional Engine reference an executor call cites. The pre-flight mints it when the engine allows the execute step; every
/// provider-facing member takes one, so no provider call runs without it (WC217-R023). There is no pause exception: the stricter rule of
/// U13 stands until the Founder accepts ADR-069 decision 6.
/// </summary>
public sealed record ExecutorClearance(Guid DecisionRef, string Operation);

/// <summary>What the chain returns beyond pass or refuse: the clearance for the provider call, when it passed.</summary>
public sealed record PreflightOutcome(PreflightResult Result, ExecutorClearance? Clearance);

/// <summary>The chain as the publication service needs it. Executors that only need pass or refuse keep to <see cref="IExecutorPreflight"/>.</summary>
public interface IClearingPreflight : IExecutorPreflight
{
    Task<PreflightOutcome> RunWithClearanceAsync(ExecutorRequest request, CancellationToken ct);
}

/// <summary>The approved version of an item and the artifact the owner approved for it.</summary>
public sealed record PublicationApprovalFacts(
    bool IsApproved,
    int ApprovedVersionNo,
    Guid? ArtifactId,
    string? ArtifactDigest
);

public interface IPublicationApprovalReader
{
    Task<PublicationApprovalFacts> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    );
}

/// <summary>Check 2: the current policy verdict for the digest, and the dynamic checks again now.</summary>
public interface IPublicationPolicyPort
{
    Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct);
}

/// <summary>Check 3: any cost has a valid reservation. An operation that spends nothing passes.</summary>
public interface ICostReservationPort
{
    Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct);
}

/// <summary>Check 5, the part every family shares: <c>PublishAuthority</c> is read again at dispatch (C8).</summary>
public interface IPublishAuthorityReader
{
    Task<bool> IsGrantedAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>The scope target of the confirmed approval: the same platform, the same connected account and a time inside the window (C5).</summary>
public interface IScopeTargetReader
{
    Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct);
}

/// <summary>What check 6 reads. A read that fails is <see cref="KillSwitchUnknown"/>, never "not held".</summary>
public sealed record PublicationStopState(
    bool KillSwitchHeld,
    bool KillSwitchUnknown,
    bool EmergencyStop
)
{
    public static PublicationStopState Clear { get; } = new(false, false, false);

    public bool Any => KillSwitchHeld || KillSwitchUnknown || EmergencyStop;
}

public interface IPublicationStopReader
{
    Task<PublicationStopState> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        CancellationToken ct
    );
}

/// <summary>A change to the owner's item that the worker makes after reconciliation; the synchronous path leaves the item to its caller.</summary>
public sealed record PublicationSettlement(
    Guid TenantId,
    Guid RelationshipId,
    Guid SlotId,
    string ItemState,
    string? PublicationRef,
    DateTimeOffset? PublishedAt,
    string? ReceiptDigest
);

public interface IPublicationItemSettler
{
    Task SettleAsync(PublicationSettlement settlement, CancellationToken ct);
}

/// <summary>One line of the owner's timeline: ids, digests and codes only, never a caption or a token.</summary>
public sealed record PublicationTimelineEntry(
    Guid EntryId,
    Guid TenantId,
    Guid RelationshipId,
    Guid ItemId,
    Guid? ArtifactId,
    string? ArtifactDigest,
    string State,
    string? Code,
    string? PublicationRef,
    DateTimeOffset At
);

public interface IPublicationTimeline
{
    Task RecordAsync(PublicationTimelineEntry entry, CancellationToken ct);
}

/// <summary>Reads nothing and records nothing; used where no timeline is wired, so the receipt stays in the intent history.</summary>
public sealed class NoPublicationTimeline : IPublicationTimeline
{
    public Task RecordAsync(PublicationTimelineEntry entry, CancellationToken ct) =>
        Task.CompletedTask;
}

/// <summary>The item state a publication state leaves the owner's item in (pack G section 6, WC217-R014).</summary>
public static class PublicationItemStates
{
    public const string Scheduled = "SCHEDULED";
    public const string Published = "PUBLISHED";
    public const string PublishFailed = "PUBLISH_FAILED";

    /// <summary>
    /// <c>PUBLISHED</c> to <c>PUBLISHED</c>; <c>FAILED</c> to <c>PUBLISH_FAILED</c>, except an expired connection or an account that cannot
    /// publish yet, which leave the item approved and waiting for the owner to fix them; <c>RECONCILING</c>, <c>OUTCOME_UNKNOWN</c> and
    /// every state before a post exists leave it <c>SCHEDULED</c>.
    /// A post that exists stays <c>PUBLISHED</c> through correction and deletion.
    /// </summary>
    public static string Of(string publicationState, string? code = null) =>
        publicationState switch
        {
            PublicationStates.Published
            or PublicationStates.CorrectionRequired
            or PublicationStates.DeletePending
            or PublicationStates.Deleted => Published,
            PublicationStates.Failed
                when code
                    is PublicationCodes.CredentialExpired
                        or PublicationCodes.AccountUnsupported => Scheduled,
            PublicationStates.Failed => PublishFailed,
            _ => Scheduled,
        };
}

/// <summary>Codes of this pipeline that the shared set does not name. The shared closed set stays as written.</summary>
public static class MetaPublishCodes
{
    public const string ContentRejected = "content_rejected";
    public const string ConfigIssue = "config_issue";
    public const string ContainerInProgress = "CONTAINER_IN_PROGRESS";
    public const string ContainerExpired = "CONTAINER_EXPIRED";
    public const string LateSuccessEvidence = "LATE_SUCCESS_EVIDENCE";
    public const string EvidenceVerificationRequired = "CE_EVIDENCE_VERIFICATION_REQUIRED";
    public const string AllowanceReached = "allowance_reached";

    public const string PagePublishingAuthorizationMessage =
        "Complete Page Publishing Authorization on your Facebook Page, then try again.";
}

/// <summary>Configuration key <c>Publication:Enabled</c>; absent means off.</summary>
public sealed record PublicationOptions(bool Enabled)
{
    public const string EnabledKey = "Publication:Enabled";

    public static PublicationOptions From(IConfiguration configuration) =>
        new(string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase));
}

/// <summary>How long and how often the inline status poll runs before the intent waits in <c>RECONCILING</c>. Code constants, not settings.</summary>
public sealed record PublicationTiming(
    int InlinePolls,
    TimeSpan InlinePollInterval,
    TimeSpan ContainerLife,
    TimeSpan ReconcileGiveUp
)
{
    public static PublicationTiming Default { get; } =
        new(3, TimeSpan.FromSeconds(2), TimeSpan.FromHours(24), TimeSpan.FromHours(24));

    /// <summary>The wait between inline polls; replaced in tests so no real time passes.</summary>
    public Func<TimeSpan, CancellationToken, Task> Delay { get; init; } =
        (interval, ct) => Task.Delay(interval, ct);
}

/// <summary>What the owner's publish route hands to the pipeline for an Instagram post.</summary>
public sealed record PublicationCommand(
    Guid TenantId,
    Guid RelationshipId,
    Guid ActorId,
    Guid ContentItemId,
    Guid SlotId,
    int ContentVersion,
    string PlatformId,
    DateOnly SlotDate,
    string AccountId,
    string Caption,
    JsonElement Media
);

/// <summary>The result the route acts on. <c>RewriteReason</c> is the provider's refusal returned for a rewrite and a new check.</summary>
public sealed record PublicationOutcome(
    ExecutorReceipt Receipt,
    string ItemState,
    string? OwnerMessage,
    string? RewriteReason
)
{
    public bool Published => Receipt.State == PublicationStates.Published;
}

public interface IPublicationService
{
    bool Enabled { get; }

    Task<PublicationOutcome> PublishInstagramAsync(
        PublicationCommand command,
        CancellationToken ct
    );
}
