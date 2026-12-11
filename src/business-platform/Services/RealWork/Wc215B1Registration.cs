// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §5 F2, F3, §8, §9 GF-R007, GF-R015 (WC215-R021, WC215-R024, WC215-R037)
// Constitutional basis: C-023, C-059, C-063, ADR-058

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>
/// The approval artifact of WC-215: the real link store and approval windows the publish guard reads, the owner's two acts and the
/// expiry policy. Every switch defaults to off (<c>PublishGuard:Enabled</c>, <c>SkillEngine:ApprovalExpiryEnabled</c>).
/// </summary>
public static class Wc215B1Registration
{
    public static IServiceCollection AddWc215Approval(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton<IApprovedArtifactLinkStore>(
            _ => new PostgresApprovedArtifactLinkStore(connection)
        );
        services.TryAddSingleton<IApprovedOfferStore>(_ => new PostgresApprovedOfferStore(
            connection
        ));
        // Replace, not TryAdd: these are the real ports, so they win over the fail-closed defaults whichever is registered first.
        services.Replace(
            ServiceDescriptor.Singleton<IApprovedArtifactLinks>(
                provider => new ApprovedArtifactLinks(
                    provider.GetRequiredService<IApprovedArtifactLinkStore>()
                )
            )
        );
        services.Replace(
            ServiceDescriptor.Singleton<IApprovalWindows>(provider => new ApprovalWindows(
                provider.GetRequiredService<IConfiguration>()
            ))
        );
        services.TryAddSingleton(ApprovalArtifactOptions.From(configuration));
        services.TryAddSingleton(provider => new ApprovalExpiryPolicy(
            string.Equals(
                configuration[ApprovalWindowOptions.ExpiryKey],
                "true",
                StringComparison.OrdinalIgnoreCase
            ),
            provider.GetRequiredService<IApprovalWindows>()
        ));
        services.TryAddScoped<ApprovalArtifactService>();
        return services;
    }
}
