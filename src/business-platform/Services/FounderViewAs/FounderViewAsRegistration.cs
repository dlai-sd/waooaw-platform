// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.FounderViewAs;

public static class FounderViewAsRegistration
{
    /// <summary>
    /// Registers "View as customer". With the Founder switch founder_view_as_enabled off (its default) every request that asks for a view is
    /// refused and nothing else changes: a request without the view header never touches any of this.
    /// </summary>
    public static IServiceCollection AddFounderViewAs(this IServiceCollection services)
    {
        services.AddSingleton<ViewAsTicketService>();
        services.AddSingleton<IViewAsAudit, LoggingViewAsAudit>();
        services.AddScoped<IViewAsCustomerResolver, IdentityViewAsCustomerResolver>();
        services.AddScoped<FounderViewAsGate>();
        return services;
    }
}
