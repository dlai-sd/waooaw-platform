// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004, WC199-R005, WC199-R016
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using System.Globalization;
using System.Net.Http.Headers;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services;

public sealed class YouTubeConnectionOptions
{
    public const string SectionName = "ProviderConnections:YouTube";
    public const string AuthorizationHost = "accounts.google.com";
    public const string TokenHost = "oauth2.googleapis.com";
    public const string ApiHost = "www.googleapis.com";
    public const int LatestVideoCount = 10;

    // Read access to the customer's channel and videos. Posting joins later behind Google's app verification.
    public static readonly IReadOnlyList<string> Scopes =
    [
        "https://www.googleapis.com/auth/youtube.readonly",
    ];

    public string RedirectUri { get; init; } = string.Empty;

    /// <summary>Connect is offered only after Google's app verification is recorded as done (WC199-R016).</summary>
    public bool VerificationRecorded { get; init; }

    public static YouTubeConnectionOptions From(IConfiguration configuration) =>
        new()
        {
            RedirectUri = configuration[$"{SectionName}:RedirectUri"]?.Trim() ?? string.Empty,
            VerificationRecorded =
                bool.TryParse(
                    configuration[$"{SectionName}:VerificationRecorded"],
                    out var recorded
                ) && recorded,
        };

    public Uri? RedirectUriValue =>
        Uri.TryCreate(RedirectUri, UriKind.Absolute, out var uri)
        && string.IsNullOrEmpty(uri.UserInfo)
        && string.IsNullOrEmpty(uri.Fragment)
        && (uri.Scheme == Uri.UriSchemeHttps || (uri.Scheme == Uri.UriSchemeHttp && uri.IsLoopback))
            ? uri
            : null;

    // offline access plus an explicit consent prompt is what makes Google return a refresh token every time.
    public Uri AuthorizationUrl(string clientId, string state)
    {
        var query = string.Join(
            "&",
            new Dictionary<string, string>
            {
                ["client_id"] = clientId,
                ["redirect_uri"] = RedirectUri,
                ["state"] = state,
                ["response_type"] = "code",
                ["scope"] = string.Join(' ', Scopes),
                ["access_type"] = "offline",
                ["prompt"] = "consent",
                ["include_granted_scopes"] = "true",
            }.Select(pair => $"{pair.Key}={Uri.EscapeDataString(pair.Value)}")
        );
        return new Uri($"https://{AuthorizationHost}/o/oauth2/v2/auth?{query}");
    }
}

public sealed record YouTubeTokens(string AccessToken, string? RefreshToken)
{
    public override string ToString() => "YouTubeTokens { [redacted] }";
}

public sealed record YouTubeChannel(string Id, string Title, string UploadsPlaylistId);

public sealed record YouTubeVideo(
    string VideoId,
    string Title,
    string Excerpt,
    DateTimeOffset? PublishedAt,
    long? Views,
    long? Likes,
    long? Comments
);

public enum YouTubeFailure
{
    /// <summary>Google refused the grant or the token (invalid_grant, 401).</summary>
    AuthRejected,

    /// <summary>The call was refused for quota or another client reason.</summary>
    Rejected,

    /// <summary>Google could not be reached, timed out or failed on its side.</summary>
    Unavailable,

    /// <summary>The Google account has no YouTube channel, or the link names none.</summary>
    NoChannel,
}

/// <summary>A Google failure. The message is fixed text: Google error bodies are never copied into it.</summary>
public sealed class YouTubeApiException(YouTubeFailure failure)
    : Exception($"YouTube API call failed: {failure}")
{
    public YouTubeFailure Failure { get; } = failure;
}

public interface IYouTubeClient
{
    Task<YouTubeTokens> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    );

    Task<string> RefreshAccessTokenAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    );

    Task<YouTubeChannel> GetOwnChannelAsync(string accessToken, CancellationToken ct);

    Task<IReadOnlyList<YouTubeVideo>> GetLatestVideosAsync(
        string accessToken,
        string uploadsPlaylistId,
        int count,
        CancellationToken ct
    );

    Task RevokeAsync(string token, CancellationToken ct);

    /// <summary>Public channel lookup with WAOOAW's own API key: a channel id, an @handle, or a youtube.com link.</summary>
    Task<YouTubeChannel> FindPublicChannelAsync(
        string apiKey,
        string reference,
        CancellationToken ct
    );

    Task<IReadOnlyList<YouTubeVideo>> GetLatestPublicVideosAsync(
        string apiKey,
        string uploadsPlaylistId,
        int count,
        CancellationToken ct
    );
}

