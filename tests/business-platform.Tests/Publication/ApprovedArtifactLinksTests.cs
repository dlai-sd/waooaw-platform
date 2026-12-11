// Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R024, WC215-R032 (the approved artifact link store the publish pipeline reads)
// Constitutional basis: C-001, C-023, C-059, C-063

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class ApprovalLinksDatabase : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc215-01-approval-links-and-offers.sql";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("approval_links")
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
        var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(Migration));
        await ExecuteAsync(sql);
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    public async Task ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }
}

public sealed class ApprovedArtifactLinksTests(ApprovalLinksDatabase database)
    : IClassFixture<ApprovalLinksDatabase>
{
    private static ApprovedArtifactLinkRow Row(
        Guid? tenant = null,
        Guid? item = null,
        int version = 1,
        Guid? artifact = null,
        string? digest = null
    ) =>
        new(
            tenant ?? Guid.NewGuid(),
            PublicationKit.Relationship,
            item ?? Guid.NewGuid(),
            version,
            artifact ?? Guid.NewGuid(),
            digest ?? new string('a', 64),
            "SOCIAL_POST",
            Guid.NewGuid(),
            Guid.NewGuid(),
            new DateTimeOffset(2026, 12, 11, 9, 0, 0, TimeSpan.Zero)
        );

    public static IEnumerable<object[]> Stores() =>
        [
            [false],
            [true],
        ];

    private IApprovedArtifactLinkStore Store(bool postgres) =>
        postgres
            ? new PostgresApprovedArtifactLinkStore(database.App)
            : new InMemoryApprovedArtifactLinkStore();

    [Theory]
    [MemberData(nameof(Stores))]
    public async Task ALinkIsRecordedOnceAndTheSameLinkAgainReturnsTheStoredOne(bool postgres)
    {
        var store = Store(postgres);
        var row = Row();

        var first = await store.RecordAsync(row, default);
        var again = await store.RecordAsync(
            row with
            {
                ApprovalEvidenceId = Guid.NewGuid(),
            },
            default
        );
        var found = await store.FindAsync(
            row.TenantId,
            row.RelationshipId,
            row.ItemId,
            row.ApprovedVersionNo,
            default
        );

        Assert.Equal(row.ArtifactId, first.ArtifactId);
        Assert.Equal(first.ApprovalEvidenceId, again.ApprovalEvidenceId);
        Assert.Equal(row.ArtifactDigest, found!.ArtifactDigest);
        Assert.Equal("SOCIAL_POST", found.ArtifactType);
    }

    [Theory]
    [MemberData(nameof(Stores))]
    public async Task AnotherArtifactOrDigestForTheSameVersionIsAConflict(bool postgres)
    {
        var store = Store(postgres);
        var row = Row();
        await store.RecordAsync(row, default);

        await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            store.RecordAsync(row with { ArtifactId = Guid.NewGuid() }, default)
        );
        await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            store.RecordAsync(row with { ArtifactDigest = new string('b', 64) }, default)
        );
    }

    [Theory]
    [MemberData(nameof(Stores))]
    public async Task ALinkIsFoundOnlyForItsOwnTenantRelationshipItemAndVersion(bool postgres)
    {
        var store = Store(postgres);
        var row = Row();
        await store.RecordAsync(row, default);

        Assert.Null(
            await store.FindAsync(Guid.NewGuid(), row.RelationshipId, row.ItemId, 1, default)
        );
        Assert.Null(await store.FindAsync(row.TenantId, Guid.NewGuid(), row.ItemId, 1, default));
        Assert.Null(
            await store.FindAsync(row.TenantId, row.RelationshipId, Guid.NewGuid(), 1, default)
        );
        Assert.Null(
            await store.FindAsync(row.TenantId, row.RelationshipId, row.ItemId, 2, default)
        );
    }

    [Theory]
    [MemberData(nameof(Stores))]
    public async Task ThePublishGuardPortReadsWhatAnOwnerActStoredAndNothingElse(bool postgres)
    {
        var store = Store(postgres);
        var row = Row();
        await store.RecordAsync(row, default);
        var port = new ApprovedArtifactLinks(store);

        var link = await port.FindAsync(row.TenantId, row.RelationshipId, row.ItemId, 1, default);
        var none = await port.FindAsync(
            row.TenantId,
            row.RelationshipId,
            Guid.NewGuid(),
            1,
            default
        );

        Assert.Equal(
            new ApprovedArtifactLink(row.ArtifactId, row.ArtifactDigest, "SOCIAL_POST"),
            link
        );
        Assert.Null(none);
    }

    [Fact]
    public async Task TheAppendOnlyTableRefusesAnUpdateAndAnUnscopedSessionSeesNoRows()
    {
        var row = Row();
        await new PostgresApprovedArtifactLinkStore(database.App).RecordAsync(row, default);

        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                "UPDATE business.approved_artifact_links SET artifact_type = 'OTHER_TYPE'"
            )
        );
        await using var connection = new NpgsqlConnection(database.App);
        await connection.OpenAsync();
        await using var count = new NpgsqlCommand(
            "SELECT count(*) FROM business.approved_artifact_links",
            connection
        );
        Assert.Equal(0L, await count.ExecuteScalarAsync());
    }
}
