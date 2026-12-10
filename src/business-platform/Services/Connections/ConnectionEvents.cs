// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H4, §5.2, §8 (GH-R004, GH-R005)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Connections;

public static class ConnectionChanges
{
    public const string Granted = "GRANTED";
    public const string ScopeUpgradeNeeded = "SCOPE_UPGRADE_NEEDED";
    public const string NeedsRepair = "NEEDS_REPAIR";
    public const string Revoked = "REVOKED";

    public static readonly IReadOnlyList<string> All =
    [
        Granted,
        ScopeUpgradeNeeded,
        NeedsRepair,
        Revoked,
    ];
}

public static class ConnectionReasons
{
    public const string OwnerRevoked = "OWNER_REVOKED";
    public const string ProviderRevoked = "PROVIDER_REVOKED";
    public const string TokenExpired = "TOKEN_EXPIRED";
    public const string ProviderRefused = "PROVIDER_REFUSED";
    public const string ScopeReduced = "SCOPE_REDUCED";
    public const string Granted = "GRANTED";
    public const string ScopeGranted = "SCOPE_GRANTED";

    public static readonly IReadOnlyList<string> All =
    [
        OwnerRevoked,
        ProviderRevoked,
        TokenExpired,
        ProviderRefused,
        ScopeReduced,
        Granted,
        ScopeGranted,
    ];
}

/// <summary>The switch for writing and delivering connection events (the `connection_events_enabled` skill-engine setting). Off or absent means off.</summary>
public sealed class ConnectionEventOptions
{
    public const string SettingName = "SkillEngine:ConnectionEventsEnabled";

    public bool Enabled { get; init; }

    public static ConnectionEventOptions From(IConfiguration configuration) =>
        new()
        {
            Enabled = string.Equals(
                configuration[SettingName]?.Trim(),
                "true",
                StringComparison.OrdinalIgnoreCase
            ),
        };
}

/// <summary>
/// The `connection.changed` event as it travels to Professional Runtime. It carries ids, a closed change and reason and scope
/// names only; never a token, a key or a vault path. The connection belongs to the tenant, so the relationship is optional.
/// </summary>
public sealed record ConnectionChangedEvent(
    string SchemaVersion,
    Guid EventId,
    string EventType,
    Guid TenantId,
    Guid? RelationshipId,
    Guid ConnectionId,
    string Connector,
    string Change,
    IReadOnlyList<string> ScopesNow,
    DateTimeOffset OccurredAt,
    string ReasonCode
);

public static class ConnectionEventPublisher
{
    public const string SchemaVersion = "1.0.0";
    public const string EventType = "connection.changed";

    /// <summary>
    /// Adds one outbox row to the caller's context. The caller saves it in the same transaction as the change to the connection,
    /// so a rolled-back change leaves no event. With the switch off nothing is written.
    /// </summary>
    public static ConnectionEventRow? Stage(
        CustomerConnectionsDbContext db,
        ConnectionEventOptions? options,
        CustomerProviderConnection connection,
        string change,
        string reasonCode,
        DateTimeOffset now,
        Guid? relationshipId = null
    )
    {
        if (options is not { Enabled: true })
            return null;
        if (!ConnectionChanges.All.Contains(change) || !ConnectionReasons.All.Contains(reasonCode))
            throw new ArgumentException(
                "The connection change or reason is not in the closed set."
            );
        var row = new ConnectionEventRow
        {
            TenantId = connection.TenantId,
            RelationshipId = relationshipId,
            ConnectionId = connection.Id,
            Connector = connection.Provider,
            Change = change,
            ReasonCode = reasonCode,
            ScopesNow = change == ConnectionChanges.Revoked ? [] : [.. connection.Scopes],
            OccurredAt = now,
        };
        db.ConnectionEvents.Add(row);
        return row;
    }

    public static ConnectionChangedEvent ToMessage(ConnectionEventRow row) =>
        new(
            SchemaVersion,
            row.EventId,
            EventType,
            row.TenantId,
            row.RelationshipId,
            row.ConnectionId,
            row.Connector,
            row.Change,
            row.ScopesNow,
            row.OccurredAt,
            row.ReasonCode
        );
}

