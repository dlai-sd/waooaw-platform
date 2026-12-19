// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

/// <summary>
/// The Founder switch <c>ai_native_trial_ui</c>. It is off unless the settings value or a Founder runtime value says exactly true, so with
/// no value anywhere the delivered behaviour is unchanged (WC220-R056). The runtime overlay writes the value under the configuration key.
/// </summary>
public static class AiNativeTrialSwitch
{
    public const string Key = "ai_native_trial_ui";
    public const string ConfigurationKey = "AiNativeTrial:UiEnabled";

    public static bool IsOn(IConfiguration? configuration) =>
        string.Equals(configuration?[ConfigurationKey], "true", StringComparison.OrdinalIgnoreCase);
}
