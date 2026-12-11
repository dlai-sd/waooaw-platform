// Implements: architecture/reference/components/dma-executors-pack.md §5.5, §5.11 GX-ADS-R006 to GX-ADS-R009 (WC218-R046, WC218-R047, WC218-R048, WC218-R049)
// Constitutional basis: C-023, C-043, C-056, C-059, C-062, C-063, ADR-069

using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

public sealed record SpendMonitorSummary(int Checked, int Paused, int Blocked);

/// <summary>
/// The spend monitor (pack 5.5): each cycle it reads the provider's spend for every running boost and pauses it the moment a stop rule
/// holds (cap reached, end date, the owner's threshold, a provider rejection) or the kill switch, an emergency stop, approval expiry, a
/// revoked connection or lost viewer access does, and compares provider spend with the WBE ledger: a difference above the tolerance blocks
/// new spend and tells the owner (<c>SPEND_DISCREPANCY</c>). A pause goes through the executor with a decision; only while the engine is
/// unavailable, and only if the Founder accepted it, through the safe-direction path. A pause that cannot be sent alerts the owner and
/// the Founder. Repeating a pause is harmless.
/// </summary>
public sealed class SpendMonitor(
    IBoostCampaignStore campaigns,
    IMetaAdsClient client,
    IAdGrantBalance grants,
    IAdSpendLedgerReader ledger,
    IPublicationStopReader stop,
    IBoostApprovalReader approvals,
    IAdAccountBindingReader bindings,
    IAdsConnection executor,
    SafeDirectionPause safeDirection,
    ICeAvailability ce,
    IAdsAlerts alerts,
    AdsOptions options,
    TimeProvider clock,
    ILogger<SpendMonitor>? logger = null
)
{
    public async Task<SpendMonitorSummary> RunCycleAsync(CancellationToken ct)
    {
        if (!options.Enabled)
            return new SpendMonitorSummary(0, 0, 0);
        await safeDirection.RecoverAsync(ct);
        await safeDirection.AlertOverdueAsync(ct);
        int examined = 0,
            paused = 0,
            blocked = 0;
        foreach (var reference in await campaigns.ListLiveAsync(ct))
        {
            var campaign = await campaigns.GetAsync(
                reference.TenantId,
                reference.RelationshipId,
                reference.CampaignId,
                ct
            );
            if (campaign is null || !AdsCampaignStates.IsLive(campaign.State))
                continue;
            examined++;
            try
            {
                var (didPause, didBlock) = await EvaluateAsync(campaign, ct);
                paused += didPause ? 1 : 0;
                blocked += didBlock ? 1 : 0;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "The spend monitor could not evaluate a campaign: {Kind}.",
                    exception.GetType().Name
                );
            }
        }
        return new SpendMonitorSummary(examined, paused, blocked);
    }

    /// <summary>Evaluates one running campaign now; true for "paused" and for "newly blocked".</summary>
    public async Task<(bool Paused, bool Blocked)> EvaluateAsync(
        BoostCampaign campaign,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        AdsProviderCampaign? provider = null;
        if (campaign.ProviderCampaignRef is { } providerRef)
            try
            {
                provider = await client.GetCampaignAsync(
                    campaign.Terms.AdAccountRef,
                    providerRef,
                    ct
                );
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                provider = null;
            }
        if (provider is not null)
            campaign = await BookSpendAsync(campaign, provider, now, ct);

        var newlyBlocked = false;
        if (provider is not null && await DiscrepancyAsync(campaign, provider, ct))
        {
            newlyBlocked = !campaign.SpendBlocked;
            campaign = await Latch(campaign, current => current with { SpendBlocked = true }, ct);
            if (newlyBlocked)
                await alerts.AlertAsync(
                    new AdsAlert(
                        campaign.TenantId,
                        campaign.RelationshipId,
                        AdsAlertAudiences.Owner,
                        AdsAlertCodes.SpendDiscrepancy,
                        campaign.CampaignId
                    ),
                    ct
                );
        }

        var reason = await ReasonToPauseAsync(campaign, provider, now, newlyBlocked, ct);
        if (reason is null)
            return (false, newlyBlocked);
        await PauseAsync(campaign, reason, ct);
        return (true, newlyBlocked);
    }

    private async Task<BoostCampaign> BookSpendAsync(
        BoostCampaign campaign,
        AdsProviderCampaign provider,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (provider.SpentMinor <= campaign.SpentMinor)
            return campaign;
        // An owner-direct boost was paid by the owner to Meta: the spend is recorded as the owner's and no WAOOAW wallet is drawn.
        if (IsOwnerPaid(campaign))
            return await Latch(
                campaign,
                current => current with { SpentMinor = provider.SpentMinor },
                ct
            );
        var drawn = campaign.DrawnMinor;
        var delta = provider.SpentMinor - campaign.DrawnMinor;
        try
        {
            await grants.DrawMinorAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                DrawId(campaign.CampaignId, provider.SpentMinor),
                delta,
                campaign.CampaignId.ToString("N"),
                campaign.CreateDecisionId,
                now,
                ct
            );
            drawn = provider.SpentMinor;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "The included grant could not be drawn: {Kind}.",
                exception.GetType().Name
            );
        }
        return await Latch(
            campaign,
            current => current with { SpentMinor = provider.SpentMinor, DrawnMinor = drawn },
            ct
        );
    }

    private static bool IsOwnerPaid(BoostCampaign campaign) =>
        campaign.Terms.FundingSource == AdsFunding.OwnerDirect;

    private async Task<bool> DiscrepancyAsync(
        BoostCampaign campaign,
        AdsProviderCampaign provider,
        CancellationToken ct
    )
    {
        // The platform ledger holds nothing for an owner-paid boost, so there is nothing to compare; the cap stop rule still applies.
        if (IsOwnerPaid(campaign))
            return false;
        long recorded;
        try
        {
            recorded = await ledger.RecordedSpendMinorAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                campaign.CampaignId,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // Nothing to compare with this cycle; the spend stays capped by the reservation and the provider-side cap.
            return false;
        }
        return Math.Abs(provider.SpentMinor - recorded) > options.SpendToleranceMinor;
    }

    private async Task<string?> ReasonToPauseAsync(
        BoostCampaign campaign,
        AdsProviderCampaign? provider,
        DateTimeOffset now,
        bool discrepancy,
        CancellationToken ct
    )
    {
        PublicationStopState state;
        try
        {
            state = await stop.ReadAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                SandboxFamilies.Ads,
                ExecutorOperations.AdsBoostCreate,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return AdsPauseReasons.FailSafeHalt;
        }
        if (state.KillSwitchUnknown)
            return AdsPauseReasons.FailSafeHalt;
        if (state.KillSwitchHeld)
            return AdsPauseReasons.KillSwitch;
        if (state.EmergencyStop)
            return AdsPauseReasons.EmergencyStop;

        BoostApproval? approval = null;
        try
        {
            approval = await approvals.ReadAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                campaign.ItemId,
                campaign.ItemVersion,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            approval = null;
        }
        if (approval is null || approval.ApprovalExpiresAt <= now)
            return AdsPauseReasons.ApprovalExpiry;

        AdAccountBinding? binding = null;
        try
        {
            binding = await bindings.ReadAsync(campaign.TenantId, campaign.RelationshipId, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            binding = null;
        }
        if (
            binding is null
            || binding.AccountModel != AdsAccountModels.WaooawManaged
            || binding.AdAccountRef != campaign.Terms.AdAccountRef
        )
            return AdsPauseReasons.ConnectionRevoked;
        try
        {
            var facts = await client.GetAccountReadinessAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                campaign.Terms.AdAccountRef,
                ct
            );
            if (!facts.ViewerAccessPresent)
                return AdsPauseReasons.ViewerAccessLost;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The read failed: access is not proven lost, and the provider-side cap stays the last line.
        }

        if (provider?.ProviderState == AdsProviderStates.Rejected)
            return AdsPauseReasons.ProviderRejection;
        var terms = campaign.Terms;
        var spent = provider?.SpentMinor ?? campaign.SpentMinor;
        if (spent >= terms.TotalCapMinor)
            return AdsPauseReasons.StopRuleCap;
        if (now >= terms.EndsAt)
            return AdsPauseReasons.StopRuleEndDate;
        if (terms.MaxCostPerEnquiryMinor is { } threshold && spent > 0)
        {
            var enquiries = provider?.Enquiries ?? 0;
            if (enquiries == 0 ? spent > threshold : spent / enquiries > threshold)
                return AdsPauseReasons.StopRuleOwnerThreshold;
        }
        return discrepancy ? AdsPauseReasons.SpendDiscrepancy : null;
    }

    /// <summary>Latches the reason in the campaign record first (a stop condition already held by the platform), then pauses: with a decision, or in the safe direction while the engine is unavailable.</summary>
    public async Task PauseAsync(BoostCampaign campaign, string reason, CancellationToken ct)
    {
        campaign = await Latch(
            campaign,
            current =>
                current with
                {
                    LatchedTrigger = reason,
                    State =
                        current.State == AdsCampaignStates.Paused
                            ? current.State
                            : AdsCampaignStates.PausePending,
                },
            ct
        );
        if (await ce.IsAvailableAsync(ct))
        {
            var result = await executor.PauseBoostAsync(PauseRequest(campaign, reason), ct);
            if (result.Receipt.State == PublicationStates.Blocked)
                await AlertPauseNotSentAsync(campaign, ct);
            return;
        }
        var outcome = await safeDirection.PauseBoostAsync(
            campaign.TenantId,
            campaign.RelationshipId,
            campaign.CampaignId,
            reason,
            ct
        );
        if (reason is AdsPauseReasons.KillSwitch or AdsPauseReasons.EmergencyStop)
            await safeDirection.CancelQueuedSendsAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                campaign.CampaignId,
                reason,
                ct
            );
        // A refusal of the path wrote no journal row and sent nothing: the owner and the Founder hear of it here.
        if (!outcome.Done && outcome.JournalId is null)
            await AlertPauseNotSentAsync(campaign, ct);
    }

    private ExecutorRequest PauseRequest(BoostCampaign campaign, string reason)
    {
        // One request per sweep interval: a pause the provider refused or never answered is sent again by the next cycle, while the
        // same cycle never asks twice. A pause is the safe direction, so it is the one call that may be repeated.
        var bucket =
            clock.GetUtcNow().ToUnixTimeSeconds()
            / Math.Max(1L, (long)options.SweepInterval.TotalSeconds);
        var key = $"ads-pause|{campaign.CampaignId:N}|{reason}|{bucket}";
        return new ExecutorRequest(
            campaign.TenantId,
            campaign.RelationshipId,
            Guid.Empty,
            campaign.ItemId,
            campaign.ItemVersion,
            SandboxFamilies.Ads,
            ExecutorOperations.AdsBoostPause,
            SandboxTargetKinds.AdAccount,
            campaign.Terms.AdAccountRef,
            campaign.ArtifactDigest,
            key,
            Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(key))),
            clock.GetUtcNow().AddMinutes(2),
            AdsRendering.Render(null, campaign.CampaignId, reason)
        );
    }

    private async Task AlertPauseNotSentAsync(BoostCampaign campaign, CancellationToken ct)
    {
        foreach (var audience in new[] { AdsAlertAudiences.Owner, AdsAlertAudiences.Founder })
            await alerts.AlertAsync(
                new AdsAlert(
                    campaign.TenantId,
                    campaign.RelationshipId,
                    audience,
                    AdsAlertCodes.PauseNotSent,
                    campaign.CampaignId
                ),
                ct
            );
    }

    private async Task<BoostCampaign> Latch(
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

    private static Guid DrawId(Guid campaignId, long totalSpent)
    {
        var hash = SHA256.HashData(Encoding.UTF8.GetBytes($"ads-draw|{campaignId:N}|{totalSpent}"));
        return new Guid(hash.AsSpan(0, 16));
    }
}

