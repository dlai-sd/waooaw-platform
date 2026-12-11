// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: durable delivery URLs; the paid holds the owner digest lists)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-068

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc219W;

/// <summary>One PostgreSQL with the real migrations of the Contact Book, of the bookings and of the delivery URLs, each replayed once to prove it is idempotent.</summary>
public sealed class Wc219WDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-05-retention-and-erasure.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc217-03-booking-holds.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc219-w1-01-media-delivery-urls.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("wc219w")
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

    public async Task<object?> AsAppAsync(Guid tenant, Guid relationship, string sql)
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
        var result = await command.ExecuteScalarAsync();
        await transaction.CommitAsync();
        return result;
    }
}

public sealed class Wc219WPostgresTests(Wc219WDatabase database) : IClassFixture<Wc219WDatabase>
{
    private static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Relationship = Guid.Parse("22222222-2222-4222-8222-222222222222");
    private static readonly Guid OtherRelationship = Guid.Parse(
        "33333333-3333-4333-8333-333333333333"
    );
    private static readonly DateTimeOffset Now = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);
    private static readonly string Digest = new('a', 64);

    private static string Hash(char c) => new(c, 64);

    private static MediaUrlGrant Grant(
        char hash,
        string key = "slot-key-1",
        Guid? tenant = null,
        DateTimeOffset? expires = null
    ) =>
        new(
            Hash(hash),
            tenant ?? Tenant,
            Relationship,
            key,
            "asset-1",
            Digest,
            expires ?? Now.AddHours(24)
        );

    [Fact]
    public async Task ADeliveryUrlIsStoredFoundByHashWithoutAScopeAndRevokedOnceForItsIntent()
    {
        await database.ExecuteAsync("TRUNCATE business.media_delivery_urls");
        var store = new PostgresMediaUrlGrantStore(database.App);
        var grant = Grant('1');

        await store.AddAsync(grant, default);
        await store.AddAsync(Grant('2', "slot-key-2"), default);
        var found = await store.FindAsync(Hash('1'), default);
        var unknown = await store.FindAsync(Hash('9'), default);
        var wrongTenant = await store.RevokeAsync(Guid.NewGuid(), "slot-key-1", Now, default);
        var revoked = await store.RevokeAsync(Tenant, "slot-key-1", Now, default);
        var again = await store.RevokeAsync(Tenant, "slot-key-1", Now, default);
        var after = await store.FindAsync(Hash('1'), default);
        var untouched = await store.FindAsync(Hash('2'), default);

        Assert.Equal(grant, found);
        Assert.Null(unknown);
        Assert.Empty(wrongTenant);
        Assert.Equal(Digest, Assert.Single(revoked));
        Assert.Empty(again);
        Assert.True(after!.Revoked);
        Assert.False(untouched!.Revoked);
    }

    [Fact]
    public async Task OnlyAnExpiredRowOlderThanTheRetentionIsPurgedAndTheTableHoldsNoTokenOrUrl()
    {
        await database.ExecuteAsync("TRUNCATE business.media_delivery_urls");
        var store = new PostgresMediaUrlGrantStore(database.App);
        await store.AddAsync(Grant('3', "old", expires: Now.AddHours(-1)), default);
        await store.AddAsync(Grant('4', "recent", expires: Now.AddDays(3)), default);
        await store.AddAsync(Grant('5', "live", expires: Now.AddHours(5)), default);

        await store.PurgeAsync(Now + MediaUrlRetention.AfterExpiry, default);

        Assert.Null(await store.FindAsync(Hash('3'), default));
        Assert.NotNull(await store.FindAsync(Hash('4'), default));
        Assert.NotNull(await store.FindAsync(Hash('5'), default));
        Assert.Equal(
            0L,
            await database.ExecuteAsync(
                "SELECT count(*) FROM information_schema.columns WHERE table_schema='business' AND table_name='media_delivery_urls' AND column_name IN ('token','url')"
            )
        );
    }

    [Fact]
    public async Task RowSecurityShowsOnlyTheScopeAndTheApplicationRoleCannotDeleteOrRewriteARow()
    {
        await database.ExecuteAsync("TRUNCATE business.media_delivery_urls");
        var store = new PostgresMediaUrlGrantStore(database.App);
        await store.AddAsync(Grant('6'), default);

        Assert.Equal(
            1L,
            await database.AsAppAsync(
                Tenant,
                Relationship,
                "SELECT count(*) FROM business.media_delivery_urls"
            )
        );
        Assert.Equal(
            0L,
            await database.AsAppAsync(
                Tenant,
                OtherRelationship,
                "SELECT count(*) FROM business.media_delivery_urls"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "DELETE FROM business.media_delivery_urls WHERE true"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "UPDATE business.media_delivery_urls SET asset_ref='other' WHERE true"
            )
        );
    }

    private static BookingHold Hold(
        string state,
        string? payment,
        Guid? relationship = null,
        DateTimeOffset? slot = null
    )
    {
        var start = slot ?? Now.AddDays(2);
        return new BookingHold(
            Guid.NewGuid(),
            Tenant,
            relationship ?? Relationship,
            "contact_1",
            null,
            "svc_cut",
            start,
            start.AddHours(1),
            state,
            Now.AddHours(1),
            payment is null ? null : "pay_" + Guid.NewGuid().ToString("N")[..8],
            payment,
            1234,
            "XTS",
            1,
            Now,
            Now
        );
    }

    [Fact]
    public async Task OnlyThePaidHoldsThatAreStillHoldsOfThisRelationshipAreListedForTheDigest()
    {
        await database.ExecuteAsync("TRUNCATE business.booking_holds");
        var holds = new PostgresBookingHoldStore(database.App);
        var paid = Hold(BookingStates.Held, PaymentStatuses.Paid, slot: Now.AddDays(3));
        var earlier = Hold(BookingStates.Held, PaymentStatuses.Paid, slot: Now.AddDays(2));
        foreach (
            var hold in new[]
            {
                paid,
                earlier,
                Hold(BookingStates.Held, PaymentStatuses.LinkIssued, slot: Now.AddDays(4)),
                Hold(BookingStates.Held, PaymentStatuses.Reconciling, slot: Now.AddDays(5)),
                Hold(BookingStates.Confirmed, PaymentStatuses.Paid, slot: Now.AddDays(6)),
                Hold(
                    BookingStates.Held,
                    PaymentStatuses.Paid,
                    OtherRelationship,
                    slot: Now.AddDays(3)
                ),
            }
        )
            await holds.TryHoldAsync(hold, default);

        var listed = await new PostgresPaidBookingHolds(database.App).ListAsync(
            Tenant,
            Relationship,
            default
        );

        Assert.Equal([earlier.HoldId, paid.HoldId], listed.Select(row => row.BookingRef));
        var first = listed[0];
        Assert.Equal(1, first.Version);
        Assert.Equal("contact_1", first.ContactRef);
        Assert.Equal(1234, first.AmountMinor);
        Assert.Equal("XTS", first.Currency);
        Assert.Empty(
            await new PostgresPaidBookingHolds(database.App).ListAsync(
                Tenant,
                Guid.NewGuid(),
                default
            )
        );
    }
}

