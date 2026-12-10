// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001, WC199-R003, WC199-R005, WC199-R009, WC199-R015, WC199-R016
// constitutional_basis: C-023, C-059, C-063, C-083, C-084

using System.Net;
using System.Text;
using System.Text.Json;
using FluentAssertions;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>Stands in for a provider over HTTP: records what was sent and answers from a function.</summary>
internal sealed class ScriptedProvider : HttpMessageHandler
{
    public sealed record Seen(
        HttpMethod Method,
        Uri Uri,
        string? Bearer,
        string? ApiKey,
        string Body,
        bool RestLi
    );

    public List<Seen> Requests { get; } = [];
    public Func<Seen, HttpResponseMessage> Respond { get; set; } = _ => new(HttpStatusCode.OK);
    public Exception? Throw { get; set; }

    protected override async Task<HttpResponseMessage> SendAsync(
        HttpRequestMessage request,
        CancellationToken cancellationToken
    )
    {
        if (Throw is not null)
            throw Throw;
        var seen = new Seen(
            request.Method,
            request.RequestUri!,
            request.Headers.Authorization?.ToString(),
            request.Headers.TryGetValues("x-goog-api-key", out var keys) ? keys.Single() : null,
            request.Content is null
                ? ""
                : await request.Content.ReadAsStringAsync(cancellationToken),
            request.Headers.Contains("X-Restli-Protocol-Version")
        );
        Requests.Add(seen);
        return Respond(seen);
    }

    public static HttpResponseMessage Json(HttpStatusCode status, string json) =>
        new(status) { Content = new StringContent(json, Encoding.UTF8, "application/json") };

    public static HttpResponseMessage Ok(string json) => Json(HttpStatusCode.OK, json);
}

public sealed class YouTubeApiClientTests
{
    private const string Channel =
        """{"items":[{"id":"UCacme","snippet":{"title":"Acme"},"contentDetails":{"relatedPlaylists":{"uploads":"UUacme"}}}]}""";

    private readonly ScriptedProvider _provider = new();

    private YouTubeApiClient Client() => new(new HttpClient(_provider));

    [Fact]
    public async Task TheCodeExchangeSendsTheSecretInTheBodyAndReturnsBothTokens()
    {
        _provider.Respond = _ =>
            ScriptedProvider.Ok("""{"access_token":"acc","refresh_token":"ref"}""");

        var tokens = await Client()
            .ExchangeCodeAsync("client", "the-secret", "https://app.test/cb", "the-code", default);

        tokens.AccessToken.Should().Be("acc");
        tokens.RefreshToken.Should().Be("ref");
        tokens.ToString().Should().NotContain("acc").And.NotContain("ref");
        var sent = _provider.Requests.Single();
        sent.Uri.Host.Should().Be("oauth2.googleapis.com");
        sent.Uri.ToString().Should().NotContain("the-secret").And.NotContain("the-code");
        sent.Body.Should().Contain("grant_type=authorization_code").And.Contain("the-secret");
    }

