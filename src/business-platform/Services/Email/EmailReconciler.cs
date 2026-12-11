// Implements: architecture/reference/components/dma-executors-pack.md §4.5 (reconcile on timeout, no lookup means unknown), §4.11 GX-EML-R004 (WC219-R026)
// Constitutional basis: C-023, C-041, C-059, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Email;

/// <summary>
/// Settles the email intents that timed out. It reads the provider first and never sends: it holds only the read-only
/// <see cref="IEmailProviderReader"/>. With no lookup, or a message it cannot prove inside the window, the recipient is
/// <c>OUTCOME_UNKNOWN</c>: that stays visible and the recipient is not sent that digest again.
/// </summary>
public sealed class EmailReconciler(
    IPublicationIntentStore intents,
    IEmailProviderReader reader,
    EmailOptions options,
    TimeProvider clock
)
{
    /// <summary>Reads each reconciling email intent once and returns how many reached a final state.</summary>
    public async Task<int> RunOnceAsync(CancellationToken ct)
    {
        var settled = 0;
        foreach (var intent in await intents.ListReconcilingAsync(SandboxFamilies.Email, ct))
        {
            var next = await ReconcileAsync(intent, ct);
            if (next is null)
                continue;
            await intents.SaveAsync(next, ct);
            settled++;
        }
        return settled;
    }

    private async Task<PublicationIntent?> ReconcileAsync(
        PublicationIntent intent,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        if (!reader.SupportsLookup || SenderOf(intent) is not { } sender)
            return Unknown(intent, now);

        EmailStatusReadback status;
        try
        {
            status = await reader.GetEmailStatusAsync(
                new EmailStatusQuery(
                    intent.TenantId,
                    sender,
                    intent.IdempotencyKey,
                    intent.ProviderCorrelation
                ),
                ct
            );
        }
        catch (EmailClientException)
        {
            return Expired(intent, now) ? Unknown(intent, now) : null;
        }

        switch (status.State)
        {
            case EmailLookupState.Accepted:
                var reference = status.ProviderMessageRef is { Length: <= 128 } found
                    ? found
                    : intent.PublicationRef;
                return intent with
                {
                    State = PublicationStates.Published,
                    ProviderCorrelation = reference,
                    PublicationRef = reference,
                    ReceiptDigest = EmailDigests.Sha256Hex(
                        $"{ExecutorOperations.EmailSend}|{reference}|{intent.RequestDigest}"
                    ),
                    Code = null,
                    UpdatedAt = now,
                };
            case EmailLookupState.Failed:
                return intent with
                {
                    State = PublicationStates.Failed,
                    Code = PublicationCodes.ProviderUnavailable,
                    UpdatedAt = now,
                };
            default:
                // Not found is not proof it was not sent, so it is never sent again: it waits, then it is unknown.
                return Expired(intent, now) ? Unknown(intent, now) : null;
        }
    }

    private bool Expired(PublicationIntent intent, DateTimeOffset now) =>
        now - intent.UpdatedAt > options.ReconcileWindow;

    private static string? SenderOf(PublicationIntent intent) =>
        intent.StepRef is { } step
        && step.StartsWith("email:", StringComparison.Ordinal)
        && step.Length > 6
            ? step[6..]
            : null;

    private static PublicationIntent Unknown(PublicationIntent intent, DateTimeOffset now) =>
        intent with
        {
            State = PublicationStates.OutcomeUnknown,
            Code = PublicationCodes.OutcomeUnknown,
            UpdatedAt = now,
        };
}

/// <summary>The sweep: the reconciler, on an interval, only while <c>EmailExecutor:Enabled</c> is on.</summary>
public sealed class EmailSweepWorker(
    IServiceScopeFactory scopes,
    EmailOptions options,
    ILogger<EmailSweepWorker>? logger = null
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
                    .ServiceProvider.GetRequiredService<EmailReconciler>()
                    .RunOnceAsync(stoppingToken);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger?.LogWarning("The email sweep failed: {Kind}.", exception.GetType().Name);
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
