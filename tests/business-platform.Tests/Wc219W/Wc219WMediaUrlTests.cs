// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: durable delivery URLs of approved assets)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Booking;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;
using PublicationClock = Waooaw.BusinessPlatform.Tests.Publication.FixedClock;

namespace Waooaw.BusinessPlatform.Tests.Wc219W;

public sealed class Wc219WMediaUrlTests
{
    private static readonly byte[] Picture = Encoding.UTF8.GetBytes("a-picture-the-owner-approved");
    private static readonly string PictureDigest = StoreBackedApprovedAssetSource.DigestOf(Picture);

    private sealed class FlakyStore(IMediaUrlGrantStore inner) : IMediaUrlGrantStore
    {
        public bool FailAdd { get; set; }
        public bool FailFind { get; set; }
        public bool FailRevoke { get; set; }
        public bool FailPurge { get; set; }

        public Task AddAsync(MediaUrlGrant grant, CancellationToken ct) =>
            FailAdd ? Task.FromException(new IOException("down")) : inner.AddAsync(grant, ct);

        public Task<MediaUrlGrant?> FindAsync(string tokenHash, CancellationToken ct) =>
            FailFind
                ? Task.FromException<MediaUrlGrant?>(new IOException("down"))
                : inner.FindAsync(tokenHash, ct);

        public Task<IReadOnlyList<string>> RevokeAsync(
            Guid tenantId,
            string idempotencyKey,
            DateTimeOffset at,
            CancellationToken ct
        ) =>
            FailRevoke
                ? Task.FromException<IReadOnlyList<string>>(new IOException("down"))
                : inner.RevokeAsync(tenantId, idempotencyKey, at, ct);

        public Task PurgeAsync(DateTimeOffset asOf, CancellationToken ct) =>
            FailPurge ? Task.FromException(new IOException("down")) : inner.PurgeAsync(asOf, ct);
    }

    private sealed class World
    {
        public MemoryAssetStore Assets { get; } = new();
        public PublicationClock Clock { get; } = new(PublicationKit.Now);
        public InMemoryMediaUrlGrantStore Rows { get; } = new();
        public FlakyStore Store { get; }
        public CollectingLogger<MediaDeliveryUrlService> Log { get; } = new();

        public World()
        {
            Store = new FlakyStore(Rows);
            Assets.Put(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                "asset-1",
                Picture,
                "image/jpeg"
            );
        }

        /// <summary>One more instance of the service over the same store: another replica, or the same one after a restart.</summary>
        public MediaDeliveryUrlService Instance() =>
            new(
                new StoreBackedApprovedAssetSource(Assets),
                new MediaDeliveryOptions("https://media.test/api/v1/publication/media"),
                Clock,
                null,
                Log,
                Store
            );

        public async Task<IssuedMediaUrl> IssueAsync(
            MediaDeliveryUrlService service,
            string key = "slot-key-0001"
        )
        {
            var request = PublicationKit.Request(
                key: key,
                rendering: JsonSerializer.SerializeToElement(
                    new
                    {
                        caption = "Festival offer.",
                        mediaKind = "IMAGE",
                        assets = new[]
                        {
                            new
                            {
                                @ref = "asset-1",
                                digest = PictureDigest,
                                contentType = "image/jpeg",
                                bytes = Picture.Length,
                                width = 1080,
                                height = 1350,
                            },
                        },
                        isAiGenerated = true,
                        platformId = "INSTAGRAM",
                    }
                )
            );
            return await service.IssueAsync(
                request,
                InstagramRendering.Read(request.Rendering)!.Assets[0],
                default
            );
        }
    }

    private static string TokenOf(IssuedMediaUrl issued) =>
        issued.Url[(issued.Url.LastIndexOf('/') + 1)..];

