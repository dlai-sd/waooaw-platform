// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §7, §12 (WC216-R001 to WC216-R027)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>
/// The policy service of WC-216: rule sets, the verdict store, the advisory classifier, the service, the execution gate and the seam of
/// WC-215. The eleven checks and the fail-closed readers come from <c>AddWc216PolicyChecks</c>; with none registered every check
/// answers <c>HOLD_FOR_OWNER</c>. Every switch defaults to off (<c>Policy:Enabled</c>).
/// </summary>
public static class Wc216P2Registration
{
    public static IServiceCollection AddWc216Policy(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton(PolicyOptions.From(configuration));
        services.TryAddSingleton<IRuleSetStore>(_ => new PostgresRuleSetStore(connection));
        services.TryAddSingleton<IPolicyVerdictStore>(_ => new PostgresPolicyVerdictStore(
            connection
        ));
        services.TryAddSingleton(provider => new RuleSetRepository(
            provider.GetRequiredService<IRuleSetStore>(),
            provider.GetRequiredService<PolicyOptions>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System
        ));
        services.TryAddSingleton<IClaimsModelPort, UnconfiguredClaimsModelPort>();
        services.TryAddSingleton<IClaimsClassifier>(provider => new ClaimsClassifierClient(
            provider.GetRequiredService<IClaimsModelPort>()
        ));
        services.TryAddSingleton<IPolicyCheckService>(provider => new PolicyCheckService(
            provider.GetServices<IPolicyCheck>(),
            provider.GetRequiredService<RuleSetRepository>(),
            provider.GetRequiredService<IPolicyVerdictStore>(),
            provider.GetRequiredService<PolicyOptions>(),
            provider.GetService<IClaimsClassifier>(),
            provider.GetService<ILogger<PolicyCheckService>>()
        ));
        services.TryAddSingleton<IApprovalPolicyRecheck>(provider =>
            provider.GetRequiredService<IPolicyCheckService>() as IApprovalPolicyRecheck
            ?? new NoApprovalPolicyRecheck()
        );
        services.TryAddSingleton<PolicyWorkloadAuthority>();
        services.TryAddScoped<PolicyExecutionGate>();
        // Replace, not TryAdd: this is the real port of WC-215, so it wins over any earlier default whichever is registered first.
        services.Replace(
            ServiceDescriptor.Singleton<IArtifactPolicyVerdicts>(
                provider => new ArtifactPolicyVerdicts(
                    provider.GetRequiredService<IPolicyVerdictStore>(),
                    provider.GetRequiredService<PolicyOptions>()
                )
            )
        );
        return services;
    }
}
