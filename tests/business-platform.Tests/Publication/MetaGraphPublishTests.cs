// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R005, WC217-R013, WC217-R021, WC217-R022
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class MetaGraphPublishTests
{
    private readonly List<(HttpMethod Method, Uri Uri, string? Auth, string Body)> _seen = [];
    private Func<HttpRequestMessage, HttpResponseMessage> _respond = _ => new(HttpStatusCode.OK);

    private const string Version = "v99.0";
    private const string PageToken = "page-token-xyz";

    private MetaGraphClient Client() =>
        new(
            new HttpClient(new StandIn(this)),
            new MetaConnectionOptions { GraphVersion = Version }
        );

    private sealed class StandIn(MetaGraphPublishTests owner) : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        )
        {
            owner._seen.Add(
                (
                    request.Method,
                    request.RequestUri!,
                    request.Headers.Authorization?.ToString(),
                    request.Content is null
                        ? ""
                        : await request.Content.ReadAsStringAsync(cancellationToken)
                )
            );
            return owner._respond(request);
        }
    }

    private static HttpResponseMessage Json(HttpStatusCode status, string json) =>
        new(status) { Content = new StringContent(json, Encoding.UTF8, "application/json") };

    [Fact]
    public async Task TheContainerIsCreatedThenPublishedThroughTheInstagramAccountOfThePageAndNoTokenIsInAUrl()
    {
        _respond = request =>
            request.RequestUri!.AbsolutePath switch
            {
                $"/{Version}/42" => Json(
                    HttpStatusCode.OK,
                    """{"instagram_business_account":{"id":"1784"}}"""
                ),
                $"/{Version}/1784/media" => Json(HttpStatusCode.OK, """{"id":"9001"}"""),
                $"/{Version}/9001" => Json(HttpStatusCode.OK, """{"status_code":"FINISHED"}"""),
                $"/{Version}/1784/media_publish" => Json(HttpStatusCode.OK, """{"id":"7001"}"""),
                _ => Json(HttpStatusCode.NotFound, "{}"),
            };
        var client = Client();

        var instagramId = await client.ResolveInstagramAccountAsync("42", PageToken, default);
        var container = await client.CreateInstagramContainerAsync(
            instagramId,
            PageToken,
            new GraphContainerSpec("IMAGE", "https://media.test/d/abc", "Hello", true),
            default
        );
        var status = await client.GetContainerStatusAsync(container, PageToken, default);
        var media = await client.PublishInstagramContainerAsync(
            instagramId,
            PageToken,
            container,
            default
        );

        Assert.Equal(
            ("1784", "9001", "FINISHED", "7001"),
            (instagramId, container, status.Code, media)
        );
        Assert.All(_seen, call => Assert.Equal("Bearer " + PageToken, call.Auth));
        Assert.All(_seen, call => Assert.DoesNotContain(PageToken, call.Uri.ToString()));
        Assert.All(_seen, call => Assert.Equal("graph.facebook.com", call.Uri.Host));
        var create = _seen[1];
        Assert.Contains("image_url=https%3A%2F%2Fmedia.test%2Fd%2Fabc", create.Body);
        Assert.Contains("caption=Hello", create.Body);
        Assert.Contains("is_ai_generated=true", create.Body);
        Assert.Equal("creation_id=9001", _seen[3].Body);
    }

    [Fact]
    public async Task AReelIsCreatedAsAVideoUrlAndAnAiFlagIsNotSentWhenTheAssetWasNotGenerated()
    {
        _respond = _ => Json(HttpStatusCode.OK, """{"id":"9002"}""");

        await Client()
            .CreateInstagramContainerAsync(
                "1784",
                PageToken,
                new GraphContainerSpec("REEL", "https://media.test/d/clip", "Clip", false),
                default
            );

        Assert.Contains("video_url=", _seen[0].Body);
        Assert.Contains("media_type=REELS", _seen[0].Body);
        Assert.DoesNotContain("is_ai_generated", _seen[0].Body);
    }

    [Theory]
    [InlineData("1784/../x", "https://media.test/d/a")]
    [InlineData("1784", "http://media.test/d/a")]
    [InlineData("1784", "not a url")]
    [InlineData("1784", "https://user:pass@media.test/d/a")]
    public async Task AContainerRequestThatCouldRedirectTheCallOrLeakAUrlIsRefusedBeforeSending(
        string instagramId,
        string mediaUrl
    )
    {
        var failure = await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client()
                .CreateInstagramContainerAsync(
                    instagramId,
                    PageToken,
                    new GraphContainerSpec("IMAGE", mediaUrl, "Hello", false),
                    default
                )
        );

        Assert.Equal(MetaGraphFailure.Rejected, failure.Failure);
        Assert.Empty(_seen);
    }

    [Fact]
    public async Task AStatusCodeOutsideTheKnownSetIsRefusedAndAnErrorSubcodeIsRead()
    {
        _respond = _ =>
            Json(
                HttpStatusCode.OK,
                """{"status_code":"ERROR","status":"Error: unsupported video (2207026)"}"""
            );
        var error = await Client().GetContainerStatusAsync("9001", PageToken, default);
        _respond = _ => Json(HttpStatusCode.OK, """{"status_code":"SOMETHING_NEW"}""");

        var unknown = await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().GetContainerStatusAsync("9001", PageToken, default)
        );

        Assert.Equal("ERROR", error.Code);
        Assert.Equal(2207026, error.Subcode);
        Assert.Equal(MetaGraphFailure.Rejected, unknown.Failure);
    }

    [Fact]
    public async Task TheMediaReadGivesAnHttpsPermalinkAndTheKnownConfigIssuesOnly()
    {
        _respond = _ =>
            Json(
                HttpStatusCode.OK,
                """{"id":"7001","permalink":"https://www.instagram.com/p/x/","timestamp":"2026-12-11T09:00:00+0000","config_issue":"CAPTION_NOT_ATTACHED"}"""
            );
        var withIssue = await Client().ReadInstagramMediaDetailAsync("7001", PageToken, default);
        _respond = _ =>
            Json(
                HttpStatusCode.OK,
                """{"id":"7001","permalink":"http://www.instagram.com/p/x/","config_issue":"SOMETHING_ELSE"}"""
            );

        var plain = await Client().ReadInstagramMediaDetailAsync("7001", PageToken, default);

        Assert.Equal("CAPTION_NOT_ATTACHED", withIssue.ConfigIssue);
        Assert.Equal("https://www.instagram.com/p/x/", withIssue.Permalink);
        Assert.NotNull(withIssue.Timestamp);
        Assert.Null(plain.ConfigIssue);
        Assert.Null(plain.Permalink);
    }

    [Theory]
    [InlineData(
        400,
        """{"error":{"type":"OAuthException","code":9004,"error_subcode":2207052,"message":"leak-body"}}""",
        MetaGraphFailure.ContentRejected
    )]
    [InlineData(
        400,
        """{"error":{"type":"OAuthException","code":100,"error_subcode":2207026,"message":"leak-body"}}""",
        MetaGraphFailure.ContentRejected
    )]
    [InlineData(
        400,
        """{"error":{"type":"OAuthException","code":190,"message":"leak-body"}}""",
        MetaGraphFailure.AuthRejected
    )]
    [InlineData(
        400,
        """{"error":{"type":"OAuthException","code":100,"error_subcode":2207042,"message":"leak-body"}}""",
        MetaGraphFailure.RateLimited
    )]
    [InlineData(
        400,
        """{"error":{"type":"GraphMethodException","code":4,"message":"leak-body"}}""",
        MetaGraphFailure.RateLimited
    )]
    [InlineData(
        403,
        """{"error":{"type":"OAuthException","code":10,"message":"leak-body"}}""",
        MetaGraphFailure.AccountUnsupported
    )]
    [InlineData(
        400,
        """{"error":{"type":"Other","code":100,"message":"leak-body"}}""",
        MetaGraphFailure.Rejected
    )]
    [InlineData(500, """{"error":{"message":"leak-body"}}""", MetaGraphFailure.Unavailable)]
    public async Task EveryGraphRefusalIsClassifiedByItsOwnCodesAndNeverCopiesTheBody(
        int status,
        string body,
        MetaGraphFailure expected
    )
    {
        _respond = _ => Json((HttpStatusCode)status, body);

        var failure = await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().PublishInstagramContainerAsync("1784", PageToken, "9001", default)
        );

        Assert.Equal(expected, failure.Failure);
        Assert.DoesNotContain("leak-body", failure.Message);
    }

    [Fact]
    public async Task TheFacebookTextPathKeepsItsOriginalClassificationOfTheSameErrors()
    {
        _respond = _ =>
            Json(
                HttpStatusCode.BadRequest,
                """{"error":{"type":"OAuthException","code":200,"error_subcode":2207042}}"""
            );

        var failure = await Assert.ThrowsAsync<MetaGraphException>(() =>
            Client().PublishAsync("42", PageToken, "hello", default)
        );

        Assert.Equal(MetaGraphFailure.AuthRejected, failure.Failure);
    }

    [Fact]
    public async Task AnImplementerThatDoesNotPublishMediaFailsClosedThroughTheDefaultMembers()
    {
        IMetaGraphClient textOnly = new TextOnlyGraph();

        var failure = await Assert.ThrowsAsync<MetaGraphException>(() =>
            textOnly.PublishInstagramContainerAsync("1784", PageToken, "9001", default)
        );

        Assert.Equal(MetaGraphFailure.Rejected, failure.Failure);
    }

    [Fact]
    public void NoLogCallOfTheGraphClientOrThePublicationFolderNamesATokenASecretOrACredential()
    {
        var folder = Path.GetDirectoryName(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/Publication/PublicationContracts.cs"
            )
        )!;
        var files = Directory
            .GetFiles(folder, "*.cs")
            .Append(RepositoryPaths.Resolve("src/business-platform/Services/MetaGraphClient.cs"))
            .Append(RepositoryPaths.Resolve("src/business-platform/Services/MetaSocialAdapter.cs"))
            .ToArray();
        var logCall = new Regex(
            @"[Ll]ogger\??\.Log\w+\((?<arguments>.*?)\);",
            RegexOptions.Singleline
        );
        var forbidden = new Regex(
            "token|secret|credential|password|bearer|vault",
            RegexOptions.IgnoreCase
        );

        var offences = files
            .SelectMany(file =>
                logCall
                    .Matches(File.ReadAllText(file))
                    .Select(match =>
                        (File: Path.GetFileName(file), Text: match.Groups["arguments"].Value)
                    )
            )
            .Where(call => forbidden.IsMatch(call.Text))
            .ToArray();

        Assert.True(files.Length > 8);
        Assert.Empty(offences);
    }

    [Fact]
    public void NoPublicationFileCarriesALiteralThatLooksLikeAProviderToken()
    {
        var folder = Path.GetDirectoryName(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/Publication/PublicationContracts.cs"
            )
        )!;
        var tokenLike = new Regex(
            @"EAA[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{20,}|sk_(live|test)_[A-Za-z0-9]{10,}"
        );

        var offences = Directory
            .GetFiles(folder, "*.cs")
            .Where(file => tokenLike.IsMatch(File.ReadAllText(file)))
            .ToArray();

        Assert.Empty(offences);
    }

    private sealed class TextOnlyGraph : IMetaGraphClient
    {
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
}
