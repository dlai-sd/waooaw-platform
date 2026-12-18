// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.7, §6.8 (WC220-R036, WC220-R048) and architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.10 (WC220-R065)
// Constitutional basis: C-001, C-059, C-101

using System.Globalization;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>The monthly contribution of one hire in paise (package price excluding tax minus the measured delivery cost), read from pricing and billing records. Never typed.</summary>
public interface IMonthlyContributionSource
{
    Task<long?> MonthlyContributionPaiseAsync(string agentType, CancellationToken cancellationToken);
}

/// <summary>Until pricing and measured delivery cost can be read, payback is honestly unreadable rather than a guess (WC220-R039 measures it).</summary>
public sealed class UnreadableContributionSource : IMonthlyContributionSource
{
    public Task<long?> MonthlyContributionPaiseAsync(string agentType, CancellationToken cancellationToken) =>
        Task.FromResult<long?>(null);
}

/// <summary>The opaque agent type as a domain tag. A catalogue-backed resolver can replace it without changing the board.</summary>
public interface IDomainTagResolver
{
    string TagFor(string agentType);
}

public sealed class AgentTypeDomainTagResolver : IDomainTagResolver
{
    public string TagFor(string agentType) => agentType.ToLowerInvariant();
}

public sealed record ReadableMetric(bool Readable, string? Reason, double? Value, long? Paise)
{
    public static ReadableMetric Unreadable(string reason) => new(false, reason, null, null);

    public static ReadableMetric OfPaise(long paise) => new(true, null, null, paise);

    public static ReadableMetric OfRatio(double ratio) =>
        new(true, null, Math.Round(ratio, 4, MidpointRounding.AwayFromZero), null);
}

public sealed record BoardCut(
    string Key,
    int TrialsStarted,
    int Hires,
    bool EnoughToRead,
    ReadableMetric AcquisitionCostPerTrial,
    ReadableMetric Conversion,
    ReadableMetric CostPerHire,
    ReadableMetric PaybackMonths,
    int SimulatedHires = 0
);

public sealed record TrancheTotal(string Tranche, long SettledPaise, int Trials);

public sealed record CeilingBoard(
    bool Enabled,
    bool Paused,
    long? CeilingPaise,
    long? RemainingTodayPaise,
    long? FirstSlicePaise,
    int Queued,
    int ReleasedNotBegun
);

public sealed record FunnelBoardRow(string Event, string Step, string? PathTag, long Count);

public sealed record TrialEconomicsView(
    string CohortWeek,
    DateTimeOffset CohortFrom,
    DateTimeOffset CohortTo,
    bool CostViewAvailable,
    int TrialsStarted,
    int MinimumToRead,
    ReadableMetric AcquisitionCostPerTrial,
    ReadableMetric AcquisitionCostSpreadMin,
    ReadableMetric AcquisitionCostSpreadMax,
    IReadOnlyList<TrancheTotal> SpendByTranche,
    ReadableMetric Conversion,
    ReadableMetric CostPerHire,
    ReadableMetric PaybackMonths,
    IReadOnlyList<BoardCut> ByDomain,
    string PathCutNote,
    IReadOnlyList<FunnelBoardRow> Funnel,
    CeilingBoard Ceiling,
    IReadOnlyList<string> PackHealth,
    string Calibration,
    IReadOnlyList<string> Redaction,
    int SimulatedHires = 0,
    bool HireModesRead = true
);

