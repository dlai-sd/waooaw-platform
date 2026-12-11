// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R010
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class MediaDeliveryUrlServiceTests
{
    private sealed class Assets(ApprovedAssetFacts? facts) : IApprovedAssetSource
    {
        public Task<ApprovedAssetFacts?> DescribeAsync(
            Guid tenantId,
            Guid relationshipId,
            string assetRef,
            CancellationToken ct
        ) => Task.FromResult(facts);
    }

    private sealed class Capture : ILogger<MediaDeliveryUrlService>
    {
        public List<string> Lines { get; } = [];

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) => Lines.Add(formatter(state, exception));
    }

    private static readonly ApprovedAssetFacts Matching = new(
        PublicationKit.AssetDigest,
        "image/jpeg",
        500_000
    );

    private static (MediaDeliveryUrlService Service, FixedClock Clock, Capture Log) Build(
        ApprovedAssetFacts? facts,
        string? baseUrl = "https://media.test/d"
    )
    {
        var clock = new FixedClock(PublicationKit.Now);
        var log = new Capture();
        return (
            new MediaDeliveryUrlService(
                new Assets(facts),
                new MediaDeliveryOptions(baseUrl),
                clock,
                null,
                log
            ),
            clock,
            log
        );
    }

    private static RenderingAsset Asset() =>
        InstagramRendering.Read(PublicationKit.ImageRendering())!.Assets[0];

    private static string TokenOf(IssuedMediaUrl issued) =>
        issued.Url[(issued.Url.LastIndexOf('/') + 1)..];

    [Fact]
    public async Task AUrlIsIssuedOnlyForAnApprovedDigestWithAnUnguessablePathThatNamesNoCustomer()
    {
        var (service, _, _) = Build(Matching);

        var issued = await service.IssueAsync(PublicationKit.Request(), Asset(), default);

        Assert.StartsWith("https://media.test/d/", issued.Url);
        Assert.True(TokenOf(issued).Length >= 40);
        Assert.DoesNotContain(PublicationKit.Tenant.ToString("D"), issued.Url);
        Assert.DoesNotContain(PublicationKit.Relationship.ToString("N"), issued.Url);
        Assert.Equal(PublicationKit.Now.AddHours(24), issued.ExpiresAt);
        Assert.Equal(PublicationKit.AssetDigest, issued.AssetDigest);
    }

    [Fact]
    public async Task ADigestThatIsNotInTheApprovedRenderingIsNeverIssued()
    {
        var (service, _, _) = Build(Matching);

        var refused = await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() =>
            service.IssueAsync(
                PublicationKit.Request(),
                Asset() with
                {
                    Digest = new string('d', 64),
                },
                default
            )
        );

        Assert.Equal(PublicationCodes.DigestMismatch, refused.Code);
    }

    [Theory]
    [InlineData("other-type")]
    [InlineData("other-size")]
    [InlineData("other-digest")]
    [InlineData("unknown-asset")]
    public async Task AnAssetWhoseStoredTypeSizeOrDigestDiffersFromTheApprovedOneIsRefused(
        string scenario
    )
    {
        ApprovedAssetFacts? facts = scenario switch
        {
            "other-type" => Matching with { ContentType = "image/png" },
            "other-size" => Matching with { Bytes = 1 },
            "other-digest" => Matching with { Digest = new string('e', 64) },
            _ => null,
        };
        var (service, _, _) = Build(facts);

        var refused = await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() =>
            service.IssueAsync(PublicationKit.Request(), Asset(), default)
        );

        Assert.Equal(PublicationCodes.DigestMismatch, refused.Code);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("http://media.test/d")]
    [InlineData("not a url")]
    public async Task WithoutAnHttpsBaseUrlNoUrlIsIssued(string? baseUrl)
    {
        var (service, _, _) = Build(Matching, baseUrl);

        var refused = await Assert.ThrowsAsync<MediaDeliveryRefusedException>(() =>
            service.IssueAsync(PublicationKit.Request(), Asset(), default)
        );

        Assert.Equal(PublicationCodes.NotConfigured, refused.Code);
    }

    [Fact]
    public async Task TheUrlIsMultiFetchValidFromCreationAndRevokedOnSettle()
    {
        var (service, _, _) = Build(Matching);
        var request = PublicationKit.Request();
        var issued = await service.IssueAsync(request, Asset(), default);
        var token = TokenOf(issued);

        var first = service.Resolve(token);
        var second = service.Resolve(token);
        service.Settle(request.TenantId, request.IdempotencyKey);
        var afterSettle = service.Resolve(token);

        Assert.NotNull(first);
        Assert.Equal(first, second);
        Assert.Equal("asset-1", first!.AssetRef);
        Assert.Equal(PublicationKit.AssetDigest, first.Digest);
        Assert.Null(afterSettle);
    }

    [Fact]
    public async Task TheUrlIsNeverValidPastTheContainersTwentyFourHourLife()
    {
        var (service, clock, _) = Build(Matching);
        var issued = await service.IssueAsync(PublicationKit.Request(), Asset(), default);
        var token = TokenOf(issued);

        clock.Value = PublicationKit.Now.AddHours(24).AddSeconds(-1);
        var justInside = service.Resolve(token);
        clock.Value = PublicationKit.Now.AddHours(24);
        var atTheEnd = service.Resolve(token);

        Assert.NotNull(justInside);
        Assert.Null(atTheEnd);
        Assert.Null(service.Resolve("a-token-that-was-never-issued"));
    }

    [Fact]
    public async Task TheUrlIsLoggedByDigestOnlyAndNeverPrintsItself()
    {
        var (service, _, log) = Build(Matching);
        var request = PublicationKit.Request();

        var issued = await service.IssueAsync(request, Asset(), default);
        service.Settle(request.TenantId, request.IdempotencyKey);

        Assert.All(log.Lines, line => Assert.Contains(PublicationKit.AssetDigest, line));
        Assert.All(log.Lines, line => Assert.DoesNotContain(TokenOf(issued), line));
        Assert.DoesNotContain(TokenOf(issued), issued.ToString());
        Assert.Equal(2, log.Lines.Count);
    }
}
