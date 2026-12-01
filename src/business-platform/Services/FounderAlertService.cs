// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R013
// Constitutional basis: C-007, C-023, C-059, C-063
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Alerts;

namespace Waooaw.BusinessPlatform.Services;

public sealed record FounderAlertView(
    string Code,
    string Kind,
    string EventKey,
    string Summary,
    string ActionPath,
    DateTimeOffset? OccurredAt,
    DateTimeOffset RaisedAt,
    bool NewlyRaised,
    bool Acknowledged
);

/// <summary>
/// One Founder alert for each failed payment, renewal entering grace, refund request, open money discrepancy and
/// submitted pricing version waiting to be authorized, raised
/// once and never repeated. It reuses the operator page record the operations console already lists and acknowledges
/// (<see cref="AlertDelivery"/> on the operator page channel): each event gets its own signal code, so the record itself
/// is the memory of what was raised, and a second look at the same event adds nothing. The alert says where to act.
/// </summary>
public sealed class FounderAlertService(
    FounderService founder,
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
    TimeProvider clock,
    ILogger<FounderAlertService> logger
)
{
    public const string Emitted = "EMITTED";
    private const string Acknowledged = "ACKNOWLEDGED";
    private const int ReasonLength = 120;
    private const string WaitingSignalPrefix = "FOUNDER_PRICING_AWAITING_AUTHORIZATION_";
    private static readonly SemaphoreSlim OneAtATime = new(1, 1);

    public static string CodeFor(string kind, string eventKey)
    {
        var digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(eventKey)))[..16];
        return $"FOUNDER_{kind}_{digest}";
    }

    public async Task<IReadOnlyList<FounderAlertView>> EvaluateAsync(
        PricingAdminActor actor,
        CancellationToken ct
    )
    {
        var feed = await founder.ExecuteAsync(
            actor,
            new FounderCommand("alertFeed", new Dictionary<string, string>(), [], null, null, null),
            ct
        );
        if (
            feed.Body is not { ValueKind: JsonValueKind.Object } root
            || !root.TryGetProperty("events", out var events)
            || events.ValueKind != JsonValueKind.Array
        )
            return [];
        var views = new List<FounderAlertView>();
        await OneAtATime.WaitAsync(ct);
        try
        {
            await using var db = await dbFactory.CreateDbContextAsync(ct);
            foreach (var item in events.EnumerateArray())
            {
                var kind = Text(item, "kind");
                var key = Text(item, "eventKey");
                if (kind is null || key is null)
                    continue;
                var code = CodeFor(kind, key);
                var summary = Text(item, "summary") ?? kind;
                var raised = await db
                    .AlertDeliveries.AsNoTracking()
                    .Where(value =>
                        value.Signal == code
                        && value.Channel == AlertChannels.OperatorPage
                        && value.Outcome == Emitted
                    )
                    .OrderBy(value => value.RecordedAt)
                    .FirstOrDefaultAsync(ct);
                var newly = raised is null;
                var raisedAt = raised?.RecordedAt ?? clock.GetUtcNow();
                if (newly)
                {
                    db.AlertDeliveries.Add(
                        new AlertDelivery
                        {
                            Signal = code,
                            AlertClass = AlertClasses.Operations,
                            Channel = AlertChannels.OperatorPage,
                            Outcome = Emitted,
                            Reason =
                                summary.Length > ReasonLength ? summary[..ReasonLength] : summary,
                            RecordedAt = raisedAt,
                        }
                    );
                    await db.SaveChangesAsync(ct);
                    // The monitoring pipeline reads this line, as it does the operator pages.
                    logger.LogWarning(
                        "Founder alert raised: Kind={Kind} Code={Code} ActionPath={ActionPath}",
                        kind,
                        code,
                        Text(item, "actionPath")
                    );
                }
                var acknowledged = await db
                    .AlertDeliveries.AsNoTracking()
                    .AnyAsync(
                        value =>
                            value.Signal == code
                            && value.Channel == AlertChannels.OperatorPage
                            && value.Outcome == Acknowledged,
                        ct
                    );
                views.Add(
                    new FounderAlertView(
                        code,
                        kind,
                        key,
                        summary,
                        Text(item, "actionPath") ?? "/admin/money",
                        item.TryGetProperty("occurredAt", out var at)
                        && at.ValueKind == JsonValueKind.String
                        && DateTimeOffset.TryParse(at.GetString(), out var parsed)
                            ? parsed
                            : null,
                        raisedAt,
                        newly,
                        acknowledged
                    )
                );
            }
            await ClearResolvedAsync(db, views, ct);
        }
        finally
        {
            OneAtATime.Release();
        }
        return views;
    }

    private static string? Text(JsonElement item, string name) =>
        item.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    /// <summary>
    /// A pricing version waits only while it is submitted: once it is authorized, sent back or discarded it leaves the
    /// feed, and its page is acknowledged here so it also leaves the operator list instead of lingering as urgent.
    /// </summary>
    private async Task ClearResolvedAsync(
        EmploymentRelationshipDbContext db,
        List<FounderAlertView> current,
        CancellationToken ct
    )
    {
        var waiting = await db
            .AlertDeliveries.AsNoTracking()
            .Where(value =>
                value.Signal.StartsWith(WaitingSignalPrefix)
                && value.Channel == AlertChannels.OperatorPage
            )
            .Select(value => new { value.Signal, value.Outcome })
            .ToListAsync(ct);
        var live = current.Select(view => view.Code).ToHashSet(StringComparer.Ordinal);
        var settled = waiting
            .Where(value => value.Outcome == Acknowledged)
            .Select(value => value.Signal)
            .ToHashSet(StringComparer.Ordinal);
        var gone = waiting
            .Where(value => value.Outcome == Emitted)
            .Select(value => value.Signal)
            .Distinct(StringComparer.Ordinal)
            .Where(signal => !live.Contains(signal) && !settled.Contains(signal))
            .ToList();
        foreach (var signal in gone)
        {
            db.AlertDeliveries.Add(
                new AlertDelivery
                {
                    Signal = signal,
                    AlertClass = AlertClasses.Operations,
                    Channel = AlertChannels.OperatorPage,
                    Outcome = Acknowledged,
                    Reason = "No longer waiting for the Founder",
                    RecordedAt = clock.GetUtcNow(),
                }
            );
        }
        if (gone.Count > 0)
            await db.SaveChangesAsync(ct);
    }
}
