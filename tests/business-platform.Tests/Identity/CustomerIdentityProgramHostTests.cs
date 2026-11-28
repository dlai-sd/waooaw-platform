using System.Data.Common;
using System.IdentityModel.Tokens.Jwt;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Tokens;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;
using Waooaw.BusinessPlatform.Tests.AcceptanceSynthetic;
using Xunit;
using GoogleWorkspaceProofAdapter = Waooaw.BusinessPlatform.Services.VerifiedIdentityProofAdapter;

namespace Waooaw.BusinessPlatform.Tests.Identity;

public sealed class CustomerIdentityProgramHostTests : IAsyncLifetime
{
    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("synthetic_program_journey")
        .WithUsername("test_owner")
        .WithPassword("synthetic-owner-password")
        .Build();
    private readonly RSA _signer = RSA.Create(2048);
    private readonly GoogleWorkspaceProofAdapterTests.SyntheticKeycloakHandler _broker = new();
    private readonly CapturingVerificationDispatcher _verificationDispatcher = new();
    private readonly IdentityBrokerReadOptions _configuration =
        GoogleWorkspaceProofAdapterTests.Configuration();
    private WebApplicationFactory<Program>? _baseFactory;
    private WebApplicationFactory<Program>? _factory;
    private HttpClient _client = null!;
    private SyntheticOidcHandler _oidc = null!;