public sealed class Wc219WProviderSeedTests
{
    private static readonly string Sql = File.ReadAllText(
        RepositoryPaths.Resolve(
            "infrastructure/postgres/init/99zzzzzzzz-wc219-w1-02-gemini-image-provider.sql"
        )
    );

    [Fact]
    public void TheImageVendorIsASeededProviderRowOnTheRegistryTheResolverAlreadyServesAndHoldsNoSecret()
    {
        Assert.StartsWith("-- wc177-apply: update", Sql);
        Assert.True(ProviderSecretNames.IsValidProviderName("gemini-image"));
        Assert.Contains("'gemini-image', 'API_KEY'", Sql);
        Assert.Contains("'providers/platform/gemini-image'", Sql);
        Assert.Contains("ON CONFLICT (provider_name) WHERE tenant_id IS NULL DO NOTHING", Sql);
        Assert.DoesNotMatch(@"(?m)^\s*(BEGIN|COMMIT)\s*;", Sql);
        // The registry row carries a vault path and the vendor's public model-list address, never a key.
        Assert.DoesNotContain("AIza", Sql);
        Assert.DoesNotContain("key=", Sql, StringComparison.OrdinalIgnoreCase);
        Assert.EndsWith("gemini-image", ProviderSecretNames.For("gemini-image"));
    }
}