    [Fact]
    public async Task AnExchangeWithoutARefreshTokenSaysSo()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"access_token":"acc"}""");

        var tokens = await Client()
            .ExchangeCodeAsync("c", "s", "https://app.test/cb", "code", default);

        tokens.RefreshToken.Should().BeNull();
    }

    [Fact]
    public async Task ARefreshReturnsAFreshAccessToken()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"access_token":"fresh"}""");

        (await Client().RefreshAccessTokenAsync("c", "s", "refresh-1", default))
            .Should()
            .Be("fresh");

        _provider.Requests.Single().Body.Should().Contain("grant_type=refresh_token");
    }

    [Fact]
    public async Task AResponseWithoutAnAccessTokenIsRefused()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"nothing":"here"}""");

        var failure = await Assert.ThrowsAsync<YouTubeApiException>(() =>
            Client().RefreshAccessTokenAsync("c", "s", "r", default)
        );

        failure.Failure.Should().Be(YouTubeFailure.Rejected);
    }

    [Fact]
    public async Task TheOwnChannelIsReadWithTheBearerTokenAndNoTokenInTheUrl()
    {
        _provider.Respond = _ => ScriptedProvider.Ok(Channel);

        var channel = await Client().GetOwnChannelAsync("access-1", default);

        channel.Should().Be(new YouTubeChannel("UCacme", "Acme", "UUacme"));
        var sent = _provider.Requests.Single();
        sent.Bearer.Should().Be("Bearer access-1");
        sent.Uri.ToString().Should().Contain("mine=true").And.NotContain("access-1");
    }

    [Theory]
    [InlineData("""{"items":[]}""")]
    [InlineData("""{"kind":"youtube#channelListResponse"}""")]
    public async Task AGoogleAccountWithoutAChannelIsReportedAsNoChannel(string body)
    {
        _provider.Respond = _ => ScriptedProvider.Ok(body);

        var failure = await Assert.ThrowsAsync<YouTubeApiException>(() =>
            Client().GetOwnChannelAsync("a", default)
        );

        failure.Failure.Should().Be(YouTubeFailure.NoChannel);
    }

    [Fact]
    public async Task AChannelMissingItsTitleOrUploadsListIsRefused()
    {
        _provider.Respond = _ =>
            ScriptedProvider.Ok("""{"items":[{"id":"UCacme","snippet":{"title":"Acme"}}]}""");

        var failure = await Assert.ThrowsAsync<YouTubeApiException>(() =>
            Client().GetOwnChannelAsync("a", default)
        );

        failure.Failure.Should().Be(YouTubeFailure.Rejected);
    }

    [Theory]
    [InlineData(401, "", YouTubeFailure.AuthRejected)]
    [InlineData(500, "", YouTubeFailure.Unavailable)]
    [InlineData(503, "not json", YouTubeFailure.Unavailable)]
    [InlineData(400, """{"error":"invalid_grant"}""", YouTubeFailure.AuthRejected)]
    [InlineData(400, """{"error":"invalid_token"}""", YouTubeFailure.AuthRejected)]
    [InlineData(403, """{"error":"quotaExceeded"}""", YouTubeFailure.Rejected)]
    [InlineData(403, """{"error":{"message":"leak"}}""", YouTubeFailure.Rejected)]
    public async Task GoogleErrorsAreClassifiedWithoutCopyingTheirText(
        int status,
        string body,
        YouTubeFailure expected
    )
    {
        _provider.Respond = _ => ScriptedProvider.Json((HttpStatusCode)status, body);

        var failure = await Assert.ThrowsAsync<YouTubeApiException>(() =>
            Client().GetOwnChannelAsync("a", default)
        );

        failure.Failure.Should().Be(expected);
        failure.Message.Should().NotContain("leak").And.NotContain("quota");
    }

    [Fact]
    public async Task ANetworkFailureIsUnavailableAndAHugeResponseIsRefused()
    {
        _provider.Throw = new HttpRequestException("down");
        (
            await Assert.ThrowsAsync<YouTubeApiException>(() =>
                Client().GetOwnChannelAsync("a", default)
            )
        )
            .Failure.Should()
            .Be(YouTubeFailure.Unavailable);

        _provider.Throw = null;
        _provider.Respond = _ => ScriptedProvider.Ok(new string('a', 600_000));
        (
            await Assert.ThrowsAsync<YouTubeApiException>(() =>
                Client().GetOwnChannelAsync("a", default)
            )
        )
            .Failure.Should()
            .Be(YouTubeFailure.Rejected);
    }

    private HttpResponseMessage VideoRoute(ScriptedProvider.Seen seen) =>
        seen.Uri.AbsolutePath.EndsWith("playlistItems")
            ? ScriptedProvider.Ok(
                """{"items":[{"contentDetails":{"videoId":"v1"}},{"contentDetails":{"videoId":"v2"}},{"contentDetails":{}},{"contentDetails":{"videoId":"bad id!"}}]}"""
            )
            : ScriptedProvider.Ok(
                """
                {"items":[
                  {"id":"v2","snippet":{"title":"Second","publishedAt":"2026-12-02T10:00:00Z"}},
                  {"id":"v1","snippet":{"title":"First","description":"LONG","publishedAt":"2026-12-01T10:00:00Z"},"statistics":{"viewCount":"10","likeCount":"2"}},
                  {"id":"v3","snippet":{"title":"Not listed"}}
                ]}
                """.Replace("LONG", new string('d', 200))
            );

    [Fact]
    public async Task TheLatestVideosKeepTheUploadsOrderAndTrimTheExcerptAndHiddenCountsStayNull()
    {
        _provider.Respond = VideoRoute;

        var videos = await Client().GetLatestVideosAsync("access-1", "UUacme", 10, default);

        videos.Select(v => v.VideoId).Should().Equal("v1", "v2");
        videos[0].Excerpt.Should().HaveLength(140);
        videos[0].Views.Should().Be(10);
        videos[0].Likes.Should().Be(2);
        videos[0].Comments.Should().BeNull();
        videos[1].Views.Should().BeNull();
        videos[1].PublishedAt.Should().NotBeNull();
        _provider
            .Requests.Should()
            .OnlyContain(r => r.Bearer == "Bearer access-1" && r.ApiKey == null);
        _provider.Requests[1].Uri.ToString().Should().Contain("id=v1,v2").And.NotContain("bad");
    }

    [Fact]
    public async Task APublicReadUsesTheKeyInAHeaderAndNeverABearerToken()
    {
        _provider.Respond = VideoRoute;

        await Client().GetLatestPublicVideosAsync("the-api-key", "UUacme", 10, default);

        _provider.Requests.Should().OnlyContain(r => r.ApiKey == "the-api-key" && r.Bearer == null);
        _provider.Requests.Should().OnlyContain(r => !r.Uri.ToString().Contains("the-api-key"));
    }

    [Fact]
    public async Task AnEmptyUploadsListReturnsNothingAndAskedOnlyOnce()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"items":[]}""");

        (await Client().GetLatestVideosAsync("a", "UUacme", 10, default)).Should().BeEmpty();

        _provider.Requests.Should().ContainSingle();
    }

    [Fact]
    public async Task AnUploadsListIdThatCouldChangeTheRequestIsRefused()
    {
        var failure = await Assert.ThrowsAsync<YouTubeApiException>(() =>
            Client().GetLatestVideosAsync("a", "UU&part=secret", 10, default)
        );

        failure.Failure.Should().Be(YouTubeFailure.Rejected);
        _provider.Requests.Should().BeEmpty();
    }

    [Fact]
    public async Task RevokingAcceptsAnEmptyAnswerAndReportsARefusal()
    {
        _provider.Respond = _ => new HttpResponseMessage(HttpStatusCode.OK);
        await Client().RevokeAsync("refresh-1", default);
        _provider.Requests.Single().Uri.AbsolutePath.Should().Be("/revoke");
        _provider.Requests.Single().Body.Should().Contain("token=refresh-1");

        _provider.Respond = _ =>
            ScriptedProvider.Json(HttpStatusCode.BadRequest, """{"error":"invalid_token"}""");
        (await Assert.ThrowsAsync<YouTubeApiException>(() => Client().RevokeAsync("x", default)))
            .Failure.Should()
            .Be(YouTubeFailure.AuthRejected);
    }

    [Fact]
    public async Task AnInvalidSuccessBodyIsRefused()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("[1,2]");

        (
            await Assert.ThrowsAsync<YouTubeApiException>(() =>
                Client().GetOwnChannelAsync("a", default)
            )
        )
            .Failure.Should()
            .Be(YouTubeFailure.Rejected);
    }

    [Fact]
    public void TheOptionsBuildTheConsentAddressAndOnlyTrustAWellFormedRedirect()
    {
        var options = new YouTubeConnectionOptions
        {
            RedirectUri = "https://app.test/api/provider-connections/youtube/callback",
        };

        var url = options.AuthorizationUrl("client-1", "state-1").ToString();

        url.Should()
            .StartWith("https://accounts.google.com/o/oauth2/v2/auth?")
            .And.Contain("access_type=offline")
            .And.Contain("include_granted_scopes=true")
            .And.Contain("state=state-1");
        new YouTubeConnectionOptions { RedirectUri = "http://app.test/cb" }
            .RedirectUriValue.Should()
            .BeNull();
        new YouTubeConnectionOptions { RedirectUri = "http://localhost:3000/cb" }
            .RedirectUriValue.Should()
            .NotBeNull();
        YouTubeConnectionOptions
            .From(
                new ConfigurationBuilder()
                    .AddInMemoryCollection(
                        new Dictionary<string, string?>
                        {
                            ["ProviderConnections:YouTube:VerificationRecorded"] = "true",
                            ["ProviderConnections:YouTube:RedirectUri"] = " https://app.test/cb ",
                        }
                    )
                    .Build()
            )
            .Should()
            .Match<YouTubeConnectionOptions>(o =>
                o.VerificationRecorded && o.RedirectUri == "https://app.test/cb"
            );
    }

    [Theory]
    [InlineData("https://www.youtube.com/@AcmeBakery", "forHandle=%40AcmeBakery")]
    [InlineData("@AcmeBakery", "forHandle=%40AcmeBakery")]
    [InlineData("youtube.com/channel/UCsyntheticchannel0000001", "id=UCsyntheticchannel0000001")]
    [InlineData("UCsyntheticchannel0000001", "id=UCsyntheticchannel0000001")]
    [InlineData("https://www.youtube.com/user/acmebakery", "forUsername=acmebakery")]
    public async Task PublicChannelReferencesInEveryShapeAreResolvedWithTheKeyInAHeader(
        string reference,
        string expected
    )
    {
        _provider.Respond = _ => ScriptedProvider.Ok(Channel);

        var channel = await Client().FindPublicChannelAsync("public-key", reference, default);

        channel.Title.Should().Be("Acme");
        var sent = _provider.Requests.Single();
        sent.Uri.ToString().Should().Contain(expected).And.NotContain("public-key");
        sent.ApiKey.Should().Be("public-key");
    }

    [Theory]
    [InlineData("https://evil.example/@x")]
    [InlineData("https://www.youtube.com/watch?v=abc")]
    [InlineData("https://www.youtube.com/user/bad name")]
    [InlineData("not a channel at all")]
    [InlineData("")]
    public async Task APublicChannelReferenceThatIsNotAChannelIsRefusedBeforeAnyCall(
        string reference
    )
    {
        await Assert.ThrowsAsync<YouTubeApiException>(() =>
            Client().FindPublicChannelAsync("k", reference, default)
        );

        _provider.Requests.Should().BeEmpty();
    }
}

