// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R027, WC217-R028, WC217-R029, WC217-R030, WC217-R043, WC217-R044
// Constitutional basis: C-023, C-059, C-063

using System.Reflection;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Web;
using FluentAssertions;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Google;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.GoogleFamily;

public sealed class GoogleConnectionServiceTests
{
    [Fact]
    public async Task StartAsksForExactlyOneScopeGroupOnGoogleOwnScreenAndNothingSilently()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R027
        var harness = new GoogleConnectionHarness();
        var service = harness.Build();

        var start = await service.StartAsync(
            harness.Tenant,
            harness.Actor,
            GoogleScopeGroups.BusinessProfile,
            default
        );

        var url = new Uri(start.AuthorizationUrl);
        url.Host.Should().Be("accounts.google.com");
        var scope = HttpUtility.ParseQueryString(url.Query)["scope"];
        scope.Should().Be(GoogleScopeGroups.ScopeFor(GoogleScopeGroups.BusinessProfile));
        scope.Should().NotContain(GoogleScopeGroups.ScopeFor(GoogleScopeGroups.SearchConsole));
        scope.Should().NotContain(GoogleScopeGroups.ScopeFor(GoogleScopeGroups.Analytics));
        harness.OAuth.ExchangeCalls.Should().Be(0);
        harness.Vault.Written.Should().BeEmpty();

