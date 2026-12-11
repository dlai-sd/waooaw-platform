// Implements: architecture/reference/components/dma-executors-pack.md §5.5 Pause is the safe direction, §5.11 GX-ADS-R015 (WC218-R039, WC218-R040, WC218-R055)
// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md GG-R030, GG-R031 (WC218-R039, WC218-R040)
// Constitutional basis: C-023, C-043, C-056, C-059, C-062, C-063, ADR-031, ADR-069 decision 6

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

public sealed record SafeDirectionOutcome(bool Done, string? Code, Guid? JournalId)
{
    public static SafeDirectionOutcome Refused(string code) => new(false, code, null);
}

/// <summary>
/// The one named exception to "no provider call without a Constitutional Engine decision" (ADR-069 decision 6, PROPOSED; severable).
/// While the engine is unavailable, and only when the Founder has accepted the decision (<c>AdsExecutor:SafeDirectionPause</c>), two
/// things may run and nothing else: <c>meta.ads.boost.pause</c> at the provider, and the local cancellation of queued sends. Each needs a
/// trigger already latched in the platform (never an owner's discretionary pause), cites the decision of the approved create, can only set
/// the campaign to paused, and is written to a durable journal row with a deterministic id before the call. On recovery
/// <c>SPEND_HALT_RECORDED</c> goes to the engine in journal order before any other operation, with the delay; a row not submitted within
/// the bounded time alerts the platform owner. With the setting off the path is absent and a pause needs a decision like any call.
/// </summary>
public sealed class SafeDirectionPause(
    AdsOptions options,
    ISafeDirectionJournal journal,
    IBoostCampaignStore campaigns,
    IMetaAdsClient client,
    IPublicationStopReader stop,
    ICeAvailability ce,
    ISpendHaltEvidence evidence,
    IQueuedSendCanceller sends,
    IAdsAlerts alerts,
    TimeProvider clock,
    ILogger<SafeDirectionPause>? logger = null
)
{
    public Task<SafeDirectionOutcome> PauseBoostAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string trigger,
        CancellationToken ct
    ) =>
        RunAsync(
            tenantId,
            relationshipId,
            campaignId,
            trigger,
            SafeDirectionActions.PauseBoost,
            ct
        );

    public Task<SafeDirectionOutcome> CancelQueuedSendsAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string trigger,
        CancellationToken ct
    ) =>
        RunAsync(
            tenantId,
            relationshipId,
            campaignId,
            trigger,
            SafeDirectionActions.CancelQueuedSends,
            ct
        );

    private async Task<SafeDirectionOutcome> RunAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string trigger,
        string action,
        CancellationToken ct
    )
    {
        if (!options.SafeDirectionPause)
            return SafeDirectionOutcome.Refused(AdsCodes.SafeDirectionNotAccepted);
        if (!AdsPauseReasons.IsLatchable(trigger))
            return SafeDirectionOutcome.Refused(AdsCodes.DiscretionaryPauseRefused);
        if (await ce.IsAvailableAsync(ct))
            return SafeDirectionOutcome.Refused(AdsCodes.CeAvailable);
        var campaign = await campaigns.GetAsync(tenantId, relationshipId, campaignId, ct);
        if (campaign is null)
            return SafeDirectionOutcome.Refused(AdsCodes.CampaignNotFound);
        if (campaign.CreateDecisionId is not { } parent)
            return SafeDirectionOutcome.Refused(PublicationCodes.NotApproved);
        if (!await IsLatchedAsync(campaign, trigger, ct))
            return SafeDirectionOutcome.Refused(AdsCodes.TriggerNotLatched);

        var row = await journal.AppendAsync(
            new SafeDirectionRow(
                SafeDirectionIds.For(tenantId, relationshipId, campaignId, action, trigger),
                0,
                tenantId,
                relationshipId,
                campaignId,
                action,
                trigger,
                parent,
                clock.GetUtcNow(),
                null,
                null,
                null,
                null,
                null
            ),
            ct
        );
        return await ExecuteAsync(row, campaign, ct);
    }

    /// <summary>The step after the journal row exists. It is also the recovery of a row whose provider call never happened.</summary>
    private async Task<SafeDirectionOutcome> ExecuteAsync(
        SafeDirectionRow row,
        BoostCampaign campaign,
        CancellationToken ct
    )
    {
        if (row.ProviderCalledAt is not null && row.ProviderOutcome == "DONE")
            return new SafeDirectionOutcome(true, null, row.JournalId);
        var done = false;
        try
        {
            if (row.Action == SafeDirectionActions.CancelQueuedSends)
            {
                await sends.CancelAsync(row.TenantId, row.RelationshipId, ct);
                done = true;
            }
            else if (campaign.ProviderCampaignRef is { } providerRef)
            {
                var call = new AdsCampaignCall(
                    row.TenantId,
                    row.RelationshipId,
                    campaign.Terms.AdAccountRef,
                    providerRef,
                    row.JournalId.ToString("N")
                );
                await client.PauseBoostAsync(
                    new SafeDirectionPauseAuthority(row.ParentDecisionId, row.JournalId),
                    call,
                    ct
                );
                var seen = await client.GetCampaignAsync(
                    campaign.Terms.AdAccountRef,
                    providerRef,
                    ct
                );
                done = seen?.ProviderState == AdsProviderStates.Paused;
                if (done)
                    await campaigns.UpdateAsync(
                        row.TenantId,
                        row.RelationshipId,
                        row.CampaignId,
                        current => current with { State = AdsCampaignStates.Paused },
                        clock,
                        ct
                    );
            }
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "Safe-direction {Action} for a campaign failed with {Kind}.",
                row.Action,
                exception.GetType().Name
            );
        }
        await journal.RecordProviderCallAsync(
            row.TenantId,
            row.RelationshipId,
            row.JournalId,
            clock.GetUtcNow(),
            done ? "DONE" : "FAILED",
            ct
        );
        if (!done)
            await AlertNotSentAsync(row, ct);
        return new SafeDirectionOutcome(
            done,
            done ? null : PublicationCodes.ProviderUnavailable,
            row.JournalId
        );
    }

    /// <summary>
    /// A trigger is latched when the platform already holds it: the Emergency Stop or the kill switch in their own stores, the fail-safe
    /// halt when the switch cannot be read, anything else on the campaign record. A claim the platform does not hold is refused.
    /// </summary>
    private async Task<bool> IsLatchedAsync(
        BoostCampaign campaign,
        string trigger,
        CancellationToken ct
    )
    {
        if (
            trigger
            is not (
                AdsPauseReasons.KillSwitch
                or AdsPauseReasons.EmergencyStop
                or AdsPauseReasons.FailSafeHalt
            )
        )
            return campaign.LatchedTrigger == trigger;
        PublicationStopState state;
        try
        {
            state = await stop.ReadAsync(
                campaign.TenantId,
                campaign.RelationshipId,
                SandboxFamilies.Ads,
                ExecutorOperations.AdsBoostPause,
                ct
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return trigger == AdsPauseReasons.FailSafeHalt;
        }
        return trigger switch
        {
            AdsPauseReasons.KillSwitch => state.KillSwitchHeld,
            AdsPauseReasons.EmergencyStop => state.EmergencyStop,
            _ => state.KillSwitchUnknown,
        };
    }

    /// <summary>
    /// Recovery, once the engine answers: a row whose provider call never ran is driven again, then <c>SPEND_HALT_RECORDED</c> is submitted
    /// for every unsubmitted row in journal order, with the delay. Nothing later is submitted if an earlier row cannot be, so the order
    /// holds. True when nothing is left to submit.
    /// </summary>
    public async Task<bool> RecoverAsync(CancellationToken ct)
    {
        var open = await journal.ListUnsubmittedAsync(ct);
        if (open.Count == 0)
            return true;
        if (!await ce.IsAvailableAsync(ct))
            return false;
        foreach (var row in open.OrderBy(item => item.Sequence))
        {
            var current = row;
            if (current.ProviderCalledAt is null)
            {
                var campaign = await campaigns.GetAsync(
                    current.TenantId,
                    current.RelationshipId,
                    current.CampaignId,
                    ct
                );
                if (campaign is not null)
                    await ExecuteAsync(current, campaign, ct);
            }
            var now = clock.GetUtcNow();
            var delay = now - row.CreatedAt;
            try
            {
                await evidence.SubmitAsync(row, delay, ct);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                return false;
            }
            await journal.MarkSubmittedAsync(
                row.TenantId,
                row.RelationshipId,
                row.JournalId,
                now,
                (int)Math.Max(0, delay.TotalSeconds),
                ct
            );
        }
        return true;
    }

    /// <summary>A row not submitted within the bounded time alerts the platform owner, once.</summary>
    public async Task<int> AlertOverdueAsync(CancellationToken ct)
    {
        var alerted = 0;
        foreach (var row in await journal.ListUnsubmittedAsync(ct))
        {
            if (
                row.AlertedAt is not null
                || clock.GetUtcNow() - row.CreatedAt <= options.JournalSubmitWithin
            )
                continue;
            await alerts.AlertAsync(
                new AdsAlert(
                    row.TenantId,
                    row.RelationshipId,
                    AdsAlertAudiences.PlatformOwner,
                    AdsAlertCodes.JournalNotSubmitted,
                    row.CampaignId
                ),
                ct
            );
            await journal.MarkAlertedAsync(
                row.TenantId,
                row.RelationshipId,
                row.JournalId,
                clock.GetUtcNow(),
                ct
            );
            alerted++;
        }
        return alerted;
    }

    private async Task AlertNotSentAsync(SafeDirectionRow row, CancellationToken ct)
    {
        foreach (var audience in new[] { AdsAlertAudiences.Owner, AdsAlertAudiences.Founder })
            await alerts.AlertAsync(
                new AdsAlert(
                    row.TenantId,
                    row.RelationshipId,
                    audience,
                    AdsAlertCodes.PauseNotSent,
                    row.CampaignId
                ),
                ct
            );
    }
}
