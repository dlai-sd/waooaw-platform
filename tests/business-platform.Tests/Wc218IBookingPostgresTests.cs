// Implements: architecture/reference/components/dma-executors-pack.md §6.7 (WC217-R059) and the Contact Book rules of ADR-068 (WC-218 package I: the durable queue of booking notices)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-068

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Booking;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

/// <summary>One PostgreSQL with the real migrations of the Contact Book, of the bookings and of the notice queue, each replayed once to prove it is idempotent.</summary>
public sealed class Wc218IBookingNoticeDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-05-retention-and-erasure.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc217-03-booking-holds.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc218-i1-booking-outbound-notices.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("notices")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app;"
        );
        foreach (var migration in Migrations)
        {
            var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(migration));
            await ExecuteAsync(sql);
            await ExecuteAsync(sql);
        }
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    public async Task<object?> AsAppAsync(
        Guid tenant,
        Guid relationship,
        string sql,
        params (string Name, object Value)[] parameters
    )
    {
        await using var connection = new NpgsqlConnection(App);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var scope = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true), set_config('app.current_relationship_id', @r, true)",
                connection,
                transaction
            )
        )
        {
            scope.Parameters.AddWithValue("t", tenant.ToString("D"));
            scope.Parameters.AddWithValue("r", relationship.ToString("D"));
            await scope.ExecuteNonQueryAsync();
        }
        await using var command = new NpgsqlCommand(sql, connection, transaction);
        foreach (var (name, value) in parameters)
            command.Parameters.AddWithValue(name, value);
        var result = await command.ExecuteScalarAsync();
        await transaction.CommitAsync();
        return result;
    }
}

