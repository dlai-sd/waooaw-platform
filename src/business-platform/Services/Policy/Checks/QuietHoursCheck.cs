// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.6, §10 GI-R029, GI-R030 (WC216-R010, WC216-R011, WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-063

using System.Globalization;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>quiet_hours</c>: the customer's send window and the frequency caps, all read from the rule set (<c>sendWindows</c>,
/// <c>frequencyCaps</c>), never from code. A reply inside a customer-started thread has no time block. A send outside its window or over a
/// rolling cap is <c>ALLOW_WITH_CHANGES</c> with the next allowed time. While the rule set is <c>NOT_REVIEWED</c>, marketing and review asks
/// are off except to <c>pilotAllowList</c> contacts. Sends are counted from the contact thread, which holds every channel and skill.
/// A review ask reads the number of asks already sent for the service from <c>content.priorReviewAsks</c>.
/// Dynamic: re-run at dispatch.
/// </summary>
public sealed class QuietHoursCheck(IContactThreadReader threads) : IPolicyCheck
{
    public const string CheckId = "quiet_hours";

    public string Id => CheckId;
    public bool Dynamic => true;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (!PolicyRequests.IsCustomerMessage(request))
            return CheckOutcome.Pass(CheckId);
        var purpose = PolicyRequests.EffectivePurpose(request);
        if (purpose is null)
            return CheckOutcome.Unavailable(CheckId, "purpose_missing");
        if (purpose == PolicyRequests.Reply)
            return CheckOutcome.Pass(CheckId);
        if (string.IsNullOrWhiteSpace(request.ContactId))
            return CheckOutcome.Unavailable(CheckId, "contact_missing");

