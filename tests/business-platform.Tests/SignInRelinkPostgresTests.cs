// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R001
// constitutional_basis: C-005, C-023, C-026, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Logging.Abstractions;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Operations;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// Applies the real directory and re-link migrations over actor-scoped identity tables with forced row security, then
/// proves the re-link moves a customer's account to a new Keycloak subject in one step, through the existing actor
/// policy, and refuses every case that is not unambiguous.
/// </summary>
public sealed class SignInRelinkPostgresTests : IAsyncLifetime
{
    private const string Directory =
        "infrastructure/postgres/init/99zzzzzzzz-wc172-03-operator-customer-directory.sql";
    private const string Migration =
        "infrastructure/postgres/init/99zzzzzzzz-wc190-01-operator-sign-in-relink.sql";
    private const string Restore =
        "infrastructure/postgres/init/99zzzzzzzz-wc192-01-sign-in-restore.sql";
    private const string Issuer = "https://auth.demo.waooaw.com/realms/waooaw";
    private const string Digest =
        "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
    private static readonly Guid Registration = Guid.Parse("11111111-1111-1111-1111-111111111111");
    private static readonly Guid Account = Guid.Parse("22222222-2222-2222-2222-222222222222");
    private static readonly Guid LoginMethod = Guid.Parse("33333333-3333-3333-3333-333333333333");

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("relink")
        .WithUsername("test_owner")
        .WithPassword("synthetic-owner-password")
        .Build();