public sealed class LinkedInApiClientTests
{
    private readonly ScriptedProvider _provider = new();

    private LinkedInApiClient Client() => new(new HttpClient(_provider));

    [Fact]
    public async Task TheCodeExchangeReturnsTokensWithTheirLifetimeAndKeepsSecretsOutOfTheUrl()
    {
        _provider.Respond = _ =>
            ScriptedProvider.Ok(
                """{"access_token":"acc","refresh_token":"ref","expires_in":5184000}"""
            );

        var tokens = await Client()
            .ExchangeCodeAsync("client", "the-secret", "https://app.test/cb", "the-code", default);

        tokens.AccessToken.Should().Be("acc");
        tokens.RefreshToken.Should().Be("ref");
        tokens.ExpiresInSeconds.Should().Be(5_184_000);
        tokens.ToString().Should().NotContain("acc");
        var sent = _provider.Requests.Single();
        sent.Uri.Host.Should().Be("www.linkedin.com");
        sent.Uri.ToString().Should().NotContain("the-secret").And.NotContain("the-code");
        sent.Body.Should().Contain("grant_type=authorization_code");
    }

    [Fact]
    public async Task ARefreshUsesTheRefreshGrantAndAMissingLifetimeIsZero()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"access_token":"acc2"}""");

        var tokens = await Client().RefreshAsync("c", "s", "ref-1", default);

        tokens.ExpiresInSeconds.Should().Be(0);
        tokens.RefreshToken.Should().BeNull();
        _provider
            .Requests.Single()
            .Body.Should()
            .Contain("grant_type=refresh_token")
            .And.Contain("ref-1");
    }

    [Fact]
    public async Task ATokenResponseWithoutAnAccessTokenIsRefused()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"expires_in":10}""");

        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().RefreshAsync("c", "s", "r", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Rejected);
    }

    [Fact]
    public async Task TheMemberIsReadFromTheSignInProfileAndAMissingNameGetsAPlainOne()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"sub":"abc123","name":"Pat Doe"}""");
        var member = await Client().GetMemberAsync("acc", default);
        member.Should().Be(new LinkedInMember("abc123", "Pat Doe"));
        _provider.Requests.Single().Bearer.Should().Be("Bearer acc");

        _provider.Respond = _ => ScriptedProvider.Ok("""{"sub":"abc123"}""");
        (await Client().GetMemberAsync("acc", default)).Name.Should().Be("LinkedIn member");

        _provider.Respond = _ => ScriptedProvider.Ok("""{"name":"No id"}""");
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().GetMemberAsync("acc", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NoAccount);
    }

    [Fact]
    public async Task APostIsSharedAsThePublicMemberWithTheRestLiHeaderAndTheBearerToken()
    {
        _provider.Respond = _ =>
            ScriptedProvider.Json(HttpStatusCode.Created, """{"id":"urn:li:share:77"}""");

        var id = await Client().CreatePostAsync("acc", "abc123", "Hello \"world\"", default);

        id.Should().Be("urn:li:share:77");
        var sent = _provider.Requests.Single();
        sent.Uri.Host.Should().Be("api.linkedin.com");
        sent.Bearer.Should().Be("Bearer acc");
        sent.RestLi.Should().BeTrue();
        using var body = JsonDocument.Parse(sent.Body);
        body.RootElement.GetProperty("author").GetString().Should().Be("urn:li:person:abc123");
        body.RootElement.GetProperty("lifecycleState").GetString().Should().Be("PUBLISHED");
        body.RootElement.GetProperty("specificContent")
            .GetProperty("com.linkedin.ugc.ShareContent")
            .GetProperty("shareCommentary")
            .GetProperty("text")
            .GetString()
            .Should()
            .Be("Hello \"world\"");
    }

    [Fact]
    public async Task APostWithoutAnIdOrForAnUnsafeMemberIdIsRefusedBeforeSending()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"ok":true}""");
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().CreatePostAsync("a", "abc", "t", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Rejected);

        _provider.Requests.Clear();
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().CreatePostAsync("a", "../x", "t", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Rejected);
        _provider.Requests.Should().BeEmpty();
    }

    [Fact]
    public async Task RevokingSendsTheTokenInTheBodyAndToleratesAnEmptyAnswer()
    {
        _provider.Respond = _ => new HttpResponseMessage(HttpStatusCode.OK);

        await Client().RevokeAsync("c", "s", "acc", default);

        _provider.Requests.Single().Body.Should().Contain("token=acc");
        _provider.Requests.Single().Uri.AbsolutePath.Should().Be("/oauth/v2/revoke");
    }

    [Theory]
    [InlineData(401, "", SocialFailure.AuthRejected)]
    [InlineData(500, "", SocialFailure.Unavailable)]
    [InlineData(400, """{"error":"invalid_grant"}""", SocialFailure.AuthRejected)]
    [InlineData(400, """{"error":"invalid_token"}""", SocialFailure.AuthRejected)]
    [InlineData(400, """{"error":"unauthorized_client"}""", SocialFailure.AuthRejected)]
    [InlineData(429, """{"error":"throttled"}""", SocialFailure.Rejected)]
    [InlineData(403, "not json", SocialFailure.Rejected)]
    public async Task LinkedInErrorsAreClassifiedWithoutCopyingTheirText(
        int status,
        string body,
        SocialFailure expected
    )
    {
        _provider.Respond = _ => ScriptedProvider.Json((HttpStatusCode)status, body);

        var failure = await Assert.ThrowsAsync<SocialPlatformException>(() =>
            Client().GetMemberAsync("a", default)
        );

        failure.Failure.Should().Be(expected);
        failure.Message.Should().NotContain("throttled");
    }

    [Fact]
    public async Task ANetworkFailureAHugeResponseAndAnInvalidSuccessBodyAreHandled()
    {
        _provider.Throw = new HttpRequestException("down");
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().GetMemberAsync("a", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Unavailable);

        _provider.Throw = null;
        _provider.Respond = _ => ScriptedProvider.Ok(new string('a', 300_000));
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().GetMemberAsync("a", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Rejected);

        _provider.Respond = _ => ScriptedProvider.Ok("[]");
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Client().GetMemberAsync("a", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Rejected);
    }
}

