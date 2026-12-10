// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R011, WC213-R012, WC213-R014, WC213-R015, WC213-R016
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017, WC213-R022, WC213-R023, WC213-R026
// constitutional_basis: C-023, C-059, C-063, C-083, C-084

using System.Reflection;
using System.Text.Json;
using System.Text.RegularExpressions;
using FluentAssertions;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Npgsql;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

internal sealed class Wc213FixedClock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

public sealed class WC213ConnectionHealthTests
{
    private static readonly DateTimeOffset Now = new(2026, 12, 10, 12, 0, 0, TimeSpan.Zero);

    [Theory]
    [InlineData("CONNECTED", 5, 2, 720, null, "OK")]
    [InlineData("CONNECTED", 5, null, null, null, "OK")]
    [InlineData("CONNECTED", 100, 47, null, null, "OK")]
    [InlineData("CONNECTED", 100, 49, null, null, "DEGRADED")]
    [InlineData("CONNECTED", 49, null, null, null, "DEGRADED")]
    [InlineData("EXPIRING", 5, 2, 48, null, "OK")]
    [InlineData("CONNECTED", 5, 2, null, "NETWORK_ERROR", "DEGRADED")]
    [InlineData("CONNECTED", 5, 2, -1, null, "NEEDS_REPAIR")]
    [InlineData("NEEDS_REPAIR", 5, 2, null, "ACCESS_EXPIRED", "NEEDS_REPAIR")]
    [InlineData("REVOKED", 5, 2, null, null, "REVOKED")]
    [InlineData("SOMETHING_ELSE", 5, 2, null, null, "NEEDS_REPAIR")]
    public void HealthIsDerivedExactlyPerTheStatusAndTimeFixture(
        string status,
        int connectedHoursAgo,
        int? verifiedHoursAgo,
        int? expiresInHours,
        string? failureCode,
        string expected
    )
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R016
        var health = ConnectionHealthDeriver.Derive(
            status,
            Now.AddHours(-connectedHoursAgo),
            verifiedHoursAgo is { } verified ? Now.AddHours(-verified) : null,
            expiresInHours is { } expiry ? Now.AddHours(expiry) : null,
            failureCode,
            Now
        );

        health.Should().Be(expected);
        ConnectionHealth.All.Should().Contain(health);
    }
}

public sealed class WC213ConnectionFactsTests
{
    private static readonly DateTimeOffset Now = new(2026, 12, 10, 12, 0, 0, TimeSpan.Zero);

    private static ProviderConnectionSummary Meta(params string[] scopes) =>
        new(
            Guid.NewGuid(),
            ProviderConnectionService.MetaProvider,
            "CONNECTED",
            "Rupali Bridal",
            "987654321",
            scopes,
            Now.AddDays(30),
            Now.AddDays(-3),
            Now.AddHours(-2)
        );

    private static ProviderCustodyConnectionInterface Interface(
        IProviderConnectionService custody
    ) => new(custody, new Mock<ISocialConnectionService>().Object, new Wc213FixedClock(Now));

    private static IProviderConnectionService CustodyOf(params ProviderConnectionSummary[] rows)
    {
        var custody = new Mock<IProviderConnectionService>();
        custody
            .Setup(service => service.ListAsync(It.IsAny<Guid>(), It.IsAny<CancellationToken>()))
            .ReturnsAsync(rows.ToList());
        return custody.Object;
    }

    [Fact]
    public async Task FactsCarryScopesHealthAndTimesAndNeverASecret()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R014
        var summary = Meta(
            "pages_manage_posts",
            ProviderCustodyConnectionInterface.InstagramPublishScope
        );

        var facts = await Interface(CustodyOf(summary)).ListAsync(Guid.NewGuid(), default);

        facts.Select(fact => fact.Connector).Should().Equal("META_FACEBOOK", "META_INSTAGRAM");
        facts
            .Should()
            .OnlyContain(fact =>
                fact.Health == ConnectionHealth.Ok
                && fact.LastVerifiedAt == summary.LastVerifiedAt
                && fact.ExpiresAt == summary.ExpiresAt
                && fact.Scopes!.Contains("pages_manage_posts")
            );

