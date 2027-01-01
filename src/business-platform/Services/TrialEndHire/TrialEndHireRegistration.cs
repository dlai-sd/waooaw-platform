// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.10 (WC220-R065), §11 (WC220-R031 to WC220-R036, WC220-R048, WC220-R055, WC220-R057)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services.FounderSwitches;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

public static class TrialEndHireRegistration
{
    /// <summary>
    /// Registers the end-of-trial, hire, retention, ceiling, funnel and board services. Every behaviour is behind its own Founder switch,
    /// off by default, so registering them changes nothing for a caller until a Founder turns one on. Call after the context and ledger
    /// registration, which these services reuse.
    /// </summary>
    public static IServiceCollection AddTrialEndHire(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            Wc219FRegistration.ConnectionOf(configuration)
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton<ITrialBillingReader, HttpTrialBillingReader>();
        services.TryAddSingleton<ITrialHireLinkStore>(_ => new PostgresTrialHireLinkStore(
            connection
        ));
        services.TryAddSingleton<ICarryOverStore>(_ => new PostgresCarryOverStore(connection));
        services.TryAddSingleton<ITrialRetentionStore>(_ => new PostgresTrialRetentionStore(
            connection
        ));
        services.TryAddSingleton<ITrialQueueStore>(_ => new PostgresTrialQueueStore(connection));
        services.TryAddSingleton<ITrialFunnelStore>(_ => new PostgresTrialFunnelStore(connection));
        services.TryAddSingleton<ITrialErasure>(provider => new PostgresTrialErasure(
            connection,
            provider.GetRequiredService<Waooaw.BusinessPlatform.Services.Context.PostgresMemoryRetention>()
        ));
        services.TryAddSingleton<IMonthlyContributionSource, BillingMonthlyContributionSource>();
        services.TryAddSingleton<ITrialCostReportReader, HttpTrialCostReportReader>();
        services.TryAddSingleton<IDomainTagResolver, AgentTypeDomainTagResolver>();
        services.TryAddScoped<ITrialBindingLookup, EfTrialBindingLookup>();
        services.TryAddScoped<IHirePaymentReferenceLookup, EfHirePaymentReferenceLookup>();
        services.TryAddScoped<ITrialPreviewSource, StorePreviewSource>();
        services.TryAddScoped<IStoryEvidenceSource, StoreStoryEvidenceSource>();
        services.TryAddScoped<IHireGoalPort, ConfigurationHireGoalPort>();
        services.AddScoped<TrialFunnelService>();
        services.AddScoped<TrialStatusService>();
        services.AddScoped<TrialStoryService>();
        services.AddScoped<TrialRetentionService>();
        services.AddScoped<TrialHireLinkService>();
        services.AddScoped<ICarriedContextSource, TrialCarriedContextSource>();
        services.AddScoped<HireStartService>();
        services.AddScoped<HirePaidSignal>();
        services.AddScoped<HireGoalConfirmationService>();
        services.TryAddScoped<IStoredDeclarationReader, EfStoredDeclarationReader>();
        services.TryAddScoped<IHiredPackageSource, BillingCurrentPackageSource>();
        services.AddScoped<TrialHireContinuityService>();
        services.AddScoped<PackageFitService>();
        services.AddScoped<TrialAdmissionGate>();
        services.AddScoped<TrialQueueService>();
        services.AddScoped<TrialEconomicsService>();
        services.AddScoped<TrialCostReportService>();
        services.AddHostedService<TrialRetentionHostedService>();
        services.AddHostedService<TrialCarryOverHostedService>();
        services.AddHostedService<TrialQueueHostedService>();
        return services;
    }
}
