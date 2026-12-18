// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §12 (WC220-R056)
// Constitutional basis: C-001, C-059, C-101

using System.Globalization;
using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>
/// The Founder switches of the end of a trial, the hire and the platform trial protections. Every one is off unless the settings value
/// or a Founder runtime value says exactly true, so with no value anywhere the delivered behaviour is unchanged (WC220-R056). The
/// runtime overlay writes a Founder value under the configuration key. Reuses the pattern of <c>AiNativeTrialSwitch</c>.
/// </summary>
public static class TrialEndHireSwitches
{
    public const string EndHire = "trial_end_hire_enabled";
    public const string EndHireKey = "TrialEndHire:Enabled";

    public const string DailyCeiling = "trial_daily_ceiling_enabled";
    public const string DailyCeilingKey = "TrialCeiling:Enabled";

    /// <summary>True queues every new trial start with the reason PAUSED; a trial already started is unaffected.</summary>
    public const string AdmissionPaused = "trial_admission_paused";
    public const string AdmissionPausedKey = "TrialCeiling:Paused";

    public const string Funnel = "trial_funnel_events_enabled";
    public const string FunnelKey = "TrialFunnel:Enabled";

    public const string Board = "trial_founder_board_enabled";
    public const string BoardKey = "TrialEconomics:BoardEnabled";

    /// <summary>The ceiling in paise per India-time day. A Founder value; absent means 0, which queues every new start while the ceiling is on.</summary>
    public const string DailyPaiseKey = "TrialCeiling:DailyPaise";

    /// <summary>The first tranche of a trial in paise (pack 4 tranche T1); the amount one admitted start reserves against the ceiling.</summary>
    public const string FirstSlicePaiseKey = "TrialCeiling:FirstSlicePaise";

    public const string QueueHoursKey = "TrialCeiling:QueueHours";
    public const int DefaultQueueHours = 72;

    /// <summary>The Founder's first-review count (FR-13): a cut with fewer trials is marked too few to read.</summary>
    public const string MinCohortKey = "TrialEconomics:MinCohort";
    public const int DefaultMinCohort = 50;

    public static bool On(IConfiguration? configuration, string configurationKey) =>
        string.Equals(
            configuration?[configurationKey],
            "true",
            StringComparison.OrdinalIgnoreCase
        );

    public static long Number(IConfiguration? configuration, string configurationKey, long fallback) =>
        long.TryParse(
            configuration?[configurationKey],
            NumberStyles.Integer,
            CultureInfo.InvariantCulture,
            out var value
        )
        && value >= 0
            ? value
            : fallback;
}
