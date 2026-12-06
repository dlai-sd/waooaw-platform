// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001, WC199-R004, WC199-R005, WC199-R010, WC199-R016
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// YouTube behind the shared connection service. The customer's refresh token is the whole secret; a short-lived
/// access token is obtained for each call and never kept. Reading only: posting to YouTube is not offered here.
/// </summary>
public sealed class YouTubeAdapter(IYouTubeClient youtube, YouTubeConnectionOptions options)
    : SocialPlatformAdapter
{
    public override string Platform => "youtube";
    public override string Provider => "youtube";
    public override string DisplayName => "YouTube";

    public override IReadOnlySet<SocialCapability> Capabilities { get; } =
        new HashSet<SocialCapability>
        {
            SocialCapability.Connect,
            SocialCapability.ReadPosts,
            SocialCapability.ReadPerformance,
            SocialCapability.Renew,
            SocialCapability.Revoke,
        };

    public override IReadOnlyList<string> Scopes => YouTubeConnectionOptions.Scopes;

    // Google's default project quota is 10,000 units a day and one test costs about 3, so this leaves ample room.
    public override int DailyCallBudget => 200;

    public override bool Offered => options.VerificationRecorded;

    public override Uri? RedirectUri => ValidRedirect(options.RedirectUri);

    public override Uri AuthorizationUrl(SocialApp app, string state) =>
        options.AuthorizationUrl(app.ClientId, state);

    public override async Task<SocialGrant> ExchangeAsync(
        SocialApp app,
        string code,
        CancellationToken ct
    )
    {
        var redirect =
            RedirectUri ?? throw new SocialPlatformException(SocialFailure.NotConfigured);
        try
        {
            var tokens = await youtube.ExchangeCodeAsync(
                app.ClientId,
                app.ClientSecret,
                redirect.ToString(),
                code,
                ct
            );
            // Without a refresh token the access would end within the hour, so it is refused rather than kept.
            var refresh =
                tokens.RefreshToken
                ?? throw new SocialPlatformException(SocialFailure.NoLastingAccess);
            var channel = await youtube.GetOwnChannelAsync(tokens.AccessToken, ct);
            return new SocialGrant(
                new SocialAccount(channel.Id, channel.Title),
                JsonSerializer.Serialize(new { refreshToken = refresh }),
                YouTubeConnectionOptions.Scopes,
                null
            );
        }
        catch (YouTubeApiException failure)
        {
            throw Translate(failure);
        }
    }

    public override async Task<SocialReadResult> ReadLatestAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        int count,
        CancellationToken ct
    )
    {
        var refresh =
            RefreshToken(credential)
            ?? throw new SocialPlatformException(SocialFailure.AuthRejected);
        var client = app ?? throw new SocialPlatformException(SocialFailure.NotConfigured);
        try
        {
            var access = await youtube.RefreshAccessTokenAsync(
                client.ClientId,
                client.ClientSecret,
                refresh,
                ct
            );
            var channel = await youtube.GetOwnChannelAsync(access, ct);
            var videos = await youtube.GetLatestVideosAsync(
                access,
                channel.UploadsPlaylistId,
                count,
                ct
            );
            return new SocialReadResult([
                .. videos.Select(video => new SocialPost(
                    video.VideoId,
                    video.Title,
                    video.Excerpt,
                    video.PublishedAt,
                    video.Views,
                    video.Likes,
                    video.Comments,
                    null
                )),
            ]);
        }
        catch (YouTubeApiException failure)
        {
            throw Translate(failure);
        }
    }

    // The refresh token does not expire on a schedule, so there is nothing to renew; a rejected grant shows up on read.
    public override Task<SocialRenewal?> RenewAsync(
        SocialApp? app,
        string credential,
        CancellationToken ct
    ) => Task.FromResult<SocialRenewal?>(null);

    public override async Task RevokeAsync(SocialApp? app, string credential, CancellationToken ct)
    {
        if (RefreshToken(credential) is not { } refresh)
            return;
        try
        {
            await youtube.RevokeAsync(refresh, ct);
        }
        catch (YouTubeApiException) { }
    }

    private static string? RefreshToken(string credential)
    {
        try
        {
            using var document = JsonDocument.Parse(credential);
            return
                document.RootElement.ValueKind == JsonValueKind.Object
                && document.RootElement.TryGetProperty("refreshToken", out var token)
                && token.GetString() is { Length: > 0 } text
                ? text
                : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private static SocialPlatformException Translate(YouTubeApiException failure) =>
        new(
            failure.Failure switch
            {
                YouTubeFailure.AuthRejected => SocialFailure.AuthRejected,
                YouTubeFailure.Unavailable => SocialFailure.Unavailable,
                YouTubeFailure.NoChannel => SocialFailure.NoAccount,
                _ => SocialFailure.Rejected,
            }
        );
}
