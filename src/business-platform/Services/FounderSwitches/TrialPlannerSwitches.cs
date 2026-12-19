// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.13 and architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md section 12 (WC220-R054, WC220-R056)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

/// <summary>
/// The three Founder switches of the trial planner and its eyes and spend. Each is off unless the settings value or a Founder runtime value says
/// exactly true, so with no value anywhere the delivered behaviour is unchanged (WC220-R056). The runtime overlay writes the value under the
/// configuration key; the Professional Runtime reads the same value live through the platform switches route.
/// </summary>
public static class TrialPlannerSwitches
{
    public const string Planner = "trial_planner_enabled";
    public const string PlannerKey = "TrialPlanner:Enabled";

    public const string Spend = "trial_spend_enabled";
    public const string SpendKey = "TrialSpend:Enabled";

    public const string Observation = "trial_observation_enabled";
    public const string ObservationKey = "TrialObservation:Enabled";

    public const string ModelPass = "trial_model_pass_enabled";
    public const string ModelPassKey = "TrialModelPass:Enabled";

    public static bool On(IConfiguration? configuration, string configurationKey) =>
        string.Equals(configuration?[configurationKey], "true", StringComparison.OrdinalIgnoreCase);

    public static bool PlannerOn(IConfiguration? configuration) => On(configuration, PlannerKey);

    /// <summary>The trial model pass needs the planner on as well: with either off, no pass is minted or accepted.</summary>
    public static bool ModelPassOn(IConfiguration? configuration) =>
        PlannerOn(configuration) && On(configuration, ModelPassKey);
}
