// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R050, WC213-R057, WC213-R060, WC213-R062, WC213-R063, WC213-R064
// Constitutional basis: C-023, C-059, C-063, ADR-058

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Alerts;

/// <summary>Owner digest and alerts, conversation routing and the approval core of WC-213. Every switch defaults to off.</summary>
public static class Wc213CRegistration
{
    public static IServiceCollection AddWc213C(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton<IOwnerLanguageSource, UnknownOwnerLanguageSource>();
        services.TryAddSingleton<IApprovalDigestSource, ArtifactApprovalDigestSource>();
        services.TryAddScoped<ApprovalDigestBuilder>();
        services.TryAddSingleton(
            Options.Create(
                new AgentDeclaredAlertOptions
                {
                    Enabled = string.Equals(
                        configuration["SkillEngine:AgentDeclaredAlertsEnabled"],
                        "true",
                        StringComparison.OrdinalIgnoreCase
                    ),
                }
            )
        );
        services.TryAddScoped<AgentDeclaredAlertService>();

        services.TryAddSingleton<IConversationSkillRouter, ConfigurationConversationSkillRouter>();

        services.TryAddSingleton<IApprovalDecidedPublisher, UnconfiguredApprovalDecidedPublisher>();
        services.TryAddSingleton(sp => new ApprovalDecidedNotifier(
            sp.GetRequiredService<IApprovalDecidedPublisher>()
        ));
        services.TryAddScoped<RealWorkWithdrawalService>();
        // Read on first use; a deployed environment that declares the approval settings but omits a window fails start-up.
        services.TryAddSingleton(sp =>
            ApprovalWindowOptions.From(sp.GetRequiredService<IConfiguration>())
        );
        services.AddHostedService<ApprovalWindowStartupCheck>();
        return services;
    }
}