        var marketingKind = purpose is PolicyRequests.Marketing or PolicyRequests.ReviewAsk;
        if (
            marketingKind
            && !ruleSet.Reviewed
            && !PolicyRequests.OnPilotAllowList(request, ruleSet)
        )
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                "marketing and review asks are off except to allow-listed pilot contacts while counsel has not reviewed (interim default)",
                "interim_marketing_off"
            );

        var caps = PolicyJson.Section(ruleSet.Body, "frequencyCaps");
        var windows = PolicyJson.Section(ruleSet.Body, "sendWindows");
        if (!TryZone(windows, out var zone))
            return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);
        if (
            !TryWindow(
                windows,
                purpose == PolicyRequests.Reminder ? "reminder" : "marketing",
                out var start,
                out var end
            )
        )
            return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);

        var effective = request.When;
        string? capRule = null;
        if (purpose == PolicyRequests.ReviewAsk)
        {
            if (
                !PolicyJson.TryNumber(caps, "reviewAsksPerService", out var asks)
                || !PolicyJson.TryNumber(caps, "reviewRemindersPerService", out var reminders)
            )
                return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);
            if (
                !PolicyJson.TryNumber(request.Content, "priorReviewAsks", out var prior)
                || prior < 0
            )
                return CheckOutcome.Unavailable(CheckId, "review_ask_history_missing");
            if (prior >= asks + reminders)
                return CheckOutcome.Fail(
                    CheckId,
                    PolicyVerdict.Block,
                    "the review ask and its one reminder have already been sent for this service",
                    "frequency_cap_reached"
                );
        }
        else
        {
            var thread = await threads.ReadAsync(
                request.TenantId,
                request.RelationshipId,
                request.ContactId,
                ct
            );
            if (thread is null)
                return CheckOutcome.Unavailable(CheckId, "contact_thread_unavailable");

            if (purpose == PolicyRequests.Reminder)
            {
                if (!PolicyJson.TryNumber(caps, "remindersPerBooking", out var perBooking))
                    return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);
                if (thread.ReminderSends.Count(sent => sent <= request.When) >= perBooking)
                    return CheckOutcome.Fail(
                        CheckId,
                        PolicyVerdict.Block,
                        "the reminders allowed for a booking have already been sent",
                        "frequency_cap_reached"
                    );
            }
            else
            {
                if (
                    !PolicyJson.TryNumber(caps, "marketingPer7Days", out var perWeek)
                    || !PolicyJson.TryNumber(caps, "marketingPer30Days", out var perMonth)
                )
                    return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);
                if (perWeek < 1 || perMonth < 1)
                    return CheckOutcome.Fail(
                        CheckId,
                        PolicyVerdict.Block,
                        "the rule set allows no marketing message in the period",
                        "frequency_cap_reached"
                    );
                var freeAt = new[]
                {
                    FreeAt(thread.MarketingSends, request.When, TimeSpan.FromDays(7), perWeek),
                    FreeAt(thread.MarketingSends, request.When, TimeSpan.FromDays(30), perMonth),
                }.Max();
                if (freeAt > effective)
                {
                    effective = freeAt;
                    capRule = "the marketing messages allowed in the rolling period have been sent";
                }
            }
        }

        var local = TimeZoneInfo.ConvertTime(effective, zone);
        if (!InWindow(TimeOnly.FromTimeSpan(local.TimeOfDay), start, end))
        {
            effective = NextStart(local, start, zone);
            capRule = "outside the customer send window";
        }
        else if (capRule is null)
        {
            return CheckOutcome.Pass(CheckId);
        }

        return CheckOutcome.Fail(
            CheckId,
            PolicyVerdict.AllowWithChanges,
            capRule ?? "outside the customer send window",
            "send_time_moved",
            "send at the next allowed time",
            changes:
            [
                new RequiredChange(
                    request.When.ToString("o", CultureInfo.InvariantCulture),
                    effective.ToString("o", CultureInfo.InvariantCulture)
                ),
            ],
            notBefore: effective
        );
    }

    /// <summary>The time a rolling period frees a slot for one more send; <c>When</c> itself when the cap is not reached.</summary>
    private static DateTimeOffset FreeAt(
        IReadOnlyList<DateTimeOffset> sends,
        DateTimeOffset when,
        TimeSpan period,
        double limit
    )
    {
        var inside = sends.Where(sent => sent <= when && sent > when - period).Order().ToArray();
        var excess = inside.Length - (int)Math.Ceiling(limit);
        return excess < 0 ? when : inside[excess] + period;
    }

    private static bool TryZone(JsonElement windows, out TimeZoneInfo zone)
    {
        zone = TimeZoneInfo.Utc;
        var id = PolicyJson.String(windows, "timeZone");
        if (string.IsNullOrWhiteSpace(id))
            return false;
        try
        {
            zone = TimeZoneInfo.FindSystemTimeZoneById(id);
            return true;
        }
        catch (Exception exception)
            when (exception is TimeZoneNotFoundException or InvalidTimeZoneException)
        {
            return false;
        }
    }

    private static bool TryWindow(
        JsonElement windows,
        string name,
        out TimeOnly start,
        out TimeOnly end
    )
    {
        start = default;
        end = default;
        var window = PolicyJson.Section(windows, name);
        return TimeOnly.TryParse(
                PolicyJson.String(window, "start"),
                CultureInfo.InvariantCulture,
                out start
            )
            && TimeOnly.TryParse(
                PolicyJson.String(window, "end"),
                CultureInfo.InvariantCulture,
                out end
            );
    }

    private static bool InWindow(TimeOnly time, TimeOnly start, TimeOnly end) =>
        start <= end ? time >= start && time < end : time >= start || time < end;

    private static DateTimeOffset NextStart(DateTimeOffset local, TimeOnly start, TimeZoneInfo zone)
    {
        var day = local.Date;
        var candidate = day.Add(start.ToTimeSpan());
        if (new DateTimeOffset(candidate, zone.GetUtcOffset(candidate)) <= local)
        {
            day = day.AddDays(1);
            candidate = day.Add(start.ToTimeSpan());
        }
        return new DateTimeOffset(candidate, zone.GetUtcOffset(candidate));
    }
}