        var response = new RelationshipConnectionsResponse(
            RelationshipConnectionsService.SchemaVersion,
            Guid.NewGuid(),
            [.. facts.Select(RelationshipConnectionsService.View)]
        );
        using var document = JsonDocument.Parse(
            JsonSerializer.Serialize(
                response,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
        var allowedNames = new HashSet<string>
        {
            "schemaVersion",
            "relationshipId",
            "connections",
            "connectionId",
            "connector",
            "accountId",
            "accountName",
            "status",
            "health",
            "scopes",
            "expiresAt",
            "lastVerifiedAt",
        };
        var credential = new Regex(
            "token|secret|password|bearer|vault|credential|customer-connection-|eyJ[A-Za-z0-9_-]{10,}",
            RegexOptions.IgnoreCase
        );
        void Walk(JsonElement element)
        {
            switch (element.ValueKind)
            {
                case JsonValueKind.Object:
                    foreach (var property in element.EnumerateObject())
                    {
                        allowedNames.Should().Contain(property.Name);
                        credential.IsMatch(property.Name).Should().BeFalse(property.Name);
                        Walk(property.Value);
                    }
                    break;
                case JsonValueKind.Array:
                    foreach (var item in element.EnumerateArray())
                        Walk(item);
                    break;
                case JsonValueKind.String:
                    credential.IsMatch(element.GetString()!).Should().BeFalse(element.GetString());
                    break;
            }
        }
        Walk(document.RootElement);
    }

    [Fact]
    public void NoMemberOfTheConnectionInterfaceOrItsFactsReturnsOrNamesAKey()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R015
        var secretLike = new Regex(
            "token|secret|password|key|vault|credential",
            RegexOptions.IgnoreCase
        );

        foreach (var member in typeof(ICustomerConnectionInterface).GetMembers())
            secretLike.IsMatch(member.Name).Should().BeFalse(member.Name);
        foreach (
            var method in typeof(ICustomerConnectionInterface).GetMethods(
                BindingFlags.Public | BindingFlags.Instance
            )
        )
            secretLike.IsMatch(method.ReturnType.ToString()).Should().BeFalse(method.Name);
        foreach (var type in new[] { typeof(ConnectionFacts), typeof(ConnectionFactView) })
        foreach (var property in type.GetProperties())
            secretLike.IsMatch(property.Name).Should().BeFalse($"{type.Name}.{property.Name}");
    }

