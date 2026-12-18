// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §9 and architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §9 (WC220-R055)
// Constitutional basis: C-001, C-059, C-101

using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>
/// The bounded funnel vocabulary of the journey steps J0 to J8 (WC220-R055). A name belongs to exactly one step, so no caller can send a
/// step or a free value. An event carries a name, its step, an optional domain tag and an optional journey path tag, never a person, a
/// message or business text. It extends the web vocabulary of <c>web/lib/acquisition.ts</c>.
/// </summary>
public static partial class TrialFunnelVocabulary
{
    public static readonly IReadOnlyDictionary<string, string> StepByEvent = new Dictionary<
        string,
        string
    >(StringComparer.Ordinal)
    {
        ["public_page_viewed"] = "J0_DISCOVER",
        ["professional_viewed"] = "J0_DISCOVER",
        ["registration_started"] = "J1_REGISTER",
        ["registration_completed"] = "J1_REGISTER",
        ["notice_given"] = "J1_REGISTER",
        ["trial_start_pressed"] = "J2_START",
        ["trial_started"] = "J2_START",
        ["trial_queued"] = "J2_QUEUED",
        ["trial_queue_released"] = "J2_QUEUED",
        ["picture_ready"] = "J3_KNOW_US",
        ["plan_shown"] = "J4_PROPOSAL",
        ["rhythm_note_sent"] = "J5_RHYTHM",
        ["trial_story_shown"] = "J6_DECIDE",
        ["hire_step_shown"] = "J6_DECIDE",
        ["hire_intent_created"] = "J6_DECIDE",
        ["hire_paid"] = "J7_AFTER_PAYMENT",
        ["carry_over_done"] = "J7_AFTER_PAYMENT",
        ["goal_confirmed"] = "J7_AFTER_PAYMENT",
        ["trial_ended_no_hire"] = "J8_NO_HIRE",
        ["trial_returned"] = "J8_NO_HIRE",
    };

    /// <summary>The ten journey paths of pack 1 section 6.1.</summary>
    public static readonly IReadOnlySet<string> PathTags = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        "RICH_RESPONSIVE",
        "THIN_EVIDENCE",
        "NEW_NO_PRESENCE",
        "SILENT_OWNER",
        "UNREALISTIC_GOAL",
        "PACKAGE_TOO_SMALL",
        "AGENCY_AFFILIATED",
        "CONNECTION_BLOCKED",
        "PACKAGE_CHANGES",
        "TRIAL_ENDING",
    };

    public static bool IsDomainTag(string? value) =>
        value is null || DomainTagPattern().IsMatch(value);

    [GeneratedRegex("^[a-z][a-z0-9_]{1,47}$")]
    private static partial Regex DomainTagPattern();
}

public sealed class TrialFunnelService(
    ITrialFunnelStore store,
    IConfiguration configuration,
    TimeProvider clock
)
{
    /// <summary>
    /// Records one event. False, with nothing stored, when the Founder switch is off, the name is not in the vocabulary, or a tag is outside
    /// its closed shape.
    /// </summary>
    public async Task<bool> RecordAsync(
        string eventName,
        string? domainTag,
        string? pathTag,
        CancellationToken cancellationToken
    )
    {
        if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.FunnelKey))
            return false;
        if (
            !TrialFunnelVocabulary.StepByEvent.TryGetValue(eventName, out var step)
            || !TrialFunnelVocabulary.IsDomainTag(domainTag)
            || (pathTag is not null && !TrialFunnelVocabulary.PathTags.Contains(pathTag))
        )
            return false;
        await store.AppendAsync(
            eventName,
            step,
            domainTag,
            pathTag,
            clock.GetUtcNow(),
            cancellationToken
        );
        return true;
    }

    /// <summary>A server-side event must never break the step that raised it.</summary>
    public async Task TryRecordAsync(
        string eventName,
        string? domainTag,
        string? pathTag,
        CancellationToken cancellationToken
    )
    {
        try
        {
            await RecordAsync(eventName, domainTag, pathTag, cancellationToken);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            // The event is a measurement; losing one is better than failing a hire or a trial end.
        }
    }
}
