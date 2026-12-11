// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H6, H7 (WC217-R027, WC217-R030)
// Constitutional basis: C-023, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Google;

public enum GoogleOAuthFailure
{
    /// <summary>Google refused the grant or the refresh token (<c>invalid_grant</c>): the owner must reconnect.</summary>
    InvalidGrant,

    /// <summary>Google could not be reached or failed on its side.</summary>
    Unavailable,

    /// <summary>Refused for another client reason; the connection is not judged broken.</summary>
    Rejected,

    /// <summary>No OAuth client is wired (the default until the custody decision and the live client).</summary>
    NotConfigured,
}

/// <summary>A Google OAuth failure. The message is fixed text: provider bodies are never copied into it.</summary>
public sealed class GoogleOAuthException(GoogleOAuthFailure failure)
    : Exception($"Google OAuth call failed: {failure}")
{
    public GoogleOAuthFailure Failure { get; } = failure;
}

/// <summary>What Google returns for a code: the refresh token to keep, the scopes granted and the account. Never logged or returned.</summary>
public sealed record GoogleGrant(
    string? RefreshToken,
    IReadOnlyList<string> GrantedScopes,
    string AccountId,
    string AccountName
)
{
    public override string ToString() => "GoogleGrant { [redacted] }";
}

/// <summary>
/// The port to Google's OAuth endpoints. The live client is not part of this package: no live Google token exists until the custody
/// keep-or-exit decision is recorded, so the registered default refuses (<see cref="GoogleOAuthFailure.NotConfigured"/>).
/// </summary>
public interface IGoogleOAuthClient
{
    Task<GoogleGrant> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    );

    /// <summary>Proves the refresh token still works; throws <see cref="GoogleOAuthException"/> with <c>InvalidGrant</c> when it does not.</summary>
    Task VerifyRefreshAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    );

    /// <summary>Best effort withdrawal of the grant at Google.</summary>
    Task RevokeAsync(string refreshToken, CancellationToken ct);
}

public sealed class UnconfiguredGoogleOAuthClient : IGoogleOAuthClient
{
    public Task<GoogleGrant> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    ) => throw new GoogleOAuthException(GoogleOAuthFailure.NotConfigured);

    public Task VerifyRefreshAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    ) => throw new GoogleOAuthException(GoogleOAuthFailure.NotConfigured);

    public Task RevokeAsync(string refreshToken, CancellationToken ct) => Task.CompletedTask;
}
