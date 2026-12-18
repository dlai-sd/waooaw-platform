// Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.8 (WC220-R068)
// Constitutional basis: C-001, C-059, C-101

using System.Globalization;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>The measured cost report of billing: per component calls, mean, p50 and p90 measured paise and the proposed rates and tranche shares. Null when billing cannot be read.</summary>
public interface ITrialCostReportReader
{
    Task<JsonElement?> GetAsync(
        DateTimeOffset? settledFrom,
        DateTimeOffset? settledTo,
        CancellationToken cancellationToken
    );
}

/// <summary>Reads the report over the billing owner's named HTTP client (the one that carries the operations token).</summary>
public sealed class HttpTrialCostReportReader(IHttpClientFactory httpClientFactory)
    : ITrialCostReportReader
{
    public async Task<JsonElement?> GetAsync(
        DateTimeOffset? settledFrom,
        DateTimeOffset? settledTo,
        CancellationToken cancellationToken
    )
    {
        var path = "/trial/cost-report";
        if (settledFrom is not null && settledTo is not null)
            path +=
                "?settled_from="
                + Uri.EscapeDataString(
                    settledFrom.Value.UtcDateTime.ToString("O", CultureInfo.InvariantCulture)
                )
                + "&settled_to="
                + Uri.EscapeDataString(
                    settledTo.Value.UtcDateTime.ToString("O", CultureInfo.InvariantCulture)
                );
        try
        {
            var client = httpClientFactory.CreateClient("WBE");
            using var response = await client.GetAsync(path, cancellationToken);
            if (!response.IsSuccessStatusCode)
                return null;
            using var document = await JsonDocument.ParseAsync(
                await response.Content.ReadAsStreamAsync(cancellationToken),
                cancellationToken: cancellationToken
            );
            return document.RootElement.Clone();
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
            )
        {
            return null;
        }
    }
}

public sealed record TrialCostReportView(
    string? CohortWeek,
    bool Available,
    string Label,
    JsonElement? Report
);

/// <summary>
/// The Founder's measured cost report (WC220-R068): what each planner call and observation read really cost, read from billing's settled
/// trial reservations, with the proposed replacement rates and tranche shares. It is a proposal the Founder reviews; reading it changes no
/// rate and no setting. With a cohort week the window is that India-time week; without one every settled call to date is read.
/// </summary>
public sealed class TrialCostReportService(ITrialCostReportReader reader)
{
    public const string ProposalLabel = "PROPOSAL_FOUNDER_REVIEWS";

    public async Task<TrialCostReportView> GetAsync(
        string? cohort,
        CancellationToken cancellationToken
    )
    {
        var from = TrialEconomicsService.WeekStart(cohort);
        var report = await reader.GetAsync(from, from?.AddDays(7), cancellationToken);
        return new TrialCostReportView(
            from is null ? null : TrialEconomicsService.WeekOf(from.Value),
            report is not null,
            ProposalLabel,
            report
        );
    }
}
