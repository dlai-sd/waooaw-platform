// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, Publish evidence guard (WC215-R029, WC215-R042)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>Until the approval package registers the real ports, nothing is linked, so a guarded publish refuses.</summary>
public sealed class UnlinkedApprovedArtifactLinks : IApprovedArtifactLinks
{
    public Task<ApprovedArtifactLink?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    ) => Task.FromResult<ApprovedArtifactLink?>(null);
}

/// <summary>No window is configured, so a guarded publish refuses.</summary>
public sealed class UnconfiguredApprovalWindows : IApprovalWindows
{
    public int? HoursFor(string artifactType) => null;
}

/// <summary>The publish evidence guard of WC-215. The switch <c>PublishGuard:Enabled</c> defaults to off.</summary>
public static class Wc215B2Registration
{
    public static IServiceCollection AddWc215PublishGuard(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton<IApprovedArtifactLinks, UnlinkedApprovedArtifactLinks>();
        services.TryAddSingleton<IApprovalWindows, UnconfiguredApprovalWindows>();
        services.TryAddSingleton(PublishGuardOptions.From(configuration));
        services.TryAddScoped<IPublishEvidenceGuard, PublishEvidenceGuard>();
        return services;
    }
}