public sealed class LinkedInAdapterTests
{
    private static readonly SocialApp App = new("client-1", "secret-1");
    private readonly FakeLinkedInClient _client = new();

    private LinkedInAdapter Adapter(
        bool offered = true,
        string redirect = "https://app.test/api/provider-connections/linkedin/callback"
    ) => new(_client, new LinkedInConnectionOptions { Offered = offered, RedirectUri = redirect });

    [Fact]
    public void TheConsentAddressNamesTheScopesTheStateAndTheRedirect()
    {
        var url = Adapter().AuthorizationUrl(App, "state-1").ToString();

        url.Should()
            .StartWith("https://www.linkedin.com/oauth/v2/authorization?")
            .And.Contain("client_id=client-1")
            .And.Contain("state=state-1")
            .And.Contain("w_member_social");
        url.Should().NotContain("secret-1");
        Assert
            .Throws<SocialPlatformException>(() => Adapter(redirect: "").AuthorizationUrl(App, "s"))
            .Failure.Should()
            .Be(SocialFailure.NotConfigured);
    }

    [Fact]
    public void ItIsOfferedOnlyWhenSwitchedOnAndDeclaresPostingButNotReading()
    {
        Adapter(offered: false).Offered.Should().BeFalse();
        var adapter = Adapter();
        adapter.Offered.Should().BeTrue();
        adapter
            .Capabilities.Should()
            .Contain(SocialCapability.Publish)
            .And.NotContain(SocialCapability.ReadPosts);
        adapter.Scopes.Should().Contain("w_member_social");
        adapter.DailyCallBudget.Should().BeGreaterThan(0);
        LinkedInConnectionOptions
            .From(
                new ConfigurationBuilder()
                    .AddInMemoryCollection(
                        new Dictionary<string, string?>
                        {
                            ["ProviderConnections:LinkedIn:Offered"] = "true",
                        }
                    )
                    .Build()
            )
            .Offered.Should()
            .BeTrue();
    }

