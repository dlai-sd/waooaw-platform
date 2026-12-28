// Implements: architecture/reference/components/dma-executors-pack.md §5 (WC218-R037 to WC218-R055)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>
/// The paid advertising and boost executor of WC-218 (package C). It reads the shared pre-flight, the sandbox guard and the intent store
/// from the publish pipeline's registration (<c>AddWc217Publication</c>), so that registration must be added too. Every switch is off by
/// default (<c>AdsExecutor:Enabled</c>); every port defaults to a fail-closed implementation, so with nothing connected the ads client is
/// mode <c>NONE</c>, no ad account is bound, no approval and no Thread Catalog unit exist, nothing can be reserved and nothing is sent.
/// The safe-direction pause is absent until <c>AdsExecutor:SafeDirectionPause</c> is set, which only the Founder's acceptance of ADR-069
/// decision 6 does.
/// </summary>
public static class Wc218CRegistration
{
    private sealed class CostReservationDecorated;

    public static IServiceCollection AddWc218Ads(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton(provider =>
            AdsOptions.From(configuration, provider.GetService<IHostEnvironment>()?.EnvironmentName)
        );
        services.TryAddSingleton<IBoostCampaignStore>(_ => new PostgresBoostCampaignStore(
            connection
        ));
        services.TryAddSingleton<ISafeDirectionJournal>(_ => new PostgresSafeDirectionJournal(
            connection
        ));
        services.TryAddSingleton<IMetaAdsClient, UnconfiguredMetaAdsClient>();
        services.TryAddSingleton<IAdAccountBindingReader, UnconfiguredAdAccountBindingReader>();
        services.TryAddSingleton<IAdAccountEntitlements, UnconfiguredAdAccountEntitlements>();
        services.TryAddSingleton<IBoostApprovalReader, UnconfiguredBoostApprovalReader>();
        services.TryAddSingleton<IAdsRuleSetSource, SeedAdsRuleSetSource>();
        services.TryAddSingleton<IAdWalletDirectory, UnconfiguredAdWalletDirectory>();
        services.TryAddSingleton<IAdGrantBalance>(provider => new PostgresAdGrantLedger(
            connection,
            provider.GetRequiredService<IAdWalletDirectory>()
        ));
        services.TryAddSingleton<IAdMonthlyCeilingReader, UnconfiguredAdMonthlyCeilingReader>();
        services.TryAddSingleton<IAdThreadCatalogUnits, UnregisteredAdThreadCatalogUnits>();
        services.TryAddSingleton<IAdSpendLedgerReader, UnconfiguredAdSpendLedgerReader>();
        services.TryAddSingleton<IAdsAlerts, UnconfiguredAdsAlerts>();
        services.TryAddSingleton<ISpendHaltEvidence, UnavailableSpendHaltEvidence>();
        services.TryAddSingleton<ICeAvailability, UnavailableCe>();
        services.TryAddSingleton<IQueuedSendCanceller, NoQueuedSends>();
        services.TryAddSingleton<IAdsWalletModel>(_ => new ConfigurationAdsWalletModel(
            configuration
        ));
        services.TryAddSingleton<IAdSpendReservations>(provider => new AdSpendReservations(
            provider.GetRequiredService<IBoostCampaignStore>(),
            provider.GetRequiredService<IAdGrantBalance>(),
            provider.GetRequiredService<IAdMonthlyCeilingReader>(),
            provider.GetRequiredService<IAdThreadCatalogUnits>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetRequiredService<IAdsWalletModel>()
        ));

        // Check 3 of the shared pre-flight is family-blind: the advertising family goes to the spend reservation, every other family to
        // the port that was registered before.
        if (services.All(descriptor => descriptor.ServiceType != typeof(CostReservationDecorated)))
        {
            services.AddSingleton<CostReservationDecorated>();
            var previous = services.LastOrDefault(descriptor =>
                descriptor.ServiceType == typeof(ICostReservationPort)
            );
            if (previous is not null)
                services.Remove(previous);
            services.AddScoped<ICostReservationPort>(provider => new AdsCostReservationPort(
                InnerPort(provider, previous),
                provider.GetRequiredService<IAdSpendReservations>(),
                provider.GetRequiredService<IBoostApprovalReader>()
            ));
        }

        services.TryAddEnumerable(ServiceDescriptor.Scoped<IFamilyPreflight, AdsFamilyPreflight>());
        services.TryAddScoped(provider => new SafeDirectionPause(
            provider.GetRequiredService<AdsOptions>(),
            provider.GetRequiredService<ISafeDirectionJournal>(),
            provider.GetRequiredService<IBoostCampaignStore>(),
            provider.GetRequiredService<IMetaAdsClient>(),
            provider.GetRequiredService<IPublicationStopReader>(),
            provider.GetRequiredService<ICeAvailability>(),
            provider.GetRequiredService<ISpendHaltEvidence>(),
            provider.GetRequiredService<IQueuedSendCanceller>(),
            provider.GetRequiredService<IAdsAlerts>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<SafeDirectionPause>>()
        ));
        services.TryAddScoped(provider => new BoostExecutor(
            provider.GetRequiredService<IExecutorPreflight>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IBoostCampaignStore>(),
            provider.GetRequiredService<IMetaAdsClient>(),
            provider.GetRequiredService<IBoostApprovalReader>(),
            provider.GetRequiredService<IAdsRuleSetSource>(),
            provider.GetRequiredService<IAdSpendReservations>(),
            provider.GetRequiredService<SafeDirectionPause>(),
            provider.GetRequiredService<IAdsAlerts>(),
            provider.GetRequiredService<AdsOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<BoostExecutor>>(),
            provider.GetService<Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder>()
        ));
        services.TryAddScoped<IAdsConnection>(provider =>
            provider.GetRequiredService<BoostExecutor>()
        );
        services.TryAddScoped(provider => new SpendMonitor(
            provider.GetRequiredService<IBoostCampaignStore>(),
            provider.GetRequiredService<IMetaAdsClient>(),
            provider.GetRequiredService<IAdGrantBalance>(),
            provider.GetRequiredService<IAdSpendLedgerReader>(),
            provider.GetRequiredService<IPublicationStopReader>(),
            provider.GetRequiredService<IBoostApprovalReader>(),
            provider.GetRequiredService<IAdAccountBindingReader>(),
            provider.GetRequiredService<IAdsConnection>(),
            provider.GetRequiredService<SafeDirectionPause>(),
            provider.GetRequiredService<ICeAvailability>(),
            provider.GetRequiredService<IAdsAlerts>(),
            provider.GetRequiredService<AdsOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<SpendMonitor>>()
        ));
        services.TryAddScoped(provider => new AdsReconciler(
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IBoostCampaignStore>(),
            provider.GetRequiredService<IMetaAdsClient>(),
            provider.GetRequiredService<IAdsAlerts>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<AdsReconciler>>()
        ));
        services.AddHostedService<AdsStartupCheck>();
        services.AddHostedService<AdsSweepWorker>();
        return services;
    }

    private static ICostReservationPort InnerPort(
        IServiceProvider provider,
        ServiceDescriptor? previous
    ) =>
        previous switch
        {
            null => new NoCostReservation(),
            { ImplementationInstance: ICostReservationPort instance } => instance,
            { ImplementationFactory: { } factory } => (ICostReservationPort)factory(provider),
            { ImplementationType: { } type } => (ICostReservationPort)
                ActivatorUtilities.CreateInstance(provider, type),
            _ => new NoCostReservation(),
        };
}
