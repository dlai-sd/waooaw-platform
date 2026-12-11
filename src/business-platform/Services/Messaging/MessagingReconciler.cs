// Implements: architecture/reference/components/dma-executors-pack.md §7.5, §7.11 GX-MSG-R005 (WC219-R041)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>
/// The scheduled reconciliation of E5. A send that timed out waits in <c>RECONCILING</c>; each pass reads the provider for our reply on the
/// target and nothing else: a customer-facing message cannot be taken back, so it never writes, never resends and never replaces. A reply
/// that is there settles the intent and its unit; a reply that is not there stays unproven until the give-up time, and then the outcome is
/// <c>OUTCOME_UNKNOWN</c>, which keeps the target's claim and so blocks a replacement. The pass does nothing while the executor is off.
/// </summary>
public sealed class MessagingReconciler(
    IPublicationIntentStore intents,
    IMetaMessagingClient meta,
    IWhatsAppBusinessClient whatsApp,
    IMessagingUnitReservations reservations,
    MessagingOptions options,
    TimeProvider clock,
    ILogger<MessagingReconciler>? logger = null
)
{
    public async Task SweepAsync(CancellationToken ct)
    {
        if (!options.Enabled)
            return;
        foreach (var intent in await intents.ListReconcilingAsync(SandboxFamilies.Messaging, ct))
        {
            if (!MessagingOperations.Contains(intent.Operation))
                continue;
            try
            {
                await ReconcileAsync(intent, ct);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning(
                    "A message reconciliation failed and is retried: {Type}.",
                    exception.GetType().Name
                );
            }
        }
    }

    private async Task ReconcileAsync(PublicationIntent intent, CancellationToken ct)
    {
        var now = clock.GetUtcNow();
        var step = SendStep.Parse(intent.StepRef);
        if (step is null)
        {
            // Nothing is known to have gone out, but nothing proves it either: the outcome is called unknown at the give-up time.
            await GiveUpIfDueAsync(intent, now, ct);
            return;
        }
        var clearance = new ExecutorClearance(step.DecisionRef, intent.Operation);
        var find = new MessagingFindCall(
            intent.TenantId,
            intent.RelationshipId,
            step.AccountRef,
            step.TargetRef,
            intent.Operation
        );
        MessagingProviderMessage? found;
        try
        {
            found = MessagingOperations.IsWhatsApp(intent.Operation)
                ? await whatsApp.FindOurReplyAsync(clearance, find, ct)
                : await meta.FindOurReplyAsync(clearance, find, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The provider could not be read now: the intent keeps waiting and nothing changes.
            logger?.LogWarning(
                "The provider could not be read for a message and is read again: {Type}.",
                exception.GetType().Name
            );
            return;
        }
        if (
            found is null
            || !string.Equals(found.ContentDigest, step.ContentDigest, StringComparison.Ordinal)
        )
        {
            await GiveUpIfDueAsync(intent, now, ct);
            return;
        }
        if (MessagingOperations.IsWhatsApp(intent.Operation))
            await reservations.SettleAsync(
                intent.TenantId,
                intent.RelationshipId,
                intent.IdempotencyKey,
                ct
            );
        await SettleClaimAsync(intent, step, found.ProviderRef, now, ct);
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.Published,
                Code = null,
                ProviderCorrelation = found.ProviderRef,
                PublicationRef = found.ProviderRef,
                UpdatedAt = now,
            },
            ct
        );
    }

    private async Task GiveUpIfDueAsync(
        PublicationIntent intent,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (now - intent.UpdatedAt < options.ReconcileGiveUp)
            return;
        await intents.SaveAsync(
            intent with
            {
                State = PublicationStates.OutcomeUnknown,
                Code = PublicationCodes.OutcomeUnknown,
                UpdatedAt = now,
            },
            ct
        );
    }

    private async Task SettleClaimAsync(
        PublicationIntent intent,
        SendStep step,
        string providerRef,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        if (step.ClaimKey.Length == 0)
            return;
        var claim = await intents.FindAsync(intent.TenantId, step.ClaimKey, ct);
        if (claim is not null)
            await intents.SaveAsync(
                claim with
                {
                    State = PublicationStates.Published,
                    PublicationRef = providerRef,
                    UpdatedAt = now,
                },
                ct
            );
    }
}

/// <summary>What the executor wrote into the intent when it started a send, so a reconciliation can read the provider without the request: the engine decision, the account or number, the target and the digest of the content.</summary>
internal sealed record SendStep(
    Guid DecisionRef,
    string AccountRef,
    string TargetRef,
    string ContentDigest,
    string ClaimKey
)
{
    public static string Format(
        Guid decisionRef,
        string accountRef,
        string targetRef,
        string contentDigest,
        string claimKey
    ) => $"{decisionRef:N}|{accountRef}|{targetRef}|{contentDigest}|{claimKey}";

    // The claim key holds pipes of its own, so it is the rest of the string.
    public static SendStep? Parse(string? step)
    {
        var parts = step?.Split('|', 5);
        return parts is { Length: 5 } && Guid.TryParseExact(parts[0], "N", out var decision)
            ? new SendStep(decision, parts[1], parts[2], parts[3], parts[4])
            : null;
    }
}

/// <summary>Runs the sweep on a timer while <c>MessagingExecutor:Enabled</c> is on; a failed pass is logged and retried on the next tick. Each pass has its own scope, so scoped ports can back the reconciler.</summary>
public sealed class MessagingSweepWorker(
    IServiceScopeFactory scopes,
    MessagingOptions options,
    ILogger<MessagingSweepWorker> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.Enabled)
            return;
        try
        {
            using var timer = new PeriodicTimer(options.SweepInterval);
            do
            {
                try
                {
                    await using var scope = scopes.CreateAsyncScope();
                    await scope
                        .ServiceProvider.GetRequiredService<MessagingReconciler>()
                        .SweepAsync(stoppingToken);
                }
                catch (Exception exception) when (exception is not OperationCanceledException)
                {
                    logger.LogError(
                        "The messaging sweep failed and is retried: {Type}.",
                        exception.GetType().Name
                    );
                }
            } while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { }
    }
}
