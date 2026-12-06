// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R003, WC199-R004, WC199-R005, WC199-R006, WC199-R008, WC199-R019
// constitutional_basis: C-023, C-059, C-063, C-083, C-084

using System.Text.Json;
using FluentAssertions;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class YouTubeConnectionServiceTests(ProviderConnectionServiceFixture fixture)
    : IClassFixture<ProviderConnectionServiceFixture>
{
    private const string ClientSecret = "synthetic-google-client-secret";
    private const string RefreshToken = "synthetic-refresh-token-value";
    private const string AccessToken = "synthetic-access-token-value";

    private readonly Guid _tenant = Guid.NewGuid();
    private readonly Guid _actor = Guid.NewGuid();
    private readonly FakeVault _vault = new();
    private readonly FakeYouTube _youtube = new();
    private readonly CapturingLogger _logger = new();

    private YouTubeConnectionService Service()
    {
        _vault.Secrets["provider-youtube-ref"] =
            $$"""{"clientId":"synthetic-client.apps.example","clientSecret":"{{ClientSecret}}"}""";
        var factory = new PooledDbContextFactory<CustomerConnectionsDbContext>(
            new DbContextOptionsBuilder<CustomerConnectionsDbContext>()
                .UseNpgsql(fixture.AppConnectionString)
                .Options
        );
        var connections = new ProviderConnectionService(
            factory,
            _vault,
            new FakeResolver(),
            new UnusedGraph(),
            new MetaConnectionOptions(),
            TimeProvider.System,
            new CapturingLogger<ProviderConnectionService>()
        );
        return new YouTubeConnectionService(
            factory,
            _vault,
            new FakeResolver(),
            _youtube,
            connections,
            new YouTubeConnectionOptions
            {
                RedirectUri = "https://app.waooaw.test/api/provider-connections/youtube/callback",
            },
            TimeProvider.System,
            _logger
        );
    }

    private static string StateOf(ProviderConnectionStart start) =>
        System.Web.HttpUtility.ParseQueryString(new Uri(start.AuthorizationUrl).Query)["state"]!;

    private async Task<ProviderConnectionSummary> ConnectAsync(YouTubeConnectionService service)
    {
        var start = await service.StartAsync(_tenant, _actor, default);
        return await service.CompleteAsync(
            _tenant,
            _actor,
            new("auth-code-1", StateOf(start)),
            default
        );
    }

    [Fact]
    public async Task StartAsksGoogleForLastingReadOnlyAccessAndStoresOnlyTheStateDigest()
    {
        var start = await Service().StartAsync(_tenant, _actor, default);

        var url = new Uri(start.AuthorizationUrl);
        url.Host.Should().Be("accounts.google.com");
        var query = System.Web.HttpUtility.ParseQueryString(url.Query);
        query["access_type"].Should().Be("offline");
        query["prompt"].Should().Be("consent");
        query["scope"].Should().Be("https://www.googleapis.com/auth/youtube.readonly");
        start.AuthorizationUrl.Should().NotContain(ClientSecret);
        var stored = await fixture.Database.ScalarAsync<string>(
            $"SELECT string_agg(state_hash, ',') FROM business.provider_connection_states WHERE tenant_id = '{_tenant}'"
        );
        stored.Should().NotContain(StateOf(start)).And.MatchRegex("^[0-9a-f]{64}$");
    }

    [Fact]
    public async Task CallbackKeepsTheRefreshTokenOnlyInTheVaultAndReturnsNoSecrets()
    {
        var service = Service();
        var summary = await ConnectAsync(service);

        summary.Provider.Should().Be("youtube");
        summary.Status.Should().Be("CONNECTED");
        summary.AccountId.Should().Be("UCsyntheticchannel0000001");
        summary.AccountName.Should().Be("Synthetic Channel");
        JsonDocument
            .Parse(_vault.Secrets[$"customer-connection-{summary.Id}"])
            .RootElement.GetProperty("refreshToken")
            .GetString()
            .Should()
            .Be(RefreshToken);

        var output = JsonSerializer.Serialize(summary) + _logger.Text;
        output
            .Should()
            .NotContain(RefreshToken)
            .And.NotContain(AccessToken)
            .And.NotContain(ClientSecret);
        var row = await fixture.Database.ScalarAsync<string>(
            $"SELECT row_to_json(c)::text FROM business.customer_provider_connections c WHERE id = '{summary.Id}'"
        );
        row.Should().NotContain(RefreshToken).And.NotContain(ClientSecret);
    }

    [Fact]
    public async Task ReconnectingTheSameChannelKeepsOneConnection()
    {
        var service = Service();
        var first = await ConnectAsync(service);
        var second = await ConnectAsync(service);

        second.Id.Should().Be(first.Id);
    }

    [Fact]
    public async Task CallbackWithoutALastingGrantIsRefusedInPlainWords()
    {
        _youtube.RefreshTokenToIssue = null;
        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            ConnectAsync(Service())
        );

        failure.Status.Should().Be(400);
        failure.Code.Should().Be("CONNECTION_NO_LASTING_ACCESS");
        _vault.Secrets.Keys.Should().NotContain(k => k.StartsWith("customer-connection-"));
    }

    [Fact]
    public async Task TestShowsTheLatestTenVideosAndVerifyAgainWorksWithoutANewConnect()
    {
        var service = Service();
        var summary = await ConnectAsync(service);

        var first = await service.TestAsync(_tenant, _actor, summary.Id, default);
        _youtube.AccessTokensIssued.Clear();
        var again = await service.TestAsync(_tenant, _actor, summary.Id, default);

        first.Videos.Should().HaveCount(10);
        first.Videos[0].Views.Should().Be(1000);
        first.ChannelName.Should().Be("Synthetic Channel");
        again.Videos.Should().HaveCount(10);
        _youtube.RefreshesUsed.Should().Be(2);
        _youtube.AccessTokensIssued.Should().HaveCount(1);
        var verified = await fixture.Database.ScalarAsync<string>(
            $"SELECT last_verified_at::text FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
        );
        verified.Should().NotBeNullOrEmpty();
        (JsonSerializer.Serialize(again) + _logger.Text)
            .Should()
            .NotContain(RefreshToken)
            .And.NotContain(AccessToken);
    }

    [Fact]
    public async Task AWithdrawnGrantMarksTheConnectionNeedsRepair()
    {
        var service = Service();
        var summary = await ConnectAsync(service);
        _youtube.Failure = YouTubeFailure.AuthRejected;

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(_tenant, _actor, summary.Id, default)
        );

        failure.Code.Should().Be("CONNECTION_NEEDS_REPAIR");
        var status = await fixture.Database.ScalarAsync<string>(
            $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
        );
        status.Should().Be("NEEDS_REPAIR");
    }

    [Fact]
    public async Task DisconnectWithdrawsTheGrantDeletesTheSecretAndRevokes()
    {
        var service = Service();
        var summary = await ConnectAsync(service);

        await service.DisconnectAsync(_tenant, _actor, summary.Id, default);

        _youtube.Revoked.Should().Equal(RefreshToken);
        _vault.Deleted.Should().Contain($"customer-connection-{summary.Id}");
        var status = await fixture.Database.ScalarAsync<string>(
            $"SELECT status FROM business.customer_provider_connections WHERE id = '{summary.Id}'"
        );
        status.Should().Be("REVOKED");
    }

    [Fact]
    public async Task ATenantCannotTestAnotherTenantsConnection()
    {
        var service = Service();
        var summary = await ConnectAsync(service);

        var failure = await Assert.ThrowsAsync<ProviderConnectionException>(() =>
            service.TestAsync(Guid.NewGuid(), _actor, summary.Id, default)
        );

        failure.Status.Should().Be(404);
    }

    [Fact]
    public async Task TheYouTubeInitFileCanBeAppliedAgain()
    {
        await fixture.Database.ApplyAsync(ProviderRegistryDatabase.YouTubeInit);
        await fixture.Database.ApplyAsync(ProviderRegistryDatabase.YouTubeInit);

        var count = await fixture.Database.ScalarAsync<long>(
            "SELECT count(*) FROM business.provider_configs WHERE provider_name = 'youtube' AND tenant_id IS NULL"
        );
        count.Should().Be(1);
    }

    private sealed class FakeResolver : IProviderCredentialResolver
    {
        public Task<ResolvedProviderCredential?> ResolveAsync(
            string providerName,
            CancellationToken ct
        ) =>
            Task.FromResult<ResolvedProviderCredential?>(
                providerName == "youtube"
                    ? new("youtube", "provider-youtube-ref", "v1", "bearer")
                    : null
            );
    }

    private sealed class FakeVault : ISecretVault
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

    private sealed class FakeYouTube : IYouTubeClient
    {
        public string? RefreshTokenToIssue { get; set; } = RefreshToken;
        public YouTubeFailure? Failure { get; set; }
        public int RefreshesUsed { get; private set; }
        public List<string> AccessTokensIssued { get; } = [];
        public List<string> Revoked { get; } = [];

        public Task<YouTubeTokens> ExchangeCodeAsync(
            string clientId,
            string clientSecret,
            string redirectUri,
            string code,
            CancellationToken ct
        ) => Task.FromResult(new YouTubeTokens(AccessToken, RefreshTokenToIssue));

        public Task<string> RefreshAccessTokenAsync(
            string clientId,
            string clientSecret,
            string refreshToken,
            CancellationToken ct
        )
        {
            if (Failure is { } failure)
                throw new YouTubeApiException(failure);
            RefreshesUsed++;
            refreshToken.Should().Be(RefreshToken);
            AccessTokensIssued.Add(AccessToken);
            return Task.FromResult(AccessToken);
        }

        public Task<YouTubeChannel> GetOwnChannelAsync(string accessToken, CancellationToken ct) =>
            Task.FromResult(
                new YouTubeChannel(
                    "UCsyntheticchannel0000001",
                    "Synthetic Channel",
                    "UUsyntheticchannel0000001"
                )
            );

        public Task<IReadOnlyList<YouTubeVideo>> GetLatestVideosAsync(
            string accessToken,
            string uploadsPlaylistId,
            int count,
            CancellationToken ct
        ) =>
            Task.FromResult<IReadOnlyList<YouTubeVideo>>([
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
            ]);

        public Task RevokeAsync(string token, CancellationToken ct)
        {
            Revoked.Add(token);
            return Task.CompletedTask;
        }
    }

    private sealed class UnusedGraph : IMetaGraphClient
    {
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
            throw new NotSupportedException();
    }

    private sealed class CapturingLogger : ILogger<YouTubeConnectionService>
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

    private sealed class CapturingLogger<T> : ILogger<T>
    {
        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) { }
    }
}