    [Fact]
    public async Task TheExchangePacksTheTokensIntoOneSecretAndNamesTheMember()
    {
        var grant = await Adapter().ExchangeAsync(App, "code-1", default);

        grant.Account.Should().Be(new SocialAccount("member-1", "Member One"));
        grant.ExpiresAt.Should().NotBeNull();
        grant.Credential.Should().Contain("access-1").And.Contain("refresh-1");
        grant.ToString().Should().NotContain("access-1");
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Adapter(redirect: "").ExchangeAsync(App, "c", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NotConfigured);
    }

    [Fact]
    public async Task PostingUsesTheStoredAccessTokenAndAnUnreadableSecretMeansReconnect()
    {
        var adapter = Adapter();
        var grant = await adapter.ExchangeAsync(App, "code-1", default);

        var id = await adapter.PublishAsync(App, grant.Credential, grant.Account, "Hello", default);

        id.Should().Be("urn:li:share:1");
        _client.PostedWith.Should().Be(("access-1", "member-1", "Hello"));
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                adapter.PublishAsync(App, "not json", grant.Account, "Hello", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.AuthRejected);
    }

    [Fact]
    public async Task ReadingIsNotSupportedForLinkedIn()
    {
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                Adapter().ReadLatestAsync(App, "{}", new SocialAccount("m", "n"), 10, default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NotSupported);
    }

