// Implements: architecture/reference/components/dma-executors-pack.md §5.5, §5.6 checks 4 and 5, §5.11 GX-ADS-R005, GX-ADS-R009 to GX-ADS-R014 (WC218-R045, WC218-R050, WC218-R051, WC218-R052, WC218-R054)
// Constitutional basis: C-023, C-041, C-043, C-056, C-059, C-063, ADR-069

using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>
/// The family part of the pre-flight for E3. Check 4: the executor is on, the platform ads token's mode matches the environment, the
/// account is the one bound to this relationship and WAOOAW-managed, and readiness holds (viewer access, funded, the account cap equal to
/// the entitlement, Page and Instagram linked). Check 5: the target is the confirmed ad account, <c>SandboxGuard.Check(ADS, AD_ACCOUNT,
/// ref)</c> allows it, no boost or budget change rides on a standing rule or a system actor's act. The guard runs before any client call,
/// reads included; a guard that cannot answer refuses. A pause needs none of the readiness: it only ever reduces spend.
/// </summary>
public sealed class AdsFamilyPreflight(
    ISandboxGuard guard,
    IAdAccountBindingReader bindings,
    IAdAccountEntitlements entitlements,
    IBoostApprovalReader approvals,
    IMetaAdsClient client,
    IBoostCampaignStore campaigns,
    AdsOptions options,
    IAdsWalletModel? walletModel = null
) : IFamilyPreflight
{
    public string Family => SandboxFamilies.Ads;

    public async Task<PreflightResult> CheckConnectionAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        // Spend needs a decided wallet model; a pause only ever reduces spend, so it never waits for one.
        if (
            request.Operation != ExecutorOperations.AdsBoostPause
            && walletModel?.Current == AdsWalletModels.Undecided
        )
            return PreflightResult.Refuse(AdsWalletCodes.ModelUndecided);
        if (
            AdsModeCheck.Evaluate(
                options.Environment,
                options.Mode,
                client.Mode,
                options.LiveStarted
            ) is
            { } modeCode
        )
            return PreflightResult.Refuse(modeCode);
        var sandbox = await SandboxAsync(request.TargetRef, ct);
        if (!sandbox.Passed)
            return sandbox;
        if (request.Operation == ExecutorOperations.AdsBoostPause)
            return PreflightResult.Pass;

        AdAccountBinding? binding;
        long? entitlement;
        try
        {
            binding = await bindings.ReadAsync(request.TenantId, request.RelationshipId, ct);
            entitlement = await entitlements.SpendCapMinorAsync(
                request.TenantId,
                request.RelationshipId,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        }
        if (binding is null)
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        // Another relationship's account, or any model but the WAOOAW-managed one, never reaches the provider.
        if (
            binding.AccountModel != AdsAccountModels.WaooawManaged
            || !string.Equals(binding.AdAccountRef, request.TargetRef, StringComparison.Ordinal)
        )
            return PreflightResult.Refuse(PublicationCodes.AccountUnsupported);
        AdAccountReadiness facts;
        try
        {
            facts = await client.GetAccountReadinessAsync(
                request.TenantId,
                request.RelationshipId,
                request.TargetRef,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        }
        if (!facts.AccountBound)
            return PreflightResult.Refuse(PublicationCodes.AccountUnsupported);
        if (!facts.ViewerAccessPresent)
            return PreflightResult.Refuse(AdsCodes.ReadAccessMissing);
        if (!facts.Funded)
            return PreflightResult.Refuse(AdsCodes.AccountNotFunded);
        if (entitlement is not { } cap || facts.SpendCapMinor != cap)
            return PreflightResult.Refuse(AdsCodes.AccountCapMismatch);
        if (!facts.PageLinked || !facts.InstagramLinked)
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        if (await HasBlockedSpendAsync(request, ct))
            return PreflightResult.Refuse(AdsCodes.SpendDiscrepancy);
        return PreflightResult.Pass;
    }

    public async Task<PreflightResult> CheckTargetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (
            request.TargetKind != SandboxTargetKinds.AdAccount
            || string.IsNullOrWhiteSpace(request.TargetRef)
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        var rendering = AdsRendering.TryParse(request.Rendering);
        if (rendering is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (
            rendering.Terms is { } terms
            && !string.Equals(terms.AdAccountRef, request.TargetRef, StringComparison.Ordinal)
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        var sandbox = await SandboxAsync(request.TargetRef, ct);
        if (!sandbox.Passed)
            return sandbox;
        if (request.Operation == ExecutorOperations.AdsBoostPause)
            return PreflightResult.Pass;
        return await CheckProvenanceAsync(request, ct);
    }

    private async Task<PreflightResult> SandboxAsync(string targetRef, CancellationToken ct)
    {
        SandboxVerdict verdict;
        try
        {
            verdict = await guard.CheckAsync(
                SandboxFamilies.Ads,
                SandboxTargetKinds.AdAccount,
                targetRef,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PreflightResult.Refuse(PublicationCodes.SandboxOnly);
        }
        return verdict.Allowed
            ? PreflightResult.Pass
            : PreflightResult.Refuse(verdict.Code ?? PublicationCodes.SandboxOnly);
    }

    /// <summary>A boost and a budget change are never accepted through a standing rule, and a system actor cannot have made either owner record (WC218-R050).</summary>
    private async Task<PreflightResult> CheckProvenanceAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        // Spend is never eligible for a standing rule, now or later (FD-3): not a setting, a fixed rule.
        if (!ApprovalClasses.NeverEligibleForStandingRule("SPEND_PLAN"))
            return PreflightResult.Refuse(AdsCodes.StandingRuleRefused);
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
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        }
        if (approval is null || !approval.OwnerActsRecorded)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        if (approval.ViaStandingRule)
            return PreflightResult.Refuse(AdsCodes.StandingRuleRefused);
        if (approval.SystemActorRecordedAct)
            return PreflightResult.Refuse(AdsCodes.SystemActorRefused);
        return PreflightResult.Pass;
    }

    private async Task<bool> HasBlockedSpendAsync(ExecutorRequest request, CancellationToken ct) =>
        request.Operation
            is ExecutorOperations.AdsBoostCreate
                or ExecutorOperations.AdsBoostActivate
                or ExecutorOperations.AdsBudgetUpdate
        && (await campaigns.ListAsync(request.TenantId, request.RelationshipId, ct)).Any(row =>
            row.SpendBlocked
        );
}