        var unknown = async () =>
            await service.StartAsync(harness.Tenant, harness.Actor, "ADS", default);
        (await unknown.Should().ThrowAsync<ProviderConnectionException>())
            .Which.Code.Should()
            .Be("CONNECTION_INVALID");
    }

    [Fact]
    public async Task EachScopeGroupIsAnOwnStepAndReadinessNeverRequestsOne()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R027, WC217-R044
        var harness = new GoogleConnectionHarness();
        var service = harness.Build();
        var facts = await harness.ConnectAsync(service);
        facts.ScopeGroups.Should().Equal(GoogleScopeGroups.BusinessProfile);

        var readiness = GoogleReadinessEvaluator.Evaluate(facts, GoogleScopeGroups.SearchConsole);

        readiness.State.Should().Be("SCOPE_UPGRADE_NEEDED");
        readiness.Prompt.Should().Be(GoogleReadinessEvaluator.UpgradePrompt);
        harness.OAuth.ExchangeCalls.Should().Be(1);
        (await service.GetFactsAsync(harness.Tenant, default))!
            .ScopeGroups.Should()
            .Equal(GoogleScopeGroups.BusinessProfile);

        // The second group is its own owner step; Google reports the earlier grant too (incremental authorization).
        harness.OAuth.GrantedScopes =
        [
            GoogleScopeGroups.ScopeFor(GoogleScopeGroups.BusinessProfile),
            GoogleScopeGroups.ScopeFor(GoogleScopeGroups.SearchConsole),
        ];
        var upgraded = await harness.ConnectAsync(service, GoogleScopeGroups.SearchConsole);
        upgraded
            .ScopeGroups.Should()
            .Equal(GoogleScopeGroups.BusinessProfile, GoogleScopeGroups.SearchConsole);
        upgraded.ConnectionId.Should().Be(facts.ConnectionId);
    }

    [Fact]
    public void NoConnectionReadsNeedsConnectionAndARepairReadsNeedsRepair()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R044
        GoogleReadinessEvaluator
            .Evaluate(null, GoogleScopeGroups.BusinessProfile)
            .Should()
            .Be(new GoogleReadiness("NEEDS_CONNECTION", null));
        GoogleReadinessEvaluator
            .Evaluate(
                GbpTestData.ReadyFacts(health: ConnectionHealth.NeedsRepair),
                GoogleScopeGroups.BusinessProfile
            )
            .State.Should()
            .Be("NEEDS_REPAIR");
        GoogleReadinessEvaluator
            .Evaluate(GbpTestData.ReadyFacts(), GoogleScopeGroups.BusinessProfile)
            .State.Should()
            .Be("READY");
    }

    [Fact]
    public async Task InvalidGrantSetsNeedsRepairAndIsNeverRetried()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R027
        var harness = new GoogleConnectionHarness();
        var service = harness.Build();
        await harness.ConnectAsync(service);
        harness.OAuth.VerifyFailure = GoogleOAuthFailure.InvalidGrant;

        (await service.VerifyAsync(harness.Tenant, default))
            .Should()
            .Be(GoogleCheckOutcome.NeedsRepair);
        var facts = (await service.GetFactsAsync(harness.Tenant, default))!;

        facts.Status.Should().Be(CustomerConnectionStatuses.NeedsRepair);
        facts.Health.Should().Be(ConnectionHealth.NeedsRepair);
        (await service.VerifyAsync(harness.Tenant, default))
            .Should()
            .Be(GoogleCheckOutcome.Skipped);
        harness.OAuth.VerifyCalls.Should().Be(1);
    }

    [Fact]
    public async Task FactsCarryGroupsReviewStatusAndApiAccessAndNeverAKeyTokenOrVaultPath()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R028
        var harness = new GoogleConnectionHarness();
        var service = harness.Build(
            businessProfileReview: GoogleReviewStatuses.TestingOnly,
            apiAccess: GoogleApiAccess.Quota0
        );
        var facts = await harness.ConnectAsync(service);
        await service.RecordLocationsAsync(
            harness.Tenant,
            [new GoogleLocationInput("locations/1", "d1")],
            default
        );

        var response = await new RelationshipConnectionsService(
            new KnownRelationship(),
            new NoOtherConnections(),
            service
        ).ReadAsync(harness.Tenant, Guid.NewGuid(), default);

        var entry = response!.Connections.Single();
        entry.Connector.Should().Be("GOOGLE");
        entry.ScopeGroups!.Should().Equal(GoogleScopeGroups.BusinessProfile);
        entry.ReviewStatus![GoogleScopeGroups.BusinessProfile].Should().Be("TESTING_ONLY");
        entry.ApiAccess.Should().Be("QUOTA_0");
        entry
            .Locations!.Should()
            .ContainSingle()
            .Which.Should()
            .Be(new GoogleLocationView("locations/1", 1));
        // A testing-mode grant ends after 7 days.
        facts
            .ExpiresAt.Should()
            .Be(harness.Clock.Now + GoogleConnectionService.TestingTokenLifetime);

        var credential = new Regex(
            "token|secret|password|bearer|vault|credential|customer-connection-|eyJ[A-Za-z0-9_-]{10,}",
            RegexOptions.IgnoreCase
        );
        using var document = JsonDocument.Parse(
            JsonSerializer.Serialize(
                response,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
        var allowed = new HashSet<string>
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
            "scopeGroups",
            "reviewStatus",
            "apiAccess",
            "locations",
            "ref",
            "version",
            GoogleScopeGroups.BusinessProfile,
        };
        void Walk(JsonElement element)
        {
            switch (element.ValueKind)
            {
                case JsonValueKind.Object:
                    foreach (var property in element.EnumerateObject())
                    {
                        allowed.Should().Contain(property.Name);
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
        document.RootElement.GetRawText().Should().NotContain(GoogleTestOAuth.RefreshToken);
    }

    [Fact]
    public async Task EachLocationIsASeparateVersionedReferenceInsideTheOneConnection()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R029
        var harness = new GoogleConnectionHarness();
        var service = harness.Build();
        var connected = await harness.ConnectAsync(service);

        await service.RecordLocationsAsync(
            harness.Tenant,
            [
                new GoogleLocationInput("locations/1", "a"),
                new GoogleLocationInput("locations/2", "b"),
            ],
            default
        );
        var facts = await service.RecordLocationsAsync(
            harness.Tenant,
            [
                new GoogleLocationInput("locations/1", "a2"),
                new GoogleLocationInput("locations/2", "b"),
            ],
            default
        );

        facts.ConnectionId.Should().Be(connected.ConnectionId);
        facts
            .Locations.Select(l => (l.Ref, l.Version))
            .Should()
            .Equal(("locations/1", 2), ("locations/2", 1));
    }

    [Fact]
    public async Task ConnectRefusesAndStoresNothingWhileCustodyIsNotDecided()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R030
        var harness = new GoogleConnectionHarness();
        var service = harness.Build(custodyDecided: false);

        var start = async () =>
            await service.StartAsync(
                harness.Tenant,
                harness.Actor,
                GoogleScopeGroups.BusinessProfile,
                default
            );
        var complete = async () =>
            await service.CompleteAsync(
                harness.Tenant,
                harness.Actor,
                new ProviderConnectionCallbackRequest("auth-code-1", new string('a', 40)),
                default
            );

        (await start.Should().ThrowAsync<ProviderConnectionException>())
            .Which.Code.Should()
            .Be(GoogleCodes.CustodyNotDecided);
        (await complete.Should().ThrowAsync<ProviderConnectionException>())
            .Which.Code.Should()
            .Be(GoogleCodes.CustodyNotDecided);
        harness.Vault.Written.Should().BeEmpty();
        harness.OAuth.ExchangeCalls.Should().Be(0);
        (await service.GetFactsAsync(harness.Tenant, default)).Should().BeNull();
        (await service.VerifyAsync(harness.Tenant, default))
            .Should()
            .Be(GoogleCheckOutcome.Skipped);
        harness.OAuth.VerifyCalls.Should().Be(0);
    }

    [Fact]
    public void AnAbsentOrUnreadableSettingMeansNoLiveTokenAndTheStricterValues()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R030, WC217-R045
        var absent = GoogleOptions.From(new ConfigurationBuilder().Build());
        var garbled = GoogleOptions.From(
            new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        ["Google:CustodyDecided"] = "yes please",
                        ["Google:BusinessProfileApiAccess"] = "approved-ish",
                        ["Google:ReviewStatus:BUSINESS_PROFILE"] = "SOON",
                        ["GbpExecutor:EditsPerMinute"] = "500",
                    }
                )
                .Build()
        );

        foreach (var options in new[] { absent, garbled })
        {
            options.CustodyDecided.Should().BeFalse();
            options.PublicationEnabled.Should().BeFalse();
            options.GbpExecutorEnabled.Should().BeFalse();
            options.BusinessProfileApiAccess.Should().Be("QUOTA_0");
            options.ReviewStatusOf(GoogleScopeGroups.BusinessProfile).Should().Be("NOT_SUBMITTED");
        }
        garbled.EditsPerMinute.Should().BeLessThan(GoogleOptions.ProviderEditLimitPerMinute);
    }

    [Fact]
    public async Task TheRefreshTokenLivesOnlyInTheVaultAndIsNeverLoggedOrReturned()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R043
        var harness = new GoogleConnectionHarness();
        var service = harness.Build();

        var facts = await harness.ConnectAsync(service);
        await service.VerifyAsync(harness.Tenant, default);
        await service.RevokeAsync(harness.Tenant, harness.Actor, default);

        harness.Log.Messages.Should().NotBeEmpty();
        harness.Log.Messages.Should().NotContain(m => m.Contains(GoogleTestOAuth.RefreshToken));
        JsonSerializer.Serialize(facts).Should().NotContain(GoogleTestOAuth.RefreshToken);
        harness
            .Vault.Secrets.Keys.Should()
            .NotContain(ProviderSecretNames.ForConnection(facts.ConnectionId));
        (await harness.Store.FindActiveAsync(harness.Tenant, default)).Should().BeNull();
    }

    [Fact]
    public void NoMemberOfAGoogleFamilyInterfaceReturnsOrNamesAKey()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R043
        var secretLike = new Regex(
            "token|secret|password|key|vault|credential|bearer",
            RegexOptions.IgnoreCase
        );
        var interfaces = new[]
        {
            typeof(IGoogleProfileConnection),
            typeof(IGoogleConnectionService),
            typeof(IGoogleBusinessClient),
            typeof(IGoogleBusinessReader),
            typeof(IGbpOwnerNotifier),
        };
        foreach (var type in interfaces.SelectMany(i => new[] { i }.Concat(i.GetInterfaces())))
        foreach (var method in type.GetMethods())
        {
            secretLike.IsMatch(method.Name).Should().BeFalse($"{type.Name}.{method.Name}");
            secretLike
                .IsMatch(method.ReturnType.ToString())
                .Should()
                .BeFalse($"{type.Name}.{method.Name}");
        }
        foreach (
            var type in new[]
            {
                typeof(GoogleConnectionFacts),
                typeof(GoogleLocationRef),
                typeof(GoogleLocationView),
                typeof(GbpWriteReceipt),
                typeof(GbpFieldReadback),
                typeof(GbpPostReadback),
                typeof(GbpReviewReadback),
                typeof(GoogleCallContext),
                typeof(ConnectionFactView),
            }
        )
        foreach (var property in type.GetProperties(BindingFlags.Public | BindingFlags.Instance))
            secretLike.IsMatch(property.Name).Should().BeFalse($"{type.Name}.{property.Name}");
    }

    [Fact]
    public void TheGoogleSourceHoldsNoSecretPatternAndNamesNoAgent()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R043
        var secret = new Regex(
            "ya29\\.|1//0[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}|GOCSPX-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{10,}\\."
        );
        var agentName = new Regex("\\bDMA\\b|digital marketing", RegexOptions.IgnoreCase);
        var folder = Path.Combine(RepositoryPaths.Root(), "src/business-platform/Services/Google");

        var files = Directory.EnumerateFiles(folder, "*.cs").ToList();

        files.Should().NotBeEmpty();
        foreach (var file in files)
        foreach (var line in File.ReadAllLines(file))
        {
            secret.IsMatch(line).Should().BeFalse(file);
            // A spec path in a header comment line may carry the agent's path prefix; nothing else may name it.
            if (!line.StartsWith("// Implements:", StringComparison.Ordinal))
                agentName.IsMatch(line).Should().BeFalse($"{file}: {line}");
        }
    }

    private sealed class KnownRelationship : IRelationshipTenantCheck
    {
        public Task<bool> ExistsAsync(Guid tenantId, Guid relationshipId, CancellationToken ct) =>
            Task.FromResult(true);
    }

    private sealed class NoOtherConnections : ICustomerConnectionInterface
    {
        public Task<IReadOnlyList<ConnectionFacts>> ListAsync(
            Guid tenantId,
            CancellationToken ct
        ) => Task.FromResult<IReadOnlyList<ConnectionFacts>>([]);

        public Task<ConnectedPost> PublishAsync(
            Guid tenantId,
            Guid actorId,
            Guid connectionId,
            string message,
            string approvalNote,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }
}
