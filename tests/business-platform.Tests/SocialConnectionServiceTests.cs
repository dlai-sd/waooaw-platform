// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001 to WC199-R016, WC199-R019
// constitutional_basis: C-023, C-059, C-063, C-083, C-084

using System.Text.Json;
using FluentAssertions;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Moq;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class SocialConnectionServiceTests(ProviderConnectionServiceFixture fixture)
    : IClassFixture<ProviderConnectionServiceFixture>
{
    private const string ClientSecret = "synthetic-google-client-secret";
    private const string RefreshToken = "synthetic-refresh-token-value";
    private const string AccessToken = "synthetic-access-token-value";
    private const string LinkedInToken = "synthetic-linkedin-token-value";
    private const string PageToken = "synthetic-page-token-value";
    private const string ApiKey = "synthetic-public-api-key";

    private readonly Guid _tenant = Guid.NewGuid();
    private readonly Guid _actor = Guid.NewGuid();
    private readonly FakeVault _vault = new();
    private readonly FakeYouTube _youtube = new();
    private readonly FakeLinkedIn _linkedin = new();
    private readonly FakeMeta _meta = new();
    private readonly RecordingNotifier _notifier = new();
    private readonly CapturingLogger _logger = new();
    private readonly SocialConnectionOptions _options = new();
    private readonly PooledDbContextFactory<CustomerConnectionsDbContext> _factory = new(
        new DbContextOptionsBuilder<CustomerConnectionsDbContext>()
            .UseNpgsql(fixture.AppConnectionString)
            .Options
    );

    private SocialConnectionService Service(bool verified = true)
    {
        _vault.Secrets["provider-youtube-ref"] =
            $$"""{"clientId":"synthetic-client.apps.example","clientSecret":"{{ClientSecret}}"}""";
        _vault.Secrets["provider-linkedin-ref"] =
            """{"clientId":"synthetic-linkedin-client","clientSecret":"synthetic-linkedin-secret"}""";
        _vault.Secrets["provider-youtube-api-ref"] = ApiKey;
        _vault.Secrets["provider-meta-ref"] =
            """{"appId":"1234567890","appSecret":"synthetic-meta-secret"}""";
        var ledger = new SocialCallLedger(_factory, TimeProvider.System);
        var registry = new SocialPlatformRegistry([
            new FacebookAdapter(_meta),
            new InstagramAdapter(_meta),
            new YouTubeAdapter(
                _youtube,
                new YouTubeConnectionOptions
                {
                    RedirectUri =
                        "https://app.waooaw.test/api/provider-connections/youtube/callback",
                    VerificationRecorded = verified,
                }
            ),
            new LinkedInAdapter(
                _linkedin,
                new LinkedInConnectionOptions
                {
                    RedirectUri =
                        "https://app.waooaw.test/api/provider-connections/linkedin/callback",
                    Offered = true,
                }
            ),
        ]);
        var connections = new ProviderConnectionService(
            _factory,
            _vault,
            new FakeResolver(),
            _meta,
            new MetaConnectionOptions { GraphVersion = "v99.0" },
            TimeProvider.System,
            new NullLogger<ProviderConnectionService>()
        );
        return new SocialConnectionService(
            ledger,
            _vault,
            new FakeResolver(),
            registry,
            connections,
            _options,
            TimeProvider.System,
            _logger
        );
    }

    private SocialConnectionHealthRunner Runner(SocialConnectionService service) =>
        new(_factory, service, _notifier, _options, new NullLogger<SocialConnectionHealthRunner>());

    private static string StateOf(ProviderConnectionStart start) =>
        System.Web.HttpUtility.ParseQueryString(new Uri(start.AuthorizationUrl).Query)["state"]!;

    private async Task<ProviderConnectionSummary> ConnectAsync(
        SocialConnectionService service,
        string platform
    )
    {
        var start = await service.StartAsync(_tenant, _actor, platform, default);
        return await service.CompleteAsync(
            _tenant,
            _actor,
            platform,
            new("auth-code-1", StateOf(start)),
            default
        );
    }

    private Task<T> Scalar<T>(string sql) => fixture.Database.ScalarAsync<T>(sql);

    // ── YouTube: connect, test, verify again, repair, disconnect ──

    [Fact]
    public async Task YouTubeStartAsksForLastingReadOnlyAccessAndStoresOnlyTheStateDigest()
    {
        var start = await Service().StartAsync(_tenant, _actor, "youtube", default);

        var url = new Uri(start.AuthorizationUrl);
        url.Host.Should().Be("accounts.google.com");
        var query = System.Web.HttpUtility.ParseQueryString(url.Query);
        query["access_type"].Should().Be("offline");
        query["prompt"].Should().Be("consent");
        query["scope"].Should().Be("https://www.googleapis.com/auth/youtube.readonly");
        start.AuthorizationUrl.Should().NotContain(ClientSecret);
        (
            await Scalar<string>(
                $"SELECT string_agg(state_hash, ',') FROM business.provider_connection_states WHERE tenant_id = '{_tenant}'"
            )
        )
            .Should()
            .NotContain(StateOf(start))
            .And.MatchRegex("^[0-9a-f]{64}$");
    }

    [Fact]
    public async Task YouTubeIsNotOfferedUntilGoogleVerificationIsRecorded()
    {
        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            Service(verified: false).StartAsync(_tenant, _actor, "youtube", default)
        );

        failure.Code.Should().Be("CONNECTION_NOT_OFFERED");
        var platforms = await Service(verified: false).PlatformsAsync(default);
        platforms.Single(p => p.Platform == "youtube").Offered.Should().BeFalse();
        platforms.Single(p => p.Platform == "linkedin").Offered.Should().BeTrue();
    }

    [Fact]
    public async Task CallbackKeepsTheRefreshTokenOnlyInTheVaultAndReturnsNoSecrets()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");

        summary.Provider.Should().Be("youtube");
        summary.Status.Should().Be("CONNECTED");
        summary.AccountId.Should().Be("UCsyntheticchannel0000001");
        JsonDocument
            .Parse(_vault.Secrets[$"customer-connection-{summary.Id}"])
            .RootElement.GetProperty("refreshToken")
            .GetString()
            .Should()
            .Be(RefreshToken);
        (JsonSerializer.Serialize(summary) + _logger.Text)
            .Should()
            .NotContain(RefreshToken)
            .And.NotContain(AccessToken)
            .And.NotContain(ClientSecret);
        (
            await Scalar<string>(
                $"SELECT row_to_json(c)::text FROM business.customer_provider_connections c WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .NotContain(RefreshToken)
            .And.NotContain(ClientSecret);
    }

    [Fact]
    public async Task ReconnectingTheSameChannelKeepsOneConnection()
    {
        var service = Service();
        var first = await ConnectAsync(service, "youtube");
        var second = await ConnectAsync(service, "youtube");

        second.Id.Should().Be(first.Id);
    }

    [Fact]
    public async Task AGoogleAccountWithoutAChannelIsToldSoInPlainWordsAndNothingIsStored()
    {
        _youtube.NoChannel = true;
        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            ConnectAsync(Service(), "youtube")
        );

        failure.Code.Should().Be("CONNECTION_NO_ACCOUNT");
        failure.Message.Should().Contain("no YouTube channel");
        _vault.Secrets.Keys.Should().NotContain(k => k.StartsWith("customer-connection-"));
    }

    [Fact]
    public async Task AGrantWithoutLastingAccessIsRefused()
    {
        _youtube.RefreshTokenToIssue = null;
        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            ConnectAsync(Service(), "youtube")
        );

        failure.Code.Should().Be("CONNECTION_NO_LASTING_ACCESS");
        _vault.Secrets.Keys.Should().NotContain(k => k.StartsWith("customer-connection-"));
    }

    [Fact]
    public async Task TestShowsTheLatestTenAndKeepsNormalizedSnapshotsAndVerifyAgainNeedsNoNewConnect()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");

        var first = await service.TestAsync(_tenant, _actor, "youtube", summary.Id, default);
        var again = await service.TestAsync(_tenant, _actor, "youtube", summary.Id, default);

        first.Posts.Should().HaveCount(10);
        first.Posts[0].Views.Should().Be(1000);
        again.Posts.Should().HaveCount(10);
        _youtube.RefreshesUsed.Should().Be(2);
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.social_performance_snapshots WHERE connection_id = '{summary.Id}'"
            )
        )
            .Should()
            .Be(10, "the second read replaces today's snapshots instead of adding to them");
        (
            await Scalar<string>(
                $"SELECT last_verified_at::text FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .NotBeNullOrEmpty();
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE connection_id = '{summary.Id}' AND operation = 'READ' AND outcome = 'OK'"
            )
        )
            .Should()
            .Be(2);
        (await service.LatestSnapshotsAsync(_tenant, default)).Should().HaveCount(10);
        (JsonSerializer.Serialize(again) + _logger.Text)
            .Should()
            .NotContain(RefreshToken)
            .And.NotContain(AccessToken);
    }

    [Fact]
    public async Task AWithdrawnGrantSetsNeedsRepairWithTheFailureCode()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        _youtube.AuthFailure = true;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "youtube", summary.Id, default)
        );

        failure.Code.Should().Be("CONNECTION_NEEDS_REPAIR");
        (
            await Scalar<string>(
                $"SELECT status || '/' || last_failure_code FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("NEEDS_REPAIR/AUTH_REJECTED");
    }

    [Fact]
    public async Task DisconnectWithdrawsTheGrantDeletesTheSecretAndRevokes()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");

        await service.DisconnectAsync(_tenant, _actor, "youtube", summary.Id, default);

        _youtube.Revoked.Should().Equal(RefreshToken);
        _vault.Deleted.Should().Contain($"customer-connection-{summary.Id}");
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("REVOKED");
    }

    [Fact]
    public async Task ATenantCannotTestAnotherTenantsConnection()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(Guid.NewGuid(), _actor, "youtube", summary.Id, default)
        );

        failure.Status.Should().Be(404);
    }

    [Fact]
    public async Task APlatformIdCannotBeUsedOnAnotherPlatformsConnection()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "linkedin", summary.Id, default)
        );

        failure.Status.Should().BeOneOf(404, 409);
    }

    // ── Quota guard: refused before the provider is called ──

    [Fact]
    public async Task ACallOverTheDailyBudgetIsRefusedBeforeTheProviderIsCalled()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        var ledger = new SocialCallLedger(_factory, TimeProvider.System);
        for (var i = 0; i < 200; i++)
            await ledger.RecordAsync(
                _tenant,
                summary.Id,
                "youtube",
                SocialCallOperations.Read,
                SocialCallOutcomes.Ok,
                null,
                null,
                null,
                default
            );

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "youtube", summary.Id, default)
        );

        failure.Status.Should().Be(429);
        failure.Code.Should().Be("CONNECTION_QUOTA_REACHED");
        failure.Message.Should().Contain("tomorrow");
        _youtube.RefreshesUsed.Should().Be(0);
    }

    // ── LinkedIn: a new platform is one adapter ──

    [Fact]
    public async Task LinkedInConnectsThroughTheSameLifecycleAndKeepsItsTokenOnlyInTheVault()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "linkedin");

        summary.Provider.Should().Be("linkedin");
        summary.AccountId.Should().Be("synthetic-member-1");
        _vault.Secrets[$"customer-connection-{summary.Id}"].Should().Contain(LinkedInToken);
        (JsonSerializer.Serialize(summary) + _logger.Text).Should().NotContain(LinkedInToken);
        summary.ExpiresAt.Should().NotBeNull();
    }

    [Fact]
    public async Task ARepeatedApprovedPostIsPostedOnceAndEveryCallLeavesEvidence()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "linkedin");

        var first = await service.PublishAsync(
            _tenant,
            _actor,
            summary.Id,
            "Hello from the approved calendar",
            default
        );
        var again = await service.PublishAsync(
            _tenant,
            _actor,
            summary.Id,
            "Hello from the approved calendar",
            default
        );

        first.ProviderPostId.Should().Be("urn:li:share:1");
        again.ProviderPostId.Should().Be(first.ProviderPostId);
        _linkedin.Posts.Should().Be(1);
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE connection_id = '{summary.Id}' AND operation = 'PUBLISH' AND outcome = 'OK' AND reference = 'urn:li:share:1'"
            )
        )
            .Should()
            .Be(1);
    }

    [Fact]
    public async Task APlatformThatCannotPostOrReadRefusesInPlainWords()
    {
        var service = Service();
        var youtube = await ConnectAsync(service, "youtube");
        var linkedin = await ConnectAsync(service, "linkedin");

        var cannotPost = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.PublishAsync(_tenant, _actor, youtube.Id, "Hello", default)
        );
        var cannotRead = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "linkedin", linkedin.Id, default)
        );

        cannotPost.Code.Should().Be("CONNECTION_CAPABILITY_MISSING");
        cannotRead.Code.Should().Be("CONNECTION_CAPABILITY_MISSING");
        _linkedin.Posts.Should().Be(0);
    }

    // ── Health: renew, check, repair, alert once, purge ──

    [Fact]
    public async Task ACheckOfAHealthyConnectionIsQuietAndRecordsTheCheck()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");

        var result = await service.CheckAsync(_tenant, summary.Id, default);

        result.Outcome.Should().Be(SocialCheckOutcome.Healthy);
        (
            await Scalar<string>(
                $"SELECT (last_checked_at IS NOT NULL)::text FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("true");
    }

    [Fact]
    public async Task AnAccessCloseToEndingBecomesExpiringAndOneThatHasEndedNeedsRepair()
    {
        var service = Service();
        _linkedin.ExpiresInSeconds = 3 * 24 * 3600;
        var soon = await ConnectAsync(service, "linkedin");
        (await service.CheckAsync(_tenant, soon.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Expiring);
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{soon.Id}'"
            )
        )
            .Should()
            .Be("EXPIRING");

        await fixture.Database.ExecuteAsync(
            $"UPDATE business.customer_provider_connections SET expires_at = now() - interval '1 hour' WHERE id = '{soon.Id}'"
        );
        (await service.CheckAsync(_tenant, soon.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.NeedsRepair);
        (
            await Scalar<string>(
                $"SELECT status || '/' || last_failure_code FROM business.customer_provider_connections WHERE id = '{soon.Id}'"
            )
        )
            .Should()
            .Be("NEEDS_REPAIR/ACCESS_EXPIRED");
    }

    [Fact]
    public async Task TheHealthPassRepairsWhatFailedAlertsOncePurgesTheExpiredAndLeavesTheHealthySilent()
    {
        var service = Service();
        var healthy = await ConnectAsync(service, "youtube");
        _youtube.Channel = "UCsyntheticchannel0000002";
        _youtube.RefreshTokenToIssue = RefreshToken + "-b";
        var broken = await ConnectAsync(service, "youtube");
        await fixture.Database.ExecuteAsync(
            $"UPDATE business.customer_provider_connections SET last_checked_at = now() - interval '2 days' WHERE tenant_id = '{_tenant}'"
        );
        await fixture.Database.ExecuteAsync(
            $"""
            INSERT INTO business.social_performance_snapshots (tenant_id, connection_id, platform, post_id, title, excerpt, fetched_at, fetched_on, expires_at)
            VALUES ('{_tenant}', '{healthy.Id}', 'youtube', 'old-post', 't', 'e', now() - interval '100 days', current_date - 100, now() - interval '10 days')
            """
        );
        _youtube.BrokenRefreshToken = RefreshToken + "-b";

        var run = await Runner(service).RunOnceAsync(default);

        run.NeedsRepair.Should().Be(1);
        run.Purged.Should().BeGreaterThanOrEqualTo(1);
        _notifier.Calls.Should().ContainSingle().Which.Should().Be((_tenant, "youtube"));
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{broken.Id}'"
            )
        )
            .Should()
            .Be("NEEDS_REPAIR");
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{healthy.Id}'"
            )
        )
            .Should()
            .Be("CONNECTED");
        (
            await Scalar<long>(
                "SELECT count(*) FROM business.social_performance_snapshots WHERE post_id = 'old-post'"
            )
        )
            .Should()
            .Be(0);

        _notifier.Calls.Clear();
        (await Runner(service).RunOnceAsync(default)).NeedsRepair.Should().Be(0);
        _notifier
            .Calls.Should()
            .BeEmpty("a connection already in NEEDS_REPAIR is not checked or alerted again");
    }

    // ── Facebook and Instagram on the shared Meta connection ──

    [Fact]
    public async Task FacebookReadsPagePostsAndInstagramWithoutALinkedAccountSaysSoWithoutBreakingTheConnection()
    {
        var service = Service();
        var id = await InsertMetaConnectionAsync();

        var facebook = await service.TestAsync(_tenant, _actor, "facebook", id, default);
        _meta.NoInstagram = true;
        var instagram = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "instagram", id, default)
        );

        facebook.Posts.Should().ContainSingle().Which.Likes.Should().Be(7);
        facebook.Posts[0].Shares.Should().Be(2);
        facebook
            .Posts[0]
            .Views.Should()
            .BeNull("Page posts give no view count without extra insight permissions");
        instagram.Code.Should().Be("CONNECTION_NO_ACCOUNT");
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{id}'"
            )
        )
            .Should()
            .Be("CONNECTED");
    }

    [Fact]
    public async Task AnInstagramPermissionRefusalNeverMarksTheFacebookConnectionAsBroken()
    {
        var service = Service();
        var id = await InsertMetaConnectionAsync();
        _meta.InstagramAuthRejected = true;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "instagram", id, default)
        );

        failure.Code.Should().Be("CONNECTION_READ_REFUSED");
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{id}'"
            )
        )
            .Should()
            .Be("CONNECTED");
    }

    private async Task<Guid> InsertMetaConnectionAsync()
    {
        var id = Guid.NewGuid();
        _vault.Secrets[$"customer-connection-{id}"] = PageToken;
        await fixture.Database.ExecuteAsync(
            $"""
            INSERT INTO business.customer_provider_connections
              (id, tenant_id, provider, status, account_id, account_name, scopes, secret_name, secret_version, created_by)
            VALUES ('{id}', '{_tenant}', 'meta', 'CONNECTED', '987654321', 'Synthetic Page', ARRAY['pages_manage_posts'],
                    'customer-connection-{id}', 'version00000001', '{_actor}')
            """
        );
        return id;
    }

    // ── YouTube public read ──

    [Fact]
    public async Task PublicReadShowsPublicNumbersOnlyWithoutSignInAndCountsAgainstATenantBudget()
    {
        var reader = new YouTubePublicReadService(
            _youtube,
            _vault,
            new FakeResolver(),
            new SocialCallLedger(_factory, TimeProvider.System),
            new SocialConnectionOptions { PublicReadsPerDay = 2 },
            TimeProvider.System
        );
        _vault.Secrets["provider-youtube-api-ref"] = ApiKey;

        var read = await reader.ReadAsync(_tenant, "@AcmeBakery", default);
        await reader.ReadAsync(_tenant, "@AcmeBakery", default);
        var limited = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            reader.ReadAsync(_tenant, "@AcmeBakery", default)
        );

        read.Posts.Should().HaveCount(10);
        read.Notice.Should().Contain("Public numbers only");
        JsonSerializer.Serialize(read).Should().NotContain(ApiKey);
        _youtube.PublicKeysUsed.Should().OnlyContain(key => key == ApiKey);
        limited.Code.Should().Be("CONNECTION_QUOTA_REACHED");
    }

    [Fact]
    public async Task PublicReadOfAChannelThatDoesNotExistSaysSo()
    {
        _youtube.NoChannel = true;
        var reader = new YouTubePublicReadService(
            _youtube,
            _vault,
            new FakeResolver(),
            new SocialCallLedger(_factory, TimeProvider.System),
            _options,
            TimeProvider.System
        );
        _vault.Secrets["provider-youtube-api-ref"] = ApiKey;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            reader.ReadAsync(_tenant, "@nobody", default)
        );

        failure.Code.Should().Be("CONNECTION_NO_ACCOUNT");
    }

    // ── Failure branches: every refusal is plain, recorded and leaves nothing half-stored ──

    [Fact]
    public async Task ThePlatformListSaysWhatIsOfferedConfiguredAndPossible()
    {
        var platforms = await Service().PlatformsAsync(default);

        platforms
            .Select(p => p.Platform)
            .Should()
            .Equal("facebook", "instagram", "youtube", "linkedin");
        platforms.Single(p => p.Platform == "facebook").ConnectRoute.Should().Be("meta");
        platforms
            .Single(p => p.Platform == "youtube")
            .Should()
            .Match<SocialPlatformView>(p =>
                p.Offered && p.Configured && p.ConnectRoute == "youtube"
            );
        platforms
            .Single(p => p.Platform == "linkedin")
            .Capabilities.Should()
            .Contain("publish")
            .And.NotContain("readposts");
        platforms.Single(p => p.Platform == "facebook").Capabilities.Should().BeInAscendingOrder();
    }

    [Fact]
    public async Task AnUnknownPlatformIsNotFoundAndMetaPlatformsGoThroughTheMetaFlow()
    {
        var service = Service();

        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.StartAsync(_tenant, _actor, "myspace", default)
            )
        )
            .Status.Should()
            .Be(404);
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.StartAsync(_tenant, _actor, "instagram", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_PROVIDER_NOT_CONFIGURED");
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.CompleteAsync(_tenant, _actor, "facebook", new("code", "state"), default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_INVALID");
    }

    [Fact]
    public async Task AMalformedAuthorizationResponseIsRefused()
    {
        var service = Service();
        var requests = new ProviderConnectionCallbackRequest[]
        {
            new(null, null),
            new("code", "short"),
            new("bad code with spaces", new string('a', 40)),
        };

        foreach (var request in requests)
            (
                await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                    service.CompleteAsync(_tenant, _actor, "youtube", request, default)
                )
            )
                .Code.Should()
                .Be("CONNECTION_INVALID");
    }

    [Fact]
    public async Task AStateWorksOnceAndOnlyForItsOwnerAndPlatform()
    {
        var service = Service();
        var state = StateOf(await service.StartAsync(_tenant, _actor, "youtube", default));

        var wrongActor = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.CompleteAsync(_tenant, Guid.NewGuid(), "youtube", new("code", state), default)
        );
        var wrongPlatform = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.CompleteAsync(_tenant, _actor, "linkedin", new("code", state), default)
        );
        await service.CompleteAsync(_tenant, _actor, "youtube", new("code", state), default);
        var replay = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.CompleteAsync(_tenant, _actor, "youtube", new("code", state), default)
        );

        new[] { wrongActor, wrongPlatform, replay }
            .Should()
            .OnlyContain(f => f.Code == "CONNECTION_STATE_INVALID");
    }

    [Fact]
    public async Task TooManyConnectionAttemptsInProgressAreRefused()
    {
        var service = Service();
        for (var i = 0; i < 10; i++)
            await service.StartAsync(_tenant, _actor, "youtube", default);

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.StartAsync(_tenant, _actor, "youtube", default)
        );

        failure.Status.Should().Be(429);
        failure.Code.Should().Be("CONNECTION_TOO_MANY_ATTEMPTS");
    }

    [Theory]
    [InlineData(YouTubeFailure.Unavailable, 503, "CONNECTION_PROVIDER_UNAVAILABLE")]
    [InlineData(YouTubeFailure.AuthRejected, 400, "CONNECTION_AUTHORIZATION_REFUSED")]
    [InlineData(YouTubeFailure.Rejected, 502, "CONNECTION_AUTHORIZATION_REFUSED")]
    public async Task AFailedExchangeIsRecordedAndExplainedWithoutStoringAnything(
        YouTubeFailure cause,
        int status,
        string code
    )
    {
        _youtube.ExchangeFailure = cause;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            ConnectAsync(Service(), "youtube")
        );

        failure.Status.Should().Be(status);
        failure.Code.Should().Be(code);
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE tenant_id = '{_tenant}' AND operation = 'CONNECT' AND outcome = 'FAILED'"
            )
        )
            .Should()
            .Be(1);
        _vault.Secrets.Keys.Should().NotContain(k => k.StartsWith("customer-connection-"));
    }

    [Fact]
    public async Task AnUnavailableVaultStopsAConnectBeforeAnythingIsKept()
    {
        var service = Service();
        _vault.FailOnSet = true;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            ConnectAsync(service, "youtube")
        );

        failure.Code.Should().Be("CONNECTION_VAULT_UNAVAILABLE");
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.customer_provider_connections WHERE tenant_id = '{_tenant}'"
            )
        )
            .Should()
            .Be(0);
    }

    [Fact]
    public async Task AMissingUnreadableOrUnavailableAppCredentialIsReportedPlainly()
    {
        var service = Service();
        _vault.Secrets["provider-youtube-ref"] = "not json";
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.StartAsync(_tenant, _actor, "youtube", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_PROVIDER_NOT_CONFIGURED");

        _vault.FailOnGet = true;
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.StartAsync(_tenant, _actor, "youtube", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_VAULT_UNAVAILABLE");
    }

    [Fact]
    public async Task DisconnectStillRevokesWhenTheProviderDoesNotConfirmAndIsSafeToRepeat()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        _youtube.RevokeFails = true;

        await service.DisconnectAsync(_tenant, _actor, "youtube", summary.Id, default);
        await service.DisconnectAsync(_tenant, _actor, "youtube", summary.Id, default);

        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("REVOKED");
        _vault.Secrets.Keys.Should().NotContain($"customer-connection-{summary.Id}");
    }

    [Theory]
    [InlineData("")]
    [InlineData("   ")]
    public async Task APostWithoutTextOrWithTooMuchIsRefusedBeforeAnyProviderCall(string message)
    {
        var service = Service();
        var summary = await ConnectAsync(service, "linkedin");

        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.PublishAsync(_tenant, _actor, summary.Id, message, default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_INVALID");
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.PublishAsync(_tenant, _actor, summary.Id, new string('x', 2001), default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_INVALID");
        _linkedin.Posts.Should().Be(0);
    }

    [Fact]
    public async Task APostToAnUnknownRevokedOrBrokenConnectionIsRefused()
    {
        var service = Service();
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.PublishAsync(_tenant, _actor, Guid.NewGuid(), "Hello", default)
            )
        )
            .Status.Should()
            .Be(404);

        var broken = await ConnectAsync(service, "linkedin");
        await fixture.Database.ExecuteAsync(
            $"UPDATE business.customer_provider_connections SET status = 'NEEDS_REPAIR' WHERE id = '{broken.Id}'"
        );
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.PublishAsync(_tenant, _actor, broken.Id, "Hello", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_NEEDS_REPAIR");

        var gone = await ConnectAsync(service, "youtube");
        await service.DisconnectAsync(_tenant, _actor, "youtube", gone.Id, default);
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.TestAsync(_tenant, _actor, "youtube", gone.Id, default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_REVOKED");
        _linkedin.Posts.Should().Be(0);
    }

    [Theory]
    [InlineData(SocialFailure.AuthRejected, 409, "CONNECTION_NEEDS_REPAIR")]
    [InlineData(SocialFailure.Unavailable, 503, "CONNECTION_PROVIDER_UNAVAILABLE")]
    [InlineData(SocialFailure.Rejected, 502, "CONNECTION_PUBLISH_REJECTED")]
    public async Task APostTheProviderRefusesIsRecordedAndExplained(
        SocialFailure cause,
        int status,
        string code
    )
    {
        var service = Service();
        var summary = await ConnectAsync(service, "linkedin");
        _linkedin.PostFailure = cause;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.PublishAsync(_tenant, _actor, summary.Id, $"Refused {cause}", default)
        );

        failure.Status.Should().Be(status);
        failure.Code.Should().Be(code);
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE connection_id = '{summary.Id}' AND operation = 'PUBLISH' AND outcome = 'FAILED'"
            )
        )
            .Should()
            .Be(1);
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be(cause == SocialFailure.AuthRejected ? "NEEDS_REPAIR" : "CONNECTED");
    }

    [Fact]
    public async Task ALostSecretMeansReconnectForAPostATestAndACheck()
    {
        var service = Service();
        var linkedin = await ConnectAsync(service, "linkedin");
        _vault.Secrets.Remove($"customer-connection-{linkedin.Id}");
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.PublishAsync(_tenant, _actor, linkedin.Id, "Hello", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_NEEDS_REPAIR");

        var youtube = await ConnectAsync(service, "youtube");
        _vault.Secrets.Remove($"customer-connection-{youtube.Id}");
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.TestAsync(_tenant, _actor, "youtube", youtube.Id, default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_NEEDS_REPAIR");
        (
            await Scalar<string>(
                $"SELECT last_failure_code FROM business.customer_provider_connections WHERE id = '{youtube.Id}'"
            )
        )
            .Should()
            .Be("CREDENTIAL_MISSING");

        var third = await ConnectAsync(service, "youtube");
        _vault.Secrets.Remove($"customer-connection-{third.Id}");
        (await service.CheckAsync(_tenant, third.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.NeedsRepair);
    }

    [Theory]
    [InlineData(YouTubeFailure.Rejected, 502, "CONNECTION_READ_REFUSED")]
    [InlineData(YouTubeFailure.Unavailable, 503, "CONNECTION_PROVIDER_UNAVAILABLE")]
    public async Task AReadTheProviderRefusesIsExplainedWithoutBreakingTheConnection(
        YouTubeFailure cause,
        int status,
        string code
    )
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        _youtube.ReadFailure = cause;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, "youtube", summary.Id, default)
        );

        failure.Status.Should().Be(status);
        failure.Code.Should().Be(code);
        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("CONNECTED");
    }

    [Fact]
    public async Task AnUnavailableVaultOnAReadIsReportedPlainly()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        _vault.FailOnGet = true;

        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                service.TestAsync(_tenant, _actor, "youtube", summary.Id, default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_VAULT_UNAVAILABLE");
    }

    [Fact]
    public async Task ACheckSkipsWhatIsGoneOrAlreadyBrokenAndReportsWhatItCannotReach()
    {
        var service = Service();
        (await service.CheckAsync(_tenant, Guid.NewGuid(), default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Skipped);

        var revoked = await ConnectAsync(service, "youtube");
        await service.DisconnectAsync(_tenant, _actor, "youtube", revoked.Id, default);
        (await service.CheckAsync(_tenant, revoked.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Skipped);

        var unreachable = await ConnectAsync(service, "youtube");
        _youtube.ReadFailure = YouTubeFailure.Unavailable;
        (await service.CheckAsync(_tenant, unreachable.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Unavailable);
        (
            await Scalar<string>(
                $"SELECT last_failure_code FROM business.customer_provider_connections WHERE id = '{unreachable.Id}'"
            )
        )
            .Should()
            .Be("CONNECTION_PROVIDER_UNAVAILABLE");

        _youtube.ReadFailure = null;
        _youtube.AuthFailure = true;
        (await service.CheckAsync(_tenant, unreachable.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.NeedsRepair);
        (await service.CheckAsync(_tenant, unreachable.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Skipped);
    }

    [Fact]
    public async Task ACheckOverTheDailyBudgetIsRecordedAsUnavailableAndNothingIsCalled()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        var ledger = new SocialCallLedger(_factory, TimeProvider.System);
        for (var i = 0; i < 200; i++)
            await ledger.RecordAsync(
                _tenant,
                summary.Id,
                "youtube",
                SocialCallOperations.Read,
                SocialCallOutcomes.Ok,
                null,
                null,
                null,
                default
            );

        (await service.CheckAsync(_tenant, summary.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Unavailable);

        _youtube.RefreshesUsed.Should().Be(0);
        (
            await Scalar<string>(
                $"SELECT last_failure_code FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("CONNECTION_QUOTA_REACHED");
    }

    [Fact]
    public async Task AnExpiringAccessIsRenewedWithTheRefreshTokenAsANewVaultVersion()
    {
        var service = Service();
        _linkedin.ExpiresInSeconds = 5 * 24 * 3600;
        _linkedin.RefreshTokenToIssue = "synthetic-linkedin-refresh";
        var summary = await ConnectAsync(service, "linkedin");

        var result = await service.CheckAsync(_tenant, summary.Id, default);

        result.Outcome.Should().Be(SocialCheckOutcome.Renewed);
        _vault
            .Secrets[$"customer-connection-{summary.Id}"]
            .Should()
            .Contain("synthetic-linkedin-renewed")
            .And.Contain("synthetic-linkedin-refresh");
        (
            await Scalar<string>(
                $"SELECT status || '/' || (expires_at > now() + interval '30 days')::text FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("CONNECTED/true");
        (
            await Scalar<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE connection_id = '{summary.Id}' AND operation = 'RENEW' AND outcome = 'OK'"
            )
        )
            .Should()
            .Be(1);
        (JsonSerializer.Serialize(result) + _logger.Text)
            .Should()
            .NotContain("synthetic-linkedin-renewed");
    }

    [Fact]
    public async Task AConnectionThatRecoveredLeavesTheExpiringStateAndANewTenantHasNoSnapshots()
    {
        var service = Service();
        var summary = await ConnectAsync(service, "youtube");
        await fixture.Database.ExecuteAsync(
            $"UPDATE business.customer_provider_connections SET status = 'EXPIRING' WHERE id = '{summary.Id}'"
        );

        (await service.CheckAsync(_tenant, summary.Id, default))
            .Outcome.Should()
            .Be(SocialCheckOutcome.Healthy);

        (
            await Scalar<string>(
                $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
            )
        )
            .Should()
            .Be("CONNECTED");
        (await service.LatestSnapshotsAsync(Guid.NewGuid(), default)).Should().BeEmpty();
    }

    [Fact]
    public async Task APostToAFacebookPageGoesThroughTheSharedServiceToo()
    {
        var service = Service();
        var id = await InsertMetaConnectionAsync();

        var posted = await service.PublishAsync(
            _tenant,
            _actor,
            id,
            "Hello from the approved calendar",
            default
        );

        posted.ProviderPostId.Should().Be("987654321_555");
    }

    // ── YouTube public read: failures ──

    private YouTubePublicReadService Reader() =>
        new(
            _youtube,
            _vault,
            new FakeResolver(),
            new SocialCallLedger(_factory, TimeProvider.System),
            _options,
            TimeProvider.System
        );

    [Fact]
    public async Task APublicReadWithoutALinkIsRefused()
    {
        _vault.Secrets["provider-youtube-api-ref"] = ApiKey;

        foreach (var reference in new string?[] { null, "", "   ", new string('x', 201) })
            (
                await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                    Reader().ReadAsync(_tenant, reference, default)
                )
            )
                .Code.Should()
                .Be("CONNECTION_INVALID");
    }

    [Theory]
    [InlineData(YouTubeFailure.Unavailable, 503, "CONNECTION_PROVIDER_UNAVAILABLE")]
    [InlineData(YouTubeFailure.AuthRejected, 503, "CONNECTION_PROVIDER_NOT_CONFIGURED")]
    [InlineData(YouTubeFailure.Rejected, 400, "CONNECTION_INVALID")]
    public async Task APublicReadTheProviderRefusesIsExplained(
        YouTubeFailure cause,
        int status,
        string code
    )
    {
        _vault.Secrets["provider-youtube-api-ref"] = ApiKey;
        _youtube.PublicFailure = cause;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            Reader().ReadAsync(_tenant, "@acme", default)
        );

        failure.Status.Should().Be(status);
        failure.Code.Should().Be(code);
    }

    [Fact]
    public async Task APublicReadNeedsTheKeyAndAReachableVault()
    {
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                Reader().ReadAsync(_tenant, "@acme", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_PROVIDER_NOT_CONFIGURED");

        _vault.Secrets["provider-youtube-api-ref"] = "   ";
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                Reader().ReadAsync(_tenant, "@acme", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_PROVIDER_NOT_CONFIGURED");

        _vault.FailOnGet = true;
        (
            await Assert.ThrowsAsync<ProviderConnectionException>(() =>
                Reader().ReadAsync(_tenant, "@acme", default)
            )
        )
            .Code.Should()
            .Be("CONNECTION_VAULT_UNAVAILABLE");
    }

    // ── Background job and alert wiring ──

    [Fact]
    public async Task TheHealthJobStartsAndStopsCleanlyWhetherSwitchedOnOrOff()
    {
        var runner = Runner(Service());

        foreach (var enabled in new[] { false, true })
        {
            var host = new SocialConnectionHealthHostedService(
                runner,
                new SocialConnectionOptions { HealthEnabled = enabled },
                new NullLogger<SocialConnectionHealthHostedService>()
            );
            await host.StartAsync(default);
            await host.StopAsync(default);
        }
    }

    [Fact]
    public async Task AFailureRaisingTheRepairAlertIsLoggedAndNeverThrown()
    {
        var factory = new Mock<IDbContextFactory<EmploymentRelationshipDbContext>>();
        factory
            .Setup(f => f.CreateDbContextAsync(It.IsAny<CancellationToken>()))
            .ThrowsAsync(new InvalidOperationException("db down"));
        var notifier = new SocialRepairNotifier(
            new Mock<IServiceScopeFactory>().Object,
            factory.Object,
            TimeProvider.System,
            new NullLogger<SocialRepairNotifier>()
        );

        await notifier.NotifyAsync(_tenant, "youtube", default);
    }

    [Fact]
    public async Task TheSocialInitFileCanBeAppliedAgain()
    {
        await fixture.Database.ApplyAsync(ProviderRegistryDatabase.SocialInit);
        await fixture.Database.ApplyAsync(ProviderRegistryDatabase.SocialInit);

        (
            await Scalar<long>(
                "SELECT count(*) FROM business.provider_configs WHERE provider_name IN ('youtube-api','linkedin') AND tenant_id IS NULL"
            )
        )
            .Should()
            .Be(2);
    }

    // ── Fakes ──

    private sealed class FakeResolver : IProviderCredentialResolver
    {
        public Task<ResolvedProviderCredential?> ResolveAsync(
            string providerName,
            CancellationToken ct
        ) =>
            Task.FromResult<ResolvedProviderCredential?>(
                providerName switch
                {
                    "youtube" => new("youtube", "provider-youtube-ref", "v1", "bearer"),
                    "youtube-api" => new("youtube-api", "provider-youtube-api-ref", "v1", "bearer"),
                    "linkedin" => new("linkedin", "provider-linkedin-ref", "v1", "bearer"),
                    "meta" => new("meta", "provider-meta-ref", "v1", "bearer"),
                    _ => null,
                }
            );
    }

    private sealed class FakeVault : ISecretVault
    {
        private int _counter;

        public Dictionary<string, string> Secrets { get; } = [];
        public List<string> Deleted { get; } = [];
        public bool FailOnSet { get; set; }
        public bool FailOnGet { get; set; }

        public Task<string> SetSecretAsync(string secretName, string value, CancellationToken ct)
        {
            if (FailOnSet)
                throw new ProviderSecretStoreException("vault down");
            Secrets[secretName] = value;
            return Task.FromResult($"version{++_counter:D8}");
        }

        public Task<string?> GetSecretAsync(
            string secretName,
            string? version,
            CancellationToken ct
        ) =>
            FailOnGet
                ? throw new ProviderSecretStoreException("vault down")
                : Task.FromResult(Secrets.GetValueOrDefault(secretName));

        public Task DeleteSecretAsync(string secretName, CancellationToken ct)
        {
            Deleted.Add(secretName);
            Secrets.Remove(secretName);
            return Task.CompletedTask;
        }
    }

    private sealed class RecordingNotifier : ISocialRepairNotifier
    {
        public List<(Guid Tenant, string Platform)> Calls { get; } = [];

        public Task NotifyAsync(Guid tenantId, string platform, CancellationToken ct)
        {
            Calls.Add((tenantId, platform));
            return Task.CompletedTask;
        }
    }

    private sealed class FakeYouTube : IYouTubeClient
    {
        public string? RefreshTokenToIssue { get; set; } = RefreshToken;
        public bool NoChannel { get; set; }
        public bool AuthFailure { get; set; }
        public string? BrokenRefreshToken { get; set; }
        public YouTubeFailure? ExchangeFailure { get; set; }
        public YouTubeFailure? ReadFailure { get; set; }
        public YouTubeFailure? PublicFailure { get; set; }
        public bool RevokeFails { get; set; }
        public string Channel { get; set; } = "UCsyntheticchannel0000001";
        public int RefreshesUsed { get; private set; }
        public List<string> Revoked { get; } = [];
        public List<string> PublicKeysUsed { get; } = [];

        public Task<YouTubeTokens> ExchangeCodeAsync(
            string clientId,
            string clientSecret,
            string redirectUri,
            string code,
            CancellationToken ct
        ) =>
            ExchangeFailure is { } failure
                ? throw new YouTubeApiException(failure)
                : Task.FromResult(new YouTubeTokens(AccessToken, RefreshTokenToIssue));

        public Task<string> RefreshAccessTokenAsync(
            string clientId,
            string clientSecret,
            string refreshToken,
            CancellationToken ct
        )
        {
            if (AuthFailure || refreshToken == BrokenRefreshToken)
                throw new YouTubeApiException(YouTubeFailure.AuthRejected);
            if (ReadFailure is { } failure)
                throw new YouTubeApiException(failure);
            RefreshesUsed++;
            return Task.FromResult(AccessToken);
        }

        public Task<YouTubeChannel> GetOwnChannelAsync(string accessToken, CancellationToken ct) =>
            NoChannel
                ? throw new YouTubeApiException(YouTubeFailure.NoChannel)
                : Task.FromResult(
                    new YouTubeChannel(Channel, "Synthetic Channel", "UU" + Channel[2..])
                );

        public Task<IReadOnlyList<YouTubeVideo>> GetLatestVideosAsync(
            string accessToken,
            string uploadsPlaylistId,
            int count,
            CancellationToken ct
        ) => Task.FromResult(Videos(count));

        public Task RevokeAsync(string token, CancellationToken ct)
        {
            if (RevokeFails)
                throw new YouTubeApiException(YouTubeFailure.Unavailable);
            Revoked.Add(token);
            return Task.CompletedTask;
        }

        public Task<YouTubeChannel> FindPublicChannelAsync(
            string apiKey,
            string reference,
            CancellationToken ct
        )
        {
            PublicKeysUsed.Add(apiKey);
            if (PublicFailure is { } failure)
                throw new YouTubeApiException(failure);
            return NoChannel
                ? throw new YouTubeApiException(YouTubeFailure.NoChannel)
                : Task.FromResult(
                    new YouTubeChannel(Channel, "Public Channel", "UU" + Channel[2..])
                );
        }

        public Task<IReadOnlyList<YouTubeVideo>> GetLatestPublicVideosAsync(
            string apiKey,
            string uploadsPlaylistId,
            int count,
            CancellationToken ct
        ) => Task.FromResult(Videos(count));

        private static IReadOnlyList<YouTubeVideo> Videos(int count) =>
            [
                .. Enumerable
                    .Range(1, count)
                    .Select(i => new YouTubeVideo(
                        $"video{i:D3}",
                        $"Video {i}",
                        $"About video {i}",
                        DateTimeOffset.UtcNow.AddDays(-i),
                        i == 1 ? 1000 : 1000 - i,
                        i,
                        i
                    )),
            ];
    }

    private sealed class FakeLinkedIn : ILinkedInClient
    {
        public int ExpiresInSeconds { get; set; } = 60 * 24 * 3600;
        public string? RefreshTokenToIssue { get; set; }
        public SocialFailure? PostFailure { get; set; }
        public int Posts { get; private set; }

        public Task<LinkedInTokens> ExchangeCodeAsync(
            string clientId,
            string clientSecret,
            string redirectUri,
            string code,
            CancellationToken ct
        ) =>
            Task.FromResult(
                new LinkedInTokens(LinkedInToken, RefreshTokenToIssue, ExpiresInSeconds)
            );

        public Task<LinkedInTokens> RefreshAsync(
            string clientId,
            string clientSecret,
            string refreshToken,
            CancellationToken ct
        ) =>
            Task.FromResult(new LinkedInTokens("synthetic-linkedin-renewed", null, 60 * 24 * 3600));

        public Task<LinkedInMember> GetMemberAsync(string accessToken, CancellationToken ct) =>
            Task.FromResult(new LinkedInMember("synthetic-member-1", "Synthetic Member"));

        public Task<string> CreatePostAsync(
            string accessToken,
            string memberId,
            string text,
            CancellationToken ct
        )
        {
            if (PostFailure is { } failure)
                throw new SocialPlatformException(failure);
            Posts++;
            return Task.FromResult($"urn:li:share:{Posts}");
        }

        public Task RevokeAsync(
            string clientId,
            string clientSecret,
            string token,
            CancellationToken ct
        ) => Task.CompletedTask;
    }

    private sealed class FakeMeta : IMetaGraphClient
    {
        public bool NoInstagram { get; set; }
        public bool InstagramAuthRejected { get; set; }

        public Task<IReadOnlyList<MetaPost>> ReadPagePostsAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        )
        {
            pageToken.Should().Be(PageToken);
            return Task.FromResult<IReadOnlyList<MetaPost>>([
                new(
                    "987654321_1",
                    "Our new menu\nCome and taste",
                    DateTimeOffset.UtcNow.AddDays(-1),
                    7,
                    3,
                    2
                ),
            ]);
        }

        public Task<IReadOnlyList<MetaPost>> ReadInstagramMediaAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        ) =>
            InstagramAuthRejected ? throw new MetaGraphException(MetaGraphFailure.AuthRejected)
            : NoInstagram ? throw new MetaGraphException(MetaGraphFailure.NoInstagramAccount)
            : Task.FromResult<IReadOnlyList<MetaPost>>([]);

        public Task<string> ExchangeCodeAsync(
            string a,
            string s,
            string r,
            string c,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<string> ExtendUserTokenAsync(
            string a,
            string s,
            string t,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<IReadOnlyList<MetaPage>> ListPagesAsync(string t, CancellationToken ct) =>
            throw new NotSupportedException();

        public Task<string> PublishAsync(string p, string t, string m, CancellationToken ct) =>
            Task.FromResult("987654321_555");
    }

    private sealed class NullLogger<T> : ILogger<T>
    {
        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => false;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) { }
    }

    private sealed class CapturingLogger : ILogger<SocialConnectionService>
    {
        private readonly List<string> _lines = [];

        public string Text => string.Join('\n', _lines);

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) => _lines.Add(formatter(state, exception) + exception);
    }
}
