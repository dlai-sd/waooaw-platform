// Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §5 N1 (the declare path of WC213-R049, used by the executors' owner notices) (WC-218 package I)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Services.Alerts;

/// <summary>
/// Raises an owner notice through the one declare path (<see cref="AgentDeclaredAlertService"/>), so the policy, not the executor, picks
/// the class and the channels. A notice that cannot be declared (the declare switch is off, the signal is refused, the store fails) is
/// logged with ids only and never stops the executor that asked.
/// </summary>
public interface IOwnerAlertDeclarer
{
    Task DeclareAsync(
        Guid tenantId,
        Guid relationshipId,
        string signal,
        string period,
        string? subjectId,
        string? title,
        CancellationToken ct
    );
}

public sealed class ScopedOwnerAlertDeclarer(
    IServiceScopeFactory scopes,
    ILogger<ScopedOwnerAlertDeclarer>? logger = null
) : IOwnerAlertDeclarer
{
    private const string Severity = "WARNING";

    public async Task DeclareAsync(
        Guid tenantId,
        Guid relationshipId,
        string signal,
        string period,
        string? subjectId,
        string? title,
        CancellationToken ct
    )
    {
        if (!AlertPolicy.IsKnownDeclaredSignal(AlertSources.AgentDeclared, signal))
        {
            logger?.LogWarning("An owner notice named a signal the policy does not know.");
            return;
        }
        try
        {
            await using var scope = scopes.CreateAsyncScope();
            await scope
                .ServiceProvider.GetRequiredService<AgentDeclaredAlertService>()
                .DeclareAsync(
                    new DeclareAlertRequest(
                        tenantId,
                        relationshipId,
                        signal,
                        Severity,
                        period,
                        AlertPolicy.DeclaredSignals[signal].Category,
                        "ALERTS",
                        subjectId,
                        new DeclareAlertContext(Title: title)
                    ),
                    ct
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogInformation(
                "An owner notice was not declared: {Type} {Signal} tenant={TenantId}.",
                exception is AlertDeclarationException declaration
                    ? declaration.Code
                    : exception.GetType().Name,
                signal,
                tenantId
            );
        }
    }
}
