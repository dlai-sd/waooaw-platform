// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.3, §6, §9 GI-R010, GI-R012, GI-R015, GI-R022 (WC216-R003, WC216-R022, WC216-R024, WC216-R027)
// Constitutional basis: C-023, C-049, C-059, C-063

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Policy;
using Xunit;
using static Waooaw.BusinessPlatform.Tests.Policy.Wc216P2Kit;

namespace Waooaw.BusinessPlatform.Tests.Policy;

/// <summary>One PostgreSQL with the real WC-216 migration, replayed once to prove it is idempotent, and the application role the services really use.</summary>
public sealed class Wc216PolicyDatabase : IAsyncLifetime
{
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc216-01-policy-verdicts-and-rule-sets.sql";

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("policy")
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
        await ExecuteAsync(sql);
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

public sealed class PolicyPostgresTests(Wc216PolicyDatabase database)
    : IClassFixture<Wc216PolicyDatabase>
{
    private static StoredPolicyVerdict Verdict(
        Guid tenant,
        Guid relationship,
        string digest,
        string verdict,
        string version = "v1",
        Guid? artifact = null,
        string rule = "r"
    ) =>
        new(
            Guid.NewGuid(),
            tenant,
            relationship,
            artifact ?? Guid.NewGuid(),
            digest,
            version,
            1,
            verdict,
            new PolicyVerdictBody(
                [
                    new PolicyFinding(
                        "claims.domain",
                        verdict == "ALLOW" ? "pass" : "fail",
                        rule,
                        null,
                        null
                    ),
                ],
                [new StoredCheckOutcome("claims.domain", verdict, false)]
            ).ToJson(),
            DateTimeOffset.UtcNow,
            null
        );

    private static long Count(object? value) => Convert.ToInt64(value);

    [Fact]
    public async Task NoVerdictIsReadAcrossTenantsOrRelationshipsAndTheSameDigestInTwoTenantsDoesNotCollide()
    {
        var store = new PostgresPolicyVerdictStore(database.App);
        var digest = DigestOf('1');
        var mine = Verdict(Tenant, Relationship, digest, "ALLOW");
        var theirs = Verdict(OtherTenant, OtherRelationship, digest, "BLOCK");
        await store.AppendAsync(mine, default);
        await store.AppendAsync(theirs, default);

        Assert.Equal(
            "ALLOW",
            (await store.LatestAsync(Tenant, Relationship, digest, default))?.Verdict
        );
        Assert.Equal(
            "BLOCK",
            (await store.LatestAsync(OtherTenant, OtherRelationship, digest, default))?.Verdict
        );
        Assert.Null(await store.LatestAsync(Tenant, OtherRelationship, digest, default));
        Assert.Null(await store.LatestAsync(OtherTenant, Relationship, digest, default));
        Assert.Empty(
            await store.ForArtifactAsync(OtherTenant, OtherRelationship, mine.ArtifactId, default)
        );
        Assert.Equal("ALLOW", store.Latest(Tenant, Relationship, digest)?.Verdict);
        Assert.Equal(
            1,
            Count(
                await database.AsAppAsync(
                    OtherTenant,
                    OtherRelationship,
                    $"SELECT count(*) FROM business.policy_verdicts WHERE artifact_digest = '{digest}'"
                )
            )
        );
        Assert.Equal(
            0,
            Count(
                await database.AsAppAsync(
                    Guid.Empty,
                    Guid.Empty,
                    "SELECT count(*) FROM business.policy_verdicts"
                )
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "INSERT INTO business.policy_verdicts (verdict_id, tenant_id, relationship_id, artifact_id, artifact_digest, rule_set_version, revision, verdict, checks_json) "
                    + $"VALUES (gen_random_uuid(), '{OtherTenant}', '{OtherRelationship}', gen_random_uuid(), '{DigestOf('2')}', 'v1', 1, 'ALLOW', '{{}}')"
            )
        );
    }

    [Fact]
    public async Task AVerdictIsAppendOnlyAndAChangedOutcomeIsANewRevisionThatNamesWhatItSupersedes()
    {
        var store = new PostgresPolicyVerdictStore(database.App);
        var digest = DigestOf('3');
        var artifact = Guid.NewGuid();
        var first = await store.AppendAsync(
            Verdict(Tenant, Relationship, digest, "ALLOW", artifact: artifact),
            default
        );
        var same = await store.AppendAsync(
            Verdict(Tenant, Relationship, digest, "ALLOW", artifact: artifact),
            default
        );
        var changed = await store.AppendAsync(
            Verdict(Tenant, Relationship, digest, "BLOCK", artifact: artifact),
            default
        );
        var newVersion = await store.AppendAsync(
            Verdict(Tenant, Relationship, digest, "BLOCK", "v2", artifact),
            default
        );

        Assert.Equal(first.VerdictId, same.VerdictId);
        Assert.Equal(2, changed.Revision);
        Assert.Equal(first.VerdictId, changed.SupersedesVerdictId);
        Assert.Equal(1, newVersion.Revision);
        Assert.Equal(changed.VerdictId, newVersion.SupersedesVerdictId);
        Assert.Equal(
            "v2",
            (await store.LatestAsync(Tenant, Relationship, digest, default))?.RuleSetVersion
        );
        Assert.Equal(
            3,
            (await store.ForArtifactAsync(Tenant, Relationship, artifact, default)).Count
        );

        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "UPDATE business.policy_verdicts SET verdict = 'ALLOW'"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(Tenant, Relationship, "DELETE FROM business.policy_verdicts")
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"UPDATE business.policy_verdicts SET verdict = 'ALLOW' WHERE artifact_digest = '{digest}'"
            )
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.policy_verdicts WHERE artifact_digest = '{digest}'"
            )
        );
    }

    [Fact]
    public async Task ARuleSetIsReadByACustomerSessionOnlyOncePublishedAndNeverWrittenByOne()
    {
        var store = new PostgresRuleSetStore(database.App);
        var draft = Published("pg1") with
        {
            Status = RuleSetStatuses.Draft,
            PublishedAt = null,
            Name = "platform.pg",
        };

        Assert.True(await store.AddDraftAsync(draft, default));
        Assert.False(await store.AddDraftAsync(draft with { RuleSetId = Guid.NewGuid() }, default));
        Assert.Null(await store.LatestPublishedAsync(Tenant, Relationship, "platform.pg", default));
        Assert.Null(
            await store.FindVersionAsync(Tenant, Relationship, "platform.pg", "pg1", default)
        );
        Assert.Equal(
            RuleSetStatuses.Draft,
            (await store.FindAsync(draft.RuleSetId, default))?.Status
        );
        Assert.Equal(
            0,
            Count(
                await database.AsAppAsync(
                    Tenant,
                    Relationship,
                    "SELECT count(*) FROM business.policy_rule_sets WHERE name = 'platform.pg'"
                )
            )
        );

        var published = await store.PublishAsync(draft.RuleSetId, Now, default);
        Assert.Equal(RuleSetStatuses.Published, published?.Status);
        Assert.Null(await store.PublishAsync(draft.RuleSetId, Now, default));
        foreach (
            var (tenant, relationship) in new[]
            {
                (Tenant, Relationship),
                (OtherTenant, OtherRelationship),
            }
        )
        {
            var read = await store.LatestPublishedAsync(
                tenant,
                relationship,
                "platform.pg",
                default
            );
            Assert.Equal("pg1", read?.Version);
            Assert.Equal("NOT_REVIEWED", read?.CounselStatus);
        }

        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                Tenant,
                Relationship,
                "INSERT INTO business.policy_rule_sets (rule_set_id, name, version, status, counsel_status, body_json, owner, text_digest) "
                    + $"VALUES (gen_random_uuid(), 'platform.pg', 'pg9', 'DRAFT', 'NOT_REVIEWED', '{{}}', 'o', '{DigestOf('4')}')"
            )
        );
        await database.AsAppAsync(
            Tenant,
            Relationship,
            "UPDATE business.policy_rule_sets SET status = 'RETIRED' WHERE name = 'platform.pg'"
        );
        Assert.Equal(
            RuleSetStatuses.Published,
            (await store.FindAsync(draft.RuleSetId, default))?.Status
        );

        var retired = await store.RetireAsync(draft.RuleSetId, default);
        Assert.Equal(RuleSetStatuses.Retired, retired?.Status);
        Assert.Null(await store.RetireAsync(draft.RuleSetId, default));
        Assert.Null(await store.LatestPublishedAsync(Tenant, Relationship, "platform.pg", default));
        Assert.Equal(
            "pg1",
            (
                await store.FindVersionAsync(Tenant, Relationship, "platform.pg", "pg1", default)
            )?.Version
        );
    }

    [Fact]
    public async Task APublishedRuleSetIsNeverEditedOrDeletedAndTheDatabaseRefusesARuleSetWithoutACounselStatus()
    {
        var store = new PostgresRuleSetStore(database.App);
        var draft = Published("pg2") with
        {
            Status = RuleSetStatuses.Draft,
            PublishedAt = null,
            Name = "platform.pg2",
        };
        await store.AddDraftAsync(draft, default);
        await store.PublishAsync(draft.RuleSetId, Now, default);
        var id = draft.RuleSetId;

        foreach (
            var sql in new[]
            {
                $"UPDATE business.policy_rule_sets SET body_json = '{{\"edited\":true}}' WHERE rule_set_id = '{id}'",
                $"UPDATE business.policy_rule_sets SET counsel_status = 'REVIEWED' WHERE rule_set_id = '{id}'",
                $"UPDATE business.policy_rule_sets SET status = 'DRAFT' WHERE rule_set_id = '{id}'",
                $"UPDATE business.policy_rule_sets SET published_at = now() WHERE rule_set_id = '{id}'",
                $"DELETE FROM business.policy_rule_sets WHERE rule_set_id = '{id}'",
            }
        )
            await Assert.ThrowsAsync<PostgresException>(() => database.ExecuteAsync(sql));

        const string insert =
            "INSERT INTO business.policy_rule_sets (rule_set_id, name, version, status, counsel_status, body_json, owner, text_digest) "
            + "VALUES (gen_random_uuid(), 'platform.pg2', '{0}', 'DRAFT', {1}, '{{}}', 'o', repeat('c', 64))";
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(string.Format(insert, "nc1", "NULL"))
        );
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(string.Format(insert, "nc2", "'MAYBE'"))
        );
        Assert.Equal(RuleSetStatuses.Published, (await store.FindAsync(id, default))?.Status);
    }
}
