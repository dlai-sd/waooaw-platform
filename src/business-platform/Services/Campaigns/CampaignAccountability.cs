// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.3 (WC229-R016: promises, remaining entitlements, cost and contribution tracked per campaign; a calendar is never a completed campaign)
// Constitutional basis: C-049, C-059, C-063; Founder WD-54 (customer economics only: the customer's cost and contribution, never WAOOAW's)

using System.Text.Json;
using System.Text.RegularExpressions;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Campaigns;

public readonly record struct CampaignScope(Guid TenantId, Guid RelationshipId);

public static class CampaignTracking
{
    public const string SpendLedger = "SPEND_LEDGER";
    public const string NotApplicable = "NOT_APPLICABLE";
    public const string KnownFigures = "KNOWN_FIGURES";
    public const string UnknownDeclared = "UNKNOWN_DECLARED";
}

public sealed record CampaignPromise(
    string PromiseId,
    string Description,
    long Quantity,
    string Unit,
    long EntitlementTotal,
    string CostTracking,
    string ContributionTracking
);

public sealed record CampaignEvent(string Type, JsonElement Payload, string IdempotencyKey);

public sealed class CampaignIncompleteException(IReadOnlyList<string> missing)
    : InvalidOperationException("CAMPAIGN_INCOMPLETE")
{
    public IReadOnlyList<string> Missing { get; } = missing;
}

public sealed class CampaignRefusedException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

public sealed record PromiseStatus(
    string PromiseId,
    long Promised,
    long Delivered,
    long EntitlementRemaining,
    bool Fulfilled
);

/// <summary>A figure that is either known or unknown; an unknown figure is never reported as zero.</summary>
public sealed record CampaignFigure(bool Known, long? Paise, string State);

public sealed record CampaignReport(
    string CampaignId,
    string Status,
    IReadOnlyList<PromiseStatus> Promises,
    CampaignFigure Cost,
    CampaignFigure Contribution
);

public interface ICampaignEventStore
{
    /// <summary>
    /// False when the same idempotency key was already recorded for the campaign (a replay); the opening of a campaign is unique. The optional <paramref name="guard"/> sees the
    /// campaign's events and may refuse the new one by code; it runs under the campaign's lock, so two concurrent writers cannot both pass a check that only one may.
    /// </summary>
    Task<bool> AppendAsync(
        CampaignScope scope,
        string campaignId,
        CampaignEvent entry,
        Func<IReadOnlyList<CampaignEvent>, string?>? guard,
        CancellationToken ct
    );

    Task<IReadOnlyList<CampaignEvent>> ListAsync(
        CampaignScope scope,
        string campaignId,
        CancellationToken ct
    );
}

public sealed class InMemoryCampaignEventStore : ICampaignEventStore
{
    private readonly object gate = new();
    private readonly Dictionary<(Guid, Guid, string), List<CampaignEvent>> books = [];

