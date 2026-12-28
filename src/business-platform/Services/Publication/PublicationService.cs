// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §3, §4.3, §6, §7 (WC217-R002 to WC217-R009, WC217-R012, WC217-R014, WC217-R017, WC217-R018, WC217-R021, WC217-R022, WC218-R032)
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>What the pipeline needs beyond the request to name the owner's slot and the approved artifact on the timeline and the item.</summary>
public sealed record PublicationContext(Guid SlotId, Guid ArtifactId);

/// <summary>
/// The provider step already made, kept in <c>step_ref</c> of the intent so a resume never repeats it: the container id, the connection it
/// was made on, the Constitutional Engine reference of the step, and whether <c>media_publish</c> was started. <c>PublishAttempted</c> is
/// written before the publish call, so a crash after it can only be read, never published again.
/// </summary>
public sealed record MetaPublishStep(
    Guid ConnectionId,
    string ContainerId,
    DateTimeOffset ContainerCreatedAt,
    int Attempt,
    bool PublishAttempted,
    string? MediaId,
    Guid DecisionRef,
    Guid SlotId,
    Guid ItemId,
    int ItemVersion,
    Guid ArtifactId,
    string ArtifactDigest
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public string Serialize() => JsonSerializer.Serialize(this, Json);

    public static MetaPublishStep? Parse(string? value)
    {
        if (string.IsNullOrWhiteSpace(value))
            return null;
        try
        {
            return JsonSerializer.Deserialize<MetaPublishStep>(value, Json);
        }
        catch (JsonException)
        {
            return null;
        }
    }
}

/// <summary>The plain words the owner reads for a code. A code with no words here is shown by the route's own refusal.</summary>
public static class PublicationOwnerMessages
{
    public static string? For(string? code) =>
        code switch
        {
            PublicationCodes.SandboxOnly =>
                "Publishing is limited to test accounts in this environment.",
            PublicationCodes.NotApproved or PublicationCodes.DigestMismatch =>
                "This post changed after you approved it. Approve the new version.",
            PublicationCodes.CredentialExpired or PublicationCodes.NeedsRepair =>
                "Your Instagram connection needs refreshing before WAOOAW can post. Your post is ready and waiting.",
            PublicationCodes.AccountUnsupported =>
                MetaPublishCodes.PagePublishingAuthorizationMessage,
            PublicationCodes.Stopped
            or PublicationCodes.KillSwitch
            or PublicationCodes.KillSwitchUnknown =>
                "Publishing is stopped, so nothing was posted.",
            PublicationCodes.ScopeTargetChanged =>
                "The account or the day changed since you confirmed it. Confirm it again.",
            MetaPublishCodes.ContainerInProgress =>
                "Instagram is still preparing your post. WAOOAW will check again and post it once.",
            _ => null,
        };
}

