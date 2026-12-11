// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R005, WC217-R007, WC217-R013, WC217-R022, WC217-R023
// Constitutional basis: C-023, C-059, C-062, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>The Meta custody component on the real connections tables, with a fake vault and a scripted Graph client.</summary>
public sealed class MetaPublishCustodyTests(ProviderConnectionServiceFixture fixture)
    : IClassFixture<ProviderConnectionServiceFixture>
{
    private const string PageToken = "synthetic-page-token-for-custody";

    private sealed class Vault : ISecretVault
    {
        public Dictionary<string, string> Secrets { get; } = [];
        public bool Down { get; set; }

        public Task<string> SetSecretAsync(string secretName, string value, CancellationToken ct)
        {
            Secrets[secretName] = value;
            return Task.FromResult("version00000001");
        }

        public Task<string?> GetSecretAsync(
            string secretName,
            string? version,
            CancellationToken ct
        ) =>
            Down
                ? throw new ProviderSecretStoreException("vault down")
                : Task.FromResult(Secrets.GetValueOrDefault(secretName));

        public Task DeleteSecretAsync(string secretName, CancellationToken ct) =>
            Task.CompletedTask;
    }

    private sealed class Graph : IMetaGraphClient
    {
        public List<string> Tokens { get; } = [];
        public List<GraphContainerSpec> Specs { get; } = [];
        public MetaGraphException? Failure { get; set; }
        public string ContainerStatus { get; set; } = "FINISHED";
        public string? ConfigIssue { get; set; }

        private void Seen(string token)
        {
            Tokens.Add(token);
            if (Failure is not null)
                throw Failure;
        }

        public Task<string> ResolveInstagramAccountAsync(
            string pageId,
            string pageToken,
            CancellationToken ct
        )
        {
            Seen(pageToken);
            return Task.FromResult("1784");
        }

        public Task<string> CreateInstagramContainerAsync(
            string instagramUserId,
            string pageToken,
            GraphContainerSpec spec,
            CancellationToken ct
        )
        {
            Seen(pageToken);
            Specs.Add(spec);
            return Task.FromResult("9001");
        }

        public Task<GraphContainerState> GetContainerStatusAsync(
            string containerId,
            string pageToken,
            CancellationToken ct
        )
        {
            Seen(pageToken);
            return Task.FromResult(new GraphContainerState(ContainerStatus, null));
        }

        public Task<string> PublishInstagramContainerAsync(
            string instagramUserId,
            string pageToken,
            string containerId,
            CancellationToken ct
        )
        {
            Seen(pageToken);
            return Task.FromResult("7001");
        }

        public Task<GraphMediaDetail> ReadInstagramMediaDetailAsync(
            string mediaId,
            string pageToken,
            CancellationToken ct
        )
        {
            Seen(pageToken);
            return Task.FromResult(
                new GraphMediaDetail(
                    mediaId,
                    "https://www.instagram.com/p/x/",
                    PublicationKit.Now,
                    ConfigIssue
                )
            );
        }

        public Task<IReadOnlyList<MetaPost>> ReadPagePostsAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<IReadOnlyList<MetaPost>> ReadInstagramMediaAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<string> ExchangeCodeAsync(
            string appId,
            string appSecret,
            string redirectUri,
            string code,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<string> ExtendUserTokenAsync(
            string appId,
            string appSecret,
            string userToken,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<IReadOnlyList<MetaPage>> ListPagesAsync(
            string userToken,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<string> PublishAsync(
            string pageId,
            string pageToken,
            string message,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }

    private readonly Guid _tenant = Guid.NewGuid();
    private readonly Vault _vault = new();
    private readonly Graph _graph = new();
    private readonly FakeConnections _connections = new();
    private readonly ExecutorClearance _clearance = new(
        PublicationKit.Decision,
        ExecutorOperations.InstagramPostContent
    );

    private ProviderCustodyMetaPublishConnection Custody(bool withInstagramAdapter = true) =>
        new(
            _connections,
            new SocialCallLedger(
                new PooledDbContextFactory<CustomerConnectionsDbContext>(
                    new DbContextOptionsBuilder<CustomerConnectionsDbContext>()
                        .UseNpgsql(fixture.AppConnectionString)
                        .Options
                ),
                TimeProvider.System
            ),
            _vault,
            new SocialPlatformRegistry(withInstagramAdapter ? [new InstagramAdapter(_graph)] : []),
            TimeProvider.System
        );

    private async Task<Guid> InsertAsync(string status = "CONNECTED", bool withSecret = true)
    {
        var id = Guid.NewGuid();
        if (withSecret)
            _vault.Secrets[$"customer-connection-{id}"] = PageToken;
        await fixture.Database.ExecuteAsync(
            $"""
            INSERT INTO business.customer_provider_connections
              (id, tenant_id, provider, status, account_id, account_name, scopes, secret_name, secret_version, created_by)
            VALUES ('{id}', '{_tenant}', 'meta', '{status}', '{id.ToString("N")[
                ..12
            ]}', 'Synthetic Page', ARRAY['instagram_basic','instagram_content_publish'],
                    'customer-connection-{id}', 'version00000001', '{Guid.NewGuid()}')
            """
        );
        return id;
    }

    private async Task<string> StatusAsync(Guid id) =>
        await fixture.Database.ScalarAsync<string>(
            $"SELECT status FROM business.customer_provider_connections WHERE id = '{id}'"
        );

    private static MetaContainerSpec Spec() =>
        new("IMAGE", "https://media.test/d/abc", "Hello", true);

    [Fact]
    public async Task ReadinessIsReadFromTheConnectionFactsWithoutCallingTheProvider()
    {
        var custody = Custody();
        var id = Guid.NewGuid();
        Task<MetaPublishReadiness> Ask() => custody.GetReadinessAsync(_tenant, "acct-1", default);

        Assert.Equal(MetaReadinessStates.NeedsConnection, (await Ask()).State);

        _connections.Facts.Add(
            new ConnectionFacts(id, "META_FACEBOOK", "CONNECTED", "acct-1", "Page")
        );
        Assert.Equal(MetaReadinessStates.ScopeMissing, (await Ask()).State);

        _connections.Facts.Clear();
        _connections.Facts.Add(
            new ConnectionFacts(
                id,
                "META_INSTAGRAM",
                "NEEDS_REPAIR",
                "acct-1",
                "Page",
                ["instagram_basic"]
            )
        );
        Assert.Equal(MetaReadinessStates.NeedsRepair, (await Ask()).State);

        _connections.Facts.Clear();
        _connections.Facts.Add(
            new ConnectionFacts(
                id,
                "META_INSTAGRAM",
                "CONNECTED",
                "acct-1",
                "Page",
                ["instagram_basic"],
                ConnectionHealth.NeedsRepair
            )
        );
        Assert.Equal(MetaReadinessStates.NeedsRepair, (await Ask()).State);

        _connections.Facts.Clear();
        _connections.Facts.Add(
            new ConnectionFacts(
                id,
                "META_INSTAGRAM",
                "CONNECTED",
                "acct-1",
                "Page",
                ["pages_show_list"]
            )
        );
        Assert.Equal(MetaReadinessStates.ScopeMissing, (await Ask()).State);

        _connections.Facts.Clear();
        _connections.Facts.Add(
            new ConnectionFacts(
                id,
                "META_INSTAGRAM",
                "CONNECTED",
                "acct-1",
                "Page",
                ["instagram_basic"]
            )
        );
        var ready = await Ask();
        Assert.Equal((MetaReadinessStates.Ready, (Guid?)id), (ready.State, ready.ConnectionId));
        Assert.Empty(_graph.Tokens);
    }

    [Fact]
    public async Task AContainerIsCreatedAndPublishedWithTheTokenHeldOnlyInsideTheCallAndEveryCallIsRecorded()
    {
        var id = await InsertAsync();
        var custody = Custody();

        var container = await custody.CreateContainerAsync(
            _clearance,
            _tenant,
            id,
            Spec(),
            default
        );
        var status = await custody.GetContainerStatusAsync(
            _clearance,
            _tenant,
            id,
            container,
            default
        );
        var media = await custody.PublishContainerAsync(
            _clearance,
            _tenant,
            id,
            container,
            default
        );
        var detail = await custody.ReadMediaAsync(_clearance, _tenant, id, media, default);

        Assert.Equal(("9001", "FINISHED", "7001"), (container, status.Code, media));
        Assert.Equal("https://www.instagram.com/p/x/", detail.Permalink);
        Assert.All(_graph.Tokens, token => Assert.Equal(PageToken, token));
        var spec = Assert.Single(_graph.Specs);
        Assert.True(spec.IsAiGenerated);
        Assert.Equal(
            1L,
            await fixture.Database.ScalarAsync<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE tenant_id = '{_tenant}' AND operation = 'PUBLISH' AND outcome = 'OK' AND reference = '7001'"
            )
        );
        Assert.Equal("CONNECTED", await StatusAsync(id));
    }

    [Fact]
    public async Task ARefusedTokenSetsNeedsRepairOnTheConnectionAndIsNeverRetried()
    {
        var id = await InsertAsync();
        _graph.Failure = new MetaGraphException(MetaGraphFailure.AuthRejected);
        var custody = Custody();

        var refused = await Assert.ThrowsAsync<MetaPublishException>(() =>
            custody.CreateContainerAsync(_clearance, _tenant, id, Spec(), default)
        );
        var again = await Assert.ThrowsAsync<MetaPublishException>(() =>
            custody.CreateContainerAsync(_clearance, _tenant, id, Spec(), default)
        );

        Assert.Equal(MetaPublishFailure.CredentialExpired, refused.Failure);
        Assert.Equal(MetaPublishFailure.CredentialExpired, again.Failure);
        Assert.Equal("NEEDS_REPAIR", await StatusAsync(id));
        Assert.Single(_graph.Tokens);
    }

    [Fact]
    public async Task APublishRefusalIsRecordedAsFailedAndMappedToTheClosedRefusal()
    {
        var id = await InsertAsync();
        _graph.Failure = new MetaGraphException(MetaGraphFailure.ContentRejected);

        var refused = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody().PublishContainerAsync(_clearance, _tenant, id, "9001", default)
        );

        Assert.Equal(MetaPublishFailure.ContentRejected, refused.Failure);
        Assert.NotNull(refused.OwnerMessage);
        Assert.Equal(
            1L,
            await fixture.Database.ScalarAsync<long>(
                $"SELECT count(*) FROM business.social_connection_calls WHERE tenant_id = '{_tenant}' AND outcome = 'FAILED'"
            )
        );
        Assert.Equal("CONNECTED", await StatusAsync(id));
    }

    [Theory]
    [InlineData(MetaGraphFailure.RateLimited, MetaPublishFailure.RateLimited)]
    [InlineData(MetaGraphFailure.Unavailable, MetaPublishFailure.Unavailable)]
    [InlineData(MetaGraphFailure.AccountUnsupported, MetaPublishFailure.AccountUnsupported)]
    [InlineData(MetaGraphFailure.NoInstagramAccount, MetaPublishFailure.AccountUnsupported)]
    public async Task EveryOtherGraphFailureIsMappedAndLeavesTheConnectionAlone(
        MetaGraphFailure graph,
        MetaPublishFailure expected
    )
    {
        var id = await InsertAsync();
        _graph.Failure = new MetaGraphException(graph);

        var refused = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody().GetContainerStatusAsync(_clearance, _tenant, id, "9001", default)
        );

        Assert.Equal(expected, refused.Failure);
        Assert.Equal("CONNECTED", await StatusAsync(id));
    }

    [Fact]
    public async Task AConnectionThatIsMissingOrNeedsRepairOrHasNoSecretIsRefusedBeforeTheProviderIsCalled()
    {
        var missing = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody().ReadMediaAsync(_clearance, _tenant, Guid.NewGuid(), "7001", default)
        );
        var broken = await InsertAsync("NEEDS_REPAIR");
        var needsRepair = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody().ReadMediaAsync(_clearance, _tenant, broken, "7001", default)
        );
        var withoutSecret = await InsertAsync(withSecret: false);
        var noSecret = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody().ReadMediaAsync(_clearance, _tenant, withoutSecret, "7001", default)
        );

        Assert.Equal(MetaPublishFailure.NotConfigured, missing.Failure);
        Assert.Equal(MetaPublishFailure.CredentialExpired, needsRepair.Failure);
        Assert.Equal(MetaPublishFailure.CredentialExpired, noSecret.Failure);
        Assert.Equal("NEEDS_REPAIR", await StatusAsync(withoutSecret));
        Assert.Empty(_graph.Tokens);
    }

    [Fact]
    public async Task AVaultThatIsDownIsUnavailableAndAMissingInstagramAdapterIsNotConfigured()
    {
        var id = await InsertAsync();
        _vault.Down = true;
        var down = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody().CreateContainerAsync(_clearance, _tenant, id, Spec(), default)
        );
        _vault.Down = false;
        var noAdapter = await Assert.ThrowsAsync<MetaPublishException>(() =>
            Custody(withInstagramAdapter: false)
                .CreateContainerAsync(_clearance, _tenant, id, Spec(), default)
        );

        Assert.Equal(MetaPublishFailure.Unavailable, down.Failure);
        Assert.Equal(MetaPublishFailure.NotConfigured, noAdapter.Failure);
        Assert.Equal("CONNECTED", await StatusAsync(id));
    }
}