/// <summary>The transport to Professional Runtime. Delivery is at least once; the event id is the receiver's idempotency key.</summary>
public interface IConnectionEventSink
{
    Task DeliverAsync(ConnectionChangedEvent message, CancellationToken ct);
}

public sealed record ConnectionEventDispatchRun(int Delivered, int Failed);

/// <summary>Delivers undelivered outbox rows in order. A row that fails stays undelivered and is tried again at the next pass.</summary>
public sealed class ConnectionEventDispatcher(
    IDbContextFactory<CustomerConnectionsDbContext> dbFactory,
    IConnectionEventSink? sink,
    ConnectionEventOptions options,
    ILogger<ConnectionEventDispatcher> logger
)
{
    public const int BatchSize = 50;

    public async Task<ConnectionEventDispatchRun> RunOnceAsync(CancellationToken ct)
    {
        // Without a transport the rows simply wait in the outbox (the seam to Professional Runtime is wired separately).
        if (!options.Enabled || sink is null)
            return new(0, 0);
        List<DueEvent> due;
        await using (var db = await dbFactory.CreateDbContextAsync(ct))
            due = await db
                .Database.SqlQuery<DueEvent>(
                    $"SELECT event_id AS \"EventId\", tenant_id AS \"TenantId\", relationship_id AS \"RelationshipId\", connection_id AS \"ConnectionId\", connector AS \"Connector\", change AS \"Change\", reason_code AS \"ReasonCode\", scopes_now AS \"ScopesNow\", occurred_at AS \"OccurredAt\" FROM business.connection_events_due({BatchSize})"
                )
                .ToListAsync(ct);

        var delivered = 0;
        var failed = 0;
        foreach (var row in due)
        {
            ct.ThrowIfCancellationRequested();
            try
            {
                await sink.DeliverAsync(
                    new ConnectionChangedEvent(
                        ConnectionEventPublisher.SchemaVersion,
                        row.EventId,
                        ConnectionEventPublisher.EventType,
                        row.TenantId,
                        row.RelationshipId,
                        row.ConnectionId,
                        row.Connector,
                        row.Change,
                        row.ScopesNow,
                        row.OccurredAt,
                        row.ReasonCode
                    ),
                    ct
                );
                await using var mark = await dbFactory.CreateDbContextAsync(ct);
                await mark
                    .Database.SqlQuery<bool>(
                        $"SELECT business.connection_event_delivered({row.EventId}) AS \"Value\""
                    )
                    .SingleAsync(ct);
                delivered++;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                failed++;
                logger.LogWarning(
                    "Connection event not delivered: event={EventId} reason={Reason}",
                    row.EventId,
                    exception.GetType().Name
                );
                // Order matters for one connection (a repair after a revoke must not overtake it), so stop at the first failure.
                break;
            }
        }
        return new(delivered, failed);
    }

    private sealed class DueEvent
    {
        public Guid EventId { get; init; }
        public Guid TenantId { get; init; }
        public Guid? RelationshipId { get; init; }
        public Guid ConnectionId { get; init; }
        public string Connector { get; init; } = string.Empty;
        public string Change { get; init; } = string.Empty;
        public string ReasonCode { get; init; } = string.Empty;
        public string[] ScopesNow { get; init; } = [];
        public DateTimeOffset OccurredAt { get; init; }
    }
}

public sealed class ConnectionEventDispatcherHostedService(
    ConnectionEventDispatcher dispatcher,
    ConnectionEventOptions options,
    ILogger<ConnectionEventDispatcherHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.Enabled)
            return;
        try
        {
            using var timer = new PeriodicTimer(TimeSpan.FromSeconds(5));
            while (await timer.WaitForNextTickAsync(stoppingToken))
            {
                try
                {
                    await dispatcher.RunOnceAsync(stoppingToken);
                }
                catch (Exception exception) when (exception is not OperationCanceledException)
                {
                    logger.LogError(
                        "Connection event dispatch pass failed: reason={Reason}",
                        exception.GetType().Name
                    );
                }
            }
        }
        catch (OperationCanceledException) { }
    }
}
