// Implements: architecture/reference/components/dma-executors-pack.md §3.4, §3.6 (both owner acts and the per-action-type opt-in, read at dispatch) (WC-218 package I; replaces WC217-R037's fail-closed default)
// Constitutional basis: C-001, C-023, C-041, C-059, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// Reads what the owner recorded for one request from the platform's own records: the approved artifact link of the item version, the
/// approval and the scope confirmation of that exact digest (<see cref="RealWorkDecisionService.Check"/>, which also applies expiry and
/// the Decision Space version), and the opt-in of each Business Profile operation. The scope confirmation counts only for the location
/// the request targets. Anything missing, stale or unreadable reads as no act: the default stays fail closed.
/// </summary>
public sealed class LedgerGbpOwnerActs(
    IServiceScopeFactory scopes,
    IApprovedArtifactLinks links,
    IActionPermissionReader permissions,
    ILogger<LedgerGbpOwnerActs>? logger = null
) : IGbpOwnerActs
{
    public async Task<GbpOwnerActs> ReadAsync(ExecutorRequest request, CancellationToken ct)
    {
        try
        {
            var link = await links.FindAsync(
                request.TenantId,
                request.RelationshipId,
                request.ItemId,
                request.ItemVersion,
                ct
            );
            if (
                link is null
                || !string.Equals(
                    link.ArtifactDigest,
                    request.ArtifactDigest,
                    StringComparison.Ordinal
                )
            )
                return GbpOwnerActs.None;
            await using var scope = scopes.CreateAsyncScope();
            var state = scope
                .ServiceProvider.GetRequiredService<RealWorkDecisionService>()
                .Check(
                    request.TenantId,
                    request.RelationshipId,
                    link.ArtifactId,
                    request.ArtifactDigest
                );
            var approved =
                state.Approval is not null
                && (
                    state.BlockedReason is null
                    || state.BlockedReason.StartsWith(
                        "SCOPE_CONFIRMATION",
                        StringComparison.Ordinal
                    )
                );
            var confirmed =
                approved
                && state.Executable
                && state.ScopeConfirmation?.Scope is { } binding
                && string.Equals(binding.AccountId, request.TargetRef, StringComparison.Ordinal);
            var opted = new HashSet<string>(StringComparer.Ordinal);
            foreach (var operation in GbpOperations.All)
                if (
                    await permissions.IsGrantedAsync(
                        request.TenantId,
                        request.RelationshipId,
                        operation,
                        ct
                    )
                    is true
                )
                    opted.Add(operation);
            return new GbpOwnerActs(approved, confirmed, opted);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "The owner acts for a Business Profile request could not be read: {Type}.",
                exception.GetType().Name
            );
            return GbpOwnerActs.None;
        }
    }
}