public sealed class Wc218IBookingNoticePostgresTests(Wc218IBookingNoticeDatabase database)
    : IClassFixture<Wc218IBookingNoticeDatabase>
{
    private static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Relationship = Guid.Parse("22222222-2222-4222-8222-222222222222");
    private static readonly Guid OtherRelationship = Guid.Parse(
        "33333333-3333-4333-8333-333333333333"
    );
    private static readonly DateTimeOffset Now = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);
    private static readonly string Digest = new('c', 64);

    private Task ResetAsync() =>
        database.ExecuteAsync(
            "TRUNCATE business.booking_outbound_notices, business.booking_holds, business.memory_deletion_records"
        );

    private static QueuedBookingNotice Notice(
        string kind = BookingNoticeKinds.PaymentLink,
        Guid? relationship = null,
        Guid? booking = null
    ) =>
        new(
            Guid.NewGuid(),
            Tenant,
            relationship ?? Relationship,
            kind,
            "contact_1",
            booking ?? Guid.NewGuid(),
            kind == BookingNoticeKinds.PaymentLink ? "link_1" : null,
            kind == BookingNoticeKinds.PaymentLink ? Now.AddDays(1) : null,
            Digest,
            BookingNoticeStates.Pending,
            Now,
            null
        );

    [Fact]
    public async Task ANoticeIsStoredReadAndReleasedOnceThroughTheApplicationRole()
    {
        await ResetAsync();
        var store = new PostgresBookingNoticeStore(database.App);
        var notice = Notice();
        var confirmation = Notice(BookingNoticeKinds.Confirmation);

        Assert.True(await store.AddAsync(notice, default));
        Assert.True(await store.AddAsync(confirmation, default));
        Assert.False(await store.AddAsync(notice with { NoticeId = Guid.NewGuid() }, default));
        Assert.Equal(2, (await store.ListPendingAsync(Tenant, Relationship, default)).Count);
        Assert.Equal(notice, await store.GetAsync(Tenant, Relationship, notice.NoticeId, default));
        Assert.Null(await store.GetAsync(Tenant, OtherRelationship, notice.NoticeId, default));

        Assert.True(
            await store.TryReleaseAsync(
                Tenant,
                Relationship,
                notice.NoticeId,
                Now.AddMinutes(1),
                default
            )
        );
        Assert.False(
            await store.TryReleaseAsync(
                Tenant,
                Relationship,
                notice.NoticeId,
                Now.AddMinutes(2),
                default
            )
        );
        Assert.False(
            await store.TryReleaseAsync(
                Tenant,
                OtherRelationship,
                confirmation.NoticeId,
                Now,
                default
            )
        );
        var released = await store.GetAsync(Tenant, Relationship, notice.NoticeId, default);
        Assert.Equal(BookingNoticeStates.Released, released!.State);
        Assert.Equal(Now.AddMinutes(1), released.ReleasedAt);
        Assert.Equal(
            confirmation,
            Assert.Single(await store.ListPendingAsync(Tenant, Relationship, default))
        );
        Assert.Null(confirmation.LinkRef);
    }

    [Fact]
    public async Task RowSecuritySeesOnlyTheScopeAndTheRoleCannotDeleteOrRewriteAnIdentity()
    {
        await ResetAsync();
        var store = new PostgresBookingNoticeStore(database.App);
        var notice = Notice();
        await store.AddAsync(notice, default);
        await store.AddAsync(Notice(relationship: OtherRelationship), default);

        Assert.Equal(
            1L,
            await database.AsAppAsync(
                Tenant,
                Relationship,
                "SELECT count(*) FROM business.booking_outbound_notices"
            )
        );
        var foreign = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "INSERT INTO business.booking_outbound_notices (notice_id, tenant_id, relationship_id, kind, contact_ref, booking_ref) "
                    + "VALUES (gen_random_uuid(), @t, @r, 'BOOKING_CONFIRMATION', 'c', gen_random_uuid())",
                ("t", Tenant),
                ("r", OtherRelationship)
            )
        );
        var identity = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "UPDATE business.booking_outbound_notices SET contact_ref='other' WHERE notice_id=@id",
                ("id", notice.NoticeId)
            )
        );
        var delete = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "DELETE FROM business.booking_outbound_notices WHERE notice_id=@id",
                ("id", notice.NoticeId)
            )
        );

        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, foreign.SqlState);
        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, identity.SqlState);
        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, delete.SqlState);
    }

    [Fact]
    public async Task ADatabaseThatSkipsTheStoreStillRefusesAPaymentLinkWithoutALinkAndAReleaseThatIsNotOnce()
    {
        await ResetAsync();
        var store = new PostgresBookingNoticeStore(database.App);
        var notice = Notice();
        await store.AddAsync(notice, default);
        await store.TryReleaseAsync(Tenant, Relationship, notice.NoticeId, Now, default);

        var noLink = await Assert.ThrowsAsync<PostgresException>(() =>
            store.AddAsync(Notice() with { LinkRef = null }, default)
        );
        var again = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "UPDATE business.booking_outbound_notices SET state='RELEASED', released_at=now() WHERE notice_id=@id",
                ("id", notice.NoticeId)
            )
        );

        Assert.Equal(PostgresErrorCodes.CheckViolation, noLink.SqlState);
        Assert.Equal(PostgresErrorCodes.IntegrityConstraintViolation, again.SqlState);
    }

    [Fact]
    public async Task ErasureRemovesTheRelationshipsNoticesAndRetentionWaitsNinetyDays()
    {
        await ResetAsync();
        var store = new PostgresBookingNoticeStore(database.App);
        await store.AddAsync(Notice(), default);
        await store.AddAsync(Notice(BookingNoticeKinds.Confirmation), default);
        var other = Notice(relationship: OtherRelationship);
        await store.AddAsync(other, default);

        var removed = await database.AsAppAsync(
            Tenant,
            Relationship,
            "SELECT business.wc217_erase_relationship(@t, @r, 'tester', now())",
            ("t", Tenant),
            ("r", Relationship)
        );

        Assert.Equal(2, Convert.ToInt32(removed));
        Assert.Empty(await store.ListPendingAsync(Tenant, Relationship, default));
        Assert.NotNull(await store.GetAsync(Tenant, OtherRelationship, other.NoticeId, default));
        Assert.Equal(
            2L,
            Convert.ToInt64(
                await database.AsAppAsync(
                    Tenant,
                    Relationship,
                    "SELECT rows_removed FROM business.memory_deletion_records WHERE relationship_id=@r AND source_table='booking_outbound_notices'",
                    ("r", Relationship)
                )
            )
        );

        const string purge =
            "SELECT business.wc217_purge_booking_holds_after_relationship(@t, @r, @ended, @asof)";
        var tooSoon = await database.AsAppAsync(
            Tenant,
            OtherRelationship,
            purge,
            ("t", Tenant),
            ("r", OtherRelationship),
            ("ended", Now.AddDays(-89).ToUniversalTime()),
            ("asof", Now.ToUniversalTime())
        );
        var due = await database.AsAppAsync(
            Tenant,
            OtherRelationship,
            purge,
            ("t", Tenant),
            ("r", OtherRelationship),
            ("ended", Now.AddDays(-91).ToUniversalTime()),
            ("asof", Now.ToUniversalTime())
        );
        Assert.Equal(0, Convert.ToInt32(tooSoon));
        Assert.Equal(1, Convert.ToInt32(due));
        Assert.Empty(await store.ListPendingAsync(Tenant, OtherRelationship, default));
    }
}