    private string RuntimeConnectionString =>
        new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "bp_runtime",
            Password = "synthetic-runtime-password",
        }.ConnectionString;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsAdminAsync(
            """
            CREATE ROLE business_app NOLOGIN;
            CREATE ROLE bp_runtime LOGIN PASSWORD 'synthetic-runtime-password' IN ROLE business_app;
            CREATE ROLE identity_resolver_owner NOLOGIN;
            CREATE ROLE web_session_owner NOLOGIN;
            CREATE SCHEMA identity;
            GRANT USAGE ON SCHEMA identity TO business_app, identity_resolver_owner;
            CREATE TABLE identity.registrations (
                registration_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                actor_issuer varchar(256),
                actor_subject varchar(256) NOT NULL,
                state varchar(64) NOT NULL,
                account_id uuid,
                display_name varchar(120),
                masked_email varchar(254),
                masked_mobile varchar(32),
                email_hmac_domain varchar(16), email_hmac_version varchar(32), email_hmac_key varchar(128),
                mobile_hmac_domain varchar(16), mobile_hmac_version varchar(32), mobile_hmac_key varchar(128),
                created_at timestamptz NOT NULL DEFAULT now(),
                updated_at timestamptz NOT NULL DEFAULT now(),
                completed_at timestamptz
            );
            CREATE TABLE identity.actor_bindings (
                actor_binding_id uuid PRIMARY KEY,
                actor_issuer varchar(256) COLLATE "C" NOT NULL,
                actor_subject varchar(256) COLLATE "C" NOT NULL,
                login_method_id uuid NOT NULL,
                account_id uuid NOT NULL,
                status varchar(16) NOT NULL CHECK (status IN ('ACTIVE', 'RETIRED')),
                proof_source varchar(32) NOT NULL CHECK (proof_source = 'KEYCLOAK_FEDERATED_IDENTITY'),
                verified_at timestamptz NOT NULL,
                auth_time timestamptz NOT NULL,
                trust_config_digest varchar(64) NOT NULL CHECK (trust_config_digest ~ '^[0-9a-f]{64}$'),
                correlation_id uuid NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now(),
                CONSTRAINT actor_bindings_actor_unique UNIQUE (actor_issuer, actor_subject)
            );
            CREATE UNIQUE INDEX actor_bindings_active_login_unique ON identity.actor_bindings(login_method_id) WHERE status = 'ACTIVE';
            CREATE TABLE identity.login_methods (
                login_method_id uuid PRIMARY KEY,
                provider_issuer varchar(256) COLLATE "C" NOT NULL,
                broker_alias varchar(40) COLLATE "C" NOT NULL,
                provider_subject varchar(256) COLLATE "C" NOT NULL,
                account_id uuid NOT NULL,
                status varchar(16) NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now()
            );
            ALTER TABLE identity.login_methods ENABLE ROW LEVEL SECURITY;
            ALTER TABLE identity.login_methods FORCE ROW LEVEL SECURITY;
            GRANT SELECT, INSERT ON identity.login_methods TO business_app;
            CREATE POLICY actor_scope ON identity.login_methods TO business_app
                USING (EXISTS (SELECT 1 FROM identity.actor_bindings AS actor
                    WHERE actor.account_id = login_methods.account_id AND actor.login_method_id = login_methods.login_method_id));
            ALTER TABLE identity.registrations ENABLE ROW LEVEL SECURITY;
            ALTER TABLE identity.registrations FORCE ROW LEVEL SECURITY;
            ALTER TABLE identity.actor_bindings ENABLE ROW LEVEL SECURITY;
            ALTER TABLE identity.actor_bindings FORCE ROW LEVEL SECURITY;
            GRANT SELECT, INSERT ON identity.actor_bindings TO business_app;
            GRANT SELECT (actor_issuer, actor_subject, account_id, login_method_id, status)
                ON identity.actor_bindings TO identity_resolver_owner;
            GRANT UPDATE (status) ON identity.actor_bindings TO identity_resolver_owner;
            CREATE POLICY actor_scope ON identity.actor_bindings TO business_app, identity_resolver_owner
                USING (actor_issuer = NULLIF(current_setting('app.identity_issuer', true), '') COLLATE "C"
                   AND actor_subject = NULLIF(current_setting('app.identity_subject', true), '') COLLATE "C")
                WITH CHECK (actor_issuer = NULLIF(current_setting('app.identity_issuer', true), '') COLLATE "C"
                   AND actor_subject = NULLIF(current_setting('app.identity_subject', true), '') COLLATE "C");
            -- As in 99zzzzzzzz-wc188-02-runtime-identity-by-account.sql, which the restore relies on.
            CREATE POLICY runtime_account_read ON identity.actor_bindings FOR SELECT TO identity_resolver_owner
                USING (status = 'ACTIVE'
                   AND actor_issuer = NULLIF(pg_catalog.current_setting('app.identity_issuer', true), '') COLLATE "C"
                   AND NULLIF(pg_catalog.current_setting('app.identity_subject', true), '') IS NULL
                   AND account_id::text = NULLIF(pg_catalog.current_setting('app.identity_account', true), ''));
            """
        );
        foreach (var path in new[] { Directory, Migration, Restore })
        {
            var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(path));
            // Applying a file twice must leave the same schema.
            await ExecuteAsAdminAsync(sql);
            await ExecuteAsAdminAsync(sql);
        }
        await SeedAsync();
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    private async Task SeedAsync() =>
        await ExecuteAsAdminAsync(
            $"""
            INSERT INTO identity.registrations (registration_id, actor_issuer, actor_subject, state, account_id, display_name)
            VALUES ('{Registration}', '{Issuer}', 'old-sub', 'Completed', '{Account}', 'Asha Rao'),
                   (gen_random_uuid(), '{Issuer}', 'visitor-sub', 'Started', NULL, NULL);
            INSERT INTO identity.login_methods (login_method_id, provider_issuer, broker_alias, provider_subject, account_id, status)
            VALUES ('{LoginMethod}', 'https://accounts.google.com', 'google', 'google-sub-1', '{Account}', 'ACTIVE');
            INSERT INTO identity.actor_bindings (actor_binding_id, actor_issuer, actor_subject, login_method_id, account_id,
                status, proof_source, verified_at, auth_time, trust_config_digest, correlation_id)
            VALUES (gen_random_uuid(), '{Issuer}', 'old-sub', '{LoginMethod}', '{Account}', 'ACTIVE',
                'KEYCLOAK_FEDERATED_IDENTITY', now(), now(), '{Digest}', gen_random_uuid()),
                   (gen_random_uuid(), '{Issuer}', 'other-sub', gen_random_uuid(), gen_random_uuid(), 'ACTIVE',
                'KEYCLOAK_FEDERATED_IDENTITY', now(), now(), '{Digest}', gen_random_uuid());
            """
        );

    private async Task ExecuteAsAdminAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    private async Task<T?> ScalarAsync<T>(string connectionString, string sql)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        var value = await command.ExecuteScalarAsync();
        return value is null or DBNull ? default : (T)value;
    }

    private Task<string?> RelinkAsync(
        string oldSubject,
        string newSubject,
        string digest = Digest
    ) =>
        ScalarAsync<string>(
            RuntimeConnectionString,
            $"SELECT identity.operator_relink_sign_in('{Issuer}', '{oldSubject}', '{newSubject}', '{digest}', gen_random_uuid())"
        );

    private Task<string?> StatusOfAsync(string subject) =>
        ScalarAsync<string>(
            _postgres.GetConnectionString(),
            $"SELECT status FROM identity.actor_bindings WHERE actor_subject = '{subject}'"
        );

    [Fact]
    public async Task TheRegistrationNamesTheActorThatOwnsIt()
    {
        var row = await ScalarAsync<string>(
            RuntimeConnectionString,
            $"SELECT actor_subject || '/' || state FROM identity.operator_relink_subject('{Registration}')"
        );

        Assert.Equal("old-sub/Completed", row);
    }

    [Fact]
    public async Task ARegistrationWithoutAnAccountIsNotEligible()
    {
        var visitor = await ScalarAsync<long>(
            RuntimeConnectionString,
            "SELECT count(*) FROM identity.operator_relink_subject(gen_random_uuid())"
        );

        Assert.Equal(0, visitor);
    }

    [Fact]
    public async Task TheApplicationCannotChangeABindingDirectly()
    {
        await using var connection = new NpgsqlConnection(RuntimeConnectionString);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            "UPDATE identity.actor_bindings SET status = 'RETIRED'",
            connection
        );

        await Assert.ThrowsAsync<PostgresException>(() => command.ExecuteNonQueryAsync());
    }

    [Fact]
    public async Task RelinkingRetiresTheOldBindingAndBindsTheSameAccountToTheNewSubject()
    {
        Assert.Equal("RELINKED", await RelinkAsync("old-sub", "new-sub"));

        Assert.Equal("RETIRED", await StatusOfAsync("old-sub"));
        Assert.Equal("ACTIVE", await StatusOfAsync("new-sub"));
        var moved = await ScalarAsync<bool>(
            _postgres.GetConnectionString(),
            $"SELECT login_method_id = '{LoginMethod}' AND account_id = '{Account}' FROM identity.actor_bindings WHERE actor_subject = 'new-sub'"
        );
        Assert.True(moved);
        // The actor settings of the caller are put back, so nothing leaks into the rest of the transaction.
        Assert.Equal(
            "",
            await ScalarAsync<string>(
                RuntimeConnectionString,
                "SELECT coalesce(current_setting('app.identity_subject', true), '')"
            )
        );
        // A second call finds the new sign-in already bound and changes nothing.
        Assert.Equal("NEW_SIGN_IN_ALREADY_BOUND", await RelinkAsync("old-sub", "new-sub"));
    }

    [Fact]
    public async Task ASignInThatBelongsToAnotherAccountIsNeverTakenOver()
    {
        Assert.Equal("NEW_SIGN_IN_ALREADY_BOUND", await RelinkAsync("old-sub", "other-sub"));
        Assert.Equal("ACTIVE", await StatusOfAsync("old-sub"));
        Assert.Equal("ACTIVE", await StatusOfAsync("other-sub"));
    }

    [Fact]
    public async Task TheOriginalSignInIsTurnedBackOnAndTheReplacementIsRetired()
    {
        Assert.Equal("RELINKED", await RelinkAsync("old-sub", "new-sub"));

        Assert.Equal("RESTORED", await RelinkAsync("old-sub", "old-sub"));

        Assert.Equal("ACTIVE", await StatusOfAsync("old-sub"));
        Assert.Equal("RETIRED", await StatusOfAsync("new-sub"));
        Assert.Equal("ACTIVE", await StatusOfAsync("other-sub"));
        Assert.Equal("ALREADY_CURRENT", await RelinkAsync("old-sub", "old-sub"));
        Assert.Equal(
            "",
            await ScalarAsync<string>(
                RuntimeConnectionString,
                "SELECT coalesce(current_setting('app.identity_account', true), '')"
            )
        );
    }

    [Fact]
    public async Task TheRestoreWorksWhenNoReplacementBindingExistsAndNeverTouchesAnotherAccount()
    {
        await ExecuteAsAdminAsync(
            $"UPDATE identity.actor_bindings SET status = 'RETIRED' WHERE actor_subject = 'old-sub'"
        );

        Assert.Equal("RESTORED", await RelinkAsync("old-sub", "old-sub"));

        Assert.Equal("ACTIVE", await StatusOfAsync("old-sub"));
        Assert.Equal("ACTIVE", await StatusOfAsync("other-sub"));
        // The application role still sees no binding without naming an actor.
        await using var connection = new NpgsqlConnection(RuntimeConnectionString);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            "SELECT count(*) FROM identity.actor_bindings",
            connection
        );
        Assert.Equal(0L, await command.ExecuteScalarAsync());
    }

    [Fact]
    public async Task NothingChangesWhenThereIsNothingToMoveOrTheRequestIsInvalid()
    {
        Assert.Equal("ALREADY_CURRENT", await RelinkAsync("old-sub", "old-sub"));
        Assert.Equal("NO_ACTIVE_BINDING", await RelinkAsync("unknown-sub", "brand-new-sub"));
        await Assert.ThrowsAsync<PostgresException>(() =>
            RelinkAsync("old-sub", "x-sub", "not-a-digest")
        );
        Assert.Equal("ACTIVE", await StatusOfAsync("old-sub"));
        Assert.Null(await StatusOfAsync("x-sub"));
    }

    private sealed class FakeKeycloak(params BrokerUserMatch[] users) : IBrokerUserLookup
    {
        public string? Alias { get; private set; }
        public string? ProviderSubject { get; private set; }
        public bool Fails { get; init; }

        public Task<BrokerUserLookup> FindUsersByProviderSubjectAsync(
            string brokerAlias,
            string providerSubject,
            CancellationToken ct
        )
        {
            (Alias, ProviderSubject) = (brokerAlias, providerSubject);
            if (Fails)
                throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
            return Task.FromResult(new BrokerUserLookup(users, Issuer, Digest));
        }
    }

    private static BrokerUserMatch User(string id, bool enabled = true, bool verified = true) =>
        new(id, enabled, verified, false);

    private SignInRelinkService Service(IBrokerUserLookup keycloak)
    {
        var options = new DbContextOptionsBuilder<IdentityDbContext>()
            .UseNpgsql(RuntimeConnectionString)
            .Options;
        return new SignInRelinkService(
            new PooledDbContextFactory<IdentityDbContext>(options),
            keycloak,
            NullLogger<SignInRelinkService>.Instance
        );
    }

    [Fact]
    public async Task TheServiceAsksKeycloakForTheStoredGoogleSubjectAndMovesTheAccountToTheOneUserItFinds()
    {
        var keycloak = new FakeKeycloak(User("new-sub"));

        var outcome = await Service(keycloak).RelinkAsync(Registration, CancellationToken.None);

        Assert.Equal(SignInRelinkOutcome.Relinked, outcome);
        Assert.Equal(("google", "google-sub-1"), (keycloak.Alias, keycloak.ProviderSubject));
        Assert.Equal("RETIRED", await StatusOfAsync("old-sub"));
        Assert.Equal("ACTIVE", await StatusOfAsync("new-sub"));
    }

    [Fact]
    public async Task TheServiceChangesNothingWhenKeycloakDoesNotGiveOneUsableUser()
    {
        var service = (IBrokerUserLookup keycloak) =>
            Service(keycloak).RelinkAsync(Registration, CancellationToken.None);

        Assert.Equal(SignInRelinkOutcome.NoNewSignIn, await service(new FakeKeycloak()));
        Assert.Equal(
            SignInRelinkOutcome.NoNewSignIn,
            await service(new FakeKeycloak(User("a", enabled: false), User("b", verified: false)))
        );
        Assert.Equal(
            SignInRelinkOutcome.Ambiguous,
            await service(new FakeKeycloak(User("a"), User("b")))
        );
        Assert.Equal(
            SignInRelinkOutcome.AlreadyCurrent,
            await service(new FakeKeycloak(User("old-sub")))
        );
        Assert.Equal(
            SignInRelinkOutcome.Unavailable,
            await service(new FakeKeycloak { Fails = true })
        );
        Assert.Equal(
            SignInRelinkOutcome.NewSignInAlreadyBound,
            await service(new FakeKeycloak(User("other-sub")))
        );
        Assert.Equal("ACTIVE", await StatusOfAsync("old-sub"));
    }

    [Fact]
    public async Task TheServiceTurnsTheOriginalSignInBackOnWhenKeycloakHoldsTheOriginalIdAgain()
    {
        Assert.Equal(
            SignInRelinkOutcome.Relinked,
            await Service(new FakeKeycloak(User("new-sub")))
                .RelinkAsync(Registration, CancellationToken.None)
        );
        // The registration still names the original id; a re-link to a different id is no longer possible from a retired binding.
        Assert.Equal(
            SignInRelinkOutcome.NotEligible,
            await Service(new FakeKeycloak(User("third-sub")))
                .RelinkAsync(Registration, CancellationToken.None)
        );

        var restored = await Service(new FakeKeycloak(User("old-sub")))
            .RelinkAsync(Registration, CancellationToken.None);

        Assert.Equal(SignInRelinkOutcome.Restored, restored);
        Assert.Equal("ACTIVE", await StatusOfAsync("old-sub"));
        Assert.Equal("RETIRED", await StatusOfAsync("new-sub"));
        Assert.Equal(
            SignInRelinkOutcome.AlreadyCurrent,
            await Service(new FakeKeycloak(User("old-sub")))
                .RelinkAsync(Registration, CancellationToken.None)
        );
    }

    [Fact]
    public async Task TheServiceRefusesARegistrationThatNeverBecameAnAccount()
    {
        var visitor = await ScalarAsync<Guid>(
            _postgres.GetConnectionString(),
            "SELECT registration_id FROM identity.registrations WHERE actor_subject = 'visitor-sub'"
        );

        var outcome = await Service(new FakeKeycloak(User("new-sub")))
            .RelinkAsync(visitor, CancellationToken.None);

        Assert.Equal(SignInRelinkOutcome.NotEligible, outcome);
    }
}
