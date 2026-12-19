// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.1, §6.4, §6.5 (WC220-R031, WC220-R033, WC220-R051)
// Constitutional basis: C-001, C-059, C-101

using System.Globalization;
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>The trial's status as billing reports it: the end date and the days left are billing's, never computed here.</summary>
public sealed record TrialBillingStatus(
    Guid TrialId,
    string Status,
    DateTimeOffset StartedAt,
    DateTimeOffset EndsAt,
    string? EndsOn,
    int? DaysLeft
);

public sealed record HireReadiness(bool Open, string Code);

/// <summary>
/// When a hire started and where that time came from (PROVIDER, SERVER_FALLBACK or SIMULATED), with the offer as billing computed it. The
/// confirmation mode says who confirmed the payment (PROVIDER or SIMULATED, WC220-R065); a record from before the mode existed is PROVIDER.
/// </summary>
public sealed record HireStartRecord(
    DateTimeOffset HireStartedAt,
    string HireStartedOn,
    string Source,
    Guid? TrialId,
    JsonElement? OfferDisclosure,
    string ConfirmationMode = "PROVIDER",
    string? ProviderTimeBasis = null
);

/// <summary>The confirmation mode of the hire of one trial, as billing recorded it (WC220-R065).</summary>
public sealed record TrialHireMode(Guid TrialId, string ConfirmationMode);

public sealed record TrialCeilingUsage(
    DateTimeOffset DayStart,
    long CeilingPaise,
    long SpentTodayPaise,
    long UnspentFirstSlicesPaise,
    long RemainingTodayPaise,
    long FirstSlicePaise
);

public sealed record TrancheSpend(string Tranche, long SettledPaise);

public sealed record TrialCostRow(
    Guid TrialId,
    string AgentType,
    DateTimeOffset StartedAt,
    long CapPaise,
    long SettledPaise,
    IReadOnlyList<TrancheSpend> ByTranche,
    string Outcome
);

/// <summary>
/// The reads of the billing owner this feature needs. Every method answers null when billing cannot be read, so a caller says so
/// plainly instead of showing a stale number or guessing a date.
/// </summary>
public interface ITrialBillingReader
{
    Task<TrialBillingStatus?> GetStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken cancellationToken
    );

    Task<HireReadiness?> GetHireReadinessAsync(
        string agentType,
        CancellationToken cancellationToken
    );

    Task<HireStartRecord?> GetHireStartAsync(
        string paymentReference,
        CancellationToken cancellationToken
    );

    Task<TrialCeilingUsage?> GetCeilingAsync(
        long ceilingPaise,
        long firstSlicePaise,
        CancellationToken cancellationToken
    );

    Task<IReadOnlyList<TrialCostRow>?> GetAcquisitionCostAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    );

    /// <summary>
    /// The confirmation mode of each hire of a trial that started in the window. Null when billing cannot be read, which a caller treats as
    /// unclassified, never as real. The default answers null so a reader that predates the mode keeps working.
    /// </summary>
    Task<IReadOnlyList<TrialHireMode>?> GetHireModesAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    ) => Task.FromResult<IReadOnlyList<TrialHireMode>?>(null);
}