/// <summary>
/// The publish pipeline for the Instagram post: idempotency first, the seven pre-flight checks, the provider steps with the container id
/// stored before anything else, and a receipt of state, opaque references, a time and a digest. Nothing is published twice: a repeat of
/// the same request returns the stored receipt, a failure after the container resumes from its id, a timeout waits in
/// <c>RECONCILING</c> and is only ever read (WC217-R003, R005, R006, R008). The owner's item is left to the caller on this path.
/// </summary>
public sealed class PublicationService(
    IPublicationIntentStore store,
    IClearingPreflight preflight,
    IMetaPublishConnection meta,
    IMediaDeliveryUrlService media,
    ICapabilityRuleSource rules,
    IPublicationApprovalReader approvals,
    PublicationReconciler reconciler,
    IPublicationTimeline timeline,
    PublicationOptions options,
    TimeProvider clock,
    PublicationTiming? timing = null,
    ILogger<PublicationService>? logger = null,
    Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder? executions = null
) : IPublicationService
{
    private static readonly JsonElement NoAssets = JsonDocument.Parse("[]").RootElement.Clone();

    private PublicationTiming Timing => timing ?? PublicationTiming.Default;

    public bool Enabled => options.Enabled;

    public async Task<PublicationOutcome> PublishInstagramAsync(
        PublicationCommand command,
        CancellationToken ct
    )
    {
        var facts = await approvals.ReadAsync(
            command.TenantId,
            command.RelationshipId,
            command.ContentItemId,
            command.ContentVersion,
            ct
        );
        if (
            !facts.IsApproved
            || facts.ArtifactId is not { } artifactId
            || facts.ArtifactDigest is null
        )
            return Refused(PublicationCodes.NotApproved);
        var request = BuildRequest(command, facts.ArtifactDigest);
        return await PublishAsync(request, new PublicationContext(command.SlotId, artifactId), ct);
    }

    public async Task<PublicationOutcome> PublishAsync(
        ExecutorRequest request,
        PublicationContext context,
        CancellationToken ct
    )
    {
        if (!Enabled)
            return Refused(PublicationCodes.NotConfigured);
        if (
            request.Family != SandboxFamilies.MetaPublish
            || request.Operation != ExecutorOperations.InstagramPostContent
        )
            return Refused(PublicationCodes.OperationNotAdmitted);

        PublicationIntent intent;
        bool created;
        try
        {
            (intent, created) = await store.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                request.Family,
                request.Operation,
                request.IdempotencyKey,
                request.CanonicalRequestDigest,
                ct
            );
        }
        catch (IdempotencyConflictException)
        {
            return Refused(PublicationCodes.IdempotencyConflict);
        }

        if (!created)
        {
            // A repeat is answered from the stored receipt; only an intent that never reached the provider's publish step runs again.
            var earlier = MetaPublishStep.Parse(intent.StepRef);
            var resumable =
                intent.State
                    is PublicationStates.Requested
                        or PublicationStates.Validating
                        or PublicationStates.Blocked
                        or PublicationStates.Accepted
                        or PublicationStates.Stopped
                        or PublicationStates.Dispatching
                        or PublicationStates.Reconciling
                || (
                    intent.State == PublicationStates.Failed
                    && intent.Code
                        is PublicationCodes.CredentialExpired
                            or PublicationCodes.AccountUnsupported
                );
            if (!resumable)
                return OutcomeOf(intent);
            if (earlier is { PublishAttempted: true })
                return OutcomeOf(await reconciler.ReconcileAsync(intent, ct));
        }

        intent = await SaveAsync(
            intent with
            {
                State = PublicationStates.Validating,
                Code = null,
            },
            ct
        );
        var checks = await preflight.RunWithClearanceAsync(request, ct);
        if (!checks.Result.Passed || checks.Clearance is null)
        {
            var code = checks.Result.Code ?? PublicationCodes.NotConfigured;
            var stopped =
                code == PublicationCodes.Stopped
                || code == PublicationCodes.KillSwitch
                || code == PublicationCodes.KillSwitchUnknown;
            intent = await SaveAsync(
                intent with
                {
                    State = stopped ? PublicationStates.Stopped : PublicationStates.Blocked,
                    Code = code,
                },
                ct
            );
            await RecordTimelineAsync(request, context, intent, ct);
            return OutcomeOf(intent);
        }

        intent = await SaveAsync(intent with { State = PublicationStates.Accepted }, ct);
        intent = await SaveAsync(intent with { State = PublicationStates.Dispatching }, ct);
        return await DispatchAsync(intent, request, context, checks.Clearance, ct);
    }

    private async Task<PublicationOutcome> DispatchAsync(
        PublicationIntent intent,
        ExecutorRequest request,
        PublicationContext context,
        ExecutorClearance clearance,
        CancellationToken ct
    )
    {
        var rendering = InstagramRendering.Read(request.Rendering);
        var invalid = InstagramRenderingValidator.Validate(
            rendering,
            rules.Current,
            clock.GetUtcNow()
        );
        if (rendering is null || invalid is not null)
            return await BlockAsync(
                intent,
                request,
                context,
                invalid ?? PublicationCodes.InvalidRequest,
                ct
            );
        var readiness = await meta.GetReadinessAsync(request.TenantId, request.TargetRef, ct);
        if (
            readiness.State != MetaReadinessStates.Ready
            || readiness.ConnectionId is not { } connectionId
        )
            return await BlockAsync(
                intent,
                request,
                context,
                readiness.State switch
                {
                    MetaReadinessStates.NeedsRepair => PublicationCodes.NeedsRepair,
                    MetaReadinessStates.ScopeMissing => PublicationCodes.ScopeMissing,
                    _ => PublicationCodes.NeedsConnection,
                },
                ct
            );

        var current = intent;
        var step = MetaPublishStep.Parse(intent.StepRef);
        try
        {
            if (step is null)
            {
                step = await NewContainerAsync(
                    request,
                    context,
                    clearance,
                    rendering,
                    connectionId,
                    1,
                    ct
                );
                current = await SaveAsync(
                    current with
                    {
                        StepRef = step.Serialize(),
                        ProviderCorrelation = step.ContainerId,
                    },
                    ct
                );
            }

            var renewed = false;
            var finished = false;
            for (var poll = 0; !finished; poll++)
            {
                if (step.PublishAttempted)
                    return OutcomeOf(await reconciler.ReconcileAsync(current, ct));
                var status = await meta.GetContainerStatusAsync(
                    clearance,
                    request.TenantId,
                    step.ConnectionId,
                    step.ContainerId,
                    ct
                );
                switch (status.Code)
                {
                    case MetaContainerStatusCodes.Published:
                        // The container was already published: record the receipt and never call media_publish again.
                        return await FinishAsync(
                            current,
                            step with
                            {
                                PublishAttempted = true,
                            },
                            request,
                            context,
                            clearance,
                            ct
                        );
                    case MetaContainerStatusCodes.Error:
                        await media.SettleAsync(request.TenantId, request.IdempotencyKey, ct);
                        return await FailAsync(
                            current,
                            request,
                            context,
                            MetaPublishCodes.ContentRejected,
                            null,
                            ProviderRefusalWords,
                            ct
                        );
                    case MetaContainerStatusCodes.Expired:
                        await media.SettleAsync(request.TenantId, request.IdempotencyKey, ct);
                        if (renewed)
                            return await WaitAsync(
                                current,
                                request,
                                context,
                                MetaPublishCodes.ContainerExpired,
                                ct
                            );
                        // A resume after EXPIRED makes a new container and a new intent step; the old id is never used again.
                        renewed = true;
                        step = await NewContainerAsync(
                            request,
                            context,
                            clearance,
                            rendering,
                            connectionId,
                            step.Attempt + 1,
                            ct
                        );
                        current = await SaveAsync(
                            current with
                            {
                                StepRef = step.Serialize(),
                                ProviderCorrelation = step.ContainerId,
                                Code = null,
                            },
                            ct
                        );
                        poll = -1;
                        continue;
                    case MetaContainerStatusCodes.Finished:
                        // The provider has fetched the picture: the delivery URL ends here (WC218-R032).
                        await media.SettleAsync(request.TenantId, request.IdempotencyKey, ct);
                        finished = true;
                        continue;
                    default:
                        if (poll + 1 >= Timing.InlinePolls)
                            return await WaitAsync(
                                current,
                                request,
                                context,
                                MetaPublishCodes.ContainerInProgress,
                                ct
                            );
                        await Timing.Delay(Timing.InlinePollInterval, ct);
                        continue;
                }
            }

            // The journal row comes before the call: a crash after it can only be read afterwards, never published again.
            step = step with
            {
                PublishAttempted = true,
            };
            current = await SaveAsync(current with { StepRef = step.Serialize() }, ct);
            string mediaId;
            try
            {
                mediaId = await meta.PublishContainerAsync(
                    clearance,
                    request.TenantId,
                    step.ConnectionId,
                    step.ContainerId,
                    ct
                );
            }
            catch (MetaPublishException refused)
                when (refused.Failure != MetaPublishFailure.Unavailable)
            {
                // The provider refused the call, so nothing was posted and the step may be tried again later.
                step = step with
                {
                    PublishAttempted = false,
                };
                current = await SaveAsync(current with { StepRef = step.Serialize() }, ct);
                throw;
            }
            step = step with { MediaId = mediaId };
            current = await SaveAsync(
                current with
                {
                    StepRef = step.Serialize(),
                    PublicationRef = mediaId,
                },
                ct
            );
            return await FinishAsync(current, step, request, context, clearance, ct);
        }
        catch (MediaDeliveryRefusedException refused)
        {
            return await BlockAsync(current, request, context, refused.Code, ct);
        }
        catch (MetaPublishException failure)
        {
            return await HandleFailureAsync(current, request, context, failure, ct);
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            // An unexpected failure is treated as a timeout: wait and read, never publish blind.
            logger?.LogWarning(
                "publication_unexpected_failure intent={IntentId} reason={Reason}",
                current.IntentId,
                exception.GetType().Name
            );
            return await WaitAsync(
                current,
                request,
                context,
                PublicationCodes.ProviderUnavailable,
                ct
            );
        }
    }

    private const string ProviderRefusalWords =
        "Instagram did not accept this post. The wording or the picture needs a change before it can be posted.";

    private async Task<MetaPublishStep> NewContainerAsync(
        ExecutorRequest request,
        PublicationContext context,
        ExecutorClearance clearance,
        InstagramRendering rendering,
        Guid connectionId,
        int attempt,
        CancellationToken ct
    )
    {
        var issued = await media.IssueAsync(request, rendering.Assets[0], ct);
        var spec = new MetaContainerSpec(
            rendering.MediaKind,
            issued.Url,
            rendering.Caption,
            rendering.IsAiGenerated
        );
        string containerId;
        try
        {
            containerId = await meta.CreateContainerAsync(
                clearance,
                request.TenantId,
                connectionId,
                spec,
                ct
            );
        }
        catch (MetaPublishException limited)
            when (limited.Failure == MetaPublishFailure.RateLimited)
        {
            // Creating a container spends nothing, so one retry is allowed after the rate limit (pack G section 9).
            await Timing.Delay(Timing.InlinePollInterval, ct);
            containerId = await meta.CreateContainerAsync(
                clearance,
                request.TenantId,
                connectionId,
                spec,
                ct
            );
        }
        return new MetaPublishStep(
            connectionId,
            containerId,
            clock.GetUtcNow(),
            attempt,
            false,
            null,
            clearance.DecisionRef,
            context.SlotId,
            request.ItemId,
            request.ItemVersion,
            context.ArtifactId,
            request.ArtifactDigest
        );
    }

    private async Task<PublicationOutcome> FinishAsync(
        PublicationIntent current,
        MetaPublishStep step,
        ExecutorRequest request,
        PublicationContext context,
        ExecutorClearance clearance,
        CancellationToken ct
    )
    {
        media.Settle(request.TenantId, request.IdempotencyKey);
        MetaPublishedMedia? detail = null;
        if (step.MediaId is not null)
            try
            {
                detail = await meta.ReadMediaAsync(
                    clearance,
                    request.TenantId,
                    step.ConnectionId,
                    step.MediaId,
                    ct
                );
            }
            catch (MetaPublishException)
            {
                // The post exists; a failed follow-up read only costs the permalink.
            }
        var publicationRef = step.MediaId ?? step.ContainerId;
        if (detail?.ConfigIssue is { } issue)
        {
            // Posted, but not plain success: it waits with the reason shown (U5).
            var waiting = await SaveAsync(
                current with
                {
                    State = PublicationStates.Reconciling,
                    StepRef = step.Serialize(),
                    ProviderCorrelation = step.ContainerId,
                    PublicationRef = publicationRef,
                    Code = $"{MetaPublishCodes.ConfigIssue}:{issue}",
                },
                ct
            );
            await RecordTimelineAsync(request, context, waiting, ct);
            return OutcomeOf(
                waiting,
                $"Instagram posted it but needs a look: {issue.Replace('_', ' ').ToLowerInvariant()}."
            );
        }
        var verifiedAt = detail?.PublishedAt ?? clock.GetUtcNow();
        var published = await SaveAsync(
            current with
            {
                State = PublicationStates.Published,
                StepRef = step.Serialize(),
                ProviderCorrelation = step.ContainerId,
                PublicationRef = publicationRef,
                ReceiptDigest = ReceiptDigest(
                    current.IntentId,
                    publicationRef,
                    step.ContainerId,
                    verifiedAt
                ),
                Code = null,
            },
            ct,
            verifiedAt
        );
        await RecordTimelineAsync(request, context, published, ct);
        // The provider's own receipt is verified: the approved work was actually executed, which is what a lesson application waits for.
        if (executions is not null)
            await executions.RecordAsync(
                request.TenantId,
                request.RelationshipId,
                context.ArtifactId,
                "verified:" + (published.ReceiptDigest ?? published.IntentId.ToString("N")),
                ct
            );
        return OutcomeOf(published);
    }

    private async Task<PublicationOutcome> HandleFailureAsync(
        PublicationIntent current,
        ExecutorRequest request,
        PublicationContext context,
        MetaPublishException failure,
        CancellationToken ct
    )
    {
        switch (failure.Failure)
        {
            case MetaPublishFailure.CredentialExpired:
                media.Settle(request.TenantId, request.IdempotencyKey);
                // The connection already needs repair. Not retried; the item stays approved and waiting.
                return await FailAsync(
                    current,
                    request,
                    context,
                    PublicationCodes.CredentialExpired,
                    null,
                    null,
                    ct
                );
            case MetaPublishFailure.AccountUnsupported:
                media.Settle(request.TenantId, request.IdempotencyKey);
                return await FailAsync(
                    current,
                    request,
                    context,
                    PublicationCodes.AccountUnsupported,
                    failure.OwnerMessage,
                    null,
                    ct
                );
            case MetaPublishFailure.ContentRejected:
                media.Settle(request.TenantId, request.IdempotencyKey);
                return await FailAsync(
                    current,
                    request,
                    context,
                    MetaPublishCodes.ContentRejected,
                    null,
                    failure.OwnerMessage ?? ProviderRefusalWords,
                    ct
                );
            case MetaPublishFailure.RateLimited:
                return await WaitAsync(current, request, context, PublicationCodes.RateLimited, ct);
            case MetaPublishFailure.ScopeInsufficient:
                return await BlockAsync(
                    current,
                    request,
                    context,
                    PublicationCodes.ScopeInsufficient,
                    ct
                );
            case MetaPublishFailure.NotConfigured:
                return await BlockAsync(
                    current,
                    request,
                    context,
                    PublicationCodes.NotConfigured,
                    ct
                );
            case MetaPublishFailure.NotAuthorized:
                return await BlockAsync(
                    current,
                    request,
                    context,
                    MetaPublishCodes.EvidenceVerificationRequired,
                    ct
                );
            default:
                return await WaitAsync(
                    current,
                    request,
                    context,
                    PublicationCodes.ProviderUnavailable,
                    ct
                );
        }
    }

    private async Task<PublicationOutcome> BlockAsync(
        PublicationIntent current,
        ExecutorRequest request,
        PublicationContext context,
        string code,
        CancellationToken ct
    )
    {
        var blocked = await SaveAsync(
            current with
            {
                State = PublicationStates.Blocked,
                Code = code,
            },
            ct
        );
        await RecordTimelineAsync(request, context, blocked, ct);
        return OutcomeOf(blocked);
    }

    private async Task<PublicationOutcome> FailAsync(
        PublicationIntent current,
        ExecutorRequest request,
        PublicationContext context,
        string code,
        string? ownerMessage,
        string? rewriteReason,
        CancellationToken ct
    )
    {
        var failed = await SaveAsync(
            current with
            {
                State = PublicationStates.Failed,
                Code = code,
            },
            ct
        );
        await RecordTimelineAsync(request, context, failed, ct);
        return OutcomeOf(failed, ownerMessage ?? rewriteReason, rewriteReason);
    }

    private async Task<PublicationOutcome> WaitAsync(
        PublicationIntent current,
        ExecutorRequest request,
        PublicationContext context,
        string code,
        CancellationToken ct
    )
    {
        var waiting = await SaveAsync(
            current with
            {
                State = PublicationStates.Reconciling,
                Code = code,
            },
            ct
        );
        await RecordTimelineAsync(request, context, waiting, ct);
        return OutcomeOf(waiting);
    }

    private async Task<PublicationIntent> SaveAsync(
        PublicationIntent next,
        CancellationToken ct,
        DateTimeOffset? at = null
    )
    {
        var stamped = next with { UpdatedAt = at ?? clock.GetUtcNow() };
        await store.SaveAsync(stamped, ct);
        return stamped;
    }

    private async Task RecordTimelineAsync(
        ExecutorRequest request,
        PublicationContext context,
        PublicationIntent intent,
        CancellationToken ct
    )
    {
        try
        {
            await timeline.RecordAsync(
                new PublicationTimelineEntry(
                    EntryId(intent.IntentId, intent.State, intent.Code),
                    request.TenantId,
                    request.RelationshipId,
                    request.ItemId,
                    context.ArtifactId,
                    request.ArtifactDigest,
                    intent.State,
                    intent.Code,
                    intent.PublicationRef,
                    intent.UpdatedAt
                ),
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("publication_timeline_failed intent={IntentId}", intent.IntentId);
        }
    }

    private PublicationOutcome OutcomeOf(
        PublicationIntent intent,
        string? ownerMessage = null,
        string? rewriteReason = null
    ) =>
        new(
            new ExecutorReceipt(
                intent.State,
                intent.ProviderCorrelation,
                intent.PublicationRef,
                intent.State == PublicationStates.Published ? intent.UpdatedAt : null,
                intent.ReceiptDigest,
                intent.Code
            ),
            PublicationItemStates.Of(intent.State, intent.Code),
            ownerMessage ?? PublicationOwnerMessages.For(intent.Code),
            rewriteReason
        );

    private static PublicationOutcome Refused(string code) =>
        new(
            new ExecutorReceipt(PublicationStates.Blocked, null, null, null, null, code),
            PublicationItemStates.Scheduled,
            PublicationOwnerMessages.For(code),
            null
        );

    public ExecutorRequest BuildRequest(PublicationCommand command, string artifactDigest)
    {
        var assets =
            command.Media.ValueKind == JsonValueKind.Object
            && command.Media.TryGetProperty("assets", out var listed)
            && listed.ValueKind == JsonValueKind.Array
                ? listed
                : NoAssets;
        var kind =
            command.Media.ValueKind == JsonValueKind.Object
            && command.Media.TryGetProperty("mediaKind", out var mediaKind)
            && mediaKind.ValueKind == JsonValueKind.String
                ? mediaKind.GetString() ?? InstagramRendering.Image
                : InstagramRendering.Image;
        var generated =
            command.Media.ValueKind == JsonValueKind.Object
            && command.Media.TryGetProperty("isAiGenerated", out var ai)
            && ai.ValueKind == JsonValueKind.True;
        var rendering = JsonSerializer.SerializeToElement(
            new
            {
                caption = command.Caption,
                mediaKind = kind,
                assets,
                isAiGenerated = generated,
                platformId = command.PlatformId,
                slotDate = command.SlotDate.ToString(
                    "yyyy-MM-dd",
                    System.Globalization.CultureInfo.InvariantCulture
                ),
            }
        );
        return new ExecutorRequest(
            command.TenantId,
            command.RelationshipId,
            command.ActorId,
            command.ContentItemId,
            command.ContentVersion,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            SandboxTargetKinds.Account,
            command.AccountId,
            artifactDigest,
            IdempotencyKeyOf(
                command.RelationshipId,
                command.SlotId,
                command.ContentVersion,
                ExecutorOperations.InstagramPostContent
            ),
            Sha256(
                $"{SandboxFamilies.MetaPublish}|{ExecutorOperations.InstagramPostContent}|{command.AccountId}|{artifactDigest}|{rendering.GetRawText()}"
            ),
            clock.GetUtcNow().AddMinutes(10),
            rendering
        );
    }

    /// <summary>One key per slot, version and operation, so the same slot published twice is one post.</summary>
    public static string IdempotencyKeyOf(
        Guid relationshipId,
        Guid slotId,
        int version,
        string operation
    ) => Sha256($"{relationshipId:N}|{slotId:N}|{version}|{operation}");

    private static string ReceiptDigest(
        Guid intentId,
        string publicationRef,
        string containerId,
        DateTimeOffset verifiedAt
    ) => Sha256($"{intentId:N}|{publicationRef}|{containerId}|{verifiedAt.ToUniversalTime():O}");

    internal static Guid EntryId(Guid intentId, string state, string? code) =>
        new(SHA256.HashData(Encoding.UTF8.GetBytes($"{intentId:N}|{state}|{code}")).AsSpan(0, 16));

    internal static string Sha256(string value) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
}