    private sealed class ListedCustody(IReadOnlyList<ProviderConnectionSummary> rows)
        : IProviderConnectionService
    {
        public Task<IReadOnlyList<ProviderConnectionSummary>> ListAsync(
            Guid tenantId,
            CancellationToken ct
        ) => Task.FromResult(rows);

        public Task<ProviderConnectionStart> StartMetaAsync(
            Guid tenantId,
            Guid actorId,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<ProviderConnectionStart> StartMetaUpgradeAsync(
            Guid tenantId,
            Guid actorId,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<ProviderConnectionSummary> CompleteMetaAsync(
            Guid tenantId,
            Guid actorId,
            ProviderConnectionCallbackRequest request,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task RevokeAsync(
            Guid tenantId,
            Guid actorId,
            Guid connectionId,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<ProviderConnectionPublishResult> PublishAsync(
            Guid tenantId,
            Guid actorId,
            Guid connectionId,
            ProviderConnectionPublishRequest request,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }

    [Fact]
    public async Task SwappingTheCustodyBackendKeepsEveryConnectionReadableThroughTheSameInterface()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R012
        var rows = new[]
        {
            Meta("pages_manage_posts"),
            Meta(
                "pages_manage_posts",
                ProviderCustodyConnectionInterface.InstagramPublishScope
            ) with
            {
                AccountId = "111",
            },
            new ProviderConnectionSummary(
                Guid.NewGuid(),
                "linkedin",
                "EXPIRING",
                "Studio",
                "urn-1",
                ["w_member_social"],
                Now.AddDays(5),
                Now.AddDays(-30),
                Now.AddHours(-1)
            ),
        };
        // The first backend lists newest first (the database), the second in storage order (another store).
        var database = Interface(new ListedCustody(rows.Reverse().ToList()));
        var otherStore = Interface(new ListedCustody(rows));

        var fromDatabase = await database.ListAsync(Guid.NewGuid(), default);
        var fromOtherStore = await otherStore.ListAsync(Guid.NewGuid(), default);

        fromDatabase.Should().BeEquivalentTo(fromOtherStore);
        fromDatabase.Select(fact => fact.ConnectionId).Distinct().Should().HaveCount(3);
        fromDatabase.Should().Contain(fact => fact.Connector == "META_INSTAGRAM");
    }
}

public sealed class WC213RelationshipConnectionsControllerTests
{
    private readonly Guid _tenant = Guid.NewGuid();
    private readonly Guid _otherTenant = Guid.NewGuid();
    private readonly Guid _relationship = Guid.NewGuid();

    private sealed class Gate(Func<PlatformWorkloadContext> signed) : IRelationshipConnectionsGate
    {
        public Task<PlatformWorkloadContext> RequireAsync(
            HttpContext http,
            string route,
            CancellationToken ct
        ) => Task.FromResult(signed());
    }

    private sealed class RefusingGate : IRelationshipConnectionsGate
    {
        public Task<PlatformWorkloadContext> RequireAsync(
            HttpContext http,
            string route,
            CancellationToken ct
        ) => throw new InferenceWorkloadRejectedException();
    }

    private sealed class Relationships(params (Guid Tenant, Guid Relationship)[] known)
        : IRelationshipTenantCheck
    {
        public Task<bool> ExistsAsync(Guid tenantId, Guid relationshipId, CancellationToken ct) =>
            Task.FromResult(known.Contains((tenantId, relationshipId)));
    }

    private sealed class Connections : ICustomerConnectionInterface
    {
        public List<Guid> Asked { get; } = [];

        public Task<IReadOnlyList<ConnectionFacts>> ListAsync(Guid tenantId, CancellationToken ct)
        {
            Asked.Add(tenantId);
            return Task.FromResult<IReadOnlyList<ConnectionFacts>>([
                new ConnectionFacts(
                    Guid.NewGuid(),
                    "META_FACEBOOK",
                    "CONNECTED",
                    "987654321",
                    "Rupali Bridal",
                    ["pages_manage_posts"]
                ),
            ]);
        }

        public Task<ConnectedPost> PublishAsync(
            Guid tenantId,
            Guid actorId,
            Guid connectionId,
            string message,
            string approvalNote,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }

    private RelationshipConnectionsController Controller(
        IRelationshipConnectionsGate gate,
        Connections connections
    ) =>
        new(
            gate,
            new RelationshipConnectionsService(
                new Relationships((_tenant, _relationship)),
                connections
            ),
            NullLogger<RelationshipConnectionsController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };

    private static PlatformWorkloadContext Signed(Guid tenant, Guid relationship) =>
        new("pr-runtime", "RELATIONSHIP_MANAGER", tenant.ToString("D"), relationship.ToString("D"));

    [Fact]
    public async Task ARelationshipOfAnotherTenantIsNotFoundAndAnyOtherCallerIsForbidden()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R023
        var connections = new Connections();

        var foreign = await Controller(
                new Gate(() => Signed(_otherTenant, _relationship)),
                connections
            )
            .ReadAsync(_relationship, default);
        var wrongPath = await Controller(
                new Gate(() => Signed(_tenant, _relationship)),
                connections
            )
            .ReadAsync(Guid.NewGuid(), default);
        var other = await Controller(new RefusingGate(), connections)
            .ReadAsync(_relationship, default);
        var unsigned = await Controller(
                new Gate(() => new PlatformWorkloadContext("pr-runtime", "RELATIONSHIP_MANAGER")),
                connections
            )
            .ReadAsync(_relationship, default);

        Assert.IsType<NotFoundObjectResult>(foreign);
        Assert.IsType<NotFoundObjectResult>(wrongPath);
        Assert.Equal(403, Assert.IsType<ObjectResult>(other).StatusCode);
        Assert.Equal(403, Assert.IsType<ObjectResult>(unsigned).StatusCode);
        connections.Asked.Should().BeEmpty();
    }

    [Fact]
    public async Task TheSignedTenantReadsItsOwnFactsWithoutAnySecret()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R023
        var connections = new Connections();

        var result = await Controller(new Gate(() => Signed(_tenant, _relationship)), connections)
            .ReadAsync(_relationship, default);

        var response = Assert.IsType<RelationshipConnectionsResponse>(
            Assert.IsType<OkObjectResult>(result).Value
        );
        response.RelationshipId.Should().Be(_relationship);
        response
            .Connections.Should()
            .ContainSingle()
            .Which.Scopes.Should()
            .Equal("pages_manage_posts");
        connections.Asked.Should().Equal(_tenant);
    }
}

public sealed class WC213TerminationPurgeTests
{
    private sealed class RecordingPurge : IProviderConnectionPurge
    {
        public List<(Guid Tenant, Guid Relationship)> Calls { get; } = [];
        public bool Fail { get; set; }

        public Task<int> PurgeTenantConnectionsAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        )
        {
            Calls.Add((tenantId, relationshipId));
            return Fail
                ? throw new InvalidOperationException("custody unavailable")
                : Task.FromResult(1);
        }
    }

    private static async Task<(
        EmploymentRelationshipService Service,
        Guid Tenant,
        Guid Relationship,
        Guid Participant
    )> SeedAsync(RecordingPurge purge, bool anotherLiveHire)
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var service = new EmploymentRelationshipService(
            factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance,
            connectionPurge: purge
        );
        var tenant = Guid.NewGuid();
        var participant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        await using var seed = factory.CreateDbContext();
        foreach (
            var (id, live) in new[] { (relationship, true), (Guid.NewGuid(), anotherLiveHire) }
        )
        {
            if (id != relationship && !live)
                continue;
            seed.EmploymentRelationships.Add(
                new EmploymentRelationship
                {
                    RelationshipId = id,
                    TenantId = tenant,
                    AgentInstanceId = Guid.NewGuid(),
                    ProfessionalType = "AGENT",
                    ProfessionalVersion = "1.0.0",
                    AcquisitionMode = "HIRE",
                    EvaluationIntentId = Guid.NewGuid(),
                    InitiatingParticipantId = participant,
                    State = EmploymentRelationshipState.Active,
                }
            );
        }
        seed.RelationshipParticipants.Add(
            new RelationshipParticipant
            {
                TenantId = tenant,
                RelationshipId = relationship,
                ParticipantId = participant,
                Role = RelationshipParticipantRole.Employer,
                Status = "ACTIVE",
                BoundEvidenceId = Guid.NewGuid(),
            }
        );
        await seed.SaveChangesAsync();
        return (service, tenant, relationship, participant);
    }

    private static Task<EmploymentRelationship?> TerminateAsync(
        EmploymentRelationshipService service,
        Guid tenant,
        Guid relationship,
        Guid participant
    ) =>
        service.TransitionAsync(
            tenant,
            relationship,
            participant,
            RelationshipParticipantRole.Employer,
            EmploymentRelationshipState.Terminated,
            Guid.NewGuid(),
            false,
            CancellationToken.None
        );

    [Fact]
    public async Task TerminatingTheLastLiveHirePurgesTheCustomersConnections()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R011
        var purge = new RecordingPurge();
        var (service, tenant, relationship, participant) = await SeedAsync(
            purge,
            anotherLiveHire: false
        );

        var terminated = await TerminateAsync(service, tenant, relationship, participant);

        terminated!.State.Should().Be(EmploymentRelationshipState.Terminated);
        purge.Calls.Should().Equal((tenant, relationship));
    }