    public Task<bool> AppendAsync(
        CampaignScope scope,
        string campaignId,
        CampaignEvent entry,
        Func<IReadOnlyList<CampaignEvent>, string?>? guard,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            var book = books.TryGetValue(
                (scope.TenantId, scope.RelationshipId, campaignId),
                out var found
            )
                ? found
                : books[(scope.TenantId, scope.RelationshipId, campaignId)] = [];
            if (book.Any(item => item.IdempotencyKey == entry.IdempotencyKey))
                return Task.FromResult(false);
            if (guard?.Invoke(book) is { } refusal)
                throw new CampaignRefusedException(refusal);
            if (entry.Type == "OPENED" && book.Any(item => item.Type == "OPENED"))
                throw new CampaignRefusedException("CAMPAIGN_ALREADY_OPENED");
            book.Add(entry);
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<CampaignEvent>> ListAsync(
        CampaignScope scope,
        string campaignId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<CampaignEvent>>(
                books.TryGetValue((scope.TenantId, scope.RelationshipId, campaignId), out var found)
                    ? [.. found]
                    : []
            );
    }
}

public sealed class PostgresCampaignEventStore(string connectionString) : ICampaignEventStore
{
    public async Task<bool> AppendAsync(
        CampaignScope scope,
        string campaignId,
        CampaignEvent entry,
        Func<IReadOnlyList<CampaignEvent>, string?>? guard,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            scope.TenantId,
            scope.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using (
                var locking = new NpgsqlCommand(
                    "SELECT pg_advisory_xact_lock(hashtextextended(@key, 0))",
                    connection,
                    transaction
                )
            )
            {
                locking.Parameters.AddWithValue(
                    "key",
                    $"campaign:{scope.RelationshipId:D}:{campaignId}"
                );
                await locking.ExecuteNonQueryAsync(ct);
            }
            if (guard is not null)
            {
                var existing = new List<CampaignEvent>();
                await using var list = new NpgsqlCommand(
                    "SELECT event_type, payload::text, idempotency_key FROM business.campaign_events WHERE tenant_id=@t AND relationship_id=@r AND campaign_id=@c ORDER BY seq",
                    connection,
                    transaction
                );
                list.Parameters.AddWithValue("t", scope.TenantId);
                list.Parameters.AddWithValue("r", scope.RelationshipId);
                list.Parameters.AddWithValue("c", campaignId);
                await using (var reader = await list.ExecuteReaderAsync(ct))
                    while (await reader.ReadAsync(ct))
                        existing.Add(
                            new CampaignEvent(
                                reader.GetString(0),
                                JsonDocument.Parse(reader.GetString(1)).RootElement.Clone(),
                                reader.GetString(2)
                            )
                        );
                if (
                    !existing.Any(item => item.IdempotencyKey == entry.IdempotencyKey)
                    && guard(existing) is { } refusal
                )
                    throw new CampaignRefusedException(refusal);
            }
            await using var command = new NpgsqlCommand(
                "INSERT INTO business.campaign_events (tenant_id, relationship_id, campaign_id, event_type, payload, idempotency_key) VALUES (@t,@r,@c,@type,@payload::jsonb,@key) ON CONFLICT (tenant_id, relationship_id, campaign_id, idempotency_key) DO NOTHING",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("t", scope.TenantId);
            command.Parameters.AddWithValue("r", scope.RelationshipId);
            command.Parameters.AddWithValue("c", campaignId);
            command.Parameters.AddWithValue("type", entry.Type);
            command.Parameters.AddWithValue("payload", entry.Payload.GetRawText());
            command.Parameters.AddWithValue("key", entry.IdempotencyKey);
            try
            {
                var written = await command.ExecuteNonQueryAsync(ct) == 1;
                await transaction.CommitAsync(ct);
                return written;
            }
            catch (PostgresException error)
                when (error.SqlState == PostgresErrorCodes.UniqueViolation)
            {
                throw new CampaignRefusedException("CAMPAIGN_ALREADY_OPENED");
            }
        }
    }

    public async Task<IReadOnlyList<CampaignEvent>> ListAsync(
        CampaignScope scope,
        string campaignId,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            scope.TenantId,
            scope.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var command = new NpgsqlCommand(
                "SELECT event_type, payload::text, idempotency_key FROM business.campaign_events WHERE tenant_id=@t AND relationship_id=@r AND campaign_id=@c ORDER BY seq",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("t", scope.TenantId);
            command.Parameters.AddWithValue("r", scope.RelationshipId);
            command.Parameters.AddWithValue("c", campaignId);
            var found = new List<CampaignEvent>();
            await using var reader = await command.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                found.Add(
                    new CampaignEvent(
                        reader.GetString(0),
                        JsonDocument.Parse(reader.GetString(1)).RootElement.Clone(),
                        reader.GetString(2)
                    )
                );
            return found;
        }
    }
}

/// <summary>
/// What a campaign promised and what it has really delivered. A promise is recorded only complete: what it is, how much, the entitlement it draws on, and how its cost and its
/// contribution are tracked. A delivery counts only with a receipt reference, never past the entitlement. The status follows deliveries alone, so a calendar of planned items
/// is PLANNED and never COMPLETED. Cost and contribution are the customer's own; an unknown contribution stays unknown and is never reported as zero.
/// </summary>
public sealed partial class CampaignAccountabilityService(ICampaignEventStore store)
{
    private const int MaximumPromises = 50;

