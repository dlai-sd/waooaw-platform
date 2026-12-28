// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §5.3 and §5.5 (ResultEventPublisher, BenchmarkService)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R040, WC213-R042, WC213-R043
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Ledger;

public static class ResultEventKinds
{
    public const string Published = "published";
    public const string Replied = "replied";
    public const string Booked = "booked";
    public const string Measured = "measured";
    public const string OptedOut = "opted_out";
    public const string SpendUsed = "spend_used";
}

/// <summary>An event the platform itself recorded (a timeline event, a receipt, an insights read). It carries its work item and evidence, and is independent of any skill.</summary>
public sealed record PlatformResultEvent(
    string EventId,
    long Sequence,
    string Kind,
    DateTimeOffset OccurredAt,
    string Source,
    string WorkItemId,
    string EvidenceId,
    string Derivation = ResultDerivations.Independent,
    string? Metric = null,
    decimal? Value = null,
    string? Unit = null,
    // WC229-R018: the population and observation window of a measured value, so a later reader can compare it only with a value of the same thing over the same length of time.
    MatchIdentity? Identity = null
);

/// <summary>
/// Maps the platform's own events to results. This is the only way a result enters the ledger: no skill call reaches it, and an event
/// that is a skill's own statement is refused by the ledger and never reconciled.
/// </summary>
public sealed class ResultEventPublisher(ImprovementLedgerService ledger)
{
    private static readonly IReadOnlyDictionary<string, (string Metric, string Unit)> Counted =
        new Dictionary<string, (string, string)>(StringComparer.Ordinal)
        {
            [ResultEventKinds.Published] = ("posts_published", "posts"),
            [ResultEventKinds.Replied] = ("replies_received", "replies"),
            [ResultEventKinds.Booked] = ("bookings", "bookings"),
            [ResultEventKinds.OptedOut] = ("opt_outs", "contacts"),
        };

    public Task<ResultOutcome> PublishAsync(
        LedgerScope scope,
        PlatformResultEvent platformEvent,
        CancellationToken ct
    )
    {
        string metric;
        string unit;
        decimal value;
        if (Counted.TryGetValue(platformEvent.Kind, out var counted))
        {
            (metric, unit) = counted;
            value = platformEvent.Value ?? 1m;
        }
        else if (
            platformEvent.Kind is ResultEventKinds.Measured or ResultEventKinds.SpendUsed
            && platformEvent.Value is { } measured
            && platformEvent.Unit is { } measuredUnit
        )
        {
            // A measured or spent figure names its own metric and unit; spend carries the units the credit guard recorded, never a price.
            metric =
                platformEvent.Kind == ResultEventKinds.SpendUsed
                    ? "spend_used"
                    : platformEvent.Metric ?? string.Empty;
            unit = measuredUnit;
            value = measured;
        }
        else
            return Task.FromResult(
                new ResultOutcome(null, false, false, false, null, "event_not_mapped")
            );
        return ledger.RecordResultAsync(
            scope,
            new ResultInput(
                platformEvent.EventId,
                platformEvent.Sequence,
                metric,
                value,
                unit,
                platformEvent.OccurredAt,
                platformEvent.Source,
                platformEvent.WorkItemId,
                platformEvent.EvidenceId,
                platformEvent.Derivation,
                platformEvent.Identity
            ),
            ct
        );
    }
}

/// <summary>
/// Public benchmarks with their source and date, plus this customer's own history. A benchmark row has no relationship, so nothing a
/// customer did can be in it, and the answer says so. Pooling customers' data, even anonymised, is not offered (FD-22).
/// </summary>
public sealed class BenchmarkService(ILedgerStore store, ImprovementLedgerService ledger)
{
    private static readonly Regex Word = new("^[a-z][a-z0-9_]{1,63}$", RegexOptions.Compiled);

    public async Task<BenchmarkView> ReadAsync(
        LedgerScope scope,
        Guid requestedRelationshipId,
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    )
    {
        ledger.Guard(scope, requestedRelationshipId, "benchmarks");
        if (
            !Word.IsMatch(domain)
            || !Word.IsMatch(metric)
            || (city is not null && city.Length > 80)
        )
            throw new LedgerException(LedgerErrors.PredictionInvalid);
        var rows = (await store.BenchmarksAsync(domain, city, metric, ct))
            .Where(row => !string.IsNullOrWhiteSpace(row.Source))
            .ToArray();
        return new BenchmarkView(
            rows,
            await ledger.OwnHistoryAsync(scope, metric, ct),
            false,
            rows.Length == 0
                ? ["no public benchmark is held for this request"]
                : ["public benchmarks are broad; local differences not captured"]
        );
    }
}
