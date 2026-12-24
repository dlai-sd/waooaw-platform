// Implements: architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md (WC227-R010, R025, R028; Founder review finding R01)
// Constitutional basis: C-059, C-063, C-091

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.ReservationLifecycle;

/// <summary>One row of the read-only projection <c>business.reservation_lifecycle_evidence</c>; no digest, no payload, no customer field.</summary>
public sealed record ReservationLifecycleRow(
    Guid ReservationId,
    Guid TenantId,
    Guid RelationshipId,
    string ComponentId,
    string State,
    long ReservedPaise,
    long? ActualPaise,
    DateTimeOffset ReservedAt,
    DateTimeOffset? SettledAt,
    Guid? SettlementEvidenceId,
    Guid? NonDispatchEvidenceId
);

public sealed record ReservationLifecycleEvent(string Event, DateTimeOffset At, Guid? EvidenceId);

public sealed record ReservationLifecycleReport(
    string SchemaVersion,
    Guid ReservationId,
    Guid TenantId,
    Guid RelationshipId,
    string ComponentId,
    string State,
    long ReservedPaise,
    long SettledPaise,
    IReadOnlyList<ReservationLifecycleEvent> Events
);

/// <summary>The stored row of a reservation is not one the billing owner could have written (for example SETTLED without its settlement). No projection is made of it.</summary>
public sealed class ReservationLifecycleContradictionException(string message)
    : InvalidOperationException(message);

public interface IReservationLifecycleStore
{
    Task<ReservationLifecycleRow?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    );
}

/// <summary>
/// Projects one reservation into the events a live pilot turn must show: RESERVE, then SETTLE or RELEASE. It reads exactly one row for exactly one tenant and relationship;
/// anything else is not found, so the existence of a reservation across tenants is never revealed.
/// </summary>
public sealed class ReservationLifecycleService(IReservationLifecycleStore store)
{
    public const string Schema = "waooaw.reservation-lifecycle/v1";

    public async Task<ReservationLifecycleReport?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    )
    {
        var row = await store.FindAsync(tenantId, relationshipId, reservationId, ct);
        if (row is null || row.TenantId != tenantId || row.RelationshipId != relationshipId)
            return null;
        var events = new List<ReservationLifecycleEvent> { new("RESERVE", row.ReservedAt, null) };
        long settled = 0;
        switch (row.State)
        {
            case "RESERVED":
                if (row.SettledAt is not null || row.ActualPaise is not null)
                    throw new ReservationLifecycleContradictionException("RESERVED_WITH_OUTCOME");
                break;
            case "SETTLED":
                if (
                    row.SettledAt is null
                    || row.SettlementEvidenceId is null
                    || row.ActualPaise is null
                    || row.SettledAt < row.ReservedAt
                )
                    throw new ReservationLifecycleContradictionException("SETTLED_INCOMPLETE");
                settled = row.ActualPaise.Value;
                events.Add(new("SETTLE", row.SettledAt.Value, row.SettlementEvidenceId));
                break;
            case "RELEASED":
                if (
                    row.SettledAt is null
                    || row.NonDispatchEvidenceId is null
                    || row.ActualPaise is not (null or 0)
                    || row.SettledAt < row.ReservedAt
                )
                    throw new ReservationLifecycleContradictionException("RELEASED_INCOMPLETE");
                events.Add(new("RELEASE", row.SettledAt.Value, row.NonDispatchEvidenceId));
                break;
            default:
                throw new ReservationLifecycleContradictionException("STATE_UNKNOWN");
        }
        return new ReservationLifecycleReport(
            Schema,
            row.ReservationId,
            row.TenantId,
            row.RelationshipId,
            row.ComponentId,
            row.State,
            row.ReservedPaise,
            settled,
            events
        );
    }
}

public sealed class PostgresReservationLifecycleStore(string connectionString)
    : IReservationLifecycleStore
{
    public async Task<ReservationLifecycleRow?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            tenantId,
            relationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var read = new NpgsqlCommand(
                "SELECT reservation_id, tenant_id, relationship_id, component_id, state, reserved_marked_up_paise, actual_marked_up_paise, "
                    + "reserved_at, settled_at, settlement_evidence_id, non_dispatch_evidence_id "
                    + "FROM business.reservation_lifecycle_evidence WHERE reservation_id = @k",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("k", reservationId);
            await using var rows = await read.ExecuteReaderAsync(ct);
            if (!await rows.ReadAsync(ct))
                return null;
            return new ReservationLifecycleRow(
                rows.GetGuid(0),
                rows.GetGuid(1),
                rows.GetGuid(2),
                rows.GetString(3),
                rows.GetString(4),
                rows.GetInt64(5),
                rows.IsDBNull(6) ? null : rows.GetInt64(6),
                rows.GetFieldValue<DateTimeOffset>(7),
                rows.IsDBNull(8) ? null : rows.GetFieldValue<DateTimeOffset>(8),
                rows.IsDBNull(9) ? null : rows.GetGuid(9),
                rows.IsDBNull(10) ? null : rows.GetGuid(10)
            );
        }
    }
}
