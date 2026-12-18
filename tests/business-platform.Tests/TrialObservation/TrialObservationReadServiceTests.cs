// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R067, WC220-R058)
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Text.Json;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.TrialObservation;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class TrialObservationReadServiceTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly DateTimeOffset Now = new(2026, 12, 18, 9, 0, 0, TimeSpan.Zero);

    private sealed class Clock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class Places(PlaceRecord? place, string? failure = null) : IPlacesClient
    {
        public Task<PlaceRecord> ReadPlaceAsync(string placeId, CancellationToken ct) =>
            failure is not null ? Task.FromException<PlaceRecord>(new PlacesUnavailableException(failure)) : Task.FromResult(place!);
    }

    private sealed class Reader(Func<string, GbpFieldReadback> read) : IGoogleBusinessReader
    {
        public Task<GbpPostReadback> GetPostAsync(GoogleCallContext context, string postRef, CancellationToken ct) => throw new NotSupportedException();

        public Task<GbpPostReadback> FindPostByContentAsync(GoogleCallContext context, string contentDigest, CancellationToken ct) => throw new NotSupportedException();

        public Task<GbpFieldReadback> GetProfileFieldAsync(GoogleCallContext context, string field, CancellationToken ct) => Task.FromResult(read(field));

        public Task<GbpReviewReadback> GetReviewAsync(GoogleCallContext context, string reviewRef, CancellationToken ct) => throw new NotSupportedException();
    }

    private static GoogleConnectionFacts Facts(string status = "CONNECTED", string health = "OK", string[]? groups = null, string access = GoogleApiAccess.Approved, int locations = 1) =>
        new(
            Guid.NewGuid(), "GOOGLE", status, health, "acct", "Acme", groups ?? [GoogleScopeGroups.BusinessProfile],
            new Dictionary<string, string>(), access, [.. Enumerable.Range(0, locations).Select(i => new GoogleLocationRef($"loc-{i}", 1, "d"))], null, null
        );

    private static TrialObservationReadService Service(
        GoogleConnectionFacts? facts, Func<string, GbpFieldReadback>? read = null, IPlacesClient? places = null, IYouTubePublicReadService? youtube = null)
    {
        var connection = new Mock<IGoogleProfileConnection>();
        connection.Setup(c => c.GetFactsAsync(Tenant, It.IsAny<CancellationToken>())).ReturnsAsync(facts);
        return new(
            connection.Object,
            new Reader(read ?? (_ => new GbpFieldReadback("digest", "Mon-Fri 9 to 5"))),
            places ?? new Places(new PlaceRecord(4.6, 62, true, false, ["painless", new string('x', 300)])),
            youtube ?? new Mock<IYouTubePublicReadService>().Object,
            new Clock()
        );
    }

    private static TrialObservationCall Call(string source, string? place = null, string? channel = null) =>
        new(Tenant, Relationship, source, place, "OWN_PRESENCE", channel);

    [Fact]
    public async Task ConnectedFactsAreOnlyWhatTheDeliveredReadersReturnAndTheRestIsNamedNeverGuessed()
    {
        var result = await Service(Facts()).ReadAsync(Call(TrialObservationSources.GoogleConnected), default);

        Assert.Equal(TrialObservationStatuses.Ok, result.Status);
        Assert.Equal("Google", result.Attribution);
        Assert.Equal(1, result.Facts["location_count"]);
        Assert.Equal(true, result.Facts["hours_present"]);
        Assert.Equal(true, result.Facts["services_present"]);
        Assert.Contains("rating", result.NotReadable);
        Assert.Contains("reply_rate", result.NotReadable);
        // The value of a field is Google's content: only whether it is filled in leaves the reader.
        Assert.DoesNotContain("Mon-Fri", JsonSerializer.Serialize(result));
    }

    [Theory]
    [InlineData(false, "CONNECTED", "OK", false)]
    [InlineData(true, "REVOKED", "REVOKED", true)]
    [InlineData(true, "NEEDS_REPAIR", "NEEDS_REPAIR", true)]
    [InlineData(true, "CONNECTED", "NEEDS_REPAIR", true)]
    public async Task NoUsableConnectionIsTheClosedAnswerConnectionAbsentWithNoFacts(bool exists, string status, string health, bool _)
    {
        var result = await Service(exists ? Facts(status, health) : null).ReadAsync(Call(TrialObservationSources.GoogleConnected), default);

        Assert.Equal(TrialObservationStatuses.ConnectionAbsent, result.Status);
        Assert.Empty(result.Facts);
        Assert.Empty(result.Reviews);
    }

    [Fact]
    public async Task AConnectionWithoutTheBusinessProfileGroupIsAbsentForThisRead()
    {
        var result = await Service(Facts(groups: [GoogleScopeGroups.Analytics])).ReadAsync(Call(TrialObservationSources.GoogleConnected), default);

        Assert.Equal(TrialObservationStatuses.ConnectionAbsent, result.Status);
    }

    [Fact]
    public async Task WithoutApprovedApiAccessOrOneLocationTheProfileIsNotReadAndTheLimitationIsNamed()
    {
        var reads = 0;
        var service = Service(Facts(access: GoogleApiAccess.Quota0), field => { reads++; return new GbpFieldReadback("d", "x"); });

        var result = await service.ReadAsync(Call(TrialObservationSources.GoogleConnected), default);

        Assert.Equal(0, reads);
        Assert.Equal(TrialObservationStatuses.Ok, result.Status);
        Assert.DoesNotContain("hours_present", result.Facts.Keys);
        Assert.Contains("hours_present", result.NotReadable);
    }

    [Fact]
    public async Task AGoogleRefusalOnOneFieldIsALimitationNotAFailure()
    {
        var service = Service(Facts(), field => field == "hours" ? throw new GoogleClientException(GoogleClientFailure.NotAccessible) : new GbpFieldReadback("d", "x"));

        var result = await service.ReadAsync(Call(TrialObservationSources.GoogleConnected), default);

        Assert.Equal(TrialObservationStatuses.Ok, result.Status);
        Assert.Contains("hours_present", result.NotReadable);
        Assert.True((bool)result.Facts["services_present"]!);
    }

    [Fact]
    public async Task APublicPlaceReturnsLiveFactsWithAttributionAndAtMostFiveShortReviews()
    {
        var result = await Service(null).ReadAsync(Call(TrialObservationSources.PlacePublic, place: "p1"), default);

        Assert.Equal(4.6, result.Facts["rating"]);
        Assert.Equal(62, result.Facts["review_count"]);
        Assert.Equal("Google", result.Attribution);
        Assert.Equal(2, result.Reviews.Count);
        Assert.All(result.Reviews, text => Assert.True(text.Length <= 200));
    }

    [Fact]
    public async Task APlaceKeyThatIsNotEnteredIsASourceUnavailableAnswerWithItsClosedCode()
    {
        var result = await Service(null, places: new Places(null, "places_key_not_entered")).ReadAsync(Call(TrialObservationSources.PlacePublic, place: "p1"), default);

        Assert.Equal(TrialObservationStatuses.SourceUnavailable, result.Status);
        Assert.Equal("places_key_not_entered", result.Code);
        Assert.Empty(result.Facts);
    }

    [Fact]
    public async Task APublicChannelReturnsOnlyDerivedCounts()
    {
        var youtube = new Mock<IYouTubePublicReadService>();
        youtube
            .Setup(y => y.ReadAsync(Tenant, "UC1", It.IsAny<CancellationToken>()))
            .ReturnsAsync(new YouTubePublicResult("Acme", Now, "n", [
                new SocialPostView("a", "Title one", "excerpt", Now.AddDays(-3), 100, 5, 2, null),
                new SocialPostView("b", "Title two", "excerpt", Now.AddDays(-9), 50, 1, 3, null),
            ]));

        var result = await Service(null, youtube: youtube.Object).ReadAsync(Call(TrialObservationSources.YouTubePublic, channel: "UC1"), default);

        Assert.Equal(2, result.Facts["latest_video_count"]);
        Assert.Equal(150L, result.Facts["latest_views_total"]);
        Assert.Equal(5L, result.Facts["latest_comments_total"]);
        Assert.Equal("2026-12-15", result.Facts["latest_video_at"]);
        Assert.DoesNotContain("Title", JsonSerializer.Serialize(result));
    }

    [Fact]
    public async Task AChannelTheProviderRefusesIsSourceUnavailableAndCarriesNoProviderText()
    {
        var youtube = new Mock<IYouTubePublicReadService>();
        youtube
            .Setup(y => y.ReadAsync(Tenant, "UC1", It.IsAny<CancellationToken>()))
            .ThrowsAsync(new ProviderConnectionException(404, "CONNECTION_NO_ACCOUNT", "We could not find a YouTube channel for that link."));

        var result = await Service(null, youtube: youtube.Object).ReadAsync(Call(TrialObservationSources.YouTubePublic, channel: "UC1"), default);

        Assert.Equal(TrialObservationStatuses.SourceUnavailable, result.Status);
        Assert.Equal("CONNECTION_NO_ACCOUNT", result.Code);
    }

    [Fact]
    public void TheParserReadsOnlyTheClosedShapeAndASourceItKnows()
    {
        string Body(string source, string target = "{}", string extra = "") =>
            $$"""{"schemaVersion":"1.0","tenantId":"{{Tenant}}","relationshipId":"{{Relationship}}","source":"{{source}}","target":{{target}}{{extra}}}""";
        var good = TrialObservationParser.Parse(JsonDocument.Parse(Body("google.place_public", """{"placeId":"p1","targetClass":"OWNER_NAMED_COMPETITOR"}""")).RootElement);
        Assert.Equal("p1", good.PlaceId);
        foreach (var bad in new[]
        {
            Body("site.audit"),
            Body("google.place_public"),
            Body("youtube.public"),
            Body("google.place_public", """{"placeId":"p1","targetClass":"ANYTHING"}"""),
            Body("google.connected", """{"token":"x"}"""),
            Body("google.connected", "{}", ""","extra":1"""),
        })
            Assert.Throws<TrialObservationException>(() => TrialObservationParser.Parse(JsonDocument.Parse(bad).RootElement));
        TrialObservationParser.Parse(JsonDocument.Parse(Body("google.connected")).RootElement);
    }

    [Theory]
    [InlineData(true, false)]
    [InlineData(false, true)]
    [InlineData(false, false)]
    public async Task TheRouteAnswersAsIfItDidNotExistUnlessBothFounderSwitchesAreOn(bool planner, bool observation)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?> { ["TrialPlanner:Enabled"] = planner ? "true" : "false", ["TrialObservation:Enabled"] = observation ? "true" : "false" })
            .Build();
        var controller = new TrialObservationController(null!, Service(null), configuration, NullLogger<TrialObservationController>.Instance);

        Assert.IsType<NotFoundResult>(await controller.ReadAsync(JsonDocument.Parse("{}").RootElement, default));
    }
}