    private string AppConnection =>
        new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "synthetic-app-password",
            MaxPoolSize = 1,
        }.ConnectionString;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await OwnerAsync(
            """
            CREATE ROLE business_app LOGIN PASSWORD 'synthetic-app-password' NOSUPERUSER NOBYPASSRLS;
            CREATE ROLE constitutional_app LOGIN PASSWORD 'synthetic-app-password' NOSUPERUSER NOBYPASSRLS;
            CREATE ROLE runtime_app LOGIN PASSWORD 'synthetic-app-password' NOSUPERUSER NOBYPASSRLS;
            CREATE ROLE wbe_app LOGIN PASSWORD 'synthetic-app-password' NOSUPERUSER NOBYPASSRLS;
            CREATE SCHEMA business AUTHORIZATION business_app;
            """
        );
        var canonical = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve("infrastructure/postgres/init/03-enums-and-tables.sql")
        );
        foreach (var table in new[] { "organisations", "business_domain_taxonomy" })
        {
            var start = canonical.IndexOf(
                $"CREATE TABLE IF NOT EXISTS business.{table} (",
                StringComparison.Ordinal
            );
            var end = canonical.IndexOf(");", start, StringComparison.Ordinal) + 2;
            await OwnerAsync(canonical[start..end]);
        }
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve("infrastructure/postgres/init/20-identity-boundary.sql")
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/73-wc134-required-verified-whatsapp-registration.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/38-identity-security-events.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve("infrastructure/postgres/init/39-identity-sessions.sql")
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/40-identity-account-link-evidence.sql"
                )
            )
        );
        var linkMigration = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/75-wc134-whatsapp-account-link-confirmation.sql"
            )
        );
        await OwnerAsync(linkMigration);
        await OwnerAsync(linkMigration);
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/77-wc134-confirmed-whatsapp-subject.sql"
                )
            )
        );
        await OwnerAsync(
            """
            GRANT ALL ON ALL TABLES IN SCHEMA business, identity TO business_app;
            GRANT SELECT ON ALL TABLES IN SCHEMA business TO constitutional_app, runtime_app, wbe_app;
            CREATE POLICY tenant_isolation ON business.organisations USING (tenant_id = current_setting('app.tenant_id', true)::uuid);
            """
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/29-customer-workspace-provisioning.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/47-identity-verification-permissions.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/74-wc134-whatsapp-registration-recognition.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/57-wc123-identity-lifecycle.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/56-wc123-current-membership.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/19-ae01-employment-relationship.sql"
                )
            )
        );
        await OwnerAsync(
            "ALTER TABLE business.employment_relationships ADD COLUMN acquisition_mode VARCHAR(8);"
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve("infrastructure/postgres/init/25-agent-admission.sql")
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/31-agent-instance-binding.sql"
                )
            )
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/51-wc112-acquisition-contract-transfer.sql"
                )
            )
        );
        var contextConfiguration = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/20b-ae01-context-configuration.sql"
            )
        );
        var goalsStart = contextConfiguration.IndexOf(
            "CREATE TABLE IF NOT EXISTS business.relationship_goals (",
            StringComparison.Ordinal
        );
        var goalsEnd = contextConfiguration.IndexOf(");", goalsStart, StringComparison.Ordinal) + 2;
        await OwnerAsync(contextConfiguration[goalsStart..goalsEnd]);
        var skillsStart = contextConfiguration.IndexOf(
            "CREATE TABLE IF NOT EXISTS business.relationship_skill_configuration (",
            StringComparison.Ordinal
        );
        var skillsEnd =
            contextConfiguration.IndexOf(");", skillsStart, StringComparison.Ordinal) + 2;
        await OwnerAsync(contextConfiguration[skillsStart..skillsEnd]);
        var trialsStart = contextConfiguration.IndexOf(
            "CREATE TABLE IF NOT EXISTS business.relationship_trial_bindings (",
            StringComparison.Ordinal
        );
        var trialsEnd =
            contextConfiguration.IndexOf(");", trialsStart, StringComparison.Ordinal) + 2;
        await OwnerAsync(contextConfiguration[trialsStart..trialsEnd]);
        await OwnerAsync(
            """
            ALTER TABLE business.relationship_goals ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.relationship_goals FORCE ROW LEVEL SECURITY;
            CREATE POLICY relationship_goals_tenant_isolation ON business.relationship_goals
                USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
                WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
            GRANT SELECT, INSERT, UPDATE ON business.relationship_goals TO business_app;
            ALTER TABLE business.relationship_skill_configuration ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.relationship_skill_configuration FORCE ROW LEVEL SECURITY;
            CREATE POLICY relationship_skill_configuration_tenant_isolation ON business.relationship_skill_configuration
                USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
                WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
            GRANT SELECT, INSERT, UPDATE ON business.relationship_skill_configuration TO business_app;
            ALTER TABLE business.relationship_trial_bindings ENABLE ROW LEVEL SECURITY;
            ALTER TABLE business.relationship_trial_bindings FORCE ROW LEVEL SECURITY;
            CREATE POLICY relationship_trial_bindings_tenant_isolation ON business.relationship_trial_bindings
                USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
                WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
            GRANT SELECT, INSERT, UPDATE ON business.relationship_trial_bindings TO business_app;
            """
        );
    }

    public async Task DisposeAsync()
    {
        _client?.Dispose();
        if (_factory is not null)
            await _factory.DisposeAsync();
        if (_baseFactory is not null)
            await _baseFactory.DisposeAsync();
        _signer.Dispose();
        await _postgres.DisposeAsync();
    }

    private void StartHost(
        bool brokerEnabled = true,
        bool googleEnabled = true,
        bool previewClaimsEnabled = false,
        TestIdentityConstitutionalGateway? identityGateway = null,
        ISyntheticAcceptanceRegistry? syntheticRegistry = null
    )
    {
        _oidc = new SyntheticOidcHandler(_configuration.ActorIssuer, _signer);
        var settings = new Dictionary<string, string?>
        {
            ["ConnectionStrings:Identity"] = AppConnection,
            ["ConnectionStrings:DefaultConnection"] = AppConnection,
            ["Temporal:Host"] = "",
            ["WAOOAW_WORKLOAD_CREDENTIALS"] = "",
            ["Keycloak:Authority"] = _configuration.ActorIssuer,
            ["Keycloak:RequireHttpsMetadata"] = "true",
            ["IdentityEnvironment:Keycloak:Issuer"] = _configuration.ActorIssuer,
            ["IdentityEnvironment:Keycloak:JwksUri"] =
                _configuration.ActorIssuer + "/protocol/openid-connect/certs",
            ["Identity:Hmac:Key"] = "synthetic-program-test-hmac-key-at-least-32-characters",
            ["ChannelContinuity:EnvelopeHmacKey"] = Convert.ToBase64String(new byte[32]),
            ["Conversation:CursorHmacKey"] =
                "synthetic-program-test-cursor-key-at-least-32-characters",
        };
        if (syntheticRegistry is not null)
            settings["AcceptanceSyntheticTenants:Enabled"] = "true";
        if (brokerEnabled)
        {
            settings["IdentityBrokerRead:Enabled"] = "true";
            settings["IdentityBrokerRead:ActorIssuer"] = _configuration.ActorIssuer;
            settings["IdentityBrokerRead:PrivateOrigin"] = _configuration.PrivateOrigin;
            settings["IdentityBrokerRead:AllowedPrivateHosts:0"] =
                _configuration.AllowedPrivateHosts[0];
            settings["IdentityBrokerRead:ClientId"] = _configuration.ClientId;
            settings["IdentityBrokerRead:ClientSecret"] = _configuration.ClientSecret;
            settings["IdentityBrokerRead:AllowedAuthorizedParties:0"] = "waooaw-web";
            settings["IdentityBrokerRead:Providers:google:ProviderNamespace"] = _configuration
                .Providers["google"]
                .ProviderNamespace;
            settings["IdentityBrokerRead:Providers:google:TrustConfigDigest"] = _configuration
                .Providers["google"]
                .TrustConfigDigest;
        }
        if (googleEnabled)
        {
            settings["IdentityEnvironment:Providers:0:Enabled"] = "true";
            settings["IdentityEnvironment:Providers:0:UnavailableReason"] = "";
            settings["IdentityEnvironment:Providers:0:SecretReference"] = "kv://synthetic/google";
            settings["IdentityEnvironment:Providers:0:ReadinessEvidenceReference"] =
                "SYNTHETIC-PROGRAM-HOST-ONLY";
        }
        if (previewClaimsEnabled)
        {
            settings["IdentityProviderPreview:ClaimsProofEnabled"] = "true";
            settings["IdentityProviderPreview:EnabledProviders:0"] = "GOOGLE";
        }
        _baseFactory = new WebApplicationFactory<Program>();
        _factory = _baseFactory.WithWebHostBuilder(builder =>
        {
            builder.UseEnvironment("Production");
            foreach (var setting in settings)
                builder.UseSetting(setting.Key, setting.Value);
            builder.ConfigureTestServices(services =>
            {
                services.Configure<JwtBearerOptions>(
                    JwtBearerDefaults.AuthenticationScheme,
                    options => options.Backchannel = new HttpClient(_oidc)
                );
                services
                    .AddHttpClient<GoogleWorkspaceProofAdapter>()
                    .ConfigurePrimaryHttpMessageHandler(() => _broker);
                services.RemoveAll<IIdentityVerificationDispatcher>();
                services.AddSingleton<IIdentityVerificationDispatcher>(_verificationDispatcher);
                if (syntheticRegistry is not null)
                {
                    services.RemoveAll<ISyntheticAcceptanceRegistry>();
                    services.AddSingleton(syntheticRegistry);
                }
                if (identityGateway is not null)
                {
                    services.RemoveAll<IIdentityConstitutionalGateway>();
                    services.AddSingleton<IIdentityConstitutionalGateway>(identityGateway);
                }
            });
        });
        _client = _factory.CreateClient(
            new WebApplicationFactoryClientOptions { AllowAutoRedirect = false }
        );
    }

    [Fact]
    public async Task Program_TenantlessGoogleSignup_ProfileCompleteSession_UsesRealRegistrationsAndJwtBearer()
    {
        StartHost();
        Assert.Equal(HttpStatusCode.OK, (await _client.GetAsync("/health/ready")).StatusCode);
        var schemes = await _factory!
            .Services.GetRequiredService<IAuthenticationSchemeProvider>()
            .GetAllSchemesAsync();
        Assert.Equal(typeof(JwtBearerHandler), Assert.Single(schemes).HandlerType);
        var options = _factory
            .Services.GetRequiredService<IOptionsMonitor<JwtBearerOptions>>()
            .Get(JwtBearerDefaults.AuthenticationScheme);
        Assert.True(options.TokenValidationParameters.ValidateIssuer);
        Assert.True(options.TokenValidationParameters.ValidateAudience);
        Assert.True(options.TokenValidationParameters.ValidateIssuerSigningKey);
        Assert.True(options.TokenValidationParameters.ValidateLifetime);
        Assert.Equal(
            [SecurityAlgorithms.RsaSha256],
            options.TokenValidationParameters.ValidAlgorithms
        );
        await using (
            var database = await _factory
                .Services.GetRequiredService<IDbContextFactory<IdentityDbContext>>()
                .CreateDbContextAsync()
        )
            Assert.Equal(AppConnection, database.Database.GetConnectionString());

        var token = Token();
        Assert.DoesNotContain(
            new JwtSecurityTokenHandler().ReadJwtToken(token).Claims,
            claim => claim.Type == "tenant_id"
        );
        using var marketplace = await SendAsync(
            HttpMethod.Get,
            "/api/v1/professionals/marketplace",
            token
        );
        Assert.Equal(HttpStatusCode.OK, marketplace.StatusCode);
        using var relationships = await SendAsync(
            HttpMethod.Get,
            "/api/v1/employment/relationships",
            token
        );
        Assert.Equal(HttpStatusCode.Forbidden, relationships.StatusCode);
        using var unresolved = await SendAsync(HttpMethod.Get, "/api/v1/identity/session", token);
        Assert.Equal(
            "REGISTRATION_REQUIRED",
            (await ExpectAsync(unresolved, HttpStatusCode.Conflict)).GetProperty("code").GetString()
        );
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        var registration = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("registrationId")
            .GetGuid();
        using var profile = await SendAsync(
            HttpMethod.Put,
            $"/api/v1/identity/registrations/{registration}/profile",
            token,
            new
            {
                displayName = "Synthetic Customer",
                businessName = "Synthetic Business",
                businessDomain = "Synthetic testing",
                languagePreference = "en",
            }
        );
        Assert.Equal(
            "MOBILE_VERIFICATION_REQUIRED",
            (await ExpectAsync(profile, HttpStatusCode.OK)).GetProperty("state").GetString()
        );
        await VerifyRegistrationMobileAsync(token, registration);
        using var recognitionScope = _factory.Services.CreateScope();
        var recognition =
            recognitionScope.ServiceProvider.GetRequiredService<IWhatsAppRegistrationRecognition>();
        Assert.False(
            await recognition.IsVerifiedRegistrationAsync(
                _verificationDispatcher.LastDestination,
                CancellationToken.None
            )
        );
        using var completed = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/registrations/{registration}/complete",
            token
        );
        var account = (await ExpectAsync(completed, HttpStatusCode.OK))
            .GetProperty("accountReference")
            .GetGuid();
        Assert.True(
            await recognition.IsVerifiedRegistrationAsync(
                _verificationDispatcher.LastDestination,
                CancellationToken.None
            )
        );
        Assert.False(
            await recognition.IsVerifiedRegistrationAsync("+14155559999", CancellationToken.None)
        );
        using var response = await SendAsync(HttpMethod.Get, "/api/v1/identity/session", token);
        var session = await ExpectAsync(response, HttpStatusCode.OK);
        Assert.Equal(account, session.GetProperty("accountReference").GetGuid());
        Assert.Equal("OWNER", session.GetProperty("roles")[0].GetString());
        Assert.Equal("AAL2_ACCOUNT", session.GetProperty("assuranceLevel").GetString());
        Assert.Empty(session.GetProperty("capabilities").EnumerateArray());
        Assert.True(response.Headers.CacheControl!.NoStore);
        Assert.Equal(
            new[]
            {
                "/realms/waooaw/.well-known/openid-configuration",
                "/realms/waooaw/protocol/openid-connect/certs",
            },
            _oidc.Requests
        );
        // Starting registration reads the provider identity once (the linked sign-in check, WC179-R003 C), and
        // completing it reads it again to bind the account.
        var proofRead = new[]
        {
            "POST /realms/waooaw/protocol/openid-connect/token",
            "GET /admin/realms/waooaw/users/synthetic-actor",
            "GET /admin/realms/waooaw/users/synthetic-actor/federated-identity",
        };
        Assert.Equal(proofRead.Concat(proofRead).ToArray(), _broker.Requests);
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM business.organisations WHERE identity_managed AND id = tenant_id"
            )
        );
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.memberships WHERE roles = ARRAY['OWNER']::text[]"
            )
        );
        await AssertRestrictedPoolAsync();
    }

    [Fact]
    public async Task Program_SyntheticCustomer_RegistersWithTheFixedTestCodeAndNothingIsSent()
    {
        var registry = new FakeSyntheticAcceptanceRegistry();
        registry.Actors.Add((_configuration.ActorIssuer, "synthetic-actor"));
        StartHost(syntheticRegistry: registry);
        var token = Token();
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        var registration = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("registrationId")
            .GetGuid();
        var path = $"/api/v1/identity/registrations/{registration}/mobile-verifications";

        using var sent = await SendAsync(
            HttpMethod.Post,
            path,
            token,
            new { mobile = "+15555550142" }
        );
        var challengeId = (await ExpectAsync(sent, HttpStatusCode.Accepted))
            .GetProperty("challengeId")
            .GetGuid();

        // Nothing was handed to the WhatsApp dispatcher, and the fixed test code is the proof.
        Assert.Equal(string.Empty, _verificationDispatcher.LastCode);
        using var wrong = await SendAsync(
            HttpMethod.Post,
            path + "/confirm",
            token,
            new { challengeId, code = "654321" }
        );
        Assert.NotEqual(HttpStatusCode.OK, wrong.StatusCode);
        using var confirmed = await SendAsync(
            HttpMethod.Post,
            path + "/confirm",
            token,
            new { challengeId, code = AcceptanceSyntheticOptions.DefaultTestVerificationCode }
        );
        Assert.True(
            (await ExpectAsync(confirmed, HttpStatusCode.OK))
                .GetProperty("mobileVerified")
                .GetBoolean()
        );
    }

    [Fact]
    public async Task Program_ARealCustomerStillGetsADeliveredRandomCodeWhenTheSyntheticFeatureIsOn()
    {
        StartHost(syntheticRegistry: new FakeSyntheticAcceptanceRegistry());
        var token = Token();
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        var registration = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("registrationId")
            .GetGuid();

        using var sent = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/registrations/{registration}/mobile-verifications",
            token,
            new { mobile = "+14155550143" }
        );
        await ExpectAsync(sent, HttpStatusCode.Accepted);

        Assert.Matches("^[0-9]{6}$", _verificationDispatcher.LastCode);
    }

    [Fact]
    public async Task Program_RegistrationMobile_DestinationBindingAndCooldownPersistInPostgres()
    {
        StartHost();
        var token = Token();
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        var registration = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("registrationId")
            .GetGuid();
        await OwnerAsync(
            """
            UPDATE identity.registrations
            SET mobile_verified = true, mobile_hmac_key = 'unbound-legacy-key',
                mobile_hmac_domain = 'mobile', mobile_hmac_version = 'v1',
                state = 'ReadyToComplete'
            """
        );
        var migration = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/73-wc134-required-verified-whatsapp-registration.sql"
            )
        );
        await OwnerAsync(migration);
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.registrations WHERE NOT mobile_verified AND state = 'MobileVerificationRequired'"
            )
        );
        var path = $"/api/v1/identity/registrations/{registration}/mobile-verifications";
        using var first = await SendAsync(
            HttpMethod.Post,
            path,
            token,
            new { mobile = "+14155550100" }
        );
        var firstChallengeId = (await ExpectAsync(first, HttpStatusCode.Accepted))
            .GetProperty("challengeId")
            .GetGuid();
        var firstCode = _verificationDispatcher.LastCode;
        using var limited = await SendAsync(
            HttpMethod.Post,
            path,
            token,
            new { mobile = "+14155550101" }
        );
        Assert.Equal(
            "IDENTITY_RATE_LIMITED",
            (await ExpectAsync(limited, HttpStatusCode.TooManyRequests))
                .GetProperty("code")
                .GetString()
        );
        Assert.NotNull(limited.Headers.RetryAfter);
        Assert.Equal(
            1L,
            await OwnerScalarAsync("SELECT count(*) FROM identity.verification_challenges")
        );
        Assert.Equal(
            0L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.registrations WHERE mobile_verified OR mobile_hmac_key IS NOT NULL"
            )
        );

        await OwnerAsync(
            "UPDATE identity.verification_challenges SET resend_after = now() - interval '1 second'"
        );
        using var second = await SendAsync(
            HttpMethod.Post,
            path,
            token,
            new { mobile = "+14155550101" }
        );
        var secondChallengeId = (await ExpectAsync(second, HttpStatusCode.Accepted))
            .GetProperty("challengeId")
            .GetGuid();
        var secondCode = _verificationDispatcher.LastCode;
        using var confirmed = await SendAsync(
            HttpMethod.Post,
            path + "/confirm",
            token,
            new { challengeId = firstChallengeId, code = firstCode }
        );
        Assert.True(
            (await ExpectAsync(confirmed, HttpStatusCode.OK))
                .GetProperty("mobileVerified")
                .GetBoolean()
        );
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                """
                SELECT count(*) FROM identity.registrations AS r
                JOIN identity.verification_challenges AS c ON c.registration_id = r.registration_id
                WHERE r.mobile_verified AND c.state = 'Consumed'
                  AND r.mobile_hmac_key = c.destination_hmac_key
                  AND r.mobile_hmac_version = c.destination_hmac_version
                  AND r.mobile_hmac_domain = c.destination_hmac_domain
                """
            )
        );
        using var stale = await SendAsync(
            HttpMethod.Post,
            path + "/confirm",
            token,
            new { challengeId = secondChallengeId, code = secondCode }
        );
        await ExpectAsync(stale, HttpStatusCode.Gone);
        await OwnerAsync(migration);
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.registrations WHERE mobile_verified"
            )
        );
        await AssertRestrictedPoolAsync();
    }

    [Fact]
    public async Task Program_TwoMembershipResolvedActors_ListOnlyOwnRelationships()
    {
        StartHost();
        var firstToken = Token(subject: "synthetic-actor-one");
        var secondToken = Token(subject: "synthetic-actor-two");
        var firstAccount = await CompleteAsync(firstToken, "First");
        var secondAccount = await CompleteAsync(secondToken, "Second");
        var firstTenant = await OwnerGuidAsync(
            "SELECT initial_tenant_id FROM identity.accounts WHERE account_id = @id",
            firstAccount
        );
        var secondTenant = await OwnerGuidAsync(
            "SELECT initial_tenant_id FROM identity.accounts WHERE account_id = @id",
            secondAccount
        );
        var firstRelationship = await SeedRelationshipAsync(firstTenant, firstAccount, "DMA");
        var secondRelationship = await SeedRelationshipAsync(secondTenant, secondAccount, "SALES");

        using var firstResponse = await SendAsync(
            HttpMethod.Get,
            "/api/v1/employment/relationships",
            firstToken
        );
        using var secondResponse = await SendAsync(
            HttpMethod.Get,
            "/api/v1/employment/relationships",
            secondToken
        );
        var firstItems = (await ExpectAsync(firstResponse, HttpStatusCode.OK)).GetProperty("items");
        var secondItems = (await ExpectAsync(secondResponse, HttpStatusCode.OK)).GetProperty(
            "items"
        );

        Assert.Equal(
            firstRelationship,
            Assert.Single(firstItems.EnumerateArray()).GetProperty("relationshipId").GetGuid()
        );
        Assert.Equal(
            secondRelationship,
            Assert.Single(secondItems.EnumerateArray()).GetProperty("relationshipId").GetGuid()
        );
        Assert.True(firstResponse.Headers.CacheControl!.NoStore);
        Assert.True(secondResponse.Headers.CacheControl!.NoStore);

        using var forged = await SendAsync(
            HttpMethod.Get,
            "/api/v1/employment/relationships",
            firstToken,
            header: "x-tenant-id"
        );
        Assert.Equal(
            "IDENTITY_ACTION_DENIED",
            (await ExpectAsync(forged, HttpStatusCode.Forbidden)).GetProperty("code").GetString()
        );
        await AssertRestrictedPoolAsync();
    }

    [Fact]
    public async Task Program_LocalPreviewClaims_ProgressesToRegistrationWithoutPrivateBrokerRead()
    {
        StartHost(brokerEnabled: false, googleEnabled: false, previewClaimsEnabled: true);
        var token = Token(
            authorizedParty: "waooaw-web-preview",
            providerClaim: "identity_provider"
        );

        using var unresolved = await SendAsync(HttpMethod.Get, "/api/v1/identity/session", token);
        Assert.Equal(
            "REGISTRATION_REQUIRED",
            (await ExpectAsync(unresolved, HttpStatusCode.Conflict)).GetProperty("code").GetString()
        );

        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        Assert.Equal(HttpStatusCode.Created, started.StatusCode);
        Assert.Empty(_broker.Requests);
    }

    [Theory]
    [InlineData("issuer")]
    [InlineData("audience")]
    [InlineData("signature")]
    [InlineData("missing")]
    public async Task Program_InvalidBearer_DeniedBeforeJourney(string invalid)
    {
        StartHost();
        using var wrongSigner = RSA.Create(2048);
        var token =
            invalid == "missing"
                ? null
                : Token(
                    issuer: invalid == "issuer" ? "https://wrong.invalid/realms/waooaw" : null,
                    audience: invalid == "audience" ? "wrong-audience" : "waooaw-platform",
                    signer: invalid == "signature" ? wrongSigner : null
                );
        using var response = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        Assert.Equal(
            "IDENTITY_SESSION_REQUIRED",
            (await ExpectAsync(response, HttpStatusCode.Unauthorized))
                .GetProperty("code")
                .GetString()
        );
        Assert.Empty(_broker.Requests);
        Assert.Equal(0L, await OwnerScalarAsync("SELECT count(*) FROM identity.registrations"));
    }

    [Theory]
    [InlineData("x-tenant-id")]
    [InlineData("x-account-id")]
    public async Task Program_CallerTenantInput_DeniedBeforeRegistration(string header)
    {
        StartHost();
        using var response = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            Token(),
            new { languagePreference = "en" },
            header
        );
        Assert.Equal(
            "IDENTITY_ACTION_DENIED",
            (await ExpectAsync(response, HttpStatusCode.Forbidden)).GetProperty("code").GetString()
        );
        Assert.Empty(_broker.Requests);
        Assert.Equal(0L, await OwnerScalarAsync("SELECT count(*) FROM identity.registrations"));
    }

    [Fact]
    public async Task Program_UnadaptedProtectedEndpoint_DeniedWithForgedTenantAndOwner()
    {
        StartHost();
        using var response = await SendAsync(
            HttpMethod.Get,
            "/api/v1/subscriptions",
            Token(
                extra:
                [
                    new Claim("tenant_id", Guid.NewGuid().ToString()),
                    new Claim("waooaw_roles", "OWNER"),
                ]
            )
        );
        Assert.Equal(
            "IDENTITY_ACTION_DENIED",
            (await ExpectAsync(response, HttpStatusCode.Forbidden)).GetProperty("code").GetString()
        );
        Assert.Empty(_broker.Requests);
        Assert.Equal(0L, await OwnerScalarAsync("SELECT count(*) FROM identity.accounts"));
    }

    [Theory]
    [InlineData(false, false)]
    [InlineData(false, true)]
    [InlineData(true, false)]
    public async Task Program_MissingReadiness_HealthWorksAndJourneyFailsClosed(
        bool brokerEnabled,
        bool googleEnabled
    )
    {
        StartHost(brokerEnabled, googleEnabled);
        using var health = await _client.GetAsync("/health");
        Assert.Equal(HttpStatusCode.OK, health.StatusCode);
        using var providers = await _client.GetAsync("/api/v1/identity/providers");
        Assert.Equal(
            "UNAVAILABLE",
            (await ExpectAsync(providers, HttpStatusCode.OK))
                .GetProperty("providers")[0]
                .GetProperty("availability")
                .GetString()
        );
        foreach (
            var request in new[]
            {
                (HttpMethod.Post, "/api/v1/identity/registrations"),
                (HttpMethod.Post, $"/api/v1/identity/registrations/{Guid.NewGuid()}/complete"),
                (HttpMethod.Get, "/api/v1/identity/session"),
            }
        )
        {
            using var response = await SendAsync(
                request.Item1,
                request.Item2,
                Token(),
                new { languagePreference = "en" }
            );
            Assert.Equal(
                "IDENTITY_DEPENDENCY_UNAVAILABLE",
                (await ExpectAsync(response, HttpStatusCode.ServiceUnavailable))
                    .GetProperty("code")
                    .GetString()
            );
        }
        Assert.Empty(_broker.Requests);
        Assert.Equal(0L, await OwnerScalarAsync("SELECT count(*) FROM identity.registrations"));
        Assert.Equal(0L, await OwnerScalarAsync("SELECT count(*) FROM identity.accounts"));
    }

    private string Token(
        string? issuer = null,
        string audience = "waooaw-platform",
        RSA? signer = null,
        Claim[]? extra = null,
        string subject = "synthetic-actor",
        string authorizedParty = "waooaw-web",
        string providerClaim = "idp"
    )
    {
        var claims = GoogleWorkspaceProofAdapterTests
            .Principal(subject, authorizedParty: authorizedParty, providerClaim: providerClaim)
            .Claims.Where(claim => claim.Type is not ("iss" or "aud" or "iat" or "exp"))
            .Concat(extra ?? []);
        var now = DateTime.UtcNow;
        var token = new JwtSecurityToken(
            issuer ?? _configuration.ActorIssuer,
            audience,
            claims,
            now.AddSeconds(-1),
            now.AddMinutes(10),
            new SigningCredentials(
                new RsaSecurityKey(signer ?? _signer) { KeyId = "synthetic-program-key" },
                SecurityAlgorithms.RsaSha256
            )
        );
        token.Payload["iat"] = new DateTimeOffset(now).ToUnixTimeSeconds();
        return new JwtSecurityTokenHandler().WriteToken(token);
    }

    [Fact]
    public async Task Program_AccountLinkMigration_ExpiresUnprovenLegacyLinksAndValidatesConstraint()
    {
        await OwnerAsync(
            """
            ALTER TABLE identity.account_links DROP CONSTRAINT account_links_confirmed_evidence_check;
            ALTER TABLE identity.account_links DROP CONSTRAINT account_links_confirmed_phone_subject_check;
            INSERT INTO identity.account_links
                (actor_subject, tenant_id, state, masked_mobile, verified_mobile_proof_id, start_evidence_id)
            VALUES ('synthetic-legacy', gen_random_uuid(), 'Linked', '***0100', gen_random_uuid(), gen_random_uuid());
            """
        );
        var migration = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/75-wc134-whatsapp-account-link-confirmation.sql"
            )
        );
        await OwnerAsync(migration);
        await OwnerAsync(migration);
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.account_links WHERE actor_subject = 'synthetic-legacy' AND state = 'Expired'"
            )
        );
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                """
                SELECT count(*) FROM pg_constraint
                WHERE conrelid = 'identity.account_links'::regclass
                  AND conname = 'account_links_confirmed_evidence_check' AND convalidated
                """
            )
        );
        await OwnerAsync(
            """
            UPDATE identity.account_links
            SET state = 'Linked',
                confirmation_evidence_id = gen_random_uuid(),
                confirmation_message_digest = repeat('a', 64),
                confirmed_at = clock_timestamp(),
                approval_evidence_id = gen_random_uuid(),
                start_evidence_id = gen_random_uuid(),
                created_at = clock_timestamp() - interval '1 day',
                expires_at = clock_timestamp() + interval '1 day'
            WHERE actor_subject = 'synthetic-legacy';
            """
        );
        var confirmedSubjectMigration = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/77-wc134-confirmed-whatsapp-subject.sql"
            )
        );
        await OwnerAsync(confirmedSubjectMigration);
        await OwnerAsync(confirmedSubjectMigration);
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.account_links WHERE actor_subject = 'synthetic-legacy' AND state = 'Expired'"
            )
        );
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                """
                SELECT count(*) FROM pg_constraint
                WHERE conrelid = 'identity.account_links'::regclass
                  AND conname = 'account_links_confirmed_phone_subject_check' AND convalidated
                """
            )
        );
    }

    [Fact]
    public async Task Program_AccountLink_RequiresOwnedVerifiedProofAndCurrentMembership()
    {
        var gateway = new TestIdentityConstitutionalGateway();
        StartHost(identityGateway: gateway);
        var firstToken = Token(subject: "link-owner");
        var secondToken = Token(subject: "link-other");
        var account = await CompleteAsync(firstToken, "Link Owner");
        var ownedPhone = _verificationDispatcher.LastDestination;
        var otherAccount = await CompleteAsync(secondToken, "Other Owner");
        const string proofQuery = """
            SELECT challenge.challenge_id
            FROM identity.verification_challenges AS challenge
            JOIN identity.registrations AS registration USING (registration_id)
            WHERE registration.account_id = @id AND challenge.purpose = 'Mobile'
              AND challenge.state = 'Consumed' AND challenge.delivery_state = 'SUBMITTED'
            """;
        var proofId = await OwnerGuidAsync(proofQuery, account);
        var foreignProofId = await OwnerGuidAsync(proofQuery, otherAccount);
        using var foreignProof = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/account-links",
            firstToken,
            new { verifiedMobileProofId = foreignProofId }
        );
        await ExpectAsync(foreignProof, HttpStatusCode.NotFound);
        Assert.Empty(gateway.Calls);
        var key = Guid.NewGuid();
        var body = new { };
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/account-links",
            firstToken,
            body,
            idempotencyKey: key
        );
        var linkId = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("linkId")
            .GetGuid();
        Assert.EndsWith(
            $"/api/v1/identity/account-links/{linkId:D}",
            started.Headers.Location!.ToString()
        );
        using var replayed = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/account-links",
            firstToken,
            body,
            idempotencyKey: key
        );
        Assert.Equal(
            linkId,
            (await ExpectAsync(replayed, HttpStatusCode.OK)).GetProperty("linkId").GetGuid()
        );
        Assert.Single(gateway.Calls);
        using var crossActor = await SendAsync(
            HttpMethod.Get,
            $"/api/v1/identity/account-links/{linkId}",
            secondToken
        );
        await ExpectAsync(crossActor, HttpStatusCode.NotFound);
        using var approved = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/account-links/{linkId}/approve",
            firstToken
        );
        var approvalBody = await ExpectAsync(approved, HttpStatusCode.OK);
        Assert.Equal(
            "PENDING_WHATSAPP_CONFIRMATION",
            approvalBody.GetProperty("state").GetString()
        );
        Assert.Equal(2, gateway.Calls.Count);
        Assert.Equal(1L, await OwnerScalarAsync("SELECT count(*) FROM identity.account_links"));
        Assert.Equal(
            0L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.account_links WHERE state = 'Linked'"
            )
        );
        var instruction = approvalBody.GetProperty("whatsAppConfirmation").GetString()!;
        var now = DateTimeOffset.UtcNow;
        var signedProof = new VerifiedPhoneIdentityProof(
            "synthetic-production-di-link",
            new string('b', 64),
            instruction,
            null,
            "synthetic-app",
            "AAL1_CHANNEL",
            now,
            now,
            now.AddMinutes(5),
            Guid.NewGuid()
        )
        {
            Environment = "demo",
        };
        using var confirmationScope = _factory!.Services.CreateScope();
        var confirmation =
            confirmationScope.ServiceProvider.GetRequiredService<IWhatsAppAccountLinkConfirmation>();
        var clock = new ConfirmationClock { Now = now };
        var confirmationFactory = new PooledDbContextFactory<IdentityDbContext>(
            new DbContextOptionsBuilder<IdentityDbContext>()
                .UseNpgsql(AppConnection)
                .AddInterceptors(new ExpireProofAfterSave(clock))
                .Options
        );
        var expiringConfirmation = new IdentityService(
            confirmationFactory,
            confirmationScope.ServiceProvider.GetRequiredService<IOptions<IdentityHmacOptions>>(),
            _verificationDispatcher,
            gateway,
            clock
        );
        await Assert.ThrowsAsync<IdentityActionDeniedException>(() =>
            expiringConfirmation.ConfirmAsync(
                instruction[5..],
                ownedPhone,
                signedProof,
                CancellationToken.None
            )
        );
        Assert.Equal(
            0L,
            await OwnerScalarAsync(
                "SELECT count(*) FROM identity.account_links WHERE state = 'Linked'"
            )
        );
        var lockClock = new ConfirmationClock { Now = now };
        var lockBarrier = new AccountLinkLockBarrier();
        var lockFactory = new PooledDbContextFactory<IdentityDbContext>(
            new DbContextOptionsBuilder<IdentityDbContext>()
                .UseNpgsql(AppConnection)
                .AddInterceptors(lockBarrier)
                .Options
        );
        var lockConfirmation = new IdentityService(
            lockFactory,
            confirmationScope.ServiceProvider.GetRequiredService<IOptions<IdentityHmacOptions>>(),
            _verificationDispatcher,
            gateway,
            lockClock
        );
        await using (var owner = new NpgsqlConnection(_postgres.GetConnectionString()))
        {
            await owner.OpenAsync();
            await using var heldLock = await owner.BeginTransactionAsync();
            await using var lockCommand = new NpgsqlCommand(
                "SELECT link_id FROM identity.account_links WHERE link_id = @id FOR UPDATE",
                owner,
                heldLock
            );
            lockCommand.Parameters.AddWithValue("id", linkId);
            Assert.Equal(linkId, await lockCommand.ExecuteScalarAsync());
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(15));
            var waiting = lockConfirmation.ConfirmAsync(
                instruction[5..],
                ownedPhone,
                signedProof,
                timeout.Token
            );
            try
            {
                await lockBarrier.Entered.Task.WaitAsync(TimeSpan.FromSeconds(10));
                lockClock.Now = signedProof.ExpiresAt;
            }
            finally
            {
                if (!lockBarrier.Entered.Task.IsCompletedSuccessfully)
                    timeout.Cancel();
                await heldLock.RollbackAsync();
            }
            await Assert.ThrowsAsync<IdentityActionDeniedException>(async () =>
                await waiting.WaitAsync(TimeSpan.FromSeconds(10))
            );
        }
        Assert.Equal(3, gateway.Calls.Count);
        await Assert.ThrowsAsync<IdentityActionDeniedException>(() =>
            confirmation.ConfirmAsync(
                instruction[5..],
                _verificationDispatcher.LastDestination,
                signedProof,
                CancellationToken.None
            )
        );
        Assert.False(
            await confirmation.ConfirmAsync(
                instruction[5..],
                ownedPhone,
                signedProof,
                CancellationToken.None
            )
        );
        Assert.True(
            await confirmation.ConfirmAsync(
                instruction[5..],
                ownedPhone,
                signedProof,
                CancellationToken.None
            )
        );
        Assert.Equal(4, gateway.Calls.Count);
        using var linked = await SendAsync(
            HttpMethod.Get,
            $"/api/v1/identity/account-links/{linkId}",
            firstToken
        );
        Assert.Equal(
            "LINKED",
            (await ExpectAsync(linked, HttpStatusCode.OK)).GetProperty("state").GetString()
        );
        await OwnerAsync(
            $"UPDATE identity.memberships SET status = 'SUSPENDED' WHERE account_id = '{account:D}';"
        );
        using var revoked = await SendAsync(
            HttpMethod.Get,
            $"/api/v1/identity/account-links/{linkId}",
            firstToken
        );
        await ExpectAsync(revoked, HttpStatusCode.Forbidden);
        await Assert.ThrowsAsync<IdentityResourceNotFoundException>(() =>
            confirmation.ConfirmAsync(
                instruction[5..],
                ownedPhone,
                signedProof,
                CancellationToken.None
            )
        );
        Assert.Equal(4, gateway.Calls.Count);
    }

    private async Task<HttpResponseMessage> SendAsync(
        HttpMethod method,
        string path,
        string? token,
        object? body = null,
        string? header = null,
        Guid? idempotencyKey = null
    )
    {
        using var request = new HttpRequestMessage(method, path);
        if (token is not null)
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        request.Headers.Add("Idempotency-Key", (idempotencyKey ?? Guid.NewGuid()).ToString());
        if (header is not null)
            request.Headers.Add(header, Guid.NewGuid().ToString());
        if (body is not null)
            request.Content = JsonContent.Create(body);
        return await _client.SendAsync(request);
    }

    [Theory]
    [InlineData("membership")]
    [InlineData("role")]
    [InlineData("account")]
    [InlineData("link")]
    [InlineData("proof")]
    [InlineData("registration")]
    public async Task RelationshipLinkGuardDeniesOwnerRevocationAfterAnEarlierConfirmedRead(
        string change
    )
    {
        var (identity, actor, membership, linkId, digest) = await PrepareLinkedAuthorityAsync();
        Assert.Equal(
            digest,
            await identity.GetConfirmedPhoneSubjectHashAsync(
                linkId,
                actor.Subject,
                membership.TenantId,
                CancellationToken.None,
                actor,
                membership
            )
        );
        var mutation = change switch
        {
            "membership" =>
                $"UPDATE identity.memberships SET status = 'SUSPENDED' WHERE membership_id = '{membership.MembershipId:D}'",
            "role" =>
                $"UPDATE identity.memberships SET roles = ARRAY['MANAGER'] WHERE membership_id = '{membership.MembershipId:D}'",
            "account" =>
                $"UPDATE identity.accounts SET status = 'INACTIVE' WHERE account_id = '{membership.AccountId:D}'",
            "link" =>
                $"UPDATE identity.account_links SET state = 'Cancelled' WHERE link_id = '{linkId:D}'",
            "proof" =>
                $"UPDATE identity.verification_challenges SET state = 'Expired' WHERE challenge_id = (SELECT verified_mobile_proof_id FROM identity.account_links WHERE link_id = '{linkId:D}')",
            "registration" => $"""
                -- Simulate owner-only corruption, not an allowed registration transition.
                ALTER TABLE identity.registrations DISABLE TRIGGER ALL;
                UPDATE identity.registrations SET mobile_verified = false WHERE account_id = '{membership.AccountId:D}';
                ALTER TABLE identity.registrations ENABLE TRIGGER ALL;
                """,
            _ => throw new InvalidOperationException("Unknown mutation."),
        };
        await OwnerAsync(mutation);
        await using var db = new EmploymentRelationshipDbContext(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(AppConnection)
                .Options
        );
        await using var transaction = await db.Database.BeginTransactionAsync();
        await Assert.ThrowsAsync<IdentityResourceNotFoundException>(() =>
            identity.RequireRelationshipChannelLinkAsync(
                db,
                linkId,
                digest,
                actor,
                membership,
                CancellationToken.None
            )
        );
        await transaction.RollbackAsync();
    }

    [Fact]
    public async Task RelationshipLinkGuardRetainsIdentityLocksUntilTheCallingBindingTransactionEnds()
    {
        var (identity, actor, membership, linkId, digest) = await PrepareLinkedAuthorityAsync();
        await using var db = new EmploymentRelationshipDbContext(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(AppConnection)
                .Options
        );
        await using var transaction = await db.Database.BeginTransactionAsync();
        await identity.RequireRelationshipChannelLinkAsync(
            db,
            linkId,
            digest,
            actor,
            membership,
            CancellationToken.None
        );
        Assert.Same(transaction, db.Database.CurrentTransaction);
        foreach (
            var sql in new[]
            {
                $"UPDATE identity.memberships SET status = 'SUSPENDED' WHERE membership_id = '{membership.MembershipId:D}'",
                $"UPDATE identity.account_links SET state = 'Cancelled' WHERE link_id = '{linkId:D}'",
                $"UPDATE identity.verification_challenges SET state = 'Expired' WHERE challenge_id = (SELECT verified_mobile_proof_id FROM identity.account_links WHERE link_id = '{linkId:D}')",
                $"UPDATE identity.registrations SET mobile_verified = false WHERE account_id = '{membership.AccountId:D}'",
            }
        )
        {
            await using var revoker = new NpgsqlConnection(_postgres.GetConnectionString());
            await revoker.OpenAsync();
            await using (var timeout = new NpgsqlCommand("SET lock_timeout = '250ms'", revoker))
                await timeout.ExecuteNonQueryAsync();
            await using var revoke = new NpgsqlCommand(sql, revoker);
            var blocked = await Assert.ThrowsAsync<PostgresException>(() =>
                revoke.ExecuteNonQueryAsync()
            );
            Assert.Equal(PostgresErrorCodes.LockNotAvailable, blocked.SqlState);
        }
        await transaction.RollbackAsync();
        await OwnerAsync(
            $"UPDATE identity.account_links SET state = 'Cancelled' WHERE link_id = '{linkId:D}'"
        );
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                $"SELECT count(*) FROM identity.account_links WHERE link_id = '{linkId:D}' AND state = 'Cancelled'"
            )
        );
    }

    private async Task<(
        IdentityService Identity,
        VerifiedCustomerActor Actor,
        CustomerWorkspaceMembership Membership,
        Guid LinkId,
        string Digest
    )> PrepareLinkedAuthorityAsync()
    {
        await OwnerAsync(
            """
            CREATE ROLE bp_owner NOLOGIN NOBYPASSRLS;
            CREATE ROLE web_session_owner NOLOGIN NOBYPASSRLS;
            CREATE TABLE business.conversation_executions (execution_id uuid PRIMARY KEY);
            """
        );
        await OwnerAsync(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/88-wc134-runtime-identity-authority.sql"
                )
            )
        );
        foreach (
            var migration in new[]
            {
                "94-wc134-customer-phone-change.sql",
                "96-wc134-runtime-identity-row-lock-policy.sql",
            }
        )
        {
            await OwnerAsync(
                await File.ReadAllTextAsync(
                    RepositoryPaths.Resolve($"infrastructure/postgres/init/{migration}")
                )
            );
        }
        StartHost(identityGateway: new TestIdentityConstitutionalGateway());
        var subject = Guid.NewGuid().ToString("D");
        var token = Token(subject: subject);
        var account = await CompleteAsync(token, "Channel Owner");
        var phone = _verificationDispatcher.LastDestination;
        var tenant = await OwnerGuidAsync(
            "SELECT tenant_id FROM identity.memberships WHERE account_id = @id",
            account
        );
        var membershipId = await OwnerGuidAsync(
            "SELECT membership_id FROM identity.memberships WHERE account_id = @id",
            account
        );
        var membership = new CustomerWorkspaceMembership(account, tenant, membershipId, ["OWNER"]);
        var actor = new VerifiedCustomerActor(_configuration.ActorIssuer, subject);
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/account-links",
            token,
            new { }
        );
        var linkId = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("linkId")
            .GetGuid();
        Assert.NotNull(started.Headers.Location);
        Assert.EndsWith(
            $"/api/v1/identity/account-links/{linkId:D}",
            started.Headers.Location.ToString(),
            StringComparison.Ordinal
        );
        using var read = await SendAsync(
            HttpMethod.Get,
            started.Headers.Location.ToString(),
            token
        );
        Assert.Equal(
            linkId,
            (await ExpectAsync(read, HttpStatusCode.OK)).GetProperty("linkId").GetGuid()
        );
        using var approved = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/account-links/{linkId}/approve",
            token
        );
        var instruction = (await ExpectAsync(approved, HttpStatusCode.OK))
            .GetProperty("whatsAppConfirmation")
            .GetString()!;
        var now = DateTimeOffset.UtcNow;
        var digest = new string('b', 64);
        using var scope = _factory!.Services.CreateScope();
        var identity = scope.ServiceProvider.GetRequiredService<IdentityService>();
        Assert.False(
            await identity.ConfirmAsync(
                instruction[5..],
                phone,
                new VerifiedPhoneIdentityProof(
                    "synthetic-binding-owner-confirmation",
                    digest,
                    instruction,
                    null,
                    "synthetic-app",
                    "AAL1_CHANNEL",
                    now,
                    now,
                    now.AddMinutes(5),
                    Guid.NewGuid()
                )
                {
                    Environment = "demo",
                },
                CancellationToken.None
            )
        );
        Assert.Equal(
            1L,
            await OwnerScalarAsync(
                $"""
                SELECT count(*) FROM identity.account_links
                WHERE link_id = '{linkId:D}' AND actor_subject = '{subject}'
                    AND tenant_id = '{tenant:D}' AND state = 'Linked'
                    AND confirmed_phone_subject_hash = '{digest}'
                """
            )
        );
        return (identity, actor, membership, linkId, digest);
    }

    private static async Task<JsonElement> ExpectAsync(
        HttpResponseMessage response,
        HttpStatusCode expected
    )
    {
        var body = await response.Content.ReadAsStringAsync();
        Assert.True(
            response.StatusCode == expected,
            $"Expected {expected}; received {response.StatusCode}: {body}"
        );
        return JsonSerializer.Deserialize<JsonElement>(body);
    }

    private async Task OwnerAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    private async Task<long> OwnerScalarAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return (long)(await command.ExecuteScalarAsync())!;
    }

    private async Task<Guid> CompleteAsync(string token, string name)
    {
        using var started = await SendAsync(
            HttpMethod.Post,
            "/api/v1/identity/registrations",
            token,
            new { languagePreference = "en" }
        );
        var registration = (await ExpectAsync(started, HttpStatusCode.Created))
            .GetProperty("registrationId")
            .GetGuid();
        using var profile = await SendAsync(
            HttpMethod.Put,
            $"/api/v1/identity/registrations/{registration}/profile",
            token,
            new
            {
                displayName = name,
                businessName = name + " Business",
                businessDomain = "Synthetic testing",
                languagePreference = "en",
            }
        );
        await ExpectAsync(profile, HttpStatusCode.OK);
        await VerifyRegistrationMobileAsync(token, registration);
        using var completed = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/registrations/{registration}/complete",
            token
        );
        return (await ExpectAsync(completed, HttpStatusCode.OK))
            .GetProperty("accountReference")
            .GetGuid();
    }

    private async Task VerifyRegistrationMobileAsync(string token, Guid registrationId)
    {
        var mobile = Interlocked.Increment(ref _mobileSequence);
        var challenge = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/registrations/{registrationId}/mobile-verifications",
            token,
            new { mobile = $"+1555{mobile:D7}" }
        );
        var challengeBody = await ExpectAsync(challenge, HttpStatusCode.Accepted);
        var challengeId = challengeBody.GetProperty("challengeId").GetGuid();
        using var confirmation = await SendAsync(
            HttpMethod.Post,
            $"/api/v1/identity/registrations/{registrationId}/mobile-verifications/confirm",
            token,
            new { challengeId, code = _verificationDispatcher.LastCode }
        );
        Assert.Equal(
            "READY_TO_COMPLETE",
            (await ExpectAsync(confirmation, HttpStatusCode.OK)).GetProperty("state").GetString()
        );
    }

    private static int _mobileSequence;

    private sealed class CapturingVerificationDispatcher : IIdentityVerificationDispatcher
    {
        public string LastCode { get; private set; } = string.Empty;
        public string LastDestination { get; private set; } = string.Empty;

        public Task DispatchAsync(
            IdentityVerificationPurpose purpose,
            string destination,
            string code,
            CancellationToken ct
        )
        {
            Assert.Equal(IdentityVerificationPurpose.Mobile, purpose);
            Assert.StartsWith("+", destination);
            LastCode = code;
            LastDestination = destination;
            return Task.CompletedTask;
        }
    }

    private async Task<Guid> OwnerGuidAsync(string sql, Guid id)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        command.Parameters.AddWithValue("id", id);
        return (Guid)(await command.ExecuteScalarAsync())!;
    }

    private async Task<Guid> SeedRelationshipAsync(
        Guid tenantId,
        Guid accountId,
        string professionalType
    )
    {
        var relationshipId = Guid.NewGuid();
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            """
            INSERT INTO business.employment_relationships
                (relationship_id, tenant_id, professional_type, evaluation_intent_id, initiating_participant_id)
            VALUES (@relationship, @tenant, @professional, @evaluation, @account);
            INSERT INTO business.relationship_participants
                (tenant_id, relationship_id, participant_id, role, bound_evidence_id)
            VALUES (@tenant, @relationship, @account, 'EMPLOYER', @evidence);
            """,
            connection
        );
        command.Parameters.AddWithValue("relationship", relationshipId);
        command.Parameters.AddWithValue("tenant", tenantId);
        command.Parameters.AddWithValue("professional", professionalType);
        command.Parameters.AddWithValue("evaluation", Guid.NewGuid());
        command.Parameters.AddWithValue("account", accountId);
        command.Parameters.AddWithValue("evidence", Guid.NewGuid());
        await command.ExecuteNonQueryAsync();
        return relationshipId;
    }

    private async Task AssertRestrictedPoolAsync()
    {
        await using var connection = new NpgsqlConnection(AppConnection);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            """
            SELECT current_user, rolsuper, rolbypassrls,
                COALESCE(NULLIF(current_setting('app.identity_issuer', true), ''), 'EMPTY'),
                COALESCE(NULLIF(current_setting('app.identity_subject', true), ''), 'EMPTY'),
                COALESCE(NULLIF(current_setting('app.tenant_id', true), ''), 'EMPTY'),
                COALESCE(NULLIF(current_setting('app.current_tenant_id', true), ''), 'EMPTY')
            FROM pg_roles WHERE rolname = current_user
            """,
            connection
        );
        await using var reader = await command.ExecuteReaderAsync();
        Assert.True(await reader.ReadAsync());
        Assert.Equal("business_app", reader.GetString(0));
        Assert.False(reader.GetBoolean(1));
        Assert.False(reader.GetBoolean(2));
        for (var index = 3; index < 7; index++)
            Assert.Equal("EMPTY", reader.GetString(index));
    }

    private sealed class ConfirmationClock : TimeProvider
    {
        public DateTimeOffset Now { get; set; }

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class ExpireProofAfterSave(ConfirmationClock clock) : SaveChangesInterceptor
    {
        public override ValueTask<int> SavedChangesAsync(
            SaveChangesCompletedEventData eventData,
            int result,
            CancellationToken cancellationToken = default
        )
        {
            clock.Now = clock.Now.AddMinutes(5);
            return ValueTask.FromResult(result);
        }
    }

    private sealed class AccountLinkLockBarrier : DbCommandInterceptor
    {
        public TaskCompletionSource Entered { get; } =
            new(TaskCreationOptions.RunContinuationsAsynchronously);

        public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
            DbCommand command,
            CommandEventData eventData,
            InterceptionResult<DbDataReader> result,
            CancellationToken cancellationToken = default
        )
        {
            if (
                command.CommandText.Contains("identity.account_links", StringComparison.Ordinal)
                && command.CommandText.Contains("FOR UPDATE", StringComparison.OrdinalIgnoreCase)
            )
                Entered.TrySetResult();
            return ValueTask.FromResult(result);
        }
    }

    private sealed class SyntheticOidcHandler(string issuer, RSA signer) : HttpMessageHandler
    {
        public List<string> Requests { get; } = [];

        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        )
        {
            Assert.Equal(HttpMethod.Get, request.Method);
            Assert.Equal(new Uri(issuer).Host, request.RequestUri!.Host);
            Requests.Add(request.RequestUri.AbsolutePath);
            object body;
            if (
                request.RequestUri.AbsolutePath == "/realms/waooaw/.well-known/openid-configuration"
            )
                body = new { issuer, jwks_uri = issuer + "/protocol/openid-connect/certs" };
            else
            {
                Assert.Equal(
                    "/realms/waooaw/protocol/openid-connect/certs",
                    request.RequestUri.AbsolutePath
                );
                var key = signer.ExportParameters(false);
                body = new
                {
                    keys = new[]
                    {
                        new
                        {
                            kty = "RSA",
                            use = "sig",
                            kid = "synthetic-program-key",
                            alg = "RS256",
                            n = Base64UrlEncoder.Encode(key.Modulus!),
                            e = Base64UrlEncoder.Encode(key.Exponent!),
                        },
                    },
                };
            }
            return Task.FromResult(CreateResponse(body));
        }

        private static HttpResponseMessage CreateResponse(object body) =>
            new(HttpStatusCode.OK) { Content = JsonContent.Create(body) };
    }
}
