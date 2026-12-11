// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R032
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Net;
using System.Net.Http.Headers;
using System.Text;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

internal sealed class MemoryAssetStore : IApprovedAssetBlobStore
{
    private readonly Dictionary<(Guid, Guid, string), StoredAsset> _assets = [];

    public bool Throws { get; set; }

    public int Reads { get; private set; }

    public void Put(Guid tenant, Guid relationship, string assetRef, byte[] bytes, string type) =>
        _assets[(tenant, relationship, assetRef)] = new StoredAsset(bytes, type);

    public Task<StoredAsset?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string assetRef,
        CancellationToken ct
    )
    {
        Reads++;
        if (Throws)
            return Task.FromException<StoredAsset?>(new IOException("store down"));
        return Task.FromResult(
            _assets.TryGetValue((tenantId, relationshipId, assetRef), out var found) ? found : null
        );
    }
}

public sealed class Wc218BAssetDeliveryTests
{
    private static readonly byte[] Picture = Encoding.UTF8.GetBytes("a-picture-the-owner-approved");

    private static readonly string PictureDigest = StoreBackedApprovedAssetSource.DigestOf(Picture);

    private static System.Text.Json.JsonElement Rendering(string digest, long bytes) =>
        System.Text.Json.JsonSerializer.SerializeToElement(
            new
            {
                caption = "Festival offer.",
                mediaKind = "IMAGE",
                assets = new[]
                {
                    new
                    {
                        @ref = "asset-1",
                        digest,
                        contentType = "image/jpeg",
                        bytes,
                        width = 1080,
                        height = 1350,
                    },
                },
                isAiGenerated = true,
                platformId = "INSTAGRAM",
            }
        );

    private sealed class World
    {
        public MemoryAssetStore Store { get; } = new();
        public FixedClock Clock { get; } = new(PublicationKit.Now);
        public MediaDeliveryUrlService Urls { get; }
        public ApprovedAssetDelivery Delivery { get; }

        public World()
        {
            Store.Put(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                "asset-1",
                Picture,
                "image/jpeg"
            );
            Urls = new MediaDeliveryUrlService(
                new StoreBackedApprovedAssetSource(Store),
                new MediaDeliveryOptions("https://media.test/api/v1/publication/media"),
                Clock
            );
            Delivery = new ApprovedAssetDelivery(Urls, Store);
        }

        public ExecutorRequest Request(string digest, long bytes) =>
            PublicationKit.Request(rendering: Rendering(digest, bytes));

        public Task<IssuedMediaUrl> IssueAsync(string? digest = null, long? bytes = null)
        {
            var request = Request(digest ?? PictureDigest, bytes ?? Picture.Length);
            return Urls.IssueAsync(
                request,
                InstagramRendering.Read(request.Rendering)!.Assets[0],
                default
            );
        }
    }

    private static string TokenOf(IssuedMediaUrl issued) =>
        issued.Url[(issued.Url.LastIndexOf('/') + 1)..];

    [Fact]
    public async Task AUrlIsIssuedFromTheAssetStoreAndServesTheApprovedBytesUntilSettled()
    {
        var world = new World();
        var issued = await world.IssueAsync();
        var token = TokenOf(issued);

        var first = await world.Delivery.ServeAsync(token, default);
        var second = await world.Delivery.ServeAsync(token, default);
        world.Urls.Settle(PublicationKit.Tenant, "slot-key-0001");
        var afterSettle = await world.Delivery.ServeAsync(token, default);

        Assert.StartsWith("https://media.test/api/v1/publication/media/", issued.Url);
        Assert.Equal(PictureDigest, issued.AssetDigest);
        Assert.Equal(Picture, first!.Content);
        Assert.Equal("image/jpeg", first.ContentType);
        Assert.Equal(PictureDigest, first.Digest);
        Assert.Equal(Picture, second!.Content);
        Assert.Null(afterSettle);
    }

