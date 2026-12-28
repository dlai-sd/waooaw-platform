// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §4.3, §5 (WC218-R032, WC218-R034)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>
/// The Instagram specifics of WC-218: the real approved-asset source over the private asset store, the delivery route's service and the
/// capability rule set as data. It replaces the WC-217 defaults whatever the order of registration; with no asset store address
/// (<c>Publication:AssetStoreUrl</c>) every default still fails closed, and nothing is on without <c>Publication:Enabled</c>.
/// </summary>
public static class Wc218BRegistration
{
    public static IServiceCollection AddWc218B(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(AssetStoreOptions.From(configuration));
        services.TryAddSingleton<IStorageTokenSource>(
            provider => new ManagedIdentityStorageTokenSource(
                configuration,
                HttpClientOf(provider),
                provider.GetService<TimeProvider>() ?? TimeProvider.System
            )
        );
        services.TryAddSingleton<IApprovedAssetBlobStore>(provider =>
            provider.GetRequiredService<AssetStoreOptions>().ContainerUri is { } container
                ? new HttpApprovedAssetBlobStore(
                    HttpClientOf(provider),
                    container,
                    provider.GetRequiredService<IStorageTokenSource>()
                )
                : new UnconfiguredApprovedAssetBlobStore()
        );
        services.Replace(
            ServiceDescriptor.Singleton<IApprovedAssetSource>(
                provider => new StoreBackedApprovedAssetSource(
                    provider.GetRequiredService<IApprovedAssetBlobStore>(),
                    provider.GetService<ILogger<StoreBackedApprovedAssetSource>>()
                )
            )
        );
        services.TryAddSingleton(provider => new ApprovedAssetDelivery(
            provider.GetRequiredService<IMediaDeliveryUrlService>(),
            provider.GetRequiredService<IApprovedAssetBlobStore>(),
            provider.GetService<ILogger<ApprovedAssetDelivery>>()
        ));
        // The versioned format definitions of the publishing integration (WC229-R045). Unset: no generic format check runs and the family checks are unchanged. Set: the file must be
        // readable, or publication fails closed.
        // Unset, the definitions the publishing integration shipped beside the service are used when present (the shipped file carries only verified definitions, so it enforces nothing until a
        // source is verified); a deployment can still name another file.
        var packagedFormats = Path.Combine(
            AppContext.BaseDirectory,
            "Catalog",
            "FormatConstraints",
            "publication-format-constraints.v1.json"
        );
        var formatsFileSetting = configuration["Publication:FormatConstraintsFile"]?.Trim();
        if (string.IsNullOrEmpty(formatsFileSetting) && File.Exists(packagedFormats))
            formatsFileSetting = packagedFormats;
        if (formatsFileSetting is { Length: > 0 } formatsFile)
            services.Replace(
                ServiceDescriptor.Singleton<IFormatConstraintSource>(
                    new FileFormatConstraintSource(formatsFile)
                )
            );
        if (configuration[CapabilityRuleSetJson.FileKey]?.Trim() is { Length: > 0 } rulesFile)
            services.Replace(
                ServiceDescriptor.Singleton<ICapabilityRuleSource>(
                    new FileCapabilityRuleSource(rulesFile)
                )
            );
        return services;
    }

    private static HttpClient HttpClientOf(IServiceProvider provider) =>
        provider.GetService<IHttpClientFactory>()?.CreateClient() ?? new HttpClient();
}
