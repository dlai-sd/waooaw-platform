// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.2 (WC229-R015: an ambiguous publish is reconciled before any retry and the receipt binds the approved digest)
// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §6, §7 (ReconciliationWorker; WC217-R008, WC217-R012, WC217-R014)
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using Microsoft.Extensions.Hosting;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>
/// Reads the provider for intents that wait in <c>RECONCILING</c>. It has no publish step at all: it can only observe, so it can never
/// post twice (WC217-R008). A container that turns out <c>PUBLISHED</c> settles the receipt and the owner's item; while a stop is in
/// force the same fact is recorded as evidence only and changes nothing for the owner (WC217-R012). Every read cites the Constitutional
/// Engine reference stored with the step.
/// </summary>
public sealed class PublicationReconciler(
    IPublicationIntentStore store,
    IMetaPublishConnection meta,
    IPublicationStopReader stop,
    IPublicationItemSettler settler,
    IPublicationTimeline timeline,
    IMediaDeliveryUrlService media,
    TimeProvider clock,
    PublicationTiming? timing = null,
    ILogger<PublicationReconciler>? logger = null
)
{
    private PublicationTiming Timing => timing ?? PublicationTiming.Default;

    /// <summary>One pass over the waiting intents of the Meta family; returns how many were looked at.</summary>
    public async Task<int> RunOnceAsync(CancellationToken ct)
    {
        var waiting = await store.ListReconcilingAsync(SandboxFamilies.MetaPublish, ct);
        var looked = 0;
        foreach (var intent in waiting)
            try
            {
                await ReconcileAsync(intent, ct);
                looked++;
            }
            catch (Exception exception) when (!ct.IsCancellationRequested)
            {
                logger?.LogWarning(
                    "publication_reconcile_failed intent={IntentId} reason={Reason}",
                    intent.IntentId,
                    exception.GetType().Name
                );
            }
        return looked;
    }

    public async Task<PublicationIntent> ReconcileAsync(
        PublicationIntent intent,
        CancellationToken ct
    )
    {
        if (
            intent.State is not (PublicationStates.Reconciling or PublicationStates.Dispatching)
            // A posted item with a reason to show waits for a person, not for the worker.
            || intent.Code?.StartsWith(MetaPublishCodes.ConfigIssue, StringComparison.Ordinal)
                == true
        )
            return intent;
        var now = clock.GetUtcNow();
        var step = MetaPublishStep.Parse(intent.StepRef);
        if (step is null)
            // Nothing was created at the provider, so nothing can have been published; the request itself resumes it.
            return now - intent.UpdatedAt >= Timing.ReconcileGiveUp
                ? await SaveAsync(
                    intent,
                    PublicationStates.Failed,
                    PublicationCodes.ProviderUnavailable,
                    null,
                    ct
                )
                : intent;

        PublicationStopState stopState;
        try
        {
            stopState = await stop.ReadAsync(
                intent.TenantId,
                intent.RelationshipId,
                intent.Family,
                intent.Operation,
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return intent;
        }

        MetaContainerStatus status;
        try
        {
            status = await meta.GetContainerStatusAsync(
                new ExecutorClearance(step.DecisionRef, intent.Operation),
                intent.TenantId,
                step.ConnectionId,
                step.ContainerId,
                ct
            );
        }
        catch (MetaPublishException)
        {
            // The provider could not be read now: the intent keeps waiting and nothing changes.
            return intent;
        }

        var publicationRef = step.MediaId ?? step.ContainerId;
        switch (status.Code)
        {
            case MetaContainerStatusCodes.Published when stopState.Any:
                // A late success while publication is stopped is evidence only: recorded, nothing else happens.
                return await SaveAsync(
                    intent with
                    {
                        PublicationRef = publicationRef,
                        ProviderCorrelation = step.ContainerId,
                    },
                    PublicationStates.Stopped,
                    MetaPublishCodes.LateSuccessEvidence,
                    step,
                    ct
                );
            case MetaContainerStatusCodes.Published:
                await media.SettleAsync(intent.TenantId, intent.IdempotencyKey, ct);
                var digest = PublicationService.Sha256(
                    $"{intent.IntentId:N}|{publicationRef}|{step.ContainerId}|{now.ToUniversalTime():O}"
                );
                // The item is settled first: it only acts on a still-scheduled slot, so a failure here is retried by the next pass.
                await settler.SettleAsync(
                    new PublicationSettlement(
                        intent.TenantId,
                        intent.RelationshipId,
                        step.SlotId,
                        PublicationItemStates.Published,
                        publicationRef,
                        now,
                        digest
                    ),
                    ct
                );
                var published = await SaveAsync(
                    intent with
                    {
                        PublicationRef = publicationRef,
                        ProviderCorrelation = step.ContainerId,
                        ReceiptDigest = digest,
                    },
                    PublicationStates.Published,
                    null,
                    step with
                    {
                        PublishAttempted = true,
                    },
                    ct
                );
                await RecordTimelineAsync(published, step, ct);
                return published;
            case MetaContainerStatusCodes.Error:
                await media.SettleAsync(intent.TenantId, intent.IdempotencyKey, ct);
                await settler.SettleAsync(
                    new PublicationSettlement(
                        intent.TenantId,
                        intent.RelationshipId,
                        step.SlotId,
                        PublicationItemStates.PublishFailed,
                        null,
                        null,
                        null
                    ),
                    ct
                );
                var failed = await SaveAsync(
                    intent,
                    PublicationStates.Failed,
                    MetaPublishCodes.ContentRejected,
                    null,
                    ct
                );
                await RecordTimelineAsync(failed, step, ct);
                return failed;
            case MetaContainerStatusCodes.Expired when step.PublishAttempted:
                await media.SettleAsync(intent.TenantId, intent.IdempotencyKey, ct);
                return await SaveAsync(
                    intent,
                    PublicationStates.OutcomeUnknown,
                    MetaPublishCodes.ContainerExpired,
                    null,
                    ct
                );
            case MetaContainerStatusCodes.Expired:
                // Not published: a resume of the request makes a new container; the old id is never reused.
                return intent.Code == MetaPublishCodes.ContainerExpired
                    ? intent
                    : await SaveAsync(
                        intent,
                        PublicationStates.Reconciling,
                        MetaPublishCodes.ContainerExpired,
                        null,
                        ct
                    );
            default:
                if (stopState.Any && !step.PublishAttempted)
                    return await SaveAsync(
                        intent,
                        PublicationStates.Stopped,
                        PublicationCodes.Stopped,
                        null,
                        ct
                    );
                if (
                    step.PublishAttempted
                    && now - step.ContainerCreatedAt >= Timing.ReconcileGiveUp
                )
                    return await SaveAsync(
                        intent,
                        PublicationStates.OutcomeUnknown,
                        PublicationCodes.OutcomeUnknown,
                        null,
                        ct
                    );
                return intent;
        }
    }

    private async Task<PublicationIntent> SaveAsync(
        PublicationIntent intent,
        string state,
        string? code,
        MetaPublishStep? step,
        CancellationToken ct
    )
    {
        var next = intent with
        {
            State = state,
            Code = code,
            StepRef = step is null ? intent.StepRef : step.Serialize(),
            UpdatedAt = clock.GetUtcNow(),
        };
        await store.SaveAsync(next, ct);
        return next;
    }

    private async Task RecordTimelineAsync(
        PublicationIntent intent,
        MetaPublishStep step,
        CancellationToken ct
    )
    {
        try
        {
            await timeline.RecordAsync(
                new PublicationTimelineEntry(
                    PublicationService.EntryId(intent.IntentId, intent.State, intent.Code),
                    intent.TenantId,
                    intent.RelationshipId,
                    step.ItemId,
                    step.ArtifactId,
                    step.ArtifactDigest,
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
}

/// <summary>Runs the reconciler once a minute while <c>Publication:Enabled</c> is on; off, it does nothing.</summary>
public sealed class ReconciliationWorker(
    IServiceScopeFactory scopes,
    PublicationOptions options,
    ILogger<ReconciliationWorker> logger
) : BackgroundService
{
    public static readonly TimeSpan Interval = TimeSpan.FromMinutes(1);

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.Enabled)
            return;
        try
        {
            using var timer = new PeriodicTimer(Interval);
            do
            {
                try
                {
                    using var scope = scopes.CreateScope();
                    await scope
                        .ServiceProvider.GetRequiredService<PublicationReconciler>()
                        .RunOnceAsync(stoppingToken);
                }
                catch (Exception exception) when (!stoppingToken.IsCancellationRequested)
                {
                    logger.LogWarning(
                        "publication_reconcile_pass_failed reason={Reason}",
                        exception.GetType().Name
                    );
                }
            } while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { }
    }
}