    [Fact]
    public async Task AnAccessCloseToEndingIsRenewedWithTheRefreshTokenAndAFarOneIsLeftAlone()
    {
        var adapter = Adapter();
        _client.ExpiresInSeconds = 5 * 24 * 3600;
        var soon = await adapter.ExchangeAsync(App, "code", default);

        var renewal = await adapter.RenewAsync(App, soon.Credential, default);

        renewal.Should().NotBeNull();
        renewal!.Credential.Should().Contain("access-2").And.Contain("refresh-1");
        renewal.ExpiresAt!.Value.Should().BeAfter(DateTimeOffset.UtcNow.AddDays(30));
        renewal.ToString().Should().NotContain("access-2");

        _client.ExpiresInSeconds = 60 * 24 * 3600;
        var far = await adapter.ExchangeAsync(App, "code", default);
        (await adapter.RenewAsync(App, far.Credential, default)).Should().BeNull();
        (await adapter.RenewAsync(null, soon.Credential, default)).Should().BeNull();
        (await adapter.RenewAsync(App, "not json", default)).Should().BeNull();
    }

    [Fact]
    public async Task RevokingAsksLinkedInAndAFailureIsSwallowed()
    {
        var adapter = Adapter();
        var grant = await adapter.ExchangeAsync(App, "code", default);

        await adapter.RevokeAsync(App, grant.Credential, default);
        _client.Revoked.Should().Equal("access-1");

        _client.RevokeFails = true;
        await adapter.RevokeAsync(App, grant.Credential, default);
        await adapter.RevokeAsync(null, grant.Credential, default);
        await adapter.RevokeAsync(App, "not json", default);
        _client.Revoked.Should().HaveCount(1);
    }

    private sealed class FakeLinkedInClient : ILinkedInClient
    {
        public int ExpiresInSeconds { get; set; } = 60 * 24 * 3600;
        public bool RevokeFails { get; set; }
        public (string Access, string Member, string Text)? PostedWith { get; private set; }
        public List<string> Revoked { get; } = [];

        public Task<LinkedInTokens> ExchangeCodeAsync(
            string clientId,
            string clientSecret,
            string redirectUri,
            string code,
            CancellationToken ct
        ) => Task.FromResult(new LinkedInTokens("access-1", "refresh-1", ExpiresInSeconds));

        public Task<LinkedInTokens> RefreshAsync(
            string clientId,
            string clientSecret,
            string refreshToken,
            CancellationToken ct
        ) => Task.FromResult(new LinkedInTokens("access-2", null, 60 * 24 * 3600));

        public Task<LinkedInMember> GetMemberAsync(string accessToken, CancellationToken ct) =>
            Task.FromResult(new LinkedInMember("member-1", "Member One"));

        public Task<string> CreatePostAsync(
            string accessToken,
            string memberId,
            string text,
            CancellationToken ct
        )
        {
            PostedWith = (accessToken, memberId, text);
            return Task.FromResult("urn:li:share:1");
        }

        public Task RevokeAsync(
            string clientId,
            string clientSecret,
            string token,
            CancellationToken ct
        )
        {
            if (RevokeFails)
                throw new SocialPlatformException(SocialFailure.Unavailable);
            Revoked.Add(token);
            return Task.CompletedTask;
        }
    }
}

public sealed class MetaSocialReadTests
{
    private readonly ScriptedProvider _provider = new();

    private MetaGraphClient Client() =>
        new(new HttpClient(_provider), new MetaConnectionOptions { GraphVersion = "v99.0" });

    private const string PagePosts = """
        {"data":[
          {"id":"100_1","message":"Our new menu\nCome and taste","created_time":"2026-12-01T10:00:00+0000","shares":{"count":2},"reactions":{"summary":{"total_count":7}},"comments":{"summary":{"total_count":3}}},
          {"id":"100_2","created_time":"not a date"},
          {"message":"no id"}
        ]}
        """;