/// <summary>
/// Calls Google over HTTPS on its fixed hosts only. Tokens and secrets travel in POST bodies or the Authorization
/// header, never in a URL, and no response body is logged or copied into an exception.
/// </summary>
public sealed partial class YouTubeApiClient(HttpClient http) : IYouTubeClient
{
    private const int MaximumResponseBytes = 524_288;

    [GeneratedRegex("^[A-Za-z0-9_-]{1,64}$")]
    private static partial Regex IdPattern();

    [GeneratedRegex("^@[A-Za-z0-9._-]{3,100}$")]
    private static partial Regex HandlePattern();

    public async Task<YouTubeTokens> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    )
    {
        using var document = await SendAsync(
            HttpMethod.Post,
            YouTubeConnectionOptions.TokenHost,
            "/token",
            null,
            new Dictionary<string, string>
            {
                ["grant_type"] = "authorization_code",
                ["client_id"] = clientId,
                ["client_secret"] = clientSecret,
                ["redirect_uri"] = redirectUri,
                ["code"] = code,
            },
            ct
        );
        return new YouTubeTokens(Token(document), Text(document.RootElement, "refresh_token"));
    }

    public async Task<string> RefreshAccessTokenAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    )
    {
        using var document = await SendAsync(
            HttpMethod.Post,
            YouTubeConnectionOptions.TokenHost,
            "/token",
            null,
            new Dictionary<string, string>
            {
                ["grant_type"] = "refresh_token",
                ["client_id"] = clientId,
                ["client_secret"] = clientSecret,
                ["refresh_token"] = refreshToken,
            },
            ct
        );
        return Token(document);
    }

    public async Task<YouTubeChannel> GetOwnChannelAsync(string accessToken, CancellationToken ct)
    {
        using var document = await SendAsync(
            HttpMethod.Get,
            YouTubeConnectionOptions.ApiHost,
            "/youtube/v3/channels?part=snippet,contentDetails&mine=true",
            accessToken,
            null,
            ct
        );
        return ParseChannel(document);
    }

    private static YouTubeChannel ParseChannel(JsonDocument document)
    {
        if (
            !document.RootElement.TryGetProperty("items", out var items)
            || items.ValueKind != JsonValueKind.Array
            || items.GetArrayLength() == 0
        )
            throw new YouTubeApiException(YouTubeFailure.NoChannel);
        var channel = items[0];
        var id = Text(channel, "id");
        var title = channel.TryGetProperty("snippet", out var snippet)
            ? Text(snippet, "title")
            : null;
        string? uploads = null;
        if (
            channel.TryGetProperty("contentDetails", out var details)
            && details.TryGetProperty("relatedPlaylists", out var playlists)
        )
            uploads = Text(playlists, "uploads");
        if (
            id is null
            || !IdPattern().IsMatch(id)
            || title is not { Length: > 0 }
            || uploads is null
            || !IdPattern().IsMatch(uploads)
        )
            throw new YouTubeApiException(YouTubeFailure.Rejected);
        return new YouTubeChannel(id, title.Length > 200 ? title[..200] : title, uploads);
    }

    public Task<IReadOnlyList<YouTubeVideo>> GetLatestVideosAsync(
        string accessToken,
        string uploadsPlaylistId,
        int count,
        CancellationToken ct
    ) => LatestVideosAsync(accessToken, null, uploadsPlaylistId, count, ct);

    public Task<IReadOnlyList<YouTubeVideo>> GetLatestPublicVideosAsync(
        string apiKey,
        string uploadsPlaylistId,
        int count,
        CancellationToken ct
    ) => LatestVideosAsync(null, apiKey, uploadsPlaylistId, count, ct);

    public async Task<YouTubeChannel> FindPublicChannelAsync(
        string apiKey,
        string reference,
        CancellationToken ct
    )
    {
        var lookup = ChannelLookup(reference);
        if (lookup is null)
            throw new YouTubeApiException(YouTubeFailure.Rejected);
        using var document = await SendAsync(
            HttpMethod.Get,
            YouTubeConnectionOptions.ApiHost,
            $"/youtube/v3/channels?part=snippet,contentDetails&{lookup}",
            null,
            null,
            ct,
            apiKey: apiKey
        );
        return ParseChannel(document);
    }

    // A channel id (UC...), an @handle, or a youtube.com link in any of those shapes. Anything else is refused.
    private static string? ChannelLookup(string reference)
    {
        var text = reference.Trim();
        if (text.Length is 0 or > 200)
            return null;
        if (
            Uri.TryCreate(
                text.Contains("://") ? text : $"https://{text}",
                UriKind.Absolute,
                out var uri
            ) && uri.Host.EndsWith("youtube.com", StringComparison.OrdinalIgnoreCase)
        )
        {
            var segments = uri.AbsolutePath.Split('/', StringSplitOptions.RemoveEmptyEntries);
            if (segments.Length >= 2 && segments[0] == "channel")
                text = segments[1];
            else if (segments.Length >= 1 && segments[0].StartsWith('@'))
                text = segments[0];
            else if (segments.Length >= 2 && segments[0] == "user")
                return IdPattern().IsMatch(segments[1])
                    ? $"forUsername={Uri.EscapeDataString(segments[1])}"
                    : null;
            else
                return null;
        }
        if (text.StartsWith('@'))
            return HandlePattern().IsMatch(text) ? $"forHandle={Uri.EscapeDataString(text)}" : null;
        return text.StartsWith("UC", StringComparison.Ordinal) && IdPattern().IsMatch(text)
            ? $"id={Uri.EscapeDataString(text)}"
            : null;
    }

    private async Task<IReadOnlyList<YouTubeVideo>> LatestVideosAsync(
        string? accessToken,
        string? apiKey,
        string uploadsPlaylistId,
        int count,
        CancellationToken ct
    )
    {
        if (!IdPattern().IsMatch(uploadsPlaylistId))
            throw new YouTubeApiException(YouTubeFailure.Rejected);
        using var listing = await SendAsync(
            HttpMethod.Get,
            YouTubeConnectionOptions.ApiHost,
            $"/youtube/v3/playlistItems?part=contentDetails&maxResults={count}&playlistId={Uri.EscapeDataString(uploadsPlaylistId)}",
            accessToken,
            null,
            ct,
            apiKey: apiKey
        );
        var ids = new List<string>();
        if (
            listing.RootElement.TryGetProperty("items", out var entries)
            && entries.ValueKind == JsonValueKind.Array
        )
            foreach (var entry in entries.EnumerateArray())
                if (
                    entry.TryGetProperty("contentDetails", out var details)
                    && Text(details, "videoId") is { } id
                    && IdPattern().IsMatch(id)
                )
                    ids.Add(id);
        if (ids.Count == 0)
            return [];

        using var detail = await SendAsync(
            HttpMethod.Get,
            YouTubeConnectionOptions.ApiHost,
            $"/youtube/v3/videos?part=snippet,statistics&id={string.Join(',', ids)}",
            accessToken,
            null,
            ct,
            apiKey: apiKey
        );
        var byId = new Dictionary<string, YouTubeVideo>();
        if (
            detail.RootElement.TryGetProperty("items", out var videos)
            && videos.ValueKind == JsonValueKind.Array
        )
            foreach (var video in videos.EnumerateArray())
            {
                var id = Text(video, "id");
                if (
                    id is null
                    || !IdPattern().IsMatch(id)
                    || !video.TryGetProperty("snippet", out var snippet)
                )
                    continue;
                var title = Text(snippet, "title") ?? string.Empty;
                var description = (Text(snippet, "description") ?? string.Empty).Trim();
                video.TryGetProperty("statistics", out var statistics);
                byId[id] = new YouTubeVideo(
                    id,
                    title.Length > 200 ? title[..200] : title,
                    description.Length > 140 ? description[..140] : description,
                    DateTimeOffset.TryParse(
                        Text(snippet, "publishedAt"),
                        CultureInfo.InvariantCulture,
                        DateTimeStyles.AssumeUniversal,
                        out var published
                    )
                        ? published
                        : null,
                    Count(statistics, "viewCount"),
                    Count(statistics, "likeCount"),
                    Count(statistics, "commentCount")
                );
            }
        return [.. ids.Where(byId.ContainsKey).Select(id => byId[id])];
    }

    public async Task RevokeAsync(string token, CancellationToken ct)
    {
        using var document = await SendAsync(
            HttpMethod.Post,
            YouTubeConnectionOptions.TokenHost,
            "/revoke",
            null,
            new Dictionary<string, string> { ["token"] = token },
            ct,
            allowEmptyBody: true
        );
    }

    private async Task<JsonDocument> SendAsync(
        HttpMethod method,
        string host,
        string pathAndQuery,
        string? bearer,
        Dictionary<string, string>? form,
        CancellationToken ct,
        bool allowEmptyBody = false,
        string? apiKey = null
    )
    {
        var uri = new Uri($"https://{host}{pathAndQuery}");
        if (uri.Scheme != Uri.UriSchemeHttps || uri.Host != host)
            throw new YouTubeApiException(YouTubeFailure.Rejected);
        using var request = new HttpRequestMessage(method, uri);
        if (form is not null)
            request.Content = new FormUrlEncodedContent(form);
        if (bearer is not null)
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", bearer);
        if (apiKey is not null)
            request.Headers.Add("x-goog-api-key", apiKey);
        try
        {
            using var response = await http.SendAsync(
                request,
                HttpCompletionOption.ResponseHeadersRead,
                ct
            );
            var body = await ReadAsync(response, ct);
            JsonDocument? document = null;
            try
            {
                document = JsonDocument.Parse(body.Length == 0 ? "{}"u8.ToArray() : body);
            }
            catch (JsonException) { }
            if (response.IsSuccessStatusCode)
                return document is { RootElement.ValueKind: JsonValueKind.Object } ? document
                    : allowEmptyBody ? JsonDocument.Parse("{}")
                    : throw new YouTubeApiException(YouTubeFailure.Rejected);
            using (document)
                throw new YouTubeApiException(Classify((int)response.StatusCode, document));
        }
        catch (Exception exception)
            when (exception is HttpRequestException or TaskCanceledException or IOException)
        {
            throw new YouTubeApiException(YouTubeFailure.Unavailable);
        }
    }

    private static YouTubeFailure Classify(int status, JsonDocument? document)
    {
        if (status >= 500)
            return YouTubeFailure.Unavailable;
        if (status == 401)
            return YouTubeFailure.AuthRejected;
        var error =
            document?.RootElement.ValueKind == JsonValueKind.Object
            && document.RootElement.TryGetProperty("error", out var value)
            && value.ValueKind == JsonValueKind.String
                ? value.GetString()
                : null;
        return error is "invalid_grant" or "invalid_token" or "unauthorized_client"
            ? YouTubeFailure.AuthRejected
            : YouTubeFailure.Rejected;
    }

    private static async Task<byte[]> ReadAsync(HttpResponseMessage response, CancellationToken ct)
    {
        await using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var buffer = new MemoryStream();
        var chunk = new byte[8192];
        int read;
        while ((read = await stream.ReadAsync(chunk, ct)) > 0)
        {
            buffer.Write(chunk, 0, read);
            if (buffer.Length > MaximumResponseBytes)
                throw new YouTubeApiException(YouTubeFailure.Rejected);
        }
        return buffer.ToArray();
    }

    private static string Token(JsonDocument document) =>
        Text(document.RootElement, "access_token") is { Length: > 0 } token
            ? token
            : throw new YouTubeApiException(YouTubeFailure.Rejected);

    private static long? Count(JsonElement statistics, string name) =>
        Text(statistics, name) is { } text
        && long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out var value)
            ? value
            : null;

    private static string? Text(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object
        && element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}
