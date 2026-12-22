// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.3
// Constitutional basis: C-049, C-059, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services.FounderSwitches;

namespace Waooaw.BusinessPlatform.Services.QualityThresholds;

/// <summary>Wires the Founder's quality thresholds. Inert until a Founder writes a value: with no row every value is the catalogue initial.</summary>
public static class QualityThresholdRegistration
{
    public static IServiceCollection AddQualityThresholds(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(_ =>
            QualityThresholdCatalogue.Load(QualityThresholdCatalogue.DefaultPath)
        );
        services.TryAddSingleton<IQualityThresholdStore>(_ =>
            Wc219FRegistration.ConnectionOf(configuration) is { } connection
                ? new PostgresQualityThresholdStore(connection)
                : new InMemoryQualityThresholdStore()
        );
        services.TryAddSingleton<IProfessionalTypeSource>(_ =>
            Wc219FRegistration.ConnectionOf(configuration) is { } connection
                ? new PostgresProfessionalTypeSource(connection)
                : new FixedProfessionalTypeSource()
        );
        services.TryAddSingleton(provider => new QualityThresholdService(
            provider.GetRequiredService<IQualityThresholdStore>(),
            provider.GetRequiredService<QualityThresholdCatalogue>(),
            provider.GetRequiredService<IProfessionalTypeSource>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System
        ));
        return services;
    }
}