    [Fact]
    public async Task PagePostsCarryTheirCountsAndHiddenOnesStayNullWithTheTokenInTheHeader()
    {
        _provider.Respond = _ => ScriptedProvider.Ok(PagePosts);

        var posts = await Client().ReadPagePostsAsync("100", "page-token", 5, default);

        posts.Should().HaveCount(2);
        posts[0]
            .Should()
            .Match<MetaPost>(p =>
                p.Likes == 7 && p.Comments == 3 && p.Shares == 2 && p.CreatedAt != null
            );
        posts[1]
            .Should()
            .Match<MetaPost>(p =>
                p.Likes == null
                && p.Comments == null
                && p.Shares == null
                && p.CreatedAt == null
                && p.Text == ""
            );
        var sent = _provider.Requests.Single();
        sent.Bearer.Should().Be("Bearer page-token");
        sent.Uri.AbsoluteUri.Should()
            .Contain("/100/posts")
            .And.Contain("limit=5")
            .And.NotContain("page-token");
    }

    [Fact]
    public async Task APostListWithoutDataIsEmptyAndABadPageIdOrCountIsRefusedBeforeSending()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"paging":{}}""");
        (await Client().ReadPagePostsAsync("100", "t", 5, default)).Should().BeEmpty();

        _provider.Requests.Clear();
        await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().ReadPagePostsAsync("../x", "t", 5, default)
        );
        await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().ReadPagePostsAsync("100", "t", 0, default)
        );
        await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().ReadPagePostsAsync("100", "t", 26, default)
        );
        _provider.Requests.Should().BeEmpty();
    }

    [Fact]
    public async Task InstagramMediaIsReadThroughTheLinkedBusinessAccount()
    {
        _provider.Respond = seen =>
            seen.Uri.AbsolutePath.EndsWith("/100")
                ? ScriptedProvider.Ok("""{"instagram_business_account":{"id":"900"}}""")
                : ScriptedProvider.Ok(
                    """{"data":[{"id":"900_1","caption":"Fresh bread","timestamp":"2026-12-01T10:00:00+00:00","like_count":12,"comments_count":4},{"id":"900_2"}]}"""
                );

        var media = await Client().ReadInstagramMediaAsync("100", "page-token", 5, default);

        media.Should().HaveCount(2);
        media[0]
            .Should()
            .Match<MetaPost>(p =>
                p.Likes == 12 && p.Comments == 4 && p.Shares == null && p.Text == "Fresh bread"
            );
        media[1].Likes.Should().BeNull();
        _provider.Requests.Should().HaveCount(2);
        _provider.Requests[1].Uri.AbsoluteUri.Should().Contain("/900/media");
    }

    [Fact]
    public async Task APageWithoutAnInstagramAccountIsReportedAsSuch()
    {
        _provider.Respond = _ => ScriptedProvider.Ok("""{"id":"100"}""");

        var failure = await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().ReadInstagramMediaAsync("100", "t", 5, default)
        );

        failure.Failure.Should().Be(MetaGraphFailure.NoInstagramAccount);
        _provider.Requests.Should().ContainSingle();
        await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().ReadInstagramMediaAsync("../x", "t", 5, default)
        );
    }

    [Fact]
    public async Task TheAdaptersReadPostAndTranslateGraphFailuresPerPlatform()
    {
        var graph = new FakeGraphForAdapters();
        var facebook = new FacebookAdapter(graph);
        var instagram = new InstagramAdapter(graph);
        var account = new SocialAccount("100", "Acme Page");

        var read = await facebook.ReadLatestAsync(null, "page-token", account, 10, default);
        read.Posts.Should()
            .ContainSingle()
            .Which.Should()
            .Match<SocialPost>(p =>
                p.Title == "Our new menu" && p.Likes == 7 && p.Shares == 2 && p.Views == null
            );
        (await facebook.PublishAsync(null, "page-token", account, "Hello", default))
            .Should()
            .Be("100_55");

        graph.Failure = MetaGraphFailure.AuthRejected;
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                facebook.ReadLatestAsync(null, "t", account, 10, default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.AuthRejected);
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                facebook.PublishAsync(null, "t", account, "m", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.AuthRejected);
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                instagram.ReadLatestAsync(null, "t", account, 10, default)
            )
        )
            .Failure.Should()
            .Be(
                SocialFailure.Rejected,
                "a refused Instagram read never marks the Facebook connection broken"
            );

        graph.Failure = MetaGraphFailure.Unavailable;
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                facebook.ReadLatestAsync(null, "t", account, 10, default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.Unavailable);

        graph.Failure = MetaGraphFailure.NoInstagramAccount;
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                instagram.ReadLatestAsync(null, "t", account, 10, default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NoAccount);

        graph.Failure = null;
        (await instagram.ReadLatestAsync(null, "t", account, 10, default)).Posts.Should().BeEmpty();
        await facebook.RevokeAsync(null, "t", default);
        facebook.Provider.Should().Be("meta");
        instagram.Capabilities.Should().NotContain(SocialCapability.Publish);
        facebook.Scopes.Should().Contain("pages_manage_posts");
    }

    private sealed class FakeGraphForAdapters : IMetaGraphClient
    {
        public MetaGraphFailure? Failure { get; set; }

        private void Maybe()
        {
            if (Failure is { } failure)
                throw new MetaGraphException(failure);
        }

        public Task<IReadOnlyList<MetaPost>> ReadPagePostsAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        )
        {
            Maybe();
            return Task.FromResult<IReadOnlyList<MetaPost>>([
                new("100_1", "Our new menu\nCome and taste", DateTimeOffset.UtcNow, 7, 3, 2),
            ]);
        }

        public Task<IReadOnlyList<MetaPost>> ReadInstagramMediaAsync(
            string pageId,
            string pageToken,
            int count,
            CancellationToken ct
        )
        {
            Maybe();
            return Task.FromResult<IReadOnlyList<MetaPost>>([]);
        }

        public Task<string> PublishAsync(
            string pageId,
            string pageToken,
            string message,
            CancellationToken ct
        )
        {
            Maybe();
            return Task.FromResult("100_55");
        }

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
    }
}

public sealed class SocialPlatformFoundationTests
{
    [Theory]
    [InlineData("""{"clientId":"c","clientSecret":"s"}""", true)]
    [InlineData("""{"appId":"a","appSecret":"b"}""", true)]
    [InlineData("""{"clientId":"c"}""", false)]
    [InlineData("""{"clientId":"","clientSecret":"s"}""", false)]
    [InlineData("""["c","s"]""", false)]
    [InlineData("not json", false)]
    [InlineData("", false)]
    [InlineData(null, false)]
    public void TheAppCredentialIsReadFromEitherShapeAndNeverPrinted(string? json, bool valid)
    {
        var app = SocialApp.Parse(json);

        (app is not null).Should().Be(valid);
        app?.ToString().Should().Contain("redacted");
    }

    [Fact]
    public async Task AnAdapterThatDeclaresNothingRefusesEveryCapabilityInsteadOfGuessing()
    {
        var adapter = new BareAdapter();
        var app = new SocialApp("c", "s");
        var account = new SocialAccount("1", "n");

        Assert
            .Throws<SocialPlatformException>(() => adapter.AuthorizationUrl(app, "state"))
            .Failure.Should()
            .Be(SocialFailure.NotSupported);
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                adapter.ExchangeAsync(app, "code", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NotSupported);
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                adapter.ReadLatestAsync(app, "c", account, 1, default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NotSupported);
        (
            await Assert.ThrowsAsync<SocialPlatformException>(() =>
                adapter.PublishAsync(app, "c", account, "m", default)
            )
        )
            .Failure.Should()
            .Be(SocialFailure.NotSupported);
        (await adapter.RenewAsync(app, "c", default)).Should().BeNull();
        await adapter.RevokeAsync(app, "c", default);
        adapter.Scopes.Should().BeEmpty();
        adapter.Offered.Should().BeTrue();
        adapter.RedirectUri.Should().BeNull();
        adapter.DailyCallBudget.Should().BeGreaterThan(0);
        new SocialGrant(account, "secret-value", [], null)
            .ToString()
            .Should()
            .NotContain("secret-value");
        new SocialReadResult([], "secret-value").ToString().Should().NotContain("secret-value");
    }

    [Fact]
    public void TheRegistryFindsAnAdapterByPlatformAndOnlyForItsOwnProvider()
    {
        var registry = new SocialPlatformRegistry([new BareAdapter()]);

        registry.Find("bare").Should().NotBeNull();
        registry.Find("other").Should().BeNull();
        registry.Find(null).Should().BeNull();
        registry.ForConnection("bareprov", "bare").Should().NotBeNull();
        registry.ForConnection("meta", "bare").Should().BeNull();
        registry.All.Should().ContainSingle();
    }

    private sealed class BareAdapter : SocialPlatformAdapter
    {
        public override string Platform => "bare";
        public override string Provider => "bareprov";
        public override string DisplayName => "Bare";
        public override IReadOnlySet<SocialCapability> Capabilities { get; } =
            new HashSet<SocialCapability>();
    }
}
