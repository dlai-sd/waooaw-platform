// Implements: architecture/reference/components/dma-executors-pack.md §5.3, §5.5, §5.6, §5.7, §5.11 (WC218-R041, WC218-R042, WC218-R045, WC218-R047, WC218-R053)
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-062, C-063, ADR-069

using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>
/// The family interface of E3 (executors pack 2.2, XD-1): the four admitted operations and the read of a campaign. Each executor
/// operation takes the shared <see cref="ExecutorRequest"/>, so it runs only after the pre-flight, and no member returns a credential.
/// </summary>
public interface IAdsConnection
{
    Task<AdsExecutorResult> CreateBoostAsync(ExecutorRequest request, CancellationToken ct);

    Task<AdsExecutorResult> ActivateBoostAsync(ExecutorRequest request, CancellationToken ct);

    Task<AdsExecutorResult> UpdateBudgetAsync(ExecutorRequest request, CancellationToken ct);

    Task<AdsExecutorResult> PauseBoostAsync(ExecutorRequest request, CancellationToken ct);

    /// <summary>The read-only <c>meta.ads.get_status</c>: not an executor step, so it takes no request.</summary>
    Task<AdsProviderCampaign?> GetCampaignStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    );
}

/// <summary>
/// The paid advertising executor (E3). Every operation is one pass: the closed operation is checked, the shared pre-flight runs (the
/// approved version, the Constitutional Engine decision, policy, the spend reservation, connection, the sandbox guard, the kill switch
/// and the emergency stop), the approved boost is compared field by field, the intent is recorded once, and only then is the provider
/// called, once: a spending call is never retried, a timeout enters <c>RECONCILING</c> and the provider is read first. Create is always
/// <c>PAUSED</c>; activation is its own intent; a budget change is a successor version with new owner acts, never an in-place edit.
/// </summary>
public sealed class BoostExecutor(
    IExecutorPreflight preflight,
    IPublicationIntentStore intents,
    IBoostCampaignStore campaigns,
    IMetaAdsClient client,
    IBoostApprovalReader approvals,
    IAdsRuleSetSource rules,
    IAdSpendReservations reservations,
    SafeDirectionPause safeDirection,
    IAdsAlerts alerts,
    AdsOptions options,
    TimeProvider clock,
    ILogger<BoostExecutor>? logger = null,
    Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder? executions = null
) : IAdsConnection
{
    private static readonly string[] Operations =
    [
        ExecutorOperations.AdsBoostCreate,
        ExecutorOperations.AdsBoostActivate,
        ExecutorOperations.AdsBoostPause,
        ExecutorOperations.AdsBudgetUpdate,
    ];

    public Task<AdsExecutorResult> ExecuteAsync(ExecutorRequest request, CancellationToken ct) =>
        request.Operation switch
        {
            ExecutorOperations.AdsBoostCreate => CreateBoostAsync(request, ct),
            ExecutorOperations.AdsBoostActivate => ActivateBoostAsync(request, ct),
            ExecutorOperations.AdsBoostPause => PauseBoostAsync(request, ct),
            ExecutorOperations.AdsBudgetUpdate => UpdateBudgetAsync(request, ct),
            _ => Task.FromResult(AdsExecutorResult.Refused(PublicationCodes.OperationNotAdmitted)),
        };

    public async Task<AdsExecutorResult> CreateBoostAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var admitted = await AdmitAsync(request, ExecutorOperations.AdsBoostCreate, ct);
        if (admitted.Refusal is not null)
            return admitted.Refusal;
        var (rendering, clearance) = (admitted.Rendering!, admitted.Clearance!);
        if (rendering.Terms is not { } terms)
            return await RefuseAsync(request, rendering, PublicationCodes.InvalidRequest, ct);
        var (approval, refusal) = await ApprovedAsync(request, ct);
        if (approval is null)
            return await RefuseAsync(request, rendering, refusal!, ct);
        if (approval.Terms != terms)
            return await RefuseAsync(request, rendering, PublicationCodes.DigestMismatch, ct);
        if (terms.SpecialAdCategories != BoostTerms.NoSpecialCategory)
            return await RefuseAsync(request, rendering, PublicationCodes.InvalidRequest, ct);
        if (
            rules.Current.MinimumAgeOf(terms.ClaimsDomain) is { } minimum
            && terms.MinimumAudienceAge < minimum
        )
            return await RefuseAsync(request, rendering, PublicationCodes.PolicyBlocked, ct);

        var campaign = await campaigns.FindByRequestRefAsync(
            request.TenantId,
            request.RelationshipId,
            request.IdempotencyKey,
            ct
        );
        if (campaign is null || campaign.Terms != terms)
            return await RefuseAsync(request, rendering, PublicationCodes.NotConfigured, ct);

        // Eligibility is read first: an ineligible object spends nothing.
        BoostEligibility eligibility;
        try
        {
            eligibility = await client.ReadEligibilityAsync(
                terms.AdAccountRef,
                terms.ObjectKind,
                terms.ObjectRef,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return await RefuseAsync(request, rendering, PublicationCodes.ProviderUnavailable, ct);
        }
        if (!eligibility.Eligible)
            return await RefuseAsync(request, rendering, AdsCodes.BoostIneligible, ct);

        var (intent, replay) = await BeginAsync(request, campaign.CampaignId, ct);
        if (replay is not null)
            return replay;
        if (campaign.State != AdsCampaignStates.Reserved)
            return await FinishAsync(
                intent!,
                PublicationStates.Failed,
                PublicationCodes.InvalidRequest,
                campaign,
                ct
            );

        await SaveIntentAsync(intent!, PublicationStates.Dispatching, campaign.CampaignId, ct);
        campaign = await MoveAsync(
            campaign,
            current =>
                current with
                {
                    State = AdsCampaignStates.Dispatching,
                    CreateDecisionId = clearance.DecisionRef,
                },
            ct
        );
        AdsProviderCampaign created;
        try
        {
            using var deadline = Deadline(request, ct);
            created = await client.CreateBoostAsync(
                clearance,
                new AdsCreateCall(
                    request.TenantId,
                    request.RelationshipId,
                    intent!.IntentId.ToString("N"),
                    terms
                ),
                deadline.Token
            );
        }
        catch (AdsProviderRejectedException rejected)
        {
            await reservations.ReleaseAsync(
                request.TenantId,
                request.RelationshipId,
                request.IdempotencyKey,
                null,
                ct
            );
            campaign = await MoveAsync(
                campaign,
                current => current with { State = AdsCampaignStates.Failed },
                ct
            );
            return await FinishAsync(
                intent!,
                PublicationStates.Failed,
                ClosedCode(rejected.Code),
                campaign,
                ct
            );
        }
        catch (Exception exception)
            when (!(exception is OperationCanceledException && ct.IsCancellationRequested))
        {
            // A timeout or any failure that does not prove "nothing was created" is never retried: the provider is read first.
            campaign = await MoveAsync(
                campaign,
                current => current with { State = AdsCampaignStates.Reconciling },
                ct
            );
            return await FinishAsync(
                intent!,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                campaign,
                ct
            );
        }

        var live = created.ProviderState != AdsProviderStates.Paused;
        campaign = await MoveAsync(
            campaign,
            current =>
                current with
                {
                    State = live ? AdsCampaignStates.Active : AdsCampaignStates.Paused,
                    ProviderCampaignRef = created.ProviderCampaignRef,
                },
            ct
        );
        if (live)
        {
            // Created paused is a rule, not a hope: a boost the provider already runs is a live campaign the monitor now governs.
            await AlertAsync(campaign, AdsAlertAudiences.Founder, AdsAlertCodes.OutcomeUnknown, ct);
            return await FinishAsync(
                intent!,
                PublicationStates.Failed,
                AdsCodes.CreateNotPaused,
                campaign,
                ct
            );
        }
        return await FinishAsync(intent!, PublicationStates.Published, null, campaign, ct);
    }

    public async Task<AdsExecutorResult> ActivateBoostAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var admitted = await AdmitAsync(request, ExecutorOperations.AdsBoostActivate, ct);
        if (admitted.Refusal is not null)
            return admitted.Refusal;
        var (rendering, clearance) = (admitted.Rendering!, admitted.Clearance!);
        var campaign = await FindCampaignAsync(request, rendering, ct);
        if (campaign is null)
            return await RefuseAsync(request, rendering, AdsCodes.CampaignNotFound, ct);
        var (approval, refusal) = await ApprovedAsync(request, ct);
        if (approval is null)
            return await RefuseAsync(request, rendering, refusal!, ct);
        if (
            campaign.ItemId != request.ItemId
            || campaign.ItemVersion != request.ItemVersion
            || campaign.ArtifactDigest != request.ArtifactDigest
            || approval.Terms != campaign.Terms
        )
            return await RefuseAsync(request, rendering, PublicationCodes.DigestMismatch, ct);
        var now = clock.GetUtcNow();
        if (approval.ApprovalExpiresAt <= now)
            return await RefuseAsync(request, rendering, PublicationCodes.NotApproved, ct);
        if (campaign.Terms.EndsAt <= now || campaign.ProviderCampaignRef is null)
            return await RefuseAsync(request, rendering, PublicationCodes.InvalidRequest, ct);

        var (intent, replay) = await BeginAsync(request, campaign.CampaignId, ct);
        if (replay is not null)
            return replay;
        if (campaign.State == AdsCampaignStates.Active)
            return await FinishAsync(intent!, PublicationStates.Published, null, campaign, ct);
        if (campaign.State != AdsCampaignStates.Paused)
            return await FinishAsync(
                intent!,
                PublicationStates.Failed,
                PublicationCodes.InvalidRequest,
                campaign,
                ct
            );
        await SaveIntentAsync(intent!, PublicationStates.Dispatching, campaign.CampaignId, ct);
        return await CallAndVerifyAsync(
            intent!,
            campaign,
            AdsProviderStates.Active,
            AdsCampaignStates.Active,
            (call, token) => client.ActivateBoostAsync(clearance, call, token),
            request,
            ct
        );
    }

    public async Task<AdsExecutorResult> UpdateBudgetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var admitted = await AdmitAsync(request, ExecutorOperations.AdsBudgetUpdate, ct);
        if (admitted.Refusal is not null)
            return admitted.Refusal;
        var (rendering, clearance) = (admitted.Rendering!, admitted.Clearance!);
        var campaign = await FindCampaignAsync(request, rendering, ct);
        if (campaign is null)
            return await RefuseAsync(request, rendering, AdsCodes.CampaignNotFound, ct);
        if (rendering.Terms is not { } terms)
            return await RefuseAsync(request, rendering, PublicationCodes.InvalidRequest, ct);
        var (approval, refusal) = await ApprovedAsync(request, ct);
        if (approval is null)
            return await RefuseAsync(request, rendering, refusal!, ct);
        // Any change is a material change: it runs only as an approved successor of this very campaign, never as an edit in place.
        if (
            request.ItemVersion <= campaign.ItemVersion
            || approval.PredecessorCampaignId != campaign.CampaignId
            || terms.AdAccountRef != campaign.Terms.AdAccountRef
            || terms.ObjectKind != campaign.Terms.ObjectKind
            || terms.ObjectRef != campaign.Terms.ObjectRef
            || terms.CreativeDigest != campaign.Terms.CreativeDigest
            || terms.TargetingDigest != campaign.Terms.TargetingDigest
        )
            return await RefuseAsync(request, rendering, AdsCodes.SuccessorRequired, ct);
        if (
            approval.Terms != terms
            || campaign.State is AdsCampaignStates.Failed or AdsCampaignStates.Superseded
        )
            return await RefuseAsync(request, rendering, PublicationCodes.DigestMismatch, ct);
        if (campaign.ProviderCampaignRef is null || approval.ApprovalExpiresAt <= clock.GetUtcNow())
            return await RefuseAsync(request, rendering, PublicationCodes.NotApproved, ct);

        var (intent, replay) = await BeginAsync(request, campaign.CampaignId, ct);
        if (replay is not null)
            return replay;
        await SaveIntentAsync(intent!, PublicationStates.Dispatching, campaign.CampaignId, ct);
        AdsProviderCampaign changed;
        try
        {
            using var deadline = Deadline(request, ct);
            changed = await client.UpdateBudgetAsync(
                clearance,
                new AdsBudgetCall(
                    request.TenantId,
                    request.RelationshipId,
                    campaign.ProviderCampaignRef,
                    intent!.IntentId.ToString("N"),
                    terms
                ),
                deadline.Token
            );
        }
        catch (AdsProviderRejectedException rejected)
        {
            await reservations.ReleaseAsync(
                request.TenantId,
                request.RelationshipId,
                request.IdempotencyKey,
                campaign.CampaignId,
                ct
            );
            return await FinishAsync(
                intent!,
                PublicationStates.Failed,
                ClosedCode(rejected.Code),
                campaign,
                ct
            );
        }
        catch (Exception exception)
            when (!(exception is OperationCanceledException && ct.IsCancellationRequested))
        {
            return await FinishAsync(
                intent!,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                campaign,
                ct
            );
        }
        if (changed.TotalCapMinor != terms.TotalCapMinor)
            return await FinishAsync(
                intent!,
                PublicationStates.Reconciling,
                PublicationCodes.OutcomeUnknown,
                campaign,
                ct
            );
        campaign = await MoveAsync(
            campaign,
            current =>
                current with
                {
                    Terms = terms,
                    ItemVersion = request.ItemVersion,
                    ArtifactDigest = request.ArtifactDigest,
                    CreateDecisionId = clearance.DecisionRef,
                    PendingTerms = null,
                    PendingItemVersion = 0,
                    PendingDigest = null,
                    PendingRequestRef = null,
                },
            ct
        );
        return await FinishAsync(intent!, PublicationStates.Published, null, campaign, ct);
    }

    public async Task<AdsExecutorResult> PauseBoostAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var admitted = await AdmitAsync(request, ExecutorOperations.AdsBoostPause, ct);
        if (admitted.Refusal is not null)
            return admitted.Refusal;
        var (rendering, clearance) = (admitted.Rendering!, admitted.Clearance!);
        if (rendering.Reason is not { } reason || !AdsPauseReasons.All.Contains(reason))
            return AdsExecutorResult.Refused(PublicationCodes.InvalidRequest);
        var campaign = await FindCampaignAsync(request, rendering, ct);
        if (campaign is null)
            return AdsExecutorResult.Refused(AdsCodes.CampaignNotFound);
        // A pause executes the approved artifact; it never carries content or a budget of its own.
        if (campaign.ArtifactDigest != request.ArtifactDigest || campaign.ItemId != request.ItemId)
            return AdsExecutorResult.Refused(PublicationCodes.DigestMismatch);
        if (campaign.ProviderCampaignRef is null)
            return AdsExecutorResult.Refused(PublicationCodes.InvalidRequest);

        var (intent, replay) = await BeginAsync(request, campaign.CampaignId, ct);
        if (replay is not null)
            return replay;
        // Repeating a pause is harmless: a campaign already paused is answered without a provider call.
        if (campaign.State == AdsCampaignStates.Paused)
            return await FinishAsync(intent!, PublicationStates.Published, null, campaign, ct);
        await SaveIntentAsync(intent!, PublicationStates.Dispatching, campaign.CampaignId, ct);
        return await CallAndVerifyAsync(
            intent!,
            campaign,
            AdsProviderStates.Paused,
            AdsCampaignStates.Paused,
            (call, token) =>
                client.PauseBoostAsync(new DecisionPauseAuthority(clearance), call, token),
            request,
            ct,
            alertOnFailure: true
        );
    }

    public async Task<AdsProviderCampaign?> GetCampaignStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return null;
        var campaign = await campaigns.GetAsync(tenantId, relationshipId, campaignId, ct);
        return campaign?.ProviderCampaignRef is { } providerRef
            ? await client.GetCampaignAsync(campaign.Terms.AdAccountRef, providerRef, ct)
            : null;
    }

    private async Task<AdsExecutorResult> CallAndVerifyAsync(
        PublicationIntent intent,
        BoostCampaign campaign,
        string expectedProviderState,
        string newCampaignState,
        Func<AdsCampaignCall, CancellationToken, Task<AdsProviderCampaign>> call,
        ExecutorRequest request,
        CancellationToken ct,
        bool alertOnFailure = false
    )
    {
        try
        {
            using var deadline = Deadline(request, ct);
            var received = await call(
                new AdsCampaignCall(
                    request.TenantId,
                    request.RelationshipId,
                    campaign.Terms.AdAccountRef,
                    campaign.ProviderCampaignRef!,
                    intent.IntentId.ToString("N")
                ),
                deadline.Token
            );
            var seen =
                received.ProviderState == expectedProviderState
                    ? received
                    : await client.GetCampaignAsync(
                        campaign.Terms.AdAccountRef,
                        campaign.ProviderCampaignRef!,
                        ct
                    );
            if (seen?.ProviderState != expectedProviderState)
                return await ReconcileAsync(intent, campaign, alertOnFailure, ct);
        }
        catch (AdsProviderRejectedException rejected)
        {
            if (alertOnFailure)
                await AlertPauseNotSentAsync(campaign, ct);
            return await FinishAsync(
                intent,
                PublicationStates.Failed,
                ClosedCode(rejected.Code),
                campaign,
                ct
            );
        }
        catch (Exception exception)
            when (!(exception is OperationCanceledException && ct.IsCancellationRequested))
        {
            return await ReconcileAsync(intent, campaign, alertOnFailure, ct);
        }
        campaign = await MoveAsync(
            campaign,
            current => current with { State = newCampaignState },
            ct
        );
        return await FinishAsync(intent, PublicationStates.Published, null, campaign, ct);
    }

    private async Task<AdsExecutorResult> ReconcileAsync(
        PublicationIntent intent,
        BoostCampaign campaign,
        bool alertOnFailure,
        CancellationToken ct
    )
    {
        if (alertOnFailure)
            await AlertPauseNotSentAsync(campaign, ct);
        return await FinishAsync(
            intent,
            PublicationStates.Reconciling,
            PublicationCodes.OutcomeUnknown,
            campaign,
            ct
        );
    }

    private async Task AlertPauseNotSentAsync(BoostCampaign campaign, CancellationToken ct)
    {
        await AlertAsync(campaign, AdsAlertAudiences.Owner, AdsAlertCodes.PauseNotSent, ct);
        await AlertAsync(campaign, AdsAlertAudiences.Founder, AdsAlertCodes.PauseNotSent, ct);
    }

    private Task AlertAsync(
        BoostCampaign campaign,
        string audience,
        string code,
        CancellationToken ct
    ) =>
        alerts.AlertAsync(
            new AdsAlert(
                campaign.TenantId,
                campaign.RelationshipId,
                audience,
                code,
                campaign.CampaignId
            ),
            ct
        );

    private sealed record Admission(
        AdsRendering? Rendering,
        ExecutorClearance? Clearance,
        AdsExecutorResult? Refusal
    );

    private async Task<Admission> AdmitAsync(
        ExecutorRequest request,
        string operation,
        CancellationToken ct
    )
    {
        static Admission Refuse(string code) => new(null, null, AdsExecutorResult.Refused(code));
        if (
            request.Operation != operation
            || !ExecutorOperations.IsAdmitted(request.Operation)
            || !Operations.Contains(request.Operation)
            || request.Family != SandboxFamilies.Ads
        )
            return Refuse(PublicationCodes.OperationNotAdmitted);
        if (!options.Enabled)
            return Refuse(PublicationCodes.NotConfigured);
        if (
            AdsModeCheck.Evaluate(
                options.Environment,
                options.Mode,
                client.Mode,
                options.LiveStarted
            ) is
            { } modeCode
        )
            return Refuse(modeCode);
        var rendering = AdsRendering.TryParse(request.Rendering);
        if (rendering is null)
            return Refuse(PublicationCodes.InvalidRequest);
        // The same request again is answered from its stored receipt; it changes nothing, so it needs no new pre-flight.
        if (await EarlyReplayAsync(request, ct) is { } replayed)
            return new Admission(null, null, replayed);
        // The engine is told about every safe-direction pause, in order, before any other operation runs.
        if (!await safeDirection.RecoverAsync(ct))
        {
            var pending = request.Operation != ExecutorOperations.AdsBoostPause;
            if (pending)
                return Refuse(AdsCodes.SafeDirectionPending);
        }
        PreflightResult verdict;
        ExecutorClearance? clearance = null;
        try
        {
            if (preflight is IClearingPreflight clearing)
            {
                var outcome = await clearing.RunWithClearanceAsync(request, ct);
                verdict = outcome.Result;
                clearance = outcome.Clearance;
            }
            else
                verdict = await preflight.RunAsync(request, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            await ReleaseAsync(request, rendering, ct);
            return Refuse(PublicationCodes.KillSwitchUnknown);
        }
        if (!verdict.Passed)
        {
            await ReleaseAsync(request, rendering, ct);
            return Refuse(verdict.Code ?? PublicationCodes.NotApproved);
        }
        // A chain that mints a clearance must have minted the one for this operation; no call runs on a plain pass without a decision.
        if (clearance is null || clearance.Operation != request.Operation)
        {
            await ReleaseAsync(request, rendering, ct);
            return Refuse(PublicationCodes.NotApproved);
        }
        return new Admission(rendering, clearance, null);
    }

    private Task ReleaseAsync(
        ExecutorRequest request,
        AdsRendering rendering,
        CancellationToken ct
    ) =>
        request.Operation is ExecutorOperations.AdsBoostCreate or ExecutorOperations.AdsBudgetUpdate
            ? reservations.ReleaseAsync(
                request.TenantId,
                request.RelationshipId,
                request.IdempotencyKey,
                rendering.CampaignId,
                ct
            )
            : Task.CompletedTask;

    private async Task<AdsExecutorResult> RefuseAsync(
        ExecutorRequest request,
        AdsRendering rendering,
        string code,
        CancellationToken ct
    )
    {
        await ReleaseAsync(request, rendering, ct);
        return AdsExecutorResult.Refused(code);
    }

    private async Task<(BoostApproval? Approval, string? Code)> ApprovedAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        BoostApproval? approval;
        try
        {
            approval = await approvals.ReadAsync(
                request.TenantId,
                request.RelationshipId,
                request.ItemId,
                request.ItemVersion,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return (null, PublicationCodes.NotApproved);
        }
        if (approval is null)
            return (null, PublicationCodes.NotApproved);
        return string.Equals(
            approval.ArtifactDigest,
            request.ArtifactDigest,
            StringComparison.Ordinal
        )
            ? (approval, null)
            : (null, PublicationCodes.DigestMismatch);
    }

    private Task<BoostCampaign?> FindCampaignAsync(
        ExecutorRequest request,
        AdsRendering rendering,
        CancellationToken ct
    ) =>
        rendering.CampaignId is { } id
            ? campaigns.GetAsync(request.TenantId, request.RelationshipId, id, ct)
            : Task.FromResult<BoostCampaign?>(null);

    private async Task<AdsExecutorResult?> EarlyReplayAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var existing = await intents.FindAsync(request.TenantId, request.IdempotencyKey, ct);
        if (
            existing is null
            || existing.Operation != request.Operation
            || existing.RequestDigest != request.CanonicalRequestDigest
        )
            return null;
        return await ReplayAsync(existing, request, ct);
    }

    private async Task<(PublicationIntent? Intent, AdsExecutorResult? Replay)> BeginAsync(
        ExecutorRequest request,
        Guid campaignId,
        CancellationToken ct
    )
    {
        try
        {
            var (intent, created) = await intents.BeginAsync(
                request.TenantId,
                request.RelationshipId,
                SandboxFamilies.Ads,
                request.Operation,
                request.IdempotencyKey,
                request.CanonicalRequestDigest,
                ct
            );
            var replay = await ReplayAsync(intent, request, ct);
            // A request that was in flight when the host stopped may already have spent: the provider is read, never called again.
            if (replay is null && !created && intent.State == PublicationStates.Dispatching)
            {
                await intents.SaveAsync(
                    intent with
                    {
                        State = PublicationStates.Reconciling,
                        Code = PublicationCodes.OutcomeUnknown,
                        UpdatedAt = clock.GetUtcNow(),
                    },
                    ct
                );
                replay = Build(
                    PublicationStates.Reconciling,
                    PublicationCodes.OutcomeUnknown,
                    null
                );
            }
            return (intent with { StepRef = campaignId.ToString("D") }, replay);
        }
        catch (IdempotencyConflictException)
        {
            return (null, AdsExecutorResult.Refused(PublicationCodes.IdempotencyConflict));
        }
    }

    /// <summary>The same request again returns what the first one did, and calls nothing.</summary>
    private async Task<AdsExecutorResult?> ReplayAsync(
        PublicationIntent intent,
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (
            intent.State
            is not (
                PublicationStates.Published
                or PublicationStates.Failed
                or PublicationStates.Blocked
                or PublicationStates.Stopped
                or PublicationStates.OutcomeUnknown
                or PublicationStates.Reconciling
            )
        )
            return null;
        BoostCampaign? campaign = null;
        if (
            intent.State == PublicationStates.Published
            && Guid.TryParse(intent.StepRef ?? intent.PublicationRef, out var id)
        )
            campaign = await campaigns.GetAsync(request.TenantId, request.RelationshipId, id, ct);
        return Build(intent.State, intent.Code, campaign);
    }

    private async Task<BoostCampaign> MoveAsync(
        BoostCampaign campaign,
        Func<BoostCampaign, BoostCampaign> change,
        CancellationToken ct
    ) =>
        await campaigns.UpdateAsync(
            campaign.TenantId,
            campaign.RelationshipId,
            campaign.CampaignId,
            change,
            clock,
            ct
        ) ?? change(campaign);

    private Task SaveIntentAsync(
        PublicationIntent intent,
        string state,
        Guid campaignId,
        CancellationToken ct
    ) =>
        intents.SaveAsync(
            intent with
            {
                State = state,
                StepRef = campaignId.ToString("D"),
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );

    private async Task<AdsExecutorResult> FinishAsync(
        PublicationIntent intent,
        string state,
        string? code,
        BoostCampaign campaign,
        CancellationToken ct
    )
    {
        var result = Build(state, code, campaign);
        await intents.SaveAsync(
            intent with
            {
                State = state,
                Code = code,
                StepRef = campaign.CampaignId.ToString("D"),
                ProviderCorrelation = campaign.ProviderCampaignRef,
                PublicationRef = campaign.CampaignId.ToString("D"),
                ReceiptDigest = result.Receipt.ReceiptDigest,
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
        // A campaign the provider confirmed is running is the approved work actually executed: provider-confirmed activation, not delivery or any business outcome.
        if (
            executions is not null
            && state == PublicationStates.Published
            && campaign.State == AdsCampaignStates.Active
            && campaign.ProviderCampaignRef is { } providerRef
        )
            await executions.RecordByDigestAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                campaign.ArtifactDigest,
                "activated:" + providerRef,
                ct
            );
        logger?.LogInformation(
            "Ads operation {Operation} ended in state {State} with code {Code}.",
            intent.Operation,
            state,
            code ?? "none"
        );
        return result;
    }

    private AdsExecutorResult Build(string state, string? code, BoostCampaign? campaign)
    {
        var digest = Convert.ToHexString(
            SHA256.HashData(
                Encoding.UTF8.GetBytes(
                    $"{state}|{campaign?.CampaignId}|{campaign?.State}|{campaign?.ProviderCampaignRef}|{campaign?.ItemVersion}|{code}"
                )
            )
        );
        return new AdsExecutorResult(
            new ExecutorReceipt(
                state,
                campaign?.ProviderCampaignRef,
                campaign?.CampaignId.ToString("D"),
                state == PublicationStates.Published ? clock.GetUtcNow() : null,
                digest,
                code
            ),
            campaign?.CampaignId,
            campaign?.State
        );
    }

    private static string ClosedCode(string code) =>
        code
            is AdsCodes.BoostIneligible
                or AdsCodes.CapExceeded
                or AdsCodes.AccountCapMismatch
                or AdsCodes.FundingSourceNotAllowed
                or PublicationCodes.AccountUnsupported
                or PublicationCodes.RateLimited
            ? code
            : PublicationCodes.ProviderUnavailable;

    private CancellationTokenSource Deadline(ExecutorRequest request, CancellationToken ct)
    {
        var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
        var remaining = request.Deadline - clock.GetUtcNow();
        if (remaining > TimeSpan.Zero)
            deadline.CancelAfter(remaining);
        return deadline;
    }
}
