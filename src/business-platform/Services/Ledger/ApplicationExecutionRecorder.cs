// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.7 (WC229-R047: the work a lesson was applied to was actually executed)
// Constitutional basis: C-023, C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>Called by an executor once the provider's own receipt says the approved work was done.</summary>
public interface IApplicationExecutionRecorder
{
    Task RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string executionRef,
        CancellationToken ct
    );

    /// <summary>The same, for an executor that holds the approved artifact's digest (the one value every executor request carries) and not its id.</summary>
    Task RecordByDigestAsync(
        Guid tenantId,
        Guid relationshipId,
        string artifactDigest,
        string executionRef,
        CancellationToken ct
    );
}

/// <summary>
/// Records execution for the lesson applications of one piece of work, from an authoritative execution receipt (WC229-R047). The work reference travels beside the approved artifact
/// (stamped when the proposal was registered); an artifact without one, or a work reference with no application in this relationship, records nothing. It is never called for a
/// proposal, an approval or an attempt. The work is already done when this runs, so a failure to record is logged and never undoes or fails it; the receipt it was called with stays
/// the authority and a later call with the same receipt records it.
/// </summary>
public sealed class LedgerApplicationExecutionRecorder(
    RealWorkArtifactService artifacts,
    ImprovementLedgerService ledger,
    ILogger<LedgerApplicationExecutionRecorder>? logger = null
) : IApplicationExecutionRecorder
{
    public Task RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string executionRef,
        CancellationToken ct
    ) =>
        RecordWorkAsync(
            tenantId,
            relationshipId,
            artifacts.Get(tenantId, relationshipId, artifactId)?.WorkRef,
            executionRef,
            ct
        );

    public Task RecordByDigestAsync(
        Guid tenantId,
        Guid relationshipId,
        string artifactDigest,
        string executionRef,
        CancellationToken ct
    ) =>
        RecordWorkAsync(
            tenantId,
            relationshipId,
            artifacts
                .List(tenantId, relationshipId)
                .FirstOrDefault(item =>
                    item.Status == ArtifactStatus.Locked
                    && string.Equals(item.Digest, artifactDigest, StringComparison.Ordinal)
                    && item.WorkRef is not null
                )
                ?.WorkRef,
            executionRef,
            ct
        );

    private async Task RecordWorkAsync(
        Guid tenantId,
        Guid relationshipId,
        string? workRef,
        string executionRef,
        CancellationToken ct
    )
    {
        try
        {
            if (workRef is null || string.IsNullOrWhiteSpace(executionRef))
                return;
            await ledger.RecordApplicationExecutionAsync(
                new LedgerScope(tenantId, relationshipId),
                relationshipId,
                workRef,
                executionRef,
                ct
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "Application execution was not recorded: {Type}.",
                error.GetType().Name
            );
        }
    }
}