/// <summary>Reads the billing owner over its named HTTP client (the one that carries the operations token).</summary>
public sealed class HttpTrialBillingReader(IHttpClientFactory httpClientFactory)
    : ITrialBillingReader
{
    public async Task<TrialBillingStatus?> GetStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken cancellationToken
    ) =>
        await ReadAsync(
            $"/trial/status/{customerId}?trial_id={trialId}",
            root =>
            {
                if (root.GetProperty("trial_id").GetGuid() != trialId)
                    return null;
                var status = root.GetProperty("status").GetString();
                if (status is not ("ACTIVE" or "EXPIRED" or "CONVERTED"))
                    return null;
                return new TrialBillingStatus(
                    trialId,
                    status,
                    root.GetProperty("started_at").GetDateTimeOffset(),
                    root.GetProperty("expires_at").GetDateTimeOffset(),
                    root.TryGetProperty("ends_on", out var endsOn) ? endsOn.GetString() : null,
                    root.TryGetProperty("days_left", out var daysLeft)
                    && daysLeft.ValueKind == JsonValueKind.Number
                        ? daysLeft.GetInt32()
                        : null
                );
            },
            cancellationToken
        );

    public async Task<HireReadiness?> GetHireReadinessAsync(
        string agentType,
        CancellationToken cancellationToken
    ) =>
        await ReadAsync(
            $"/trial/hire-readiness?agent_type={Uri.EscapeDataString(agentType)}",
            root => new HireReadiness(
                root.GetProperty("open").GetBoolean(),
                root.GetProperty("code").GetString() ?? "UNKNOWN"
            ),
            cancellationToken
        );

    public async Task<HireStartRecord?> GetHireStartAsync(
        string paymentReference,
        CancellationToken cancellationToken
    ) =>
        await ReadAsync(
            $"/trial/hire-start/{Uri.EscapeDataString(paymentReference)}",
            root =>
            {
                var trial = root.GetProperty("trial_id");
                var offer = root.GetProperty("offer_disclosure");
                return new HireStartRecord(
                    root.GetProperty("hire_started_at").GetDateTimeOffset(),
                    root.GetProperty("hire_started_on").GetString() ?? string.Empty,
                    root.GetProperty("hire_started_at_source").GetString() ?? "SERVER_FALLBACK",
                    trial.ValueKind == JsonValueKind.String ? trial.GetGuid() : null,
                    offer.ValueKind == JsonValueKind.Object ? offer.Clone() : null,
                    root.TryGetProperty("confirmation_mode", out var mode)
                    && mode.ValueKind == JsonValueKind.String
                        ? mode.GetString() ?? "PROVIDER"
                        : "PROVIDER",
                    root.TryGetProperty("provider_time_basis", out var basis)
                    && basis.ValueKind == JsonValueKind.String
                        ? basis.GetString()
                        : null
                );
            },
            cancellationToken
        );

    public async Task<IReadOnlyList<TrialHireMode>?> GetHireModesAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    ) =>
        await ReadAsync<IReadOnlyList<TrialHireMode>>(
            "/trial/hire-modes?started_from="
                + Uri.EscapeDataString(from.UtcDateTime.ToString("O", CultureInfo.InvariantCulture))
                + "&started_to="
                + Uri.EscapeDataString(to.UtcDateTime.ToString("O", CultureInfo.InvariantCulture)),
            root =>
            {
                var modes = new List<TrialHireMode>();
                foreach (var item in root.GetProperty("hires").EnumerateArray())
                    modes.Add(
                        new TrialHireMode(
                            item.GetProperty("trialId").GetGuid(),
                            item.GetProperty("confirmationMode").GetString() ?? string.Empty
                        )
                    );
                return modes;
            },
            cancellationToken
        );

    public async Task<TrialCeilingUsage?> GetCeilingAsync(
        long ceilingPaise,
        long firstSlicePaise,
        CancellationToken cancellationToken
    ) =>
        await ReadAsync(
            string.Create(
                CultureInfo.InvariantCulture,
                $"/trial/ceiling?ceiling_paise={ceilingPaise}&first_slice_paise={firstSlicePaise}"
            ),
            root => new TrialCeilingUsage(
                root.GetProperty("dayStart").GetDateTimeOffset(),
                root.GetProperty("ceilingPaise").GetInt64(),
                root.GetProperty("spentTodayPaise").GetInt64(),
                root.GetProperty("unspentFirstSlicesPaise").GetInt64(),
                root.GetProperty("remainingTodayPaise").GetInt64(),
                root.GetProperty("firstSlicePaise").GetInt64()
            ),
            cancellationToken
        );

    public async Task<IReadOnlyList<TrialCostRow>?> GetAcquisitionCostAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken cancellationToken
    ) =>
        await ReadAsync<IReadOnlyList<TrialCostRow>>(
            "/trial/acquisition-cost?started_from="
                + Uri.EscapeDataString(from.UtcDateTime.ToString("O", CultureInfo.InvariantCulture))
                + "&started_to="
                + Uri.EscapeDataString(to.UtcDateTime.ToString("O", CultureInfo.InvariantCulture)),
            root =>
            {
                var rows = new List<TrialCostRow>();
                foreach (var item in root.GetProperty("trials").EnumerateArray())
                {
                    var tranches = new List<TrancheSpend>();
                    foreach (var tranche in item.GetProperty("byTranche").EnumerateArray())
                        tranches.Add(
                            new TrancheSpend(
                                tranche.GetProperty("tranche").GetString() ?? "UNASSIGNED",
                                tranche.GetProperty("settledPaise").GetInt64()
                            )
                        );
                    rows.Add(
                        new TrialCostRow(
                            item.GetProperty("trialId").GetGuid(),
                            item.GetProperty("agentType").GetString() ?? string.Empty,
                            item.GetProperty("startedAt").GetDateTimeOffset(),
                            item.GetProperty("capPaise").GetInt64(),
                            item.GetProperty("settledPaise").GetInt64(),
                            tranches,
                            item.GetProperty("outcome").GetString() ?? "ACTIVE"
                        )
                    );
                }
                return rows;
            },
            cancellationToken
        );

    private async Task<T?> ReadAsync<T>(
        string path,
        Func<JsonElement, T?> parse,
        CancellationToken cancellationToken
    )
        where T : class
    {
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
            return parse(document.RootElement);
        }
        catch (Exception exception)
            when (exception
                    is HttpRequestException
                        or TaskCanceledException
                        or JsonException
                        or InvalidOperationException
                        or KeyNotFoundException
                        or FormatException
            )
        {
            return null;
        }
    }
}