    [GeneratedRegex("^[A-Za-z0-9][A-Za-z0-9_.:-]{2,63}$")]
    private static partial Regex Reference();

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public async Task<bool> OpenAsync(
        CampaignScope scope,
        string campaignId,
        IReadOnlyList<CampaignPromise> promises,
        CancellationToken ct
    )
    {
        if (!Reference().IsMatch(campaignId) || promises.Count is 0 or > MaximumPromises)
            throw new CampaignRefusedException("CAMPAIGN_INVALID");
        var missing = new List<string>();
        for (var index = 0; index < promises.Count; index++)
        {
            var promise = promises[index];
            string Name(string field) => $"promises[{index}].{field}";
            if (!Reference().IsMatch(promise.PromiseId ?? ""))
                missing.Add(Name("promiseId"));
            if (string.IsNullOrWhiteSpace(promise.Description) || promise.Description.Length > 200)
                missing.Add(Name("description"));
            if (promise.Quantity <= 0)
                missing.Add(Name("quantity"));
            if (string.IsNullOrWhiteSpace(promise.Unit))
                missing.Add(Name("unit"));
            if (promise.EntitlementTotal <= 0)
                missing.Add(Name("entitlementTotal"));
            if (
                promise.CostTracking
                is not (CampaignTracking.SpendLedger or CampaignTracking.NotApplicable)
            )
                missing.Add(Name("costTracking"));
            if (
                promise.ContributionTracking
                is not (CampaignTracking.KnownFigures or CampaignTracking.UnknownDeclared)
            )
                missing.Add(Name("contributionTracking"));
        }
        if (missing.Count > 0)
            throw new CampaignIncompleteException(missing);
        if (promises.Select(p => p.PromiseId).Distinct().Count() != promises.Count)
            throw new CampaignRefusedException("PROMISE_ID_REPEATED");
        if (promises.Any(p => p.Quantity > p.EntitlementTotal))
            throw new CampaignRefusedException("PROMISE_EXCEEDS_ENTITLEMENT");
        var body = JsonSerializer.SerializeToElement(new { promises }, Json);
        var digest = Convert.ToHexStringLower(
            System.Security.Cryptography.SHA256.HashData(
                System.Text.Encoding.UTF8.GetBytes(body.GetRawText())
            )
        );
        // The same promises again are a replay; different ones for an opened campaign are refused (a campaign's promises are never rewritten).
        return await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent("OPENED", body, $"opened:{digest}"),
            events => events.Any(e => e.Type == "OPENED") ? "CAMPAIGN_ALREADY_OPENED" : null,
            ct
        );
    }

