// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R001, WC199-R005, WC199-R010, WC199-R014
// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R005, WC217-R021, WC217-R022 (Instagram container, status and publish)
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// Facebook and Instagram behind the shared connection service. Both use the one Meta connection made by WC-149: the
/// Page access token is the whole secret. Connect stays on the WC-149 flow; this adapter reads, posts and checks.
/// </summary>
public abstract class MetaSocialAdapter(IMetaGraphClient graph) : SocialPlatformAdapter
{
    public override string Provider => ProviderConnectionService.MetaProvider;

    // Graph's Page rate limit is far above this; the budget keeps one customer from spending a shared app's room.
    public override int DailyCallBudget => 200;

    protected IMetaGraphClient Graph { get; } = graph;

    public override Task RevokeAsync(SocialApp? app, string credential, CancellationToken ct) =>
        Task.CompletedTask;

    protected static SocialReadResult ToResult(IReadOnlyList<MetaPost> posts) =>
        new([
            .. posts.Select(post => new SocialPost(
                post.Id,
                Title(post.Text),
                post.Text.Length > 140 ? post.Text[..140] : post.Text,
                post.CreatedAt,
                null,
                post.Likes,
                post.Comments,
                post.Shares
            )),
        ]);

    private static string Title(string text)
    {
        var line = text.Split('\n', 2)[0].Trim();
        return line.Length > 80 ? line[..80]
            : line.Length == 0 ? "Post"
            : line;
    }

    protected static SocialPlatformException Translate(
        MetaGraphException failure,
        bool judgeAuth
    ) =>
        new(
            failure.Failure switch
            {
                MetaGraphFailure.AuthRejected when judgeAuth => SocialFailure.AuthRejected,
                MetaGraphFailure.Unavailable => SocialFailure.Unavailable,
                MetaGraphFailure.NoInstagramAccount => SocialFailure.NoAccount,
                _ => SocialFailure.Rejected,
            }
        );
}

public sealed class FacebookAdapter(IMetaGraphClient graph) : MetaSocialAdapter(graph)
{
    public override string Platform => "facebook";
    public override string DisplayName => "Facebook";

    public override IReadOnlySet<SocialCapability> Capabilities { get; } =
        new HashSet<SocialCapability>
        {
            SocialCapability.Connect,
            SocialCapability.ReadPosts,
            SocialCapability.ReadPerformance,
            SocialCapability.Publish,
            SocialCapability.Revoke,
        };

    public override IReadOnlyList<string> Scopes => MetaConnectionOptions.Scopes;

    public override async Task<SocialReadResult> ReadLatestAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        int count,
        CancellationToken ct
    )
    {
        try
        {
            return ToResult(await Graph.ReadPagePostsAsync(account.Id, credential, count, ct));
        }
        catch (MetaGraphException failure)
        {
            throw Translate(failure, judgeAuth: true);
        }
    }

    public override async Task<string> PublishAsync(
        SocialApp? app,
        string credential,
        SocialAccount account,
        string message,
        CancellationToken ct
    )
    {
        try
        {
            return await Graph.PublishAsync(account.Id, credential, message, ct);
        }
        catch (MetaGraphException failure)
        {
            throw Translate(failure, judgeAuth: true);
        }
    }
}

/// <summary>
/// Instagram reads media of the business account linked to the connected Page. Meta asks for one more permission
/// (instagram_basic) than the WC-149 Page connection requested, so a refusal here is reported as a plain reason and never
/// marks the Facebook connection as needing repair.
/// </summary>
public sealed class InstagramAdapter(IMetaGraphClient graph) : MetaSocialAdapter(graph)
{
    public override string Platform => "instagram";
    public override string DisplayName => "Instagram";

    public override IReadOnlySet<SocialCapability> Capabilities { get; } =
        new HashSet<SocialCapability>
        {
            SocialCapability.Connect,
            SocialCapability.ReadPosts,
            SocialCapability.ReadPerformance,
        };

    // ───────────── WC-217: media publishing. The Publish capability above stays off, so the text path of the shared service never reaches it. ─────────────

    /// <summary>Maps a Graph refusal to the closed refusal of the Meta family. The messages are fixed text; no provider body is copied.</summary>
    public static MetaPublishException ToPublishFailure(MetaGraphException failure) =>
        failure.Failure switch
        {
            MetaGraphFailure.AuthRejected => new(MetaPublishFailure.CredentialExpired),
            MetaGraphFailure.RateLimited => new(MetaPublishFailure.RateLimited),
            MetaGraphFailure.AccountUnsupported => new(
                MetaPublishFailure.AccountUnsupported,
                MetaPublishCodes.PagePublishingAuthorizationMessage
            ),
            MetaGraphFailure.NoInstagramAccount => new(
                MetaPublishFailure.AccountUnsupported,
                "Link an Instagram business account to your Facebook Page, then try again."
            ),
            MetaGraphFailure.Unavailable => new(MetaPublishFailure.Unavailable),
            _ => new(
                MetaPublishFailure.ContentRejected,
                "Instagram did not accept this post. The wording or the picture needs a change before it can be posted."
            ),
        };

    public async Task<string> ResolveAccountAsync(
        string pageId,
        string credential,
        CancellationToken ct
    )
    {
        try
        {
            return await Graph.ResolveInstagramAccountAsync(pageId, credential, ct);
        }
        catch (MetaGraphException failure)
        {
            throw ToPublishFailure(failure);
        }
    }

    public async Task<string> CreateContainerAsync(
        string instagramUserId,
        string credential,
        GraphContainerSpec spec,
        CancellationToken ct
    )
    {
        try
        {
            return await Graph.CreateInstagramContainerAsync(instagramUserId, credential, spec, ct);
        }
        catch (MetaGraphException failure)
        {
            throw ToPublishFailure(failure);
        }
    }

    public async Task<GraphContainerState> GetContainerStatusAsync(
        string containerId,
        string credential,
        CancellationToken ct
    )
    {
        try
        {
            return await Graph.GetContainerStatusAsync(containerId, credential, ct);
        }
        catch (MetaGraphException failure)
        {
            throw ToPublishFailure(failure);
        }
    }

    public async Task<string> PublishContainerAsync(
        string instagramUserId,
        string credential,
        string containerId,
        CancellationToken ct
    )
    {
        try
        {
            return await Graph.PublishInstagramContainerAsync(
                instagramUserId,
                credential,
                containerId,
                ct
            );
        }
        catch (MetaGraphException failure)
        {
            throw ToPublishFailure(failure);
        }
    }

    public async Task<GraphMediaDetail> ReadMediaAsync(
        string mediaId,
        string credential,
        CancellationToken ct
    )
    {
        try
        {
            return await Graph.ReadInstagramMediaDetailAsync(mediaId, credential, ct);
        }
        catch (MetaGraphException failure)
        {
            throw ToPublishFailure(failure);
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
        try
        {
            return ToResult(await Graph.ReadInstagramMediaAsync(account.Id, credential, count, ct));
        }
        catch (MetaGraphException failure)
        {
            throw Translate(failure, judgeAuth: false);
        }
    }
}
