// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R033, WC218-R032
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>
/// The acceptance replay of an Instagram post with a picture: the approved post, the scheduled slot, the delivery URL of the real service
/// over a fake asset store, a fake media host that fetches it through the public route, one post and the receipt on the timeline. It
/// reads the results file of the group G level 2 case for the shape of the receipt. No live provider is called; a live run needs a
/// separate Founder start.
/// </summary>
public sealed class Wc218BReplayTests
{
    private static readonly byte[] Picture = Encoding.UTF8.GetBytes("the-approved-picture");

    private static JsonElement Results()
    {
        using var document = JsonDocument.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "tests/fixtures/dma-mesh/scenarios/level-2-09-g-a-facebook-post-executes.json"
                )
            )
        );
        return document.RootElement.GetProperty("scenario").GetProperty("rs").Clone();
    }

    /// <summary>The media host of the fake provider: it fetches the picture from the URL it was given, as the provider would.</summary>
    private sealed class FetchingMeta(
        FakeMeta inner,
        PublicationMediaController route,
        MediaDeliveryUrlService urls
    ) : IMetaPublishConnection
    {
        public List<string> Fetched { get; } = [];
        public string? TokenAtPublish { get; private set; }
        public bool UrlLiveAtPublish { get; private set; }
        private string? _token;

        public Task<MetaPublishReadiness> GetReadinessAsync(
            Guid tenantId,
            string accountId,
            CancellationToken ct
        ) => inner.GetReadinessAsync(tenantId, accountId, ct);

        public async Task<string> CreateContainerAsync(
            ExecutorClearance clearance,
            Guid tenantId,
            Guid connectionId,
            MetaContainerSpec spec,
            CancellationToken ct
        )
        {
            _token = spec.MediaUrl[(spec.MediaUrl.LastIndexOf('/') + 1)..];
            var fetched = await route.GetAsync(_token, ct);
            Fetched.Add(
                fetched is FileContentResult file && file.FileContents.SequenceEqual(Picture)
                    ? "picture"
                    : "nothing"
            );
            return await inner.CreateContainerAsync(clearance, tenantId, connectionId, spec, ct);
        }

        public Task<MetaContainerStatus> GetContainerStatusAsync(
            ExecutorClearance clearance,
            Guid tenantId,
            Guid connectionId,
            string containerId,
            CancellationToken ct
        ) => inner.GetContainerStatusAsync(clearance, tenantId, connectionId, containerId, ct);

        public Task<string> PublishContainerAsync(
            ExecutorClearance clearance,
            Guid tenantId,
            Guid connectionId,
            string containerId,
            CancellationToken ct
        )
        {
            TokenAtPublish = _token;
            UrlLiveAtPublish = _token is not null && urls.Resolve(_token) is not null;
            return inner.PublishContainerAsync(clearance, tenantId, connectionId, containerId, ct);
        }

        public Task<MetaPublishedMedia> ReadMediaAsync(
            ExecutorClearance clearance,
            Guid tenantId,
            Guid connectionId,
            string mediaId,
            CancellationToken ct
        ) => inner.ReadMediaAsync(clearance, tenantId, connectionId, mediaId, ct);
    }

    [Fact]
    public async Task R033AnApprovedPostInItsSlotMakesOneInstagramPostFromTheStoredPictureAndTheReceiptIsOnTheTimeline()
    {
        var results = Results();
        var rig = new PublicationRig();
        var store = new MemoryAssetStore();
        store.Put(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            "asset-1",
            Picture,
            "image/jpeg"
        );
        var urls = new MediaDeliveryUrlService(
            new StoreBackedApprovedAssetSource(store),
            new MediaDeliveryOptions("https://media.test/api/v1/publication/media"),
            rig.Clock
        );
        var route = new PublicationMediaController(new ApprovedAssetDelivery(urls, store))
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        var host = new FetchingMeta(rig.Meta, route, urls);
        var reconciler = new PublicationReconciler(
            rig.Store,
            host,
            rig.Stop,
            rig.Settler,
            rig.Timeline,
            urls,
            rig.Clock,
            rig.Timing
        );
        var service = new PublicationService(
            rig.Store,
            rig.Chain,
            host,
            urls,
            new SeedCapabilityRuleSource(),
            rig.Approvals,
            reconciler,
            rig.Timeline,
            new PublicationOptions(true),
            rig.Clock,
            rig.Timing
        );
        var request = PublicationKit.Request(
            rendering: JsonSerializer.SerializeToElement(
                new
                {
                    caption = "Festival offer from the clinic.",
                    mediaKind = "IMAGE",
                    assets = new[]
                    {
                        new
                        {
                            @ref = "asset-1",
                            digest = StoreBackedApprovedAssetSource.DigestOf(Picture),
                            contentType = "image/jpeg",
                            bytes = Picture.Length,
                            width = 1080,
                            height = 1350,
                        },
                    },
                    isAiGenerated = true,
                    platformId = "INSTAGRAM",
                    slotDate = "2026-12-11",
                }
            )
        );

        var outcome = await service.PublishAsync(request, PublicationKit.Context, default);
        var repeat = await service.PublishAsync(request, PublicationKit.Context, default);

        Assert.Equal("ACCEPTED", results.GetProperty("status").GetString());
        Assert.Equal(
            "execution.published",
            results.GetProperty("later").GetProperty("event").GetString()
        );
        Assert.Equal(
            0,
            results.GetProperty("later").GetProperty("receipt").GetProperty("costRupees").GetInt32()
        );
        Assert.Equal(PublicationStates.Published, outcome.Receipt.State);
        Assert.Equal(PublicationItemStates.Published, outcome.ItemState);
        Assert.NotNull(outcome.Receipt.PublicationRef);
        Assert.NotNull(outcome.Receipt.ReceiptDigest);
        Assert.Equal(outcome.Receipt.ReceiptDigest, repeat.Receipt.ReceiptDigest);
        Assert.Equal(["picture"], host.Fetched);
        Assert.Equal(1, rig.Meta.CreateCalls);
        Assert.Equal(1, rig.Meta.PublishCalls);
        var entry = Assert.Single(rig.Timeline.Entries);
        Assert.Equal(PublicationStates.Published, entry.State);
        Assert.Equal(PublicationKit.Item, entry.ItemId);
        Assert.Equal(outcome.Receipt.PublicationRef, entry.PublicationRef);
        // The URL ended when the container was FINISHED, before media_publish was called.
        Assert.NotNull(host.TokenAtPublish);
        Assert.False(host.UrlLiveAtPublish);
        Assert.Null(await route.GetAsync(host.TokenAtPublish!, default) as FileContentResult);
    }
}