    public async Task<bool> RecordDeliveryAsync(
        CampaignScope scope,
        string campaignId,
        string promiseId,
        long quantity,
        string receiptRef,
        CancellationToken ct
    )
    {
        if (quantity <= 0 || !Reference().IsMatch(receiptRef ?? ""))
            throw new CampaignRefusedException("DELIVERY_NEEDS_A_RECEIPT");
        string? Guard(IReadOnlyList<CampaignEvent> events)
        {
            if (events.All(e => e.Type != "OPENED"))
                return "CAMPAIGN_UNKNOWN";
            var promise = Fold(campaignId, events)
                .Promises.FirstOrDefault(p => p.PromiseId == promiseId);
            return promise is null ? "PROMISE_UNKNOWN"
                : quantity > promise.EntitlementRemaining ? "ENTITLEMENT_EXCEEDED"
                : null;
        }

        return await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent(
                "DELIVERED",
                JsonSerializer.SerializeToElement(
                    new
                    {
                        promiseId,
                        quantity,
                        receiptRef,
                    },
                    Json
                ),
                $"delivery:{receiptRef}"
            ),
            Guard,
            ct
        );
    }

    public async Task<bool> RecordCostAsync(
        CampaignScope scope,
        string campaignId,
        long paise,
        string receiptRef,
        CancellationToken ct
    )
    {
        if (paise < 0 || !Reference().IsMatch(receiptRef ?? ""))
            throw new CampaignRefusedException("COST_NEEDS_A_RECEIPT");
        return await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent(
                "COST",
                JsonSerializer.SerializeToElement(new { paise, receiptRef }, Json),
                $"cost:{receiptRef}"
            ),
            events => events.Any(e => e.Type == "OPENED") ? null : "CAMPAIGN_UNKNOWN",
            ct
        );
    }

    public async Task<bool> RecordContributionAsync(
        CampaignScope scope,
        string campaignId,
        long paise,
        string basisRef,
        CancellationToken ct
    )
    {
        if (!Reference().IsMatch(basisRef ?? ""))
            throw new CampaignRefusedException("CONTRIBUTION_NEEDS_A_BASIS");
        return await store.AppendAsync(
            scope,
            campaignId,
            new CampaignEvent(
                "CONTRIBUTION",
                JsonSerializer.SerializeToElement(new { paise, basisRef }, Json),
                $"contribution:{basisRef}"
            ),
            events => events.Any(e => e.Type == "OPENED") ? null : "CAMPAIGN_UNKNOWN",
            ct
        );
    }

    public async Task<CampaignReport> ReportAsync(
        CampaignScope scope,
        string campaignId,
        CancellationToken ct
    ) => Fold(campaignId, await store.ListAsync(scope, campaignId, ct));

    public static CampaignReport Fold(string campaignId, IReadOnlyList<CampaignEvent> events)
    {
        var opened =
            events.FirstOrDefault(e => e.Type == "OPENED")
            ?? throw new CampaignRefusedException("CAMPAIGN_UNKNOWN");
        var promises = opened
            .Payload.GetProperty("promises")
            .Deserialize<List<CampaignPromise>>(Json)!;
        var delivered = promises.ToDictionary(p => p.PromiseId, _ => 0L);
        long cost = 0;
        long? contribution = null;
        foreach (var entry in events)
        {
            switch (entry.Type)
            {
                case "DELIVERED":
                    delivered[entry.Payload.GetProperty("promiseId").GetString()!] += entry
                        .Payload.GetProperty("quantity")
                        .GetInt64();
                    break;
                case "COST":
                    cost += entry.Payload.GetProperty("paise").GetInt64();
                    break;
                case "CONTRIBUTION":
                    contribution = entry.Payload.GetProperty("paise").GetInt64();
                    break;
            }
        }
        var statuses = promises
            .Select(p => new PromiseStatus(
                p.PromiseId,
                p.Quantity,
                delivered[p.PromiseId],
                p.EntitlementTotal - delivered[p.PromiseId],
                delivered[p.PromiseId] >= p.Quantity
            ))
            .ToList();
        var status =
            statuses.All(s => s.Fulfilled) ? "COMPLETED"
            : statuses.Any(s => s.Delivered > 0) ? "IN_PROGRESS"
            : "PLANNED";
        var tracksCost = promises.Any(p => p.CostTracking == CampaignTracking.SpendLedger);
        var costFigure =
            !tracksCost ? new CampaignFigure(false, null, "NOT_APPLICABLE")
            : events.Any(e => e.Type == "COST") ? new CampaignFigure(true, cost, "KNOWN")
            : new CampaignFigure(false, null, "UNKNOWN");
        var contributionFigure = contribution is { } value
            ? new CampaignFigure(true, value, "KNOWN")
            : new CampaignFigure(false, null, "UNKNOWN");
        return new CampaignReport(campaignId, status, statuses, costFigure, contributionFigure);
    }
}
