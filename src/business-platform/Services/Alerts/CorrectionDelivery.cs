// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (delivery of a correction through the existing owner alert machinery)
// Constitutional basis: C-002, C-049, C-059, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Alerts;

public static class CorrectionDeliverySwitches
{
    public const string Enabled = "Ledger:CorrectionDelivery:Enabled";

    /// <summary>On only with the improvement ledger on and the Founder's own switch on; off by default, so no owner is told anything until it is turned on.</summary>
    public static bool On(IConfiguration configuration) =>
        MemorySwitches.On(configuration, MemorySwitches.ImprovementLedger)
        && string.Equals(configuration[Enabled], "true", StringComparison.OrdinalIgnoreCase);
}

/// <summary>
/// Delivers a correction as an in-app owner notice through the one declare path (<see cref="AgentDeclaredAlertService"/>), so the policy picks the class and the
/// channels and the owner's language and mute apply. The notice's deduplication period is the correction itself, so a retry after a crash finds the notice
/// already there and is reported as delivered, never as a second notice. It reports honestly: only a notice that exists is Delivered.
/// </summary>
public sealed class ScopedCorrectionAlertSink(
    IServiceScopeFactory scopes,
    ILogger<ScopedCorrectionAlertSink>? logger = null
) : ICorrectionNoticeSink
{
    public async Task<CorrectionDelivery> DeliverAsync(
        LedgerScope scope,
        CorrectionDisclosure correction,
        CancellationToken ct
    )
    {
        try
        {
            await using var inner = scopes.CreateAsyncScope();
            var result = await inner
                .ServiceProvider.GetRequiredService<AgentDeclaredAlertService>()
                .DeclareAsync(
                    new DeclareAlertRequest(
                        scope.TenantId,
                        scope.RelationshipId,
                        AlertSignals.FigureCorrected,
                        "INFO",
                        correction.SuccessorReconciliationId,
                        AlertPolicy.DeclaredSignals[AlertSignals.FigureCorrected].Category,
                        "ALERTS",
                        correction.SuccessorReconciliationId,
                        new DeclareAlertContext(Correction: correction)
                    ),
                    ct
                );
            return result.AlertId is { } id ? CorrectionDelivery.Done(id.ToString("N"))
                : result.Deduplicated ? CorrectionDelivery.Done("deduplicated")
                : CorrectionDelivery.Declined("NOTICE_NOT_STORED");
        }
        catch (AlertDeclarationException declined)
        {
            logger?.LogInformation(
                "A correction notice was not declared: {Code} tenant={TenantId}.",
                declined.Code,
                scope.TenantId
            );
            var code = AsCode(declined.Code);
            return declined.Code == "ALERT_DECLARATIONS_DISABLED"
                ? CorrectionDelivery.Failed(code)
                : CorrectionDelivery.Declined(code);
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "A correction notice failed: {Type} tenant={TenantId}.",
                error.GetType().Name,
                scope.TenantId
            );
            return CorrectionDelivery.Failed("ALERT_DECLARE_FAILED");
        }
    }

    private static string AsCode(string? code) =>
        string.IsNullOrWhiteSpace(code)
        || !System.Text.RegularExpressions.Regex.IsMatch(code, "^[A-Z0-9_]{1,64}$")
            ? "ALERT_REFUSED"
            : code;
}

/// <summary>Retries the corrections that are still owed: a pass every minute, each correction waiting out its own growing interval.</summary>
public sealed class CorrectionDeliveryHostedService(
    IServiceScopeFactory scopes,
    ICorrectionObligationDirectory directory,
    IConfiguration configuration,
    ILogger<CorrectionDeliveryHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        try
        {
            using var timer = new PeriodicTimer(TimeSpan.FromMinutes(1));
            do
            {
                if (CorrectionDeliverySwitches.On(configuration))
                    try
                    {
                        await using var scope = scopes.CreateAsyncScope();
                        var delivered = await scope
                            .ServiceProvider.GetRequiredService<CorrectionDisclosureService>()
                            .RunPassAsync(directory, 100, stoppingToken);
                        if (delivered > 0)
                            logger.LogInformation(
                                "Delivered {Count} correction notices.",
                                delivered
                            );
                    }
                    catch (Exception exception) when (exception is not OperationCanceledException)
                    {
                        logger.LogError(
                            exception,
                            "A correction delivery pass failed; it is retried next minute."
                        );
                    }
            } while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { }
    }
}
