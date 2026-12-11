// Implements: architecture/reference/components/dma-executors-pack.md §6.2, §6.5, §6.11 GX-BKP-R003, GX-BKP-R015 (WC217-R048, WC217-R060)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-068

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>The same rules as the database, in memory, for tests and for a host without PostgreSQL: one live hold per owner and slot, a versioned save.</summary>
public sealed class InMemoryBookingHoldStore : IBookingHoldStore
{
    private readonly object gate = new();
    private readonly Dictionary<Guid, BookingHold> rows = [];

    public Task<HoldInsertResult> TryHoldAsync(BookingHold hold, CancellationToken ct)
    {
        lock (gate)
        {
            if (rows.TryGetValue(hold.HoldId, out var existing))
                return Task.FromResult(new HoldInsertResult(existing, false, false));
            if (
                BookingStates.IsLive(hold.State)
                && rows.Values.Any(row =>
                    row.TenantId == hold.TenantId
                    && row.RelationshipId == hold.RelationshipId
                    && row.SlotStart == hold.SlotStart
                    && BookingStates.IsLive(row.State)
                )
            )
                return Task.FromResult(new HoldInsertResult(null, false, true));
            rows[hold.HoldId] = hold;
            return Task.FromResult(new HoldInsertResult(hold, true, false));
        }
    }

    public Task<BookingHold?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid holdId,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                rows.TryGetValue(holdId, out var row)
                && row.TenantId == tenantId
                && row.RelationshipId == relationshipId
                    ? row
                    : null
            );
    }

    public Task<bool> IsSlotFreeAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset slotStart,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult(
                !rows.Values.Any(row =>
                    row.TenantId == tenantId
                    && row.RelationshipId == relationshipId
                    && row.SlotStart == slotStart
                    && BookingStates.IsLive(row.State)
                )
            );
    }

    public Task<bool> TrySaveAsync(BookingHold updated, int expectedVersion, CancellationToken ct)
    {
        lock (gate)
        {
            if (
                !rows.TryGetValue(updated.HoldId, out var current)
                || current.TenantId != updated.TenantId
                || current.RelationshipId != updated.RelationshipId
                || current.Version != expectedVersion
            )
                return Task.FromResult(false);
            rows[updated.HoldId] = current with
            {
                State = updated.State,
                PaymentRef = updated.PaymentRef,
                PaymentStatus = updated.PaymentStatus,
                ApprovedAmountMinor = updated.ApprovedAmountMinor,
                ApprovedCurrency = updated.ApprovedCurrency,
                Version = expectedVersion + 1,
                UpdatedAt = updated.UpdatedAt,
            };
            return Task.FromResult(true);
        }
    }

    public Task<BookingHoldRef?> FindByPaymentRefAsync(string paymentRef, CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult(
                rows.Values.Where(row => row.PaymentRef == paymentRef)
                    .Select(row => new BookingHoldRef(row.TenantId, row.RelationshipId, row.HoldId))
                    .FirstOrDefault()
            );
    }

    public Task<IReadOnlyList<BookingHoldRef>> ListOpenPaymentsAsync(CancellationToken ct)
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<BookingHoldRef>>(
                rows.Values.Where(row => row.PaymentStatus == PaymentStatuses.LinkIssued)
                    .Select(row => new BookingHoldRef(row.TenantId, row.RelationshipId, row.HoldId))
                    .ToList()
            );
    }

    public Task<IReadOnlyList<BookingHoldRef>> ListExpiredUnpaidAsync(
        DateTimeOffset asOf,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<BookingHoldRef>>(
                rows.Values.Where(row =>
                        row.State == BookingStates.Held
                        && row.HoldExpiresAt <= asOf
                        && row.PaymentStatus
                            is not (PaymentStatuses.Paid or PaymentStatuses.Reconciling)
                    )
                    .Select(row => new BookingHoldRef(row.TenantId, row.RelationshipId, row.HoldId))
                    .ToList()
            );
    }
}