    [Fact]
    public async Task ACustomerWhoStillHasAnotherLiveHireKeepsItsConnections()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R011
        var purge = new RecordingPurge();
        var (service, tenant, relationship, participant) = await SeedAsync(
            purge,
            anotherLiveHire: true
        );

        await TerminateAsync(service, tenant, relationship, participant);

        purge.Calls.Should().BeEmpty();
    }

    [Fact]
    public async Task AFailedPurgeNeverUndoesTheTermination()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R011
        var purge = new RecordingPurge { Fail = true };
        var (service, tenant, relationship, participant) = await SeedAsync(
            purge,
            anotherLiveHire: false
        );

        var terminated = await TerminateAsync(service, tenant, relationship, participant);

        terminated!.State.Should().Be(EmploymentRelationshipState.Terminated);
        purge.Calls.Should().HaveCount(1);
    }
}

public sealed class WC213ConnectionEventsPostgresTests(ProviderConnectionServiceFixture fixture)
    : IClassFixture<ProviderConnectionServiceFixture>
{
    private const string AppSecretJson =
        """{"appId":"1234567890","appSecret":"synthetic-app-secret-value"}""";
    private readonly Guid _tenant = Guid.NewGuid();
    private readonly Guid _actor = Guid.NewGuid();
    private readonly Vault _vault = new();
    private readonly Graph _graph = new();

    private ProviderConnectionService Service(ConnectionEventOptions? events)
    {
        _vault.Secrets["provider-meta-ref"] = AppSecretJson;
        return new ProviderConnectionService(
            Factory(),
            _vault,
            new Resolver(),
            _graph,
            new MetaConnectionOptions
            {
                GraphVersion = "v99.0",
                RedirectUri = "https://app.waooaw.test/api/provider-connections/meta/callback",
            },
            TimeProvider.System,
            NullLogger<ProviderConnectionService>.Instance,
            events
        );
    }

    private PooledDbContextFactory<CustomerConnectionsDbContext> Factory() =>
        new(
            new DbContextOptionsBuilder<CustomerConnectionsDbContext>()
                .UseNpgsql(fixture.AppConnectionString)
                .Options
        );

    private static ConnectionEventOptions On => new() { Enabled = true };

    private static string StateOf(ProviderConnectionStart start) =>
        System.Web.HttpUtility.ParseQueryString(new Uri(start.AuthorizationUrl).Query)["state"]!;

    private static string[] ScopesOf(ProviderConnectionStart start) =>
        System.Web.HttpUtility.ParseQueryString(new Uri(start.AuthorizationUrl).Query)[
            "scope"
        ]!.Split(',');

    private async Task<ProviderConnectionSummary> CompleteAsync(
        ProviderConnectionService service,
        ProviderConnectionStart start,
        Guid? tenant = null
    ) =>
        await service.CompleteMetaAsync(
            tenant ?? _tenant,
            _actor,
            new ProviderConnectionCallbackRequest("auth-code-1", StateOf(start)),
            default
        );

    private async Task<ProviderConnectionSummary> ConnectAsync(
        ProviderConnectionService service,
        Guid? tenant = null
    ) =>
        await CompleteAsync(
            service,
            await service.StartMetaAsync(tenant ?? _tenant, _actor, default),
            tenant
        );

    private async Task<
        List<(string Change, string Reason, string Scopes, Guid? Relationship)>
    > EventsAsync(Guid tenant)
    {
        await using var connection = new NpgsqlConnection(fixture.Database.ConnectionString);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            "SELECT change, reason_code, array_to_string(scopes_now, ','), relationship_id FROM business.connection_events_outbox WHERE tenant_id = @tenant ORDER BY occurred_at, event_id",
            connection
        );
        command.Parameters.AddWithValue("tenant", tenant);
        var rows = new List<(string, string, string, Guid?)>();
        await using var reader = await command.ExecuteReaderAsync();
        while (await reader.ReadAsync())
            rows.Add(
                (
                    reader.GetString(0),
                    reader.GetString(1),
                    reader.GetString(2),
                    reader.IsDBNull(3) ? null : reader.GetGuid(3)
                )
            );
        return rows;
    }

    private Task<long> CountAsync(string table, Guid tenant) =>
        fixture.Database.ScalarAsync<long>(
            $"SELECT count(*) FROM business.{table} WHERE tenant_id = '{tenant}'"
        );

    [Fact]
    public async Task ARevokeWritesTheConnectionChangedEventInTheSameTransaction()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017
        var service = Service(On);
        var connection = await ConnectAsync(service);

        await service.RevokeAsync(_tenant, _actor, connection.Id, default);

        var events = await EventsAsync(_tenant);
        events
            .Select(e => (e.Change, e.Reason))
            .Should()
            .Equal(("GRANTED", "GRANTED"), ("REVOKED", "OWNER_REVOKED"));
        events[^1].Scopes.Should().BeEmpty();
        (await CountAsync("customer_provider_connections", _tenant)).Should().Be(1);
        (
            await fixture.Database.ScalarAsync<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{connection.Id}'"
            )
        )
            .Should()
            .Be("REVOKED");
    }

    [Fact]
    public async Task ARolledBackRevokeLeavesNoEvent()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017
        var service = Service(On);
        var connection = await ConnectAsync(service);
        var before = (await EventsAsync(_tenant)).Count;

        await using (var db = Factory().CreateDbContext())
        {
            await using var transaction = await db.Database.BeginTransactionAsync();
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"SELECT set_config('app.current_tenant_id', {_tenant.ToString("D")}, true)"
            );
            var row = await db.Connections.AsNoTracking().SingleAsync(c => c.Id == connection.Id);
            var now = DateTimeOffset.UtcNow;
            await db
                .Connections.Where(c => c.Id == row.Id)
                .ExecuteUpdateAsync(set =>
                    set.SetProperty(c => c.Status, CustomerConnectionStatuses.Revoked)
                        .SetProperty(c => c.RevokedAt, now)
                );
            ConnectionEventPublisher.Stage(
                db,
                On,
                row,
                ConnectionChanges.Revoked,
                ConnectionReasons.OwnerRevoked,
                now
            );
            await db.SaveChangesAsync();
            (await db.ConnectionEvents.CountAsync()).Should().Be(before + 1);

            await transaction.RollbackAsync();
        }

        (await EventsAsync(_tenant)).Should().HaveCount(before);
        (
            await fixture.Database.ScalarAsync<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{connection.Id}'"
            )
        )
            .Should()
            .Be("CONNECTED");
    }

    [Fact]
    public async Task WithTheSwitchOffNoEventIsWritten()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017
        var service = Service(events: null);
        var connection = await ConnectAsync(service);

        await service.RevokeAsync(_tenant, _actor, connection.Id, default);

        (await EventsAsync(_tenant)).Should().BeEmpty();
    }

    [Fact]
    public async Task APublishRefusalSetsNeedsRepairOnceAndIsNotRetried()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R022
        var service = Service(On);
        var connection = await ConnectAsync(service);
        _graph.PublishFailure = MetaGraphFailure.AuthRejected;
        var request = new ProviderConnectionPublishRequest("hello", true, "approved by the owner");

        var first = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.PublishAsync(_tenant, _actor, connection.Id, request, default)
        );
        var second = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.PublishAsync(_tenant, _actor, connection.Id, request, default)
        );

        first.Code.Should().Be("CONNECTION_NEEDS_REPAIR");
        second.Code.Should().Be("CONNECTION_NEEDS_REPAIR");
        _graph.PublishCalls.Should().Be(1);
        (await service.ListAsync(_tenant, default)).Single().Status.Should().Be("NEEDS_REPAIR");
        (await EventsAsync(_tenant))
            .Select(e => (e.Change, e.Reason))
            .Should()
            .Equal(("GRANTED", "GRANTED"), ("NEEDS_REPAIR", "PROVIDER_REFUSED"));
    }

    [Fact]
    public async Task InstagramScopesAreRequestedOnlyThroughTheExplicitReConsentStep()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R026
        var service = Service(On);
        var custody = new ProviderCustodyConnectionInterface(
            service,
            new Mock<ISocialConnectionService>().Object
        );

        var instagram = new[] { "instagram_basic", "instagram_content_publish" };
        var plain = await service.StartMetaAsync(_tenant, _actor, default);
        ScopesOf(plain).Should().Equal(MetaConnectionOptions.Scopes);
        var connected = await CompleteAsync(service, plain);
        connected.Scopes.Should().Equal(MetaConnectionOptions.Scopes);
        (await custody.ListAsync(_tenant, default))
            .Select(f => f.Connector)
            .Should()
            .Equal("META_FACEBOOK");

        var upgrade = await service.StartMetaUpgradeAsync(_tenant, _actor, default);
        ScopesOf(upgrade).Should().Contain(instagram);
        ScopesOf(upgrade).Should().Contain(MetaConnectionOptions.Scopes);
        StateOf(upgrade).Should().NotBe(StateOf(plain));
        var upgraded = await CompleteAsync(service, upgrade);
        upgraded.Id.Should().Be(connected.Id);
        upgraded.Scopes.Should().Contain(instagram);
        (await custody.ListAsync(_tenant, default))
            .Select(f => f.Connector)
            .Should()
            .Equal("META_FACEBOOK", "META_INSTAGRAM");

        // A plain reconnect asks for the base scopes only, so it drops the Instagram scopes again and says so.
        var reconnected = await ConnectAsync(service);
        reconnected.Scopes.Should().Equal(MetaConnectionOptions.Scopes);
        (await EventsAsync(_tenant))
            .Select(e => (e.Change, e.Reason))
            .Should()
            .Equal(
                ("GRANTED", "GRANTED"),
                ("GRANTED", "SCOPE_GRANTED"),
                ("GRANTED", "SCOPE_REDUCED")
            );
    }

    [Fact]
    public async Task TerminationPurgeRemovesTheSecretsAndRowsOfOneTenantOnly()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R011
        var service = Service(On);
        var otherTenant = Guid.NewGuid();
        var mine = await ConnectAsync(service);
        var theirs = await ConnectAsync(service, otherTenant);
        var relationship = Guid.NewGuid();

        var removed = await service.PurgeTenantConnectionsAsync(_tenant, relationship, default);

        removed.Should().Be(1);
        (await CountAsync("customer_provider_connections", _tenant)).Should().Be(0);
        (await CountAsync("customer_provider_connections", otherTenant)).Should().Be(1);
        _vault.Deleted.Should().Contain($"customer-connection-{mine.Id}");
        _vault.Deleted.Should().NotContain($"customer-connection-{theirs.Id}");
        var last = (await EventsAsync(_tenant)).Last();
        last.Change.Should().Be("REVOKED");
        last.Reason.Should().Be("OWNER_REVOKED");
        last.Scopes.Should().BeEmpty();
        last.Relationship.Should().Be(relationship);
        (await service.PurgeTenantConnectionsAsync(_tenant, relationship, default)).Should().Be(0);
    }

    private sealed class Sink : IConnectionEventSink
    {
        public List<ConnectionChangedEvent> Delivered { get; } = [];
        public bool Fail { get; set; }

        public Task DeliverAsync(ConnectionChangedEvent message, CancellationToken ct)
        {
            if (Fail)
                throw new HttpRequestException("receiver unavailable");
            Delivered.Add(message);
            return Task.CompletedTask;
        }
    }

    [Fact]
    public async Task TheDispatcherDeliversEachRowAtLeastOnceInOrderAndMarksItDelivered()
    {
        // Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017
        var service = Service(On);
        var connection = await ConnectAsync(service);
        await service.RevokeAsync(_tenant, _actor, connection.Id, default);
        var sink = new Sink { Fail = true };
        var dispatcher = new ConnectionEventDispatcher(
            Factory(),
            sink,
            On,
            NullLogger<ConnectionEventDispatcher>.Instance
        );

        var failed = await dispatcher.RunOnceAsync(default);
        failed.Failed.Should().Be(1);
        (await CountUndeliveredAsync(_tenant)).Should().Be(2);

        sink.Fail = false;
        var delivered = await dispatcher.RunOnceAsync(default);

        delivered.Failed.Should().Be(0);
        var mine = sink.Delivered.Where(e => e.TenantId == _tenant).ToList();
        mine.Select(e => e.Change).Should().Equal("GRANTED", "REVOKED");
        mine.Select(e => e.EventId).Should().OnlyHaveUniqueItems();
        mine.Should()
            .OnlyContain(e => e.EventType == "connection.changed" && e.SchemaVersion == "1.0.0");
        (await CountUndeliveredAsync(_tenant)).Should().Be(0);
        (await dispatcher.RunOnceAsync(default)).Delivered.Should().Be(0);
    }

    private Task<long> CountUndeliveredAsync(Guid tenant) =>
        fixture.Database.ScalarAsync<long>(
            $"SELECT count(*) FROM business.connection_events_outbox WHERE tenant_id = '{tenant}' AND delivered_at IS NULL"
        );

    private sealed class Resolver : IProviderCredentialResolver
    {
        public Task<ResolvedProviderCredential?> ResolveAsync(
            string providerName,
            CancellationToken ct
        ) =>
            Task.FromResult<ResolvedProviderCredential?>(
                providerName == "meta" ? new("meta", "provider-meta-ref", "v1", "bearer") : null
            );
    }

    private sealed class Vault : ISecretVault
    {
        private int _counter;

        public Dictionary<string, string> Secrets { get; } = [];
        public List<string> Deleted { get; } = [];

        public Task<string> SetSecretAsync(string secretName, string value, CancellationToken ct)
        {
            Secrets[secretName] = value;
            return Task.FromResult($"version{++_counter:D8}");
        }

        public Task<string?> GetSecretAsync(
            string secretName,
            string? version,
            CancellationToken ct
        ) => Task.FromResult(Secrets.GetValueOrDefault(secretName));

        public Task DeleteSecretAsync(string secretName, CancellationToken ct)
        {
            Deleted.Add(secretName);
            Secrets.Remove(secretName);
            return Task.CompletedTask;
        }
    }

    private sealed class Graph : IMetaGraphClient
    {
        public MetaGraphFailure? PublishFailure { get; set; }
        public int PublishCalls { get; private set; }

        public Task<IReadOnlyList<MetaPost>> ReadPagePostsAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        ) => Task.FromResult<IReadOnlyList<MetaPost>>([]);

        public Task<IReadOnlyList<MetaPost>> ReadInstagramMediaAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        ) => Task.FromResult<IReadOnlyList<MetaPost>>([]);

        public Task<string> ExchangeCodeAsync(
            string appId,
            string appSecret,
            string redirectUri,
            string code,
            CancellationToken ct
        ) => Task.FromResult("synthetic-short-token");

        public Task<string> ExtendUserTokenAsync(
            string appId,
            string appSecret,
            string userToken,
            CancellationToken ct
        ) => Task.FromResult("synthetic-user-token");

        public Task<IReadOnlyList<MetaPage>> ListPagesAsync(
            string userToken,
            CancellationToken ct
        ) =>
            Task.FromResult<IReadOnlyList<MetaPage>>([
                new("987654321", "Synthetic Page", "synthetic-page-token"),
            ]);

        public Task<string> PublishAsync(
            string pageId,
            string pageToken,
            string message,
            CancellationToken ct
        )
        {
            PublishCalls++;
            if (PublishFailure is { } failure)
                throw new MetaGraphException(failure);
            return Task.FromResult("987654321_555");
        }
    }
}
