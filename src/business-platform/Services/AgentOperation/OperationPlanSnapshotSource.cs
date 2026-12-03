// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R001, R002, R013
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-052

using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>Builds the operation caller of one active participant of a relationship, or null when they have no active role.</summary>
public interface IOperationCallerFactory
{
    Task<OperationCaller?> CreateAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        CancellationToken ct
    );
}

public sealed class WorkbenchOperationCallerFactory(
    EmploymentRelationshipService relationships,
    WorkbenchProjectionService projection
) : IOperationCallerFactory
{
    public async Task<OperationCaller?> CreateAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        CancellationToken ct
    )
    {
        var role = await relationships.GetActiveRoleAsync(
            tenantId,
            relationshipId,
            participantId,
            ct
        );
        if (role is null)
            return null;
        var context = await projection.NarrowAsync(
            new WorkbenchContext(
                tenantId,
                relationshipId,
                participantId.ToString("D"),
                participantId,
                role.Value,
                WorkbenchAudiences.FromRole(role.Value),
                Guid.NewGuid().ToString("D")
            ),
            ct
        );
        return new OperationCaller(
            tenantId,
            relationshipId,
            participantId,
            participantId.ToString("D"),
            context.Audience,
            context
        );
    }
}

/// <summary>
/// Reads the plan for the conversation context the same way for every channel. The operation service is resolved when
/// needed, because it posts into the conversation and the conversation resolves this source.
/// </summary>
public sealed class OperationPlanSnapshotSource(
    IServiceProvider services,
    IOptions<WorkbenchOptions> options
) : IPlanSnapshotSource
{
    public async Task<OperationPlanSnapshot> GetAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        if (!options.Value.Enabled)
            return OperationPlanSnapshot.Unavailable;
        var caller = await services
            .GetRequiredService<IOperationCallerFactory>()
            .CreateAsync(tenantId, relationshipId, participantId, ct);
        return caller is null
            ? OperationPlanSnapshot.Unavailable
            : await services
                .GetRequiredService<AgentOperationService>()
                .GetPlanSnapshotAsync(caller, ct);
    }
}