/// <summary>
/// The Founder board data (WC220-R036, R048): acquisition cost per trial from billing's trial acquisition-cost view, spend by tranche,
/// trial-to-hire conversion, cost per hire and payback by domain, the funnel, and the ceiling with its use. A cohort is the trials started in
/// one India-time week. A cut with fewer trials than the Founder's first-review count is marked too few to read and shows no figure. The
/// board holds no agency money, credential, token, per-customer ad spend or customer text, and no figure on it is typed by hand.
/// </summary>
public sealed class TrialEconomicsService(
    ITrialBillingReader billing,
    ITrialHireLinkStore links,
    ITrialFunnelStore funnel,
    ITrialQueueStore queue,
    IMonthlyContributionSource contribution,
    IDomainTagResolver domains,
    IConfiguration configuration,
    TimeProvider clock
)
{
    public static readonly IReadOnlyList<string> Redacted =
        ["agencyMoney", "credentials", "perCustomerAdSpend", "customerText"];

    private const double IndiaOffsetHours = 5.5;

    /// <summary>The Monday 00:00 India time of an ISO week such as 2026-W52, or null when the text is not a week.</summary>
    public static DateTimeOffset? WeekStart(string? cohort)
    {
        if (cohort is null || cohort.Length != 8 || cohort[4] != '-' || cohort[5] != 'W')
            return null;
        if (
            !int.TryParse(cohort[..4], NumberStyles.None, CultureInfo.InvariantCulture, out var year)
            || !int.TryParse(cohort[6..], NumberStyles.None, CultureInfo.InvariantCulture, out var week)
            || year is < 2024 or > 2100
            || week is < 1 or > 53
        )
            return null;
        try
        {
            var monday = ISOWeek.ToDateTime(year, week, DayOfWeek.Monday);
            return new DateTimeOffset(monday, TimeSpan.FromHours(IndiaOffsetHours));
        }
        catch (ArgumentOutOfRangeException)
        {
            return null;
        }
    }

    public static string WeekOf(DateTimeOffset moment)
    {
        var local = moment.ToOffset(TimeSpan.FromHours(IndiaOffsetHours)).DateTime;
        return $"{ISOWeek.GetYear(local)}-W{ISOWeek.GetWeekOfYear(local):00}";
    }

    public async Task<TrialEconomicsView> GetAsync(string? cohort, CancellationToken cancellationToken)
    {
        var now = clock.GetUtcNow();
        var from = WeekStart(cohort) ?? WeekStart(WeekOf(now))!.Value;
        var to = from.AddDays(7);
        var minimum = (int)
            TrialEndHireSwitches.Number(
                configuration,
                TrialEndHireSwitches.MinCohortKey,
                TrialEndHireSwitches.DefaultMinCohort
            );

        var rows = await billing.GetAcquisitionCostAsync(from, to, cancellationToken);
        var costViewAvailable = rows is not null;
        rows ??= [];
        var returned = (await links.ListAsync(from, to.AddDays(120), cancellationToken))
            .Select(link => link.TrialId)
            .ToHashSet();
        bool Hired(TrialCostRow row) => row.Outcome == "CONVERTED" || returned.Contains(row.TrialId);
        var modes = await billing.GetHireModesAsync(from, to, cancellationToken);
        var simulatedTrials = (modes ?? [])
            .Where(item => item.ConfirmationMode == "SIMULATED")
            .Select(item => item.TrialId)
            .ToHashSet();
        bool Simulated(TrialCostRow row) => simulatedTrials.Contains(row.TrialId);
        var modesRead = modes is not null;

        var allCut = await CutAsync("ALL", rows, Hired, Simulated, modesRead, minimum, cancellationToken);
        var cuts = new List<BoardCut>();
        foreach (var group in rows.GroupBy(row => domains.TagFor(row.AgentType)).OrderBy(group => group.Key))
            cuts.Add(await CutAsync(group.Key, group.ToArray(), Hired, Simulated, modesRead, minimum, cancellationToken));

        var tranches = rows.SelectMany(row => row.ByTranche.Select(t => (row.TrialId, t)))
            .GroupBy(item => item.t.Tranche)
            .OrderBy(group => group.Key, StringComparer.Ordinal)
            .Select(group => new TrancheTotal(
                group.Key,
                group.Sum(item => item.t.SettledPaise),
                group.Select(item => item.TrialId).Distinct().Count()
            ))
            .ToArray();

        var spread = rows.Count >= minimum && rows.Count > 0;
        return new TrialEconomicsView(
            WeekOf(from),
            from,
            to,
            costViewAvailable,
            rows.Count,
            minimum,
            allCut.AcquisitionCostPerTrial,
            spread
                ? ReadableMetric.OfPaise(rows.Min(row => row.SettledPaise))
                : ReadableMetric.Unreadable(costViewAvailable ? "TOO_FEW_TO_READ" : "COST_VIEW_UNAVAILABLE"),
            spread
                ? ReadableMetric.OfPaise(rows.Max(row => row.SettledPaise))
                : ReadableMetric.Unreadable(costViewAvailable ? "TOO_FEW_TO_READ" : "COST_VIEW_UNAVAILABLE"),
            tranches,
            allCut.Conversion,
            allCut.CostPerHire,
            allCut.PaybackMonths,
            cuts,
            "The journey path of a trial is held in the turn records; cost and payback by path are read there once they are exported to the board.",
            (await funnel.CountAsync(from, to, cancellationToken))
                .Select(item => new FunnelBoardRow(item.EventName, item.Step, item.PathTag, item.Count))
                .ToArray(),
            await CeilingAsync(cancellationToken),
            [],
            "NOT_READ_BY_THIS_ENDPOINT",
            Redacted,
            allCut.SimulatedHires,
            modesRead
        );
    }

    private async Task<BoardCut> CutAsync(
        string key,
        IReadOnlyList<TrialCostRow> rows,
        Func<TrialCostRow, bool> hired,
        Func<TrialCostRow, bool> simulated,
        bool modesRead,
        int minimum,
        CancellationToken cancellationToken
    )
    {
        var enough = rows.Count >= minimum && rows.Count > 0;
        var hiredRows = rows.Where(hired).ToArray();
        // WC220-R065: a hire a simulated confirmation started is counted apart and never enters conversion, cost per hire or payback.
        var simulatedHires = hiredRows.Count(simulated);
        var hires = hiredRows.Length - simulatedHires;
        var noHires = simulatedHires > 0 && hires == 0 ? "ONLY_SIMULATED_HIRES" : "NO_HIRES_YET";
        var totalCost = rows.Sum(row => row.SettledPaise);
        const string TooFew = "TOO_FEW_TO_READ";
        var costPerTrial = enough
            ? ReadableMetric.OfPaise(totalCost / rows.Count)
            : ReadableMetric.Unreadable(TooFew);
        var conversion = enough
            ? ReadableMetric.OfRatio((double)hires / rows.Count)
            : ReadableMetric.Unreadable(TooFew);
        var costPerHire =
            !enough ? ReadableMetric.Unreadable(TooFew)
            : hires == 0 ? ReadableMetric.Unreadable(noHires)
            : ReadableMetric.OfPaise(totalCost / hires);
        var payback = ReadableMetric.Unreadable(
            !enough ? TooFew
            : hires == 0 ? noHires
            : !modesRead ? "HIRE_MODE_NOT_READ"
            : "CONTRIBUTION_NOT_READ"
        );
        if (costPerHire.Readable && modesRead)
        {
            var agentTypes = rows.Select(row => row.AgentType).Distinct(StringComparer.Ordinal).ToArray();
            var monthly = agentTypes.Length == 1
                ? await contribution.MonthlyContributionPaiseAsync(agentTypes[0], cancellationToken)
                : null;
            if (monthly is > 0)
                payback = ReadableMetric.OfRatio((double)costPerHire.Paise!.Value / monthly.Value);
        }
        return new BoardCut(key, rows.Count, hires, enough, costPerTrial, conversion, costPerHire, payback, simulatedHires);
    }

    private async Task<CeilingBoard> CeilingAsync(CancellationToken cancellationToken)
    {
        var enabled = TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.DailyCeilingKey);
        var paused = TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.AdmissionPausedKey);
        var ceiling = TrialEndHireSwitches.Number(configuration, TrialEndHireSwitches.DailyPaiseKey, 0);
        var slice = TrialEndHireSwitches.Number(configuration, TrialEndHireSwitches.FirstSlicePaiseKey, 0);
        var usage = enabled && slice > 0
            ? await billing.GetCeilingAsync(ceiling, slice, cancellationToken)
            : null;
        return new CeilingBoard(
            enabled,
            paused,
            enabled ? ceiling : null,
            usage?.RemainingTodayPaise,
            enabled ? slice : null,
            await queue.CountWaitingAsync(cancellationToken),
            await queue.CountReadyAsync(cancellationToken)
        );
    }
}
