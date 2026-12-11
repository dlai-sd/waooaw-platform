// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R009 (the run context a restarted scheduler asks for before its stop barrier; WC-218 package I, the WC-217 G promise)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, ADR-046

using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>
/// What the Constitutional Engine needs to answer the stop fence for one relationship, as the platform holds it now: the contract identity
/// the platform itself uses in every engine call (the relationship's), the Decision Space version in force, and the system actor the run
/// is delegated to. No person's authority is borrowed and nothing here is a credential.
/// </summary>
public sealed record SchedulerRunContextView(
    string ContractId,
    long DecisionSpaceVersion,
    string DelegatedActorId
);

public interface ISchedulerRunContext
{
    /// <summary>Null when the relationship is unknown to the tenant or no Decision Space version is in force.</summary>
    Task<SchedulerRunContextView?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

/// <summary>Reads through the relationship check and the Decision Space versions the platform already keeps; it writes nothing.</summary>
public sealed class SchedulerRunContext(
    IRelationshipTenantCheck relationships,
    IDecisionSpaceVersions versions
) : ISchedulerRunContext
{
    public async Task<SchedulerRunContextView?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        if (!await relationships.ExistsAsync(tenantId, relationshipId, ct))
            return null;
        return versions.Current(tenantId, relationshipId) is { } version and >= 1
            ? new SchedulerRunContextView(
                relationshipId.ToString("D"),
                version,
                SchedulerActor.Name
            )
            : null;
    }
}
