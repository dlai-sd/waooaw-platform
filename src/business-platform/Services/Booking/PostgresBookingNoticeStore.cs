// Implements: architecture/reference/components/dma-executors-pack.md §6.7 (WC217-R059) and the Contact Book rules of ADR-068 (WC-218 package I)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-068

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// <c>business.booking_outbound_notices</c> through the application role. Every read and write runs in a transaction scoped to one tenant
/// and one relationship, so row security sees nothing else. The application role may insert and may move a notice from pending to
/// released; nothing else changes and nothing is deleted except by the erasure and retention functions.
/// </summary>
public sealed class PostgresBookingNoticeStore(string connectionString) : IBookingNoticeStore
{
    private const string Columns =
        "notice_id, tenant_id, relationship_id, kind, contact_ref, booking_ref, link_ref, expires_at, artifact_digest, state, queued_at, released_at";

    public async Task<bool> AddAsync(QueuedBookingNotice notice, CancellationToken ct)
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            notice.TenantId,
            notice.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.booking_outbound_notices ("
                    + Columns
                    + ") VALUES (@id,@t,@r,@kind,@contact,@booking,@link,@expires,@digest,@state,@queued,@released) ON CONFLICT DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("id", notice.NoticeId);
            insert.Parameters.AddWithValue("t", notice.TenantId);
            insert.Parameters.AddWithValue("r", notice.RelationshipId);
            insert.Parameters.AddWithValue("kind", notice.Kind);
            insert.Parameters.AddWithValue("contact", notice.ContactRef);
            insert.Parameters.AddWithValue("booking", notice.BookingRef);
            insert.Parameters.AddWithValue("link", (object?)notice.LinkRef ?? DBNull.Value);
            insert.Parameters.AddWithValue(
                "expires",
                (object?)notice.ExpiresAt?.ToUniversalTime() ?? DBNull.Value
            );
            insert.Parameters.AddWithValue(
                "digest",
                (object?)notice.ArtifactDigest ?? DBNull.Value
            );
            insert.Parameters.AddWithValue("state", notice.State);
            insert.Parameters.AddWithValue("queued", notice.QueuedAt.ToUniversalTime());
            insert.Parameters.AddWithValue(
                "released",
                (object?)notice.ReleasedAt?.ToUniversalTime() ?? DBNull.Value
            );
            var written = await insert.ExecuteNonQueryAsync(ct) == 1;
            await transaction.CommitAsync(ct);
            return written;
        }
    }

    public async Task<QueuedBookingNotice?> GetAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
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
            await using var select = new NpgsqlCommand(
                $"SELECT {Columns} FROM business.booking_outbound_notices WHERE tenant_id=@t AND relationship_id=@r AND notice_id=@id",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            select.Parameters.AddWithValue("id", noticeId);
            await using var reader = await select.ExecuteReaderAsync(ct);
            return await reader.ReadAsync(ct) ? Read(reader) : null;
        }
    }

    public async Task<IReadOnlyList<QueuedBookingNotice>> ListPendingAsync(
        Guid tenantId,
        Guid relationshipId,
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
            await using var select = new NpgsqlCommand(
                $"SELECT {Columns} FROM business.booking_outbound_notices WHERE tenant_id=@t AND relationship_id=@r AND state='PENDING' ORDER BY queued_at",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            var notices = new List<QueuedBookingNotice>();
            await using var reader = await select.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                notices.Add(Read(reader));
            return notices;
        }
    }

    public async Task<bool> TryReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid noticeId,
        DateTimeOffset releasedAt,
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
            await using var update = new NpgsqlCommand(
                "UPDATE business.booking_outbound_notices SET state='RELEASED', released_at=@at "
                    + "WHERE tenant_id=@t AND relationship_id=@r AND notice_id=@id AND state='PENDING'",
                connection,
                transaction
            );
            update.Parameters.AddWithValue("at", releasedAt.ToUniversalTime());
            update.Parameters.AddWithValue("t", tenantId);
            update.Parameters.AddWithValue("r", relationshipId);
            update.Parameters.AddWithValue("id", noticeId);
            var moved = await update.ExecuteNonQueryAsync(ct) == 1;
            await transaction.CommitAsync(ct);
            return moved;
        }
    }

    private static QueuedBookingNotice Read(NpgsqlDataReader reader) =>
        new(
            reader.GetGuid(0),
            reader.GetGuid(1),
            reader.GetGuid(2),
            reader.GetString(3),
            reader.GetString(4),
            reader.GetGuid(5),
            reader.IsDBNull(6) ? null : reader.GetString(6),
            reader.IsDBNull(7) ? null : reader.GetFieldValue<DateTimeOffset>(7),
            reader.IsDBNull(8) ? null : reader.GetString(8).Trim(),
            reader.GetString(9),
            reader.GetFieldValue<DateTimeOffset>(10),
            reader.IsDBNull(11) ? null : reader.GetFieldValue<DateTimeOffset>(11)
        );
}
