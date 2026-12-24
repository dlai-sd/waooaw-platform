// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-24, SD-25
// Constitutional basis: C-059 (Implementation Traceability)
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.Binding;

public static class BindingRegistration
{
    /// <summary>Registers the pin reader, the hire pin writer and the upgrade service. Customer approval of an upgrade is off unless configured.</summary>
    public static IServiceCollection AddEmploymentBinding(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton<IEmploymentPinReader>(_ => new PostgresEmploymentPinReader(
            connection
        ));
        services.AddSingleton<IHirePinSource>(provider => new PlatformHirePinSource(
            provider.GetRequiredService<IPromptLayerStore>()
        ));
        services.AddSingleton<IHirePinSource>(provider => new AdmittedSkillLayerPinSource(
            provider.GetRequiredService<IPromptLayerStore>()
        ));
        services.AddSingleton<IHirePinSource, AcquisitionQuoteCostPolicyPinSource>();
        services.AddSingleton<IHirePinSource>(provider =>
            provider.GetService<IAdmittedExperienceManifestSource>() is { } manifests
            && provider.GetService<IOptions<EmploymentWorkspaceOptions>>() is { } workspace
                ? new ExperienceDomainBlockPinSource(manifests, workspace)
                : new NoHirePinSource()
        );
        services.TryAddSingleton<IEmploymentPinWriter>(provider => new EmploymentPinWriter(
            provider.GetServices<IHirePinSource>(),
            provider.GetService<TimeProvider>()
        ));
        services.TryAddSingleton(provider => new EmploymentUpgradeService(
            connection,
            new EmploymentUpgradeOptions
            {
                CustomerMayApprove = configuration.GetValue<bool>(
                    "EmploymentBinding:CustomerMayApproveUpgrade"
                ),
            },
            provider.GetService<TimeProvider>()
        ));
        return services;
    }
}