/// <summary>
/// <c>business.booking_holds</c> through the application role. Every read and write runs in a transaction scoped to one tenant and one
/// relationship, so row security sees nothing else; only the sweep and the webhook lookup use the identifier-only functions of the migration.
/// </summary>
public sealed class PostgresBookingHoldStore(string connectionString) : IBookingHoldStore
{
    private const string Columns =
        "hold_id, tenant_id, relationship_id, contact_ref, lead_case_ref, service, slot_start, slot_end, state, hold_expires_at, "
        + "payment_ref, payment_status, approved_amount_minor, approved_currency, version, created_at, updated_at";

    public async Task<HoldInsertResult> TryHoldAsync(BookingHold hold, CancellationToken ct)
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            hold.TenantId,
            hold.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            try
            {
                await using var insert = new NpgsqlCommand(
                    "INSERT INTO business.booking_holds ("
                        + Columns
                        + ") VALUES (@id,@t,@r,@contact,@lead,@service,@ss,@se,@state,@exp,@pref,@pstatus,@amount,@currency,@version,@created,@updated) "
                        + "ON CONFLICT (hold_id) DO NOTHING",
                    connection,
                    transaction
                );
                Bind(insert, hold);
                var inserted = await insert.ExecuteNonQueryAsync(ct);
                var stored = await ReadAsync(connection, transaction, hold.HoldId, ct);
                await transaction.CommitAsync(ct);
                return new HoldInsertResult(stored, inserted == 1, false);
            }
            catch (PostgresException exception)
                when (exception.SqlState == PostgresErrorCodes.UniqueViolation
                    && exception.ConstraintName == "uidx_booking_holds_live_slot"
                )
            {
                return new HoldInsertResult(null, false, true);
            }
        }
    }

    public async Task<BookingHold?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid holdId,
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
            return await ReadAsync(connection, transaction, holdId, ct);
    }

    public async Task<bool> IsSlotFreeAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset slotStart,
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
            await using var command = new NpgsqlCommand(
                "SELECT NOT EXISTS (SELECT 1 FROM business.booking_holds WHERE tenant_id=@t AND relationship_id=@r "
                    + "AND slot_start=@slot AND state IN ('REQUESTED','HELD','CONFIRMED','OUTCOME_UNKNOWN'))",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("t", tenantId);
            command.Parameters.AddWithValue("r", relationshipId);
            command.Parameters.AddWithValue("slot", slotStart.ToUniversalTime());
            return (bool)(await command.ExecuteScalarAsync(ct))!;
        }
    }

    public async Task<bool> TrySaveAsync(
        BookingHold updated,
        int expectedVersion,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            updated.TenantId,
            updated.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var command = new NpgsqlCommand(
                "UPDATE business.booking_holds SET state=@state, payment_ref=@pref, payment_status=@pstatus, "
                    + "approved_amount_minor=@amount, approved_currency=@currency, version=version+1, updated_at=@updated "
                    + "WHERE hold_id=@id AND tenant_id=@t AND relationship_id=@r AND version=@expected",
                connection,
                transaction
            );
            command.Parameters.AddWithValue("state", updated.State);
            command.Parameters.AddWithValue("pref", (object?)updated.PaymentRef ?? DBNull.Value);
            command.Parameters.AddWithValue(
                "pstatus",
                (object?)updated.PaymentStatus ?? DBNull.Value
            );
            command.Parameters.AddWithValue(
                "amount",
                (object?)updated.ApprovedAmountMinor ?? DBNull.Value
            );
            command.Parameters.AddWithValue(
                "currency",
                (object?)updated.ApprovedCurrency ?? DBNull.Value
            );
            command.Parameters.AddWithValue("updated", updated.UpdatedAt.ToUniversalTime());
            command.Parameters.AddWithValue("id", updated.HoldId);
            command.Parameters.AddWithValue("t", updated.TenantId);
            command.Parameters.AddWithValue("r", updated.RelationshipId);
            command.Parameters.AddWithValue("expected", expectedVersion);
            var rows = await command.ExecuteNonQueryAsync(ct);
            await transaction.CommitAsync(ct);
            return rows == 1;
        }
    }

    public async Task<BookingHoldRef?> FindByPaymentRefAsync(
        string paymentRef,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT tenant_id, relationship_id, hold_id FROM business.wc217_booking_find_by_payment_ref(@ref)",
            connection
        );
        command.Parameters.AddWithValue("ref", paymentRef);
        await using var reader = await command.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct)
            ? new BookingHoldRef(reader.GetGuid(0), reader.GetGuid(1), reader.GetGuid(2))
            : null;
    }

    public Task<IReadOnlyList<BookingHoldRef>> ListOpenPaymentsAsync(CancellationToken ct) =>
        ListAsync(
            "SELECT tenant_id, relationship_id, hold_id FROM business.wc217_booking_open_payments()",
            null,
            ct
        );

    public Task<IReadOnlyList<BookingHoldRef>> ListExpiredUnpaidAsync(
        DateTimeOffset asOf,
        CancellationToken ct
    ) =>
        ListAsync(
            "SELECT tenant_id, relationship_id, hold_id FROM business.wc217_booking_expired_holds(@asof)",
            asOf,
            ct
        );

    private async Task<IReadOnlyList<BookingHoldRef>> ListAsync(
        string sql,
        DateTimeOffset? asOf,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(sql, connection);
        if (asOf is { } value)
            command.Parameters.AddWithValue("asof", value.ToUniversalTime());
        var found = new List<BookingHoldRef>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            found.Add(new BookingHoldRef(reader.GetGuid(0), reader.GetGuid(1), reader.GetGuid(2)));
        return found;
    }

    private static async Task<BookingHold?> ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid holdId,
        CancellationToken ct
    )
    {
        await using var command = new NpgsqlCommand(
            "SELECT " + Columns + " FROM business.booking_holds WHERE hold_id=@id",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("id", holdId);
        await using var reader = await command.ExecuteReaderAsync(ct);
        if (!await reader.ReadAsync(ct))
            return null;
        return new BookingHold(
            reader.GetGuid(0),
            reader.GetGuid(1),
            reader.GetGuid(2),
            reader.GetString(3),
            reader.IsDBNull(4) ? null : reader.GetString(4),
            reader.GetString(5),
            reader.GetFieldValue<DateTimeOffset>(6),
            reader.GetFieldValue<DateTimeOffset>(7),
            reader.GetString(8),
            reader.GetFieldValue<DateTimeOffset>(9),
            reader.IsDBNull(10) ? null : reader.GetString(10),
            reader.IsDBNull(11) ? null : reader.GetString(11),
            reader.IsDBNull(12) ? null : reader.GetInt64(12),
            reader.IsDBNull(13) ? null : reader.GetString(13),
            reader.GetInt32(14),
            reader.GetFieldValue<DateTimeOffset>(15),
            reader.GetFieldValue<DateTimeOffset>(16)
        );
    }

    private static void Bind(NpgsqlCommand command, BookingHold hold)
    {
        command.Parameters.AddWithValue("id", hold.HoldId);
        command.Parameters.AddWithValue("t", hold.TenantId);
        command.Parameters.AddWithValue("r", hold.RelationshipId);
        command.Parameters.AddWithValue("contact", hold.ContactRef);
        command.Parameters.AddWithValue("lead", (object?)hold.LeadCaseRef ?? DBNull.Value);
        command.Parameters.AddWithValue("service", hold.Service);
        command.Parameters.AddWithValue("ss", hold.SlotStart.ToUniversalTime());
        command.Parameters.AddWithValue("se", hold.SlotEnd.ToUniversalTime());
        command.Parameters.AddWithValue("state", hold.State);
        command.Parameters.AddWithValue("exp", hold.HoldExpiresAt.ToUniversalTime());
        command.Parameters.AddWithValue("pref", (object?)hold.PaymentRef ?? DBNull.Value);
        command.Parameters.AddWithValue("pstatus", (object?)hold.PaymentStatus ?? DBNull.Value);
        command.Parameters.AddWithValue(
            "amount",
            (object?)hold.ApprovedAmountMinor ?? DBNull.Value
        );
        command.Parameters.AddWithValue("currency", (object?)hold.ApprovedCurrency ?? DBNull.Value);
        command.Parameters.AddWithValue("version", hold.Version);
        command.Parameters.AddWithValue("created", hold.CreatedAt.ToUniversalTime());
        command.Parameters.AddWithValue("updated", hold.UpdatedAt.ToUniversalTime());
    }
}
