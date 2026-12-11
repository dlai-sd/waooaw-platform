// Implements: architecture/reference/components/dma-executors-pack.md §6.11 GX-BKP-R003, GX-BKP-R011, GX-BKP-R015 (WC217-R048, WC217-R055, WC217-R056, WC217-R060)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-068

using System.Text.RegularExpressions;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

/// <summary>One PostgreSQL with the real migrations of the Contact Book and of WC-217 package C, replayed once to prove they are idempotent, and the application role the services really use.</summary>
public sealed class Wc217BookingDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-05-retention-and-erasure.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc217-03-booking-holds.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("booking")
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

    /// <summary>Runs as the owner of the container (a superuser), the way an operator or a migration would.</summary>
    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    /// <summary>Runs as the application role with row security set for one tenant and one relationship.</summary>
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

public sealed class BookingPostgresTests(Wc217BookingDatabase database)
    : IClassFixture<Wc217BookingDatabase>
{
    private static readonly Guid Tenant = BookingRig.Tenant;
    private static readonly Guid Relationship = BookingRig.Relationship;
    private static readonly DateTimeOffset Slot = BookingRig.Start.AddDays(2);

    private const string InsertHold =
        "INSERT INTO business.booking_holds (hold_id, tenant_id, relationship_id, contact_ref, service, slot_start, slot_end, state, hold_expires_at) "
        + "VALUES (@id, @t, @r, 'contact_1', 'svc', @slot, @end, @state, @exp)";

    private static readonly Guid OtherRelationshipId = BookingRig.OtherRelationship;

    // Deletion records are append-only and shared by the fixture, so a reset clears them too.
    private async Task ResetAsync() =>
        await database.ExecuteAsync(
            "TRUNCATE business.booking_holds, business.memory_deletion_records"
        );

    private static BookingHold Hold(
        Guid? id = null,
        Guid? tenant = null,
        Guid? relationship = null,
        DateTimeOffset? slot = null,
        string state = BookingStates.Held
    ) =>
        new(
            id ?? Guid.NewGuid(),
            tenant ?? Tenant,
            relationship ?? Relationship,
            "contact_1",
            "lead_1",
            "svc_cut",
            slot ?? Slot,
            (slot ?? Slot).AddHours(1),
            state,
            BookingRig.Start.AddHours(1),
            null,
            null,
            BookingRig.Amount,
            BookingRig.Currency,
            1,
            BookingRig.Start,
            BookingRig.Start
        );

    private Task<object?> RawInsertAsync(
        Guid id,
        Guid tenant,
        Guid relationship,
        string state,
        DateTimeOffset? slot = null,
        (Guid Tenant, Guid Relationship)? scope = null
    ) =>
        database.AsAppAsync(
            scope?.Tenant ?? tenant,
            scope?.Relationship ?? relationship,
            InsertHold,
            ("id", id),
            ("t", tenant),
            ("r", relationship),
            ("slot", (slot ?? Slot).ToUniversalTime()),
            ("end", (slot ?? Slot).AddHours(1).ToUniversalTime()),
            ("state", state),
            ("exp", BookingRig.Start.AddHours(1).ToUniversalTime())
        );

    [Fact]
    public async Task R048_TwoConcurrentHoldsOnOneSlotLeaveOneWinnerInTheDatabase()
    {
        await ResetAsync();
        var store = new PostgresBookingHoldStore(database.App);

        var results = await Task.WhenAll(
            Enumerable.Range(0, 8).Select(_ => Task.Run(() => store.TryHoldAsync(Hold(), default)))
        );

        Assert.Single(results, result => result.Created);
        Assert.Equal(7, results.Count(result => result.SlotTaken));
        Assert.Equal(
            1L,
            await database.ExecuteAsync("SELECT count(*) FROM business.booking_holds")
        );
    }

    [Fact]
    public async Task R048_TheSameRequestTwiceMakesOneBookingAndOneHoldInTheDatabase()
    {
        await ResetAsync();
        var rig = new BookingRig(new PostgresBookingHoldStore(database.App));
        var request = rig.HoldRequest();

        var first = await rig.Executor.HoldBookingAsync(request, default);
        var second = await rig.Executor.HoldBookingAsync(request, default);
        var other = await rig.Executor.HoldBookingAsync(rig.HoldRequest(key: "another"), default);

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(first.BookingRef, second.BookingRef);
        Assert.Equal(BookingCodes.SlotUnavailable, other.Code);
        Assert.Equal(
            1L,
            await database.ExecuteAsync("SELECT count(*) FROM business.booking_holds")
        );
    }

    [Fact]
    public async Task R048_ConcurrentRequestsThroughTheExecutorLeaveOneBooking()
    {
        await ResetAsync();
        var rig = new BookingRig(new PostgresBookingHoldStore(database.App));

        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 6)
                .Select(index =>
                    Task.Run(() =>
                        rig.Executor.HoldBookingAsync(rig.HoldRequest(key: $"k-{index}"), default)
                    )
                )
        );

        Assert.Single(results, result => result.Succeeded);
        Assert.All(
            results.Where(result => !result.Succeeded),
            result => Assert.Equal(BookingCodes.SlotUnavailable, result.Code)
        );
        Assert.Equal(
            1L,
            await database.ExecuteAsync("SELECT count(*) FROM business.booking_holds")
        );
    }

    [Fact]
    public async Task R055_R056_TheSweepSettlesPaymentsAndReleasesExpiredHoldsThroughTheDatabase()
    {
        await ResetAsync();
        var rig = new BookingRig(new PostgresBookingHoldStore(database.App));
        var paid = await rig.HeldWithLinkAsync();
        rig.Payments.Statuses["pay_1"] = new PaymentStatusResult(
            ProviderPaymentStatuses.Paid,
            BookingRig.Amount,
            BookingRig.Currency,
            BookingRig.Start.AddMinutes(5)
        );
        var found = await rig.Holds.FindByPaymentRefAsync("pay_1", default);
        Assert.Equal(paid.HoldId, found!.HoldId);
        Assert.Equal(Tenant, found.TenantId);

        await rig.Reconciler.SweepAsync(default);

        var settled = await rig.Holds.GetAsync(Tenant, Relationship, paid.HoldId, default);
        Assert.Equal(PaymentStatuses.Paid, settled!.PaymentStatus);
        rig.Clock.Advance(TimeSpan.FromHours(2));
        await rig.Reconciler.SweepAsync(default);
        Assert.Equal(
            BookingStates.Held,
            (await rig.Holds.GetAsync(Tenant, Relationship, paid.HoldId, default))!.State
        );

        await ResetAsync();
        var unpaid = new BookingRig(rig.Holds);
        var held = await unpaid.Executor.HoldBookingAsync(unpaid.HoldRequest(), default);
        unpaid.Clock.Advance(TimeSpan.FromHours(2));
        await unpaid.Reconciler.SweepAsync(default);
        Assert.Equal(
            BookingStates.Expired,
            (
                await unpaid.Holds.GetAsync(Tenant, Relationship, held.BookingRef!.Value, default)
            )!.State
        );
        Assert.True(await unpaid.Holds.IsSlotFreeAsync(Tenant, Relationship, Slot, default));
    }

    [Fact]
    public async Task R060_TheTableHoldsOnlyTheBookingColumnsAndNoCredentialOrCalendar()
    {
        var columns = new List<string>();
        await using (var connection = new NpgsqlConnection(database.App))
        {
            await connection.OpenAsync();
            await using var command = new NpgsqlCommand(
                "SELECT column_name FROM information_schema.columns WHERE table_schema='business' AND table_name='booking_holds' ORDER BY ordinal_position",
                connection
            );
            await using var reader = await command.ExecuteReaderAsync();
            while (await reader.ReadAsync())
                columns.Add(reader.GetString(0));
        }

        Assert.Equal(
            new[]
            {
                "hold_id",
                "tenant_id",
                "relationship_id",
                "contact_ref",
                "lead_case_ref",
                "service",
                "slot_start",
                "slot_end",
                "state",
                "hold_expires_at",
                "payment_ref",
                "payment_status",
                "approved_amount_minor",
                "approved_currency",
                "version",
                "created_at",
                "updated_at",
            },
            columns
        );
        Assert.DoesNotContain(
            columns,
            column =>
                Regex.IsMatch(column, "key|secret|token|credential|card|calendar|phone|email|name")
        );
    }

    [Fact]
    public async Task R060_TheDatabaseRefusesASecondLiveHoldForOneOwnerAndSlot()
    {
        await ResetAsync();
        await RawInsertAsync(Guid.NewGuid(), Tenant, Relationship, "HELD");

        var live = await Assert.ThrowsAsync<PostgresException>(() =>
            RawInsertAsync(Guid.NewGuid(), Tenant, Relationship, "CONFIRMED")
        );
        await RawInsertAsync(Guid.NewGuid(), Tenant, Relationship, "CANCELLED");
        await RawInsertAsync(Guid.NewGuid(), Tenant, Relationship, "EXPIRED");
        await RawInsertAsync(Guid.NewGuid(), Tenant, OtherRelationshipId, "HELD");

        Assert.Equal(PostgresErrorCodes.UniqueViolation, live.SqlState);
        Assert.Equal("uidx_booking_holds_live_slot", live.ConstraintName);
        Assert.Equal(
            4L,
            await database.ExecuteAsync("SELECT count(*) FROM business.booking_holds")
        );
    }

    [Fact]
    public async Task R060_RowSecurityShowsABookingOnlyToItsOwnTenantAndRelationship()
    {
        await ResetAsync();
        var store = new PostgresBookingHoldStore(database.App);
        var mine = Hold();
        var theirs = Hold(
            tenant: BookingRig.OtherTenant,
            relationship: BookingRig.OtherRelationship
        );
        Assert.True((await store.TryHoldAsync(mine, default)).Created);
        Assert.True((await store.TryHoldAsync(theirs, default)).Created);

        Assert.NotNull(await store.GetAsync(Tenant, Relationship, mine.HoldId, default));
        Assert.Null(
            await store.GetAsync(Tenant, BookingRig.OtherRelationship, mine.HoldId, default)
        );
        Assert.Null(
            await store.GetAsync(BookingRig.OtherTenant, Relationship, mine.HoldId, default)
        );
        Assert.Null(await store.GetAsync(Tenant, Relationship, theirs.HoldId, default));
        Assert.True(
            await store.IsSlotFreeAsync(
                Tenant,
                BookingRig.OtherRelationship,
                Slot.AddDays(5),
                default
            )
        );
        Assert.Equal(
            1L,
            await database.AsAppAsync(
                Tenant,
                Relationship,
                "SELECT count(*) FROM business.booking_holds"
            )
        );
        var crossWrite = await Assert.ThrowsAsync<PostgresException>(() =>
            RawInsertAsync(
                Guid.NewGuid(),
                BookingRig.OtherTenant,
                Relationship,
                "HELD",
                Slot.AddDays(1),
                (Tenant, Relationship)
            )
        );
        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, crossWrite.SqlState);
    }

    [Fact]
    public async Task R060_TheApplicationRoleCanOnlyMoveStateAndPaymentColumnsAndNeverDeleteARow()
    {
        await ResetAsync();
        var id = Guid.NewGuid();
        await RawInsertAsync(id, Tenant, Relationship, "HELD");

        await database.AsAppAsync(
            Tenant,
            Relationship,
            "UPDATE business.booking_holds SET state='CANCELLED', version=version+1 WHERE hold_id=@id RETURNING 1",
            ("id", id)
        );
        var identity = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "UPDATE business.booking_holds SET service='other' WHERE hold_id=@id",
                ("id", id)
            )
        );
        var delete = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "DELETE FROM business.booking_holds WHERE hold_id=@id",
                ("id", id)
            )
        );

        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, identity.SqlState);
        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, delete.SqlState);
    }

    [Fact]
    public async Task R060_ErasureRemovesTheRelationshipsBookingsAndRecordsWhatWasRemoved()
    {
        await ResetAsync();
        var store = new PostgresBookingHoldStore(database.App);
        await store.TryHoldAsync(Hold(slot: Slot), default);
        await store.TryHoldAsync(Hold(slot: Slot.AddDays(1)), default);
        var other = Hold(tenant: Tenant, relationship: BookingRig.OtherRelationship);
        await store.TryHoldAsync(other, default);

        var wrongTenant = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                BookingRig.OtherTenant,
                Relationship,
                "SELECT business.wc217_erase_relationship(@t, @r, 'tester', now())",
                ("t", Tenant),
                ("r", Relationship)
            )
        );
        var removed = await database.AsAppAsync(
            Tenant,
            Relationship,
            "SELECT business.wc217_erase_relationship(@t, @r, 'tester', now())",
            ("t", Tenant),
            ("r", Relationship)
        );

        Assert.Equal("scope_denied", wrongTenant.MessageText);
        Assert.Equal(2, Convert.ToInt32(removed));
        Assert.Equal(
            1L,
            await database.ExecuteAsync("SELECT count(*) FROM business.booking_holds")
        );
        Assert.NotNull(
            await store.GetAsync(Tenant, BookingRig.OtherRelationship, other.HoldId, default)
        );
        Assert.Equal(
            2L,
            Convert.ToInt64(
                await database.AsAppAsync(
                    Tenant,
                    Relationship,
                    "SELECT rows_removed FROM business.memory_deletion_records WHERE relationship_id=@r AND source_table='booking_holds'",
                    ("r", Relationship)
                )
            )
        );
    }

    [Fact]
    public async Task R060_RetentionRemovesBookingsOnlyNinetyDaysAfterTheRelationshipEnded()
    {
        await ResetAsync();
        var store = new PostgresBookingHoldStore(database.App);
        await store.TryHoldAsync(Hold(), default);
        var asOf = BookingRig.Start;
        const string purge =
            "SELECT business.wc217_purge_booking_holds_after_relationship(@t, @r, @ended, @asof)";

        var tooSoon = await database.AsAppAsync(
            Tenant,
            Relationship,
            purge,
            ("t", Tenant),
            ("r", Relationship),
            ("ended", asOf.AddDays(-89).ToUniversalTime()),
            ("asof", asOf.ToUniversalTime())
        );
        var due = await database.AsAppAsync(
            Tenant,
            Relationship,
            purge,
            ("t", Tenant),
            ("r", Relationship),
            ("ended", asOf.AddDays(-91).ToUniversalTime()),
            ("asof", asOf.ToUniversalTime())
        );

        Assert.Equal(0, Convert.ToInt32(tooSoon));
        Assert.Equal(1, Convert.ToInt32(due));
        Assert.Equal(
            0L,
            await database.ExecuteAsync("SELECT count(*) FROM business.booking_holds")
        );
        Assert.Equal(
            "RETENTION",
            await database.AsAppAsync(
                Tenant,
                Relationship,
                "SELECT reason FROM business.memory_deletion_records WHERE relationship_id=@r AND source_table='booking_holds'",
                ("r", Relationship)
            )
        );
    }

    [Fact]
    public void R060_TheExecutorReadsAndWritesNoOtherBookingStoreAndIntegratesNoCalendar()
    {
        var folder = Path.Combine(RepositoryPaths.Root(), "src/business-platform/Services/Booking");
        // WC-218 package I: the queue of booking notices is a queue for the message executors, not a second booking store; the executor
        // itself still takes only the one hold store (asserted below).
        var allowed = new HashSet<string>
        {
            "booking_holds",
            "booking_outbound_notices",
            "wc217_booking_find_by_payment_ref",
            "wc217_booking_open_payments",
            "wc217_booking_expired_holds",
        };
        var referenced = Directory
            .GetFiles(folder, "*.cs")
            .SelectMany(file =>
                Regex
                    .Matches(File.ReadAllText(file), @"business\.(\w+)")
                    .Select(m => m.Groups[1].Value)
            )
            .ToHashSet();

        Assert.NotEmpty(referenced);
        Assert.Subset(allowed, referenced);
        Assert.DoesNotContain(
            Directory.GetFiles(folder, "*.cs"),
            file =>
                Regex.IsMatch(
                    File.ReadAllText(file),
                    "Google\\.Apis|Calendar(Service|Client|Api)|ICalendar",
                    RegexOptions.IgnoreCase
                )
        );
        Assert.Contains(
            typeof(BookingExecutor).GetConstructors().Single().GetParameters(),
            parameter => parameter.ParameterType == typeof(IBookingHoldStore)
        );
        Assert.Equal(
            1,
            typeof(BookingExecutor)
                .GetConstructors()
                .Single()
                .GetParameters()
                .Count(parameter =>
                    parameter.ParameterType.Name.EndsWith("Store", StringComparison.Ordinal)
                    && parameter.ParameterType != typeof(IPublicationIntentStore)
                )
        );
    }
}