    private static string HashOf(string token) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(token)));

    [Fact]
    public async Task AUrlOneInstanceIssuedIsServedByAnotherAndRevokedForBoth()
    {
        var world = new World();
        var issuer = world.Instance();
        var other = world.Instance();
        var token = TokenOf(await world.IssueAsync(issuer));
        var delivery = new ApprovedAssetDelivery(other, world.Assets);

        var served = await delivery.ServeAsync(token, default);
        await other.SettleAsync(PublicationKit.Tenant, "slot-key-0001", default);

        Assert.Equal(Picture, served!.Content);
        Assert.Null(await issuer.ResolveAsync(token, default));
        Assert.Null(await delivery.ServeAsync(token, default));
    }

    [Fact]
    public async Task OnlyTheHashOfTheTokenIsStoredNeverTheTokenOrTheUrl()
    {
        var world = new World();
        var token = TokenOf(await world.IssueAsync(world.Instance()));

        var byToken = await world.Rows.FindAsync(token, default);
        var byHash = await world.Rows.FindAsync(HashOf(token), default);

        Assert.Null(byToken);
        Assert.Equal(PictureDigest, byHash!.Digest);
        Assert.Equal("asset-1", byHash.AssetRef);
        Assert.DoesNotContain(token, byHash.ToString());
    }

    [Fact]
    public async Task AUrlEndsAtItsExpiryAndAnOldRowIsPurgedAfterTheRetention()
    {
        var world = new World();
        var service = world.Instance();
        var token = TokenOf(await world.IssueAsync(service));

        world.Clock.Value += TimeSpan.FromHours(24);
        var expired = await service.ResolveAsync(token, default);
        var stillStored = await world.Rows.FindAsync(HashOf(token), default);
        world.Clock.Value += MediaUrlRetention.AfterExpiry + TimeSpan.FromMinutes(1);
        await world.IssueAsync(service, "slot-key-0002");
        var purged = await world.Rows.FindAsync(HashOf(token), default);

        Assert.Null(expired);
        Assert.NotNull(stillStored);
        Assert.Null(purged);
    }

    [Fact]
    public async Task AStoreThatCannotBeReadServesNothingAndARevokeThatFailsIsLoggedNotThrown()
    {
        var world = new World();
        var service = world.Instance();
        var token = TokenOf(await world.IssueAsync(service));

        world.Store.FailFind = true;
        var unreadable = await service.ResolveAsync(token, default);
        world.Store.FailFind = false;
        world.Store.FailRevoke = true;
        await service.SettleAsync(PublicationKit.Tenant, "slot-key-0001", default);

        Assert.Null(unreadable);
        Assert.Contains(world.Log.Messages, line => line.Contains("media_url_unreadable"));
        Assert.Contains(world.Log.Messages, line => line.Contains("media_url_revoke_failed"));
        Assert.DoesNotContain(world.Log.Messages, line => line.Contains(token));
    }

    [Fact]
    public async Task APurgeThatFailsNeverStopsAnIssueButAWriteThatFailsDoes()
    {
        var world = new World();
        var service = world.Instance();

        world.Store.FailPurge = true;
        var issued = await world.IssueAsync(service);
        world.Store.FailAdd = true;
        await Assert.ThrowsAsync<IOException>(() => world.IssueAsync(service, "slot-key-0002"));

        Assert.NotNull(await service.ResolveAsync(TokenOf(issued), default));
        Assert.Contains(world.Log.Messages, line => line.Contains("media_url_purge_failed"));
    }

    [Fact]
    public async Task TheSynchronousMembersAndAnEmptyTokenStillWork()
    {
        var world = new World();
        var service = world.Instance();
        var token = TokenOf(await world.IssueAsync(service));

        var resolved = service.Resolve(token);
        service.Settle(PublicationKit.Tenant, "slot-key-0001");

        Assert.Equal(PictureDigest, resolved!.Digest);
        Assert.Null(service.Resolve(token));
        Assert.Null(await service.ResolveAsync("", default));
    }

    [Fact]
    public async Task RevokingTwiceOrForAnotherTenantChangesNothingMore()
    {
        var world = new World();
        var service = world.Instance();
        var token = TokenOf(await world.IssueAsync(service));

        var other = await world.Rows.RevokeAsync(
            Guid.NewGuid(),
            "slot-key-0001",
            world.Clock.Value,
            default
        );
        var first = await world.Rows.RevokeAsync(
            PublicationKit.Tenant,
            "slot-key-0001",
            world.Clock.Value,
            default
        );
        var second = await world.Rows.RevokeAsync(
            PublicationKit.Tenant,
            "slot-key-0001",
            world.Clock.Value,
            default
        );

        Assert.Empty(other);
        Assert.Equal(PictureDigest, Assert.Single(first));
        Assert.Empty(second);
        Assert.Null(await service.ResolveAsync(token, default));
    }
}
