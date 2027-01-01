// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4, 6.5, 6.7, 6.11, 6.13 (WC220-R016, R020, R025, R052, R054)
// Constitutional basis: C-001, C-059, C-101

using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.TrialPlanner;

public static class TrialPlannerRegistration
{
    /// <summary>
    /// Registers the planner's state and trajectory store and its service. Every route behind it answers as if it did not exist until the Founder
    /// switch trial_planner_enabled is true.
    /// </summary>
    public static IServiceCollection AddTrialPlanner(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.AddSingleton<ITrialPlannerStore>(_ => new PostgresTrialPlannerStore(connection));
        services.AddSingleton<IEffectiveStopReader>(_ => new PostgresEffectiveStopReader(
            connection
        ));
        services.AddScoped(provider => new TrialPlannerService(
            provider.GetRequiredService<ITrialPlannerStore>(),
            provider.GetRequiredService<IKillSwitchStore>(),
            provider.GetService<ITurnCitationRecorder>(),
            provider.GetService<IEffectiveStopReader>()
        ));
        services.AddScoped(provider => new TrialPlannerFactWriter(
            provider.GetRequiredService<ITrialPlannerStore>()
        ));
        // The planner's own reads (Google page, public place, public channel) and the trial model pass share the same switches.
        services.AddTrialModelPass(configuration);
        return services;
    }
}
