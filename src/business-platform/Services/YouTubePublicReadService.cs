// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R007, WC199-R015
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services;

public sealed record YouTubePublicResult(
    string ChannelName,
    DateTimeOffset ReadAt,
    string Notice,
    IReadOnlyList<SocialPostView> Posts
);

public interface IYouTubePublicReadService
{
    Task<YouTubePublicResult> ReadAsync(Guid tenantId, string? channel, CancellationToken ct);
}

/// <summary>
/// The latest videos of any public channel, from a link, an @handle or a channel id, with the public counts only. It
/// uses WAOOAW's own API key from Key Vault, needs no sign-in, keeps nothing and cannot post (WC199-R015).
/// </summary>
public sealed class YouTubePublicReadService(
    IYouTubeClient youtube,
    ISecretVault vault,
    IProviderCredentialResolver appCredentials,
    SocialCallLedger ledger,
    SocialConnectionOptions options,
    TimeProvider clock
) : IYouTubePublicReadService
{
    public const string KeyProvider = "youtube-api";

    public async Task<YouTubePublicResult> ReadAsync(
        Guid tenantId,
        string? channel,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(channel) || channel.Length > 200)
            throw Invalid();
        await ledger.RequireBudgetAsync(
            tenantId,
            null,
            "youtube",
            "YouTube public read",
            options.PublicReadsPerDay,
            ct
        );
        var apiKey = await KeyAsync(ct);
        try
        {
            var found = await youtube.FindPublicChannelAsync(apiKey, channel, ct);
            var videos = await youtube.GetLatestPublicVideosAsync(
                apiKey,
                found.UploadsPlaylistId,
                options.LatestPostCount,
                ct
            );
            await ledger.RecordAsync(
                tenantId,
                null,
                "youtube",
                SocialCallOperations.PublicRead,
                SocialCallOutcomes.Ok,
                null,
                null,
                null,
                ct
            );
            return new YouTubePublicResult(
                found.Title,
                clock.GetUtcNow(),
                "Public numbers only. WAOOAW can read these without a sign-in and cannot post to this channel.",
                [
                    .. videos.Select(video => new SocialPostView(
                        video.VideoId,
                        video.Title,
                        video.Excerpt,
                        video.PublishedAt,
                        video.Views,
                        video.Likes,
                        video.Comments,
                        null
                    )),
                ]
            );
        }
        catch (YouTubeApiException failure)
        {
            await ledger.RecordAsync(
                tenantId,
                null,
                "youtube",
                SocialCallOperations.PublicRead,
                SocialCallOutcomes.Failed,
                failure.Failure == YouTubeFailure.Unavailable
                    ? "PROVIDER_UNAVAILABLE"
                    : "PROVIDER_REFUSED",
                null,
                null,
                ct
            );
            throw failure.Failure switch
            {
                YouTubeFailure.NoChannel => new ProviderConnectionException(
                    404,
                    "CONNECTION_NO_ACCOUNT",
                    "We could not find a YouTube channel for that link."
                ),
                YouTubeFailure.Unavailable => new ProviderConnectionException(
                    503,
                    "CONNECTION_PROVIDER_UNAVAILABLE",
                    "YouTube could not be reached. Try again shortly."
                ),
                YouTubeFailure.AuthRejected => NotConfigured(),
                _ => Invalid(),
            };
        }
    }

    private async Task<string> KeyAsync(CancellationToken ct)
    {
        var resolved = await appCredentials.ResolveAsync(KeyProvider, ct) ?? throw NotConfigured();
        string? value;
        try
        {
            value = await vault.GetSecretAsync(resolved.SecretName, resolved.SecretVersion, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw new ProviderConnectionException(
                503,
                "CONNECTION_VAULT_UNAVAILABLE",
                "The secure store is unavailable. Try again shortly."
            );
        }
        return string.IsNullOrWhiteSpace(value) ? throw NotConfigured() : value.Trim();
    }

    private static ProviderConnectionException Invalid() =>
        new(
            400,
            "CONNECTION_INVALID",
            "That link could not be read. Paste a YouTube channel link, an @handle or a channel id."
        );

    private static ProviderConnectionException NotConfigured() =>
        new(
            503,
            "CONNECTION_PROVIDER_NOT_CONFIGURED",
            "YouTube public reading is not switched on yet."
        );
}

public interface ISocialRepairNotifier
{
    Task NotifyAsync(Guid tenantId, string platform, CancellationToken ct);
}

/// <summary>
/// Tells the customer, through the WC-171 alert policy, that a connection needs a Reconnect. The period key names the
/// platform and the day, so a connection raises at most one alert a day and nothing at all while it is healthy.
/// </summary>
public sealed class SocialRepairNotifier(
    IServiceScopeFactory scopes,
    IDbContextFactory<EmploymentRelationshipDbContext> relationships,
    TimeProvider clock,
    ILogger<SocialRepairNotifier> logger
) : ISocialRepairNotifier
{
    public async Task NotifyAsync(Guid tenantId, string platform, CancellationToken ct)
    {
        try
        {
            await using var db = await relationships.CreateDbContextAsync(ct);
            await using var transaction = await db.Database.BeginTransactionAsync(ct);
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"SELECT set_config('app.current_tenant_id', {tenantId.ToString("D")}, true)",
                ct
            );
            var relationshipId = await db
                .EmploymentRelationships.AsNoTracking()
                .Where(r =>
                    r.TenantId == tenantId && r.State != EmploymentRelationshipState.Terminated
                )
                .OrderByDescending(r => r.CreatedAt)
                .Select(r => (Guid?)r.RelationshipId)
                .FirstOrDefaultAsync(ct);
            await transaction.CommitAsync(ct);
            if (relationshipId is null)
                return;
            await using var scope = scopes.CreateAsyncScope();
            await scope
                .ServiceProvider.GetRequiredService<IOperationAlertSink>()
                .RaiseAsync(
                    tenantId,
                    relationshipId.Value,
                    "CONNECTION_NEEDS_REPAIR",
                    "HIGH",
                    $"repair-{platform}-{clock.GetUtcNow():yyyyMMdd}",
                    $"Your {platform} connection needs to be reconnected. Nothing is posted or read until you do.",
                    ct
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger.LogWarning(
                "Social repair alert not raised: platform={Platform} reason={Reason}",
                platform,
                exception.GetType().Name
            );
        }
    }
}