    [Fact]
    public async Task AnAssetWhoseBytesAreNotTheApprovedDigestIsNeverIssuedAndNeverServed()
    {
        var world = new World();

        var wrongDigest = await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() =>
            world.IssueAsync(digest: new string('c', 64))
        );
        var wrongSize = await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() =>
            world.IssueAsync(bytes: Picture.Length + 1)
        );
        var issued = await world.IssueAsync();
        // The object is swapped after the URL was issued.
        world.Store.Put(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            "asset-1",
            [1, 2, 3],
            "image/jpeg"
        );

        Assert.Equal(PublicationCodes.DigestMismatch, wrongDigest.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, wrongSize.Code);
        Assert.Null(await world.Delivery.ServeAsync(TokenOf(issued), default));
    }

    [Fact]
    public async Task OneTenantsUrlNeverReachesAnotherTenantsAssetAndAnAbsentOrUnsafeRefIsRefused()
    {
        var world = new World();
        var other = PublicationKit.Request(rendering: Rendering(PictureDigest, Picture.Length)) with
        {
            TenantId = Guid.NewGuid(),
        };
        var absent = await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() =>
            world.Urls.IssueAsync(
                other,
                InstagramRendering.Read(other.Rendering)!.Assets[0],
                default
            )
        );
        var source = new StoreBackedApprovedAssetSource(world.Store);

        Assert.Equal(PublicationCodes.DigestMismatch, absent.Code);
        Assert.Null(await source.DescribeAsync(Guid.NewGuid(), Guid.NewGuid(), "asset-1", default));
        var reads = world.Store.Reads;
        foreach (
            var unsafeRef in new[] { "../x", "a/b", "", ".hidden", "a b", new string('a', 129) }
        )
            Assert.Null(
                await source.DescribeAsync(
                    PublicationKit.Tenant,
                    PublicationKit.Relationship,
                    unsafeRef,
                    default
                )
            );
        Assert.Equal(reads, world.Store.Reads);
        Assert.Null(
            await source.DescribeAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                null!,
                default
            )
        );
    }

    [Fact]
    public async Task AStoreThatFailsMeansNoUrlAndNothingServed()
    {
        var world = new World();
        var issued = await world.IssueAsync();
        world.Store.Throws = true;

        var served = await world.Delivery.ServeAsync(TokenOf(issued), default);
        var described = await new StoreBackedApprovedAssetSource(world.Store).DescribeAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            "asset-1",
            default
        );

        Assert.Null(served);
        Assert.Null(described);
        await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() => world.IssueAsync());
    }

    [Fact]
    public async Task OnlyAPlausibleLiveTokenIsLookedUpAndNothingIsReadForAnythingElse()
    {
        var world = new World();
        var reads = world.Store.Reads;

        foreach (
            var token in new[]
            {
                null,
                "",
                "short",
                new string('a', 65),
                new string('a', 31) + "/",
                new string('a', 43),
            }
        )
            Assert.Null(await world.Delivery.ServeAsync(token, default));

        Assert.Equal(reads, world.Store.Reads);
    }

    [Fact]
    public async Task TheRouteAnswersWithTheBytesAndNoStoreHeadersAndANotFoundForEverythingElse()
    {
        var world = new World();
        var issued = await world.IssueAsync();
        var controller = new PublicationMediaController(world.Delivery)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };

        var ok = await controller.GetAsync(TokenOf(issued), default);
        var missing = await controller.GetAsync(new string('z', 43), default);

        var file = Assert.IsType<FileContentResult>(ok);
        Assert.Equal(Picture, file.FileContents);
        Assert.Equal("image/jpeg", file.ContentType);
        Assert.Equal("private, no-store", controller.Response.Headers.CacheControl.ToString());
        Assert.Equal("nosniff", controller.Response.Headers.XContentTypeOptions.ToString());
        Assert.IsType<NotFoundResult>(missing);
    }

    [Fact]
    public void TheRouteIsAnonymousBecauseTheProviderHoldsNoIdentity()
    {
        var type = typeof(PublicationMediaController);

        Assert.NotNull(
            Attribute.GetCustomAttribute(
                type,
                typeof(Microsoft.AspNetCore.Authorization.AllowAnonymousAttribute)
            )
        );
        Assert.Equal(
            "api/v1/publication/media",
            ((RouteAttribute)Attribute.GetCustomAttribute(type, typeof(RouteAttribute))!).Template
        );
    }

    [Fact]
    public void AnAssetRefNamesOneObjectUnderItsTenantAndNothingElse()
    {
        Assert.True(AssetRefs.IsSafe(PictureDigest));
        Assert.True(AssetRefs.IsSafe("asset-1.jpg"));
        Assert.False(AssetRefs.IsSafe("..%2f"));
        Assert.False(AssetRefs.IsSafe(null));
    }

    [Fact]
    public async Task TheUnconfiguredStoreKnowsNoAsset()
    {
        Assert.Null(
            await new UnconfiguredApprovedAssetBlobStore().ReadAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                "asset-1",
                default
            )
        );
    }

    // ---- the HTTP asset store -------------------------------------------------------------------------------------------------

    private sealed class Handler(Func<HttpRequestMessage, HttpResponseMessage> respond)
        : HttpMessageHandler
    {
        public List<HttpRequestMessage> Seen { get; } = [];

        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        )
        {
            Seen.Add(request);
            return Task.FromResult(respond(request));
        }
    }

    private sealed class ForwardOnly(byte[] bytes) : MemoryStream(bytes)
    {
        // With no seek there is no length to state, so the limit must hold while reading.
        public override bool CanSeek => false;
    }

    private sealed class Token(string? value) : IStorageTokenSource
    {
        public Task<string?> GetTokenAsync(CancellationToken ct) => Task.FromResult(value);
    }

    private static HttpResponseMessage Blob(byte[] bytes, string? type = "image/jpeg")
    {
        var response = new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = new ByteArrayContent(bytes),
        };
        response.Content.Headers.ContentType = type is null
            ? null
            : MediaTypeHeaderValue.Parse(type);
        return response;
    }

    private static readonly Uri Container = new("https://store.test/assets/");

    [Fact]
    public async Task TheHttpStoreReadsTheKeyOfTheTenantAndRelationshipWithTheIdentityTokenOnly()
    {
        var handler = new Handler(_ => Blob(Picture, "Image/JPEG; charset=binary"));
        var store = new HttpApprovedAssetBlobStore(
            new HttpClient(handler),
            Container,
            new Token("t0k")
        );

        var asset = await store.ReadAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            "asset-1",
            default
        );

        var seen = Assert.Single(handler.Seen);
        Assert.Equal(
            $"https://store.test/assets/{PublicationKit.Tenant:D}/{PublicationKit.Relationship:D}/asset-1",
            seen.RequestUri!.ToString()
        );
        Assert.Equal("Bearer t0k", seen.Headers.Authorization!.ToString());
        Assert.Equal("2023-11-03", seen.Headers.GetValues("x-ms-version").Single());
        Assert.Equal("", seen.RequestUri.Query);
        Assert.Equal(Picture, asset!.Content);
        Assert.Equal("image/jpeg", asset.ContentType);
    }

    [Fact]
    public async Task TheHttpStoreReadsNothingWithoutATokenAnUnsafeRefAnAbsentObjectOrAFailure()
    {
        var calls = 0;
        HttpApprovedAssetBlobStore Store(Func<HttpResponseMessage> reply, string? token = "t") =>
            new(
                new HttpClient(
                    new Handler(_ =>
                    {
                        calls++;
                        return reply();
                    })
                ),
                Container,
                new Token(token)
            );
        var tenant = PublicationKit.Tenant;
        var relationship = PublicationKit.Relationship;

        Assert.Null(
            await Store(() => Blob(Picture), null).ReadAsync(tenant, relationship, "a", default)
        );
        Assert.Null(
            await Store(() => Blob(Picture)).ReadAsync(tenant, relationship, "../a", default)
        );
        Assert.Equal(0, calls);
        Assert.Null(
            await Store(() => new HttpResponseMessage(HttpStatusCode.NotFound))
                .ReadAsync(tenant, relationship, "a", default)
        );
        Assert.Null(
            await Store(() => new HttpResponseMessage(HttpStatusCode.Forbidden))
                .ReadAsync(tenant, relationship, "a", default)
        );
        Assert.Null(
            await Store(() => Blob(Picture, null)).ReadAsync(tenant, relationship, "a", default)
        );
        Assert.Equal(3, calls);
    }

    [Fact]
    public async Task TheHttpStoreRefusesAnObjectOverTheLimitWhetherOrNotItStatesItsLength()
    {
        var tooBig = new byte[ApprovedAssetLimits.MaxBytes + 1];
        var stated = new Handler(_ => Blob(tooBig));
        var streamed = new Handler(_ =>
        {
            var response = new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StreamContent(new ForwardOnly(tooBig)),
            };
            response.Content.Headers.ContentType = new MediaTypeHeaderValue("image/jpeg");
            return response;
        });

        foreach (var handler in new[] { stated, streamed })
            Assert.Null(
                await new HttpApprovedAssetBlobStore(
                    new HttpClient(handler),
                    Container,
                    new Token("t")
                ).ReadAsync(PublicationKit.Tenant, PublicationKit.Relationship, "a", default)
            );
    }

    [Theory]
    [InlineData("https://acct.blob.core.windows.net/assets", true)]
    [InlineData("http://acct.blob.core.windows.net/assets", false)]
    [InlineData("https://user:pw@acct.blob.core.windows.net/assets", false)]
    [InlineData("https://acct.blob.core.windows.net/assets?sig=x", false)]
    [InlineData("https://acct.blob.core.windows.net/assets#f", false)]
    [InlineData("assets", false)]
    [InlineData("", false)]
    [InlineData(null, false)]
    public void TheAssetStoreAddressMustBeHttpsWithNoCredentialInIt(string? value, bool valid) =>
        Assert.Equal(valid, new AssetStoreOptions(value).ContainerUri is not null);

    // ---- the managed identity token -------------------------------------------------------------------------------------------

    private static IConfiguration Config(params (string Key, string? Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.Select(pair => new KeyValuePair<string, string?>(pair.Key, pair.Value))
            )
            .Build();

    private static readonly (string, string?)[] Identity =
    [
        ("IDENTITY_ENDPOINT", "http://127.0.0.1:42356/msi/token"),
        ("IDENTITY_HEADER", "secret-header"),
    ];

    private static HttpResponseMessage TokenReply(
        string resource = "https://storage.azure.com",
        string expires = "\"expires_on\":\"1796983200\""
    ) =>
        new(HttpStatusCode.OK)
        {
            Content = new StringContent(
                $$"""{"access_token":"jwt-1","resource":"{{resource}}",{{expires}} }""",
                Encoding.UTF8,
                "application/json"
            ),
        };

    [Fact]
    public async Task TheIdentityTokenIsReadForStorageCachedAndReadAgainOnlyNearItsEnd()
    {
        var handler = new Handler(_ => TokenReply());
        var clock = new FixedClock(new DateTimeOffset(2026, 12, 11, 9, 0, 0, TimeSpan.Zero));
        var source = new ManagedIdentityStorageTokenSource(
            Config([.. Identity, ("WAOOAW_WID_MANAGED_IDENTITY_CLIENT_ID", "client-1")]),
            new HttpClient(handler),
            clock
        );

        var first = await source.GetTokenAsync(default);
        var second = await source.GetTokenAsync(default);
        // expires_on is 2026-12-11T10:00:00Z; the token is read again five minutes before that.
        clock.Value = clock.Value.AddMinutes(60);
        var third = await source.GetTokenAsync(default);

        Assert.Equal("jwt-1", first);
        Assert.Equal("jwt-1", second);
        Assert.Equal("jwt-1", third);
        Assert.Equal(2, handler.Seen.Count);
        var query = handler.Seen[0].RequestUri!.Query;
        Assert.Contains("resource=https%3A%2F%2Fstorage.azure.com", query);
        Assert.Contains("client_id=client-1", query);
        Assert.Equal(
            "secret-header",
            handler.Seen[0].Headers.GetValues("X-IDENTITY-HEADER").Single()
        );
    }

    [Fact]
    public async Task ATokenWithoutAnExpiryIsKeptForAShortFallbackOnly()
    {
        var handler = new Handler(_ => TokenReply(expires: "\"x\":1"));
        var clock = new FixedClock(PublicationKit.Now);
        var source = new ManagedIdentityStorageTokenSource(
            Config(Identity),
            new HttpClient(handler),
            clock
        );

        await source.GetTokenAsync(default);
        clock.Value = clock.Value.AddMinutes(9);
        await source.GetTokenAsync(default);
        clock.Value = clock.Value.AddMinutes(2);
        await source.GetTokenAsync(default);

        Assert.Equal(2, handler.Seen.Count);
        Assert.DoesNotContain("client_id", handler.Seen[0].RequestUri!.Query);
    }

    [Fact]
    public async Task NoTokenIsGivenForAMissingOrUnsafeEndpointAWrongResourceOrAFailedRead()
    {
        var clock = new FixedClock(PublicationKit.Now);
        var calls = 0;
        var handler = new Handler(_ =>
        {
            calls++;
            return TokenReply();
        });
        foreach (
            var config in new[]
            {
                Config(),
                Config(("IDENTITY_ENDPOINT", "http://127.0.0.1:1/t"), ("IDENTITY_HEADER", " ")),
                Config(("IDENTITY_ENDPOINT", "http://example.test/t"), ("IDENTITY_HEADER", "h")),
                Config(("IDENTITY_ENDPOINT", "https://127.0.0.1/t"), ("IDENTITY_HEADER", "h")),
                Config(("IDENTITY_ENDPOINT", "http://u:p@127.0.0.1/t"), ("IDENTITY_HEADER", "h")),
                Config(("IDENTITY_ENDPOINT", "http://127.0.0.1/t?x=1"), ("IDENTITY_HEADER", "h")),
                Config(("IDENTITY_ENDPOINT", "http://127.0.0.1/t#x"), ("IDENTITY_HEADER", "h")),
            }
        )
            Assert.Null(
                await new ManagedIdentityStorageTokenSource(
                    config,
                    new HttpClient(handler),
                    clock
                ).GetTokenAsync(default)
            );
        Assert.Equal(0, calls);

        foreach (
            var reply in new Func<HttpResponseMessage>[]
            {
                () => new HttpResponseMessage(HttpStatusCode.BadRequest),
                () => TokenReply(resource: "https://vault.azure.net"),
                () =>
                    new HttpResponseMessage(HttpStatusCode.OK)
                    {
                        Content = new StringContent("[]", Encoding.UTF8, "application/json"),
                    },
                () =>
                    new HttpResponseMessage(HttpStatusCode.OK)
                    {
                        Content = new StringContent(
                            """{"access_token":"","resource":"https://storage.azure.com"}""",
                            Encoding.UTF8,
                            "application/json"
                        ),
                    },
            }
        )
            Assert.Null(
                await new ManagedIdentityStorageTokenSource(
                    Config(Identity),
                    new HttpClient(new Handler(_ => reply())),
                    clock
                ).GetTokenAsync(default)
            );
    }

    // ---- registration ---------------------------------------------------------------------------------------------------------

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void TheRealAssetSourceReplacesTheDefaultWhateverTheOrderOfRegistration(bool wc217First)
    {
        var configuration = Config(
            ("Publication:AssetStoreUrl", "https://store.test/assets"),
            (CapabilityRuleSetJson.FileKey, "rules.json")
        );
        var services = new ServiceCollection();
        if (wc217First)
        {
            services.AddWc217Publication(configuration);
            services.AddWc218B(configuration);
        }
        else
        {
            services.AddWc218B(configuration);
            services.AddWc217Publication(configuration);
        }

        using var provider = services.BuildServiceProvider();

        Assert.IsType<StoreBackedApprovedAssetSource>(
            provider.GetRequiredService<IApprovedAssetSource>()
        );
        Assert.IsType<HttpApprovedAssetBlobStore>(
            provider.GetRequiredService<IApprovedAssetBlobStore>()
        );
        Assert.IsType<FileCapabilityRuleSource>(
            provider.GetRequiredService<ICapabilityRuleSource>()
        );
        Assert.NotNull(provider.GetRequiredService<ApprovedAssetDelivery>());
    }

    [Fact]
    public async Task WithNoAssetStoreAddressOrRulesFileEveryDefaultStillFailsClosed()
    {
        var configuration = Config();
        var services = new ServiceCollection();
        services.AddWc217Publication(configuration);
        services.AddWc218B(configuration);

        using var provider = services.BuildServiceProvider();

        Assert.IsType<UnconfiguredApprovedAssetBlobStore>(
            provider.GetRequiredService<IApprovedAssetBlobStore>()
        );
        Assert.IsType<SeedCapabilityRuleSource>(
            provider.GetRequiredService<ICapabilityRuleSource>()
        );
        Assert.Null(
            await provider
                .GetRequiredService<IApprovedAssetSource>()
                .DescribeAsync(
                    PublicationKit.Tenant,
                    PublicationKit.Relationship,
                    "asset-1",
                    default
                )
        );
    }
}