/// <summary>
/// Reads the provider first for every create, activation, pause or budget change left in <c>RECONCILING</c> and settles it from what the
/// provider shows (WC218-R047). It never calls create again: a create the provider cannot be shown to have made stays unknown, which
/// blocks a replacement, and the owner and the Founder are told once the wait has run out.
/// </summary>
public sealed class AdsReconciler(
    IPublicationIntentStore intents,
    IBoostCampaignStore campaigns,
    IMetaAdsClient client,
    IAdsAlerts alerts,
    TimeProvider clock,
    ILogger<AdsReconciler>? logger = null
)
{
    public static readonly TimeSpan GiveUpAfter = TimeSpan.FromHours(24);

    public async Task<int> RunAsync(CancellationToken ct)
    {
        var settled = 0;
        foreach (var intent in await intents.ListReconcilingAsync(SandboxFamilies.Ads, ct))
        {
            try
            {
                settled += await SettleAsync(intent, ct) ? 1 : 0;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "An advertising intent could not be reconciled yet: {Kind}.",
                    exception.GetType().Name
                );
            }
        }
        return settled;
    }

    private async Task<bool> SettleAsync(PublicationIntent intent, CancellationToken ct)
    {
        if (!Guid.TryParse(intent.StepRef, out var campaignId))
            return false;
        var campaign = await campaigns.GetAsync(
            intent.TenantId,
            intent.RelationshipId,
            campaignId,
            ct
        );
        if (campaign is null)
            return false;
        var account = campaign.Terms.AdAccountRef;
        AdsProviderCampaign? seen;
        string expectedState;
        switch (intent.Operation)
        {
            case ExecutorOperations.AdsBoostCreate:
                seen = await client.FindCampaignByRequestAsync(
                    account,
                    intent.IntentId.ToString("N"),
                    ct
                );
                expectedState = AdsProviderStates.Paused;
                break;
            case ExecutorOperations.AdsBoostActivate:
                seen = await ReadAsync(campaign, ct);
                expectedState = AdsProviderStates.Active;
                break;
            case ExecutorOperations.AdsBoostPause:
                seen = await ReadAsync(campaign, ct);
                expectedState = AdsProviderStates.Paused;
                break;
            case ExecutorOperations.AdsBudgetUpdate:
                seen = await ReadAsync(campaign, ct);
                expectedState =
                    campaign.State == AdsCampaignStates.Active
                        ? AdsProviderStates.Active
                        : AdsProviderStates.Paused;
                break;
            default:
                return false;
        }

        var proven =
            seen is not null
            && (
                intent.Operation == ExecutorOperations.AdsBudgetUpdate
                    ? campaign.PendingTerms is { } pending
                        && seen.TotalCapMinor == pending.TotalCapMinor
                    : seen.ProviderState == expectedState
                        || intent.Operation == ExecutorOperations.AdsBoostCreate
            );
        if (!proven)
            return await WaitOrGiveUpAsync(intent, campaign, ct);

        await ApplyAsync(intent, campaign, seen!, ct);
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Published,
                Code = null,
                ProviderCorrelation = seen!.ProviderCampaignRef,
                PublicationRef = campaign.CampaignId.ToString("D"),
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
        return true;
    }

    private async Task ApplyAsync(
        PublicationIntent intent,
        BoostCampaign campaign,
        AdsProviderCampaign seen,
        CancellationToken ct
    )
    {
        await campaigns.UpdateAsync(
            campaign.TenantId,
            campaign.RelationshipId,
            campaign.CampaignId,
            current =>
            {
                if (
                    intent.Operation == ExecutorOperations.AdsBudgetUpdate
                    && current.PendingTerms is { } terms
                )
                    return current with
                    {
                        Terms = terms,
                        ItemVersion = current.PendingItemVersion,
                        ArtifactDigest = current.PendingDigest ?? current.ArtifactDigest,
                        PendingTerms = null,
                        PendingItemVersion = 0,
                        PendingDigest = null,
                        PendingRequestRef = null,
                    };
                return current with
                {
                    ProviderCampaignRef = seen.ProviderCampaignRef,
                    State =
                        seen.ProviderState == AdsProviderStates.Active
                            ? AdsCampaignStates.Active
                            : AdsCampaignStates.Paused,
                };
            },
            clock,
            ct
        );
        // A boost that exists live was not created paused: the monitor governs it from here, and the Founder hears of it.
        if (
            intent.Operation == ExecutorOperations.AdsBoostCreate
            && seen.ProviderState == AdsProviderStates.Active
        )
            await alerts.AlertAsync(
                new AdsAlert(
                    campaign.TenantId,
                    campaign.RelationshipId,
                    AdsAlertAudiences.Founder,
                    AdsAlertCodes.OutcomeUnknown,
                    campaign.CampaignId
                ),
                ct
            );
    }

    private async Task<bool> WaitOrGiveUpAsync(
        PublicationIntent intent,
        BoostCampaign campaign,
        CancellationToken ct
    )
    {
        if (clock.GetUtcNow() - intent.UpdatedAt < GiveUpAfter)
            return false;
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.OutcomeUnknown,
                Code = PublicationCodes.OutcomeUnknown,
                UpdatedAt = clock.GetUtcNow(),
            },
            ct
        );
        await campaigns.UpdateAsync(
            campaign.TenantId,
            campaign.RelationshipId,
            campaign.CampaignId,
            current => current with { State = AdsCampaignStates.OutcomeUnknown },
            clock,
            ct
        );
        foreach (var audience in new[] { AdsAlertAudiences.Owner, AdsAlertAudiences.Founder })
            await alerts.AlertAsync(
                new AdsAlert(
                    campaign.TenantId,
                    campaign.RelationshipId,
                    audience,
                    AdsAlertCodes.OutcomeUnknown,
                    campaign.CampaignId
                ),
                ct
            );
        return true;
    }

    private Task<AdsProviderCampaign?> ReadAsync(BoostCampaign campaign, CancellationToken ct) =>
        campaign.ProviderCampaignRef is { } providerRef
            ? client.GetCampaignAsync(campaign.Terms.AdAccountRef, providerRef, ct)
            : Task.FromResult<AdsProviderCampaign?>(null);
}

/// <summary>The sweep: the safe-direction recovery, the monitor and the reconciler, on an interval, only while <c>AdsExecutor:Enabled</c> is on.</summary>
public sealed class AdsSweepWorker(
    IServiceScopeFactory scopes,
    AdsOptions options,
    ILogger<AdsSweepWorker>? logger = null
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.Enabled)
            return;
        using var timer = new PeriodicTimer(options.SweepInterval);
        do
        {
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                await scope
                    .ServiceProvider.GetRequiredService<SpendMonitor>()
                    .RunCycleAsync(stoppingToken);
                await scope
                    .ServiceProvider.GetRequiredService<AdsReconciler>()
                    .RunAsync(stoppingToken);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "The advertising sweep failed: {Kind}.",
                    exception.GetType().Name
                );
            }
        } while (await WaitAsync(timer, stoppingToken));
    }

    private static async Task<bool> WaitAsync(PeriodicTimer timer, CancellationToken ct)
    {
        try
        {
            return await timer.WaitForNextTickAsync(ct);
        }
        catch (OperationCanceledException)
        {
            return false;
        }
    }
}
