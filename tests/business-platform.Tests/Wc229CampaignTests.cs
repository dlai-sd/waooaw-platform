// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.3 (WC229-R016)
// Constitutional basis: C-049, C-059, C-063
// Synthetic coaching-batch campaign (B07). CS-P33-01 promises, remaining entitlements, cost and contribution are tracked; CS-P33-02 a calendar with nothing published is never a
// completed campaign; EM1-P3.3-1 a promise without tracking of entitlement, cost or contribution is refused as incomplete and the missing field is named. The same
// scenario runs on the in-memory store and on real PostgreSQL.

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Campaigns;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229CampaignDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc229-04-campaign-accountability-events.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("wc229camp")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app; CREATE SCHEMA payload_store;"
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
}

public sealed class Wc229CampaignTests(Wc229CampaignDatabase database)
    : IClassFixture<Wc229CampaignDatabase>
{
    private static CampaignScope NewScope() => new(Guid.NewGuid(), Guid.NewGuid());

    private static readonly CampaignPromise Posts = new(
        "p_posts",
        "Twelve class posts this month",
        12,
        "post",
        16,
        CampaignTracking.SpendLedger,
        CampaignTracking.KnownFigures
    );
    private static readonly CampaignPromise Reels = new(
        "p_reels",
        "Four short videos",
        4,
        "reel",
        4,
        CampaignTracking.NotApplicable,
        CampaignTracking.UnknownDeclared
    );

    private static async Task ProveAsync(ICampaignEventStore store)
    {
        var service = new CampaignAccountabilityService(store);
        var scope = NewScope();

        // CS-P33-02: a calendar of planned items with nothing published is PLANNED, never COMPLETED; and there is no way to say otherwise.
        Assert.True(await service.OpenAsync(scope, "camp_batch_jan", [Posts, Reels], default));
        var planned = await service.ReportAsync(scope, "camp_batch_jan", default);
        Assert.Equal("PLANNED", planned.Status);
        Assert.All(planned.Promises, p => Assert.False(p.Fulfilled));
        Assert.Equal(("UNKNOWN", false), (planned.Cost.State, planned.Cost.Known));
        Assert.Equal("UNKNOWN", planned.Contribution.State);
        Assert.Null(planned.Contribution.Paise);

        // CS-P33-01: delivered items, remaining entitlement, cost and contribution.
        for (var item = 1; item <= 5; item++)
            Assert.True(
                await service.RecordDeliveryAsync(
                    scope,
                    "camp_batch_jan",
                    "p_posts",
                    1,
                    $"receipt_post_{item}",
                    default
                )
            );
        Assert.False(
            await service.RecordDeliveryAsync(
                scope,
                "camp_batch_jan",
                "p_posts",
                1,
                "receipt_post_1",
                default
            )
        ); // a replay changes nothing
        await service.RecordCostAsync(scope, "camp_batch_jan", 150000, "spend_week_1", default);
        await service.RecordCostAsync(scope, "camp_batch_jan", 50000, "spend_week_2", default);
        await service.RecordContributionAsync(
            scope,
            "camp_batch_jan",
            320000,
            "sales_basis_jan",
            default
        );
        var midway = await service.ReportAsync(scope, "camp_batch_jan", default);
        var posts = midway.Promises.Single(p => p.PromiseId == "p_posts");
        Assert.Equal(
            ("IN_PROGRESS", 5L, 11L, false),
            (midway.Status, posts.Delivered, posts.EntitlementRemaining, posts.Fulfilled)
        );
        Assert.Equal(
            (true, 200000L, "KNOWN"),
            (midway.Cost.Known, midway.Cost.Paise, midway.Cost.State)
        );
        Assert.Equal((true, 320000L), (midway.Contribution.Known, midway.Contribution.Paise));
        for (var item = 6; item <= 12; item++)
            await service.RecordDeliveryAsync(
                scope,
                "camp_batch_jan",
                "p_posts",
                1,
                $"receipt_post_{item}",
                default
            );
        Assert.Equal(
            "IN_PROGRESS",
            (await service.ReportAsync(scope, "camp_batch_jan", default)).Status
        );
        for (var item = 1; item <= 4; item++)
            await service.RecordDeliveryAsync(
                scope,
                "camp_batch_jan",
                "p_reels",
                1,
                $"receipt_reel_{item}",
                default
            );
        var done = await service.ReportAsync(scope, "camp_batch_jan", default);
        Assert.Equal("COMPLETED", done.Status);
        Assert.Equal(4L, done.Promises.Single(p => p.PromiseId == "p_posts").EntitlementRemaining);

        // A delivery needs a receipt and cannot pass the entitlement; an unknown promise or campaign is refused.
        Assert.Equal(
            "DELIVERY_NEEDS_A_RECEIPT",
            (
                await Assert.ThrowsAsync<CampaignRefusedException>(() =>
                    service.RecordDeliveryAsync(scope, "camp_batch_jan", "p_posts", 1, "", default)
                )
            ).Code
        );
        Assert.Equal(
            "ENTITLEMENT_EXCEEDED",
            (
                await Assert.ThrowsAsync<CampaignRefusedException>(() =>
                    service.RecordDeliveryAsync(
                        scope,
                        "camp_batch_jan",
                        "p_reels",
                        1,
                        "receipt_reel_extra",
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(
            "PROMISE_UNKNOWN",
            (
                await Assert.ThrowsAsync<CampaignRefusedException>(() =>
                    service.RecordDeliveryAsync(
                        scope,
                        "camp_batch_jan",
                        "p_other",
                        1,
                        "receipt_x",
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(
            "CAMPAIGN_UNKNOWN",
            (
                await Assert.ThrowsAsync<CampaignRefusedException>(() =>
                    service.ReportAsync(NewScope(), "camp_batch_jan", default)
                )
            ).Code
        );
        Assert.Equal(
            "CAMPAIGN_ALREADY_OPENED",
            (
                await Assert.ThrowsAsync<CampaignRefusedException>(() =>
                    service.OpenAsync(scope, "camp_batch_jan", [Reels], default)
                )
            ).Code
        );
    }

    [Fact]
    public async Task PromisesEntitlementsCostAndContributionAreTrackedAndACalendarIsNeverACompletedCampaign() =>
        await ProveAsync(new InMemoryCampaignEventStore());

    [Fact]
    public async Task TheSameHoldsOnRealPostgres() =>
        await ProveAsync(new PostgresCampaignEventStore(database.App));

    [Fact]
    public async Task APromiseWithoutTrackingOfEntitlementCostOrContributionIsRefusedAsIncompleteAndTheMissingFieldIsNamed()
    {
        var service = new CampaignAccountabilityService(new InMemoryCampaignEventStore());
        var scope = NewScope();
        var bare = new CampaignPromise("p_posts", "Twelve class posts", 12, "post", 0, "", "");
        var error = await Assert.ThrowsAsync<CampaignIncompleteException>(() =>
            service.OpenAsync(scope, "camp_incomplete", [bare], default)
        );
        Assert.Equal(
            [
                "promises[0].entitlementTotal",
                "promises[0].costTracking",
                "promises[0].contributionTracking",
            ],
            error.Missing
        );
        await Assert.ThrowsAsync<CampaignRefusedException>(() =>
            service.ReportAsync(scope, "camp_incomplete", default)
        ); // nothing was recorded
        var over = await Assert.ThrowsAsync<CampaignRefusedException>(() =>
            service.OpenAsync(scope, "camp_over", [Posts with { Quantity = 20 }], default)
        );
        Assert.Equal("PROMISE_EXCEEDS_ENTITLEMENT", over.Code);
    }

    [Fact]
    public async Task ConcurrentDeliveriesCannotPassTheEntitlementOnRealPostgres()
    {
        var service = new CampaignAccountabilityService(
            new PostgresCampaignEventStore(database.App)
        );
        var scope = NewScope();
        await service.OpenAsync(
            scope,
            "camp_concurrent",
            [Posts with { Quantity = 10, EntitlementTotal = 10 }],
            default
        );
        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 8)
                .Select(i =>
                    Task.Run(async () =>
                    {
                        try
                        {
                            return await service.RecordDeliveryAsync(
                                scope,
                                "camp_concurrent",
                                "p_posts",
                                3,
                                $"receipt_c_{i}",
                                default
                            );
                        }
                        catch (CampaignRefusedException error)
                            when (error.Code == "ENTITLEMENT_EXCEEDED")
                        {
                            return false;
                        }
                    })
                )
        );
        var report = await service.ReportAsync(scope, "camp_concurrent", default);
        Assert.Equal(3, results.Count(written => written));
        Assert.Equal(
            (9L, 1L),
            (report.Promises[0].Delivered, report.Promises[0].EntitlementRemaining)
        );
    }

    [Fact]
    public async Task TheCampaignRecordIsAppendOnlyOnRealPostgres()
    {
        var service = new CampaignAccountabilityService(
            new PostgresCampaignEventStore(database.App)
        );
        var scope = NewScope();
        await service.OpenAsync(scope, "camp_append_only", [Posts], default);
        await Assert.ThrowsAnyAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"UPDATE business.campaign_events SET event_type = 'COST' WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
        await Assert.ThrowsAnyAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.campaign_events WHERE relationship_id = '{scope.RelationshipId}'"
            )
        );
    }
}
