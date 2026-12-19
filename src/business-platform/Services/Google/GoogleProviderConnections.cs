// Implements: work-contracts/WC-220-ai-native-trial.md WC220-R067 (the owner's own Google connection, offered and never required, through the delivered provider-connections flow)
// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H6, H7 (WC217-R027, WC217-R030)
// Constitutional basis: C-001, C-023, C-059, C-063, C-083, C-084, C-101

using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// The Google connector family as the provider-connections controller sees it: the same view shapes as the other platforms, the same exceptions and
/// the same tenant rules, over the delivered <see cref="IGoogleConnectionService"/>. Only the read-only Business Profile scope group is started from
/// here; nothing is offered until the Founder's custody decision, the redirect address and the Google app credentials are all in place.
/// </summary>
public interface IGoogleProviderConnections
{
    Task<SocialPlatformView> PlatformAsync(CancellationToken ct);

    Task<ProviderConnectionSummary?> SummaryAsync(Guid tenantId, CancellationToken ct);

    Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        string? scopeGroup,
        CancellationToken ct
    );

    Task<ProviderConnectionSummary> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    );

    Task<ProviderConnectionSummary> TestAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        CancellationToken ct
    );

    Task RevokeAsync(Guid tenantId, Guid actorId, Guid connectionId, CancellationToken ct);
}

public sealed class GoogleProviderConnections(
    IGoogleConnectionService google,
    IGoogleConnectionStore store,
    GoogleOptions options,
    IProviderCredentialResolver appCredentials,
    TimeProvider clock
) : IGoogleProviderConnections
{
    public const string Platform = "google";
    public const string DisplayName = "Google";
    public static readonly TimeSpan ExpiryWarning = TimeSpan.FromDays(7);

    /// <summary>The one group an owner is asked for from the trial and the goals tab: the profile of their own business, read only by us.</summary>
    public const string OwnerScopeGroup = GoogleScopeGroups.BusinessProfile;

    public async Task<SocialPlatformView> PlatformAsync(CancellationToken ct)
    {
        var configured = await ConfiguredAsync(ct);
        return new SocialPlatformView(
            Platform,
            DisplayName,
            Platform,
            configured && options.CustodyDecided,
            configured,
            ["connect", "read"]
        );
    }

    public async Task<ProviderConnectionSummary?> SummaryAsync(
        Guid tenantId,
        CancellationToken ct
    ) =>
        await store.FindActiveAsync(tenantId, ct) is { } record
            ? Summarise(record, clock.GetUtcNow())
            : null;

    public async Task<ProviderConnectionStart> StartAsync(
        Guid tenantId,
        Guid actorId,
        string? scopeGroup,
        CancellationToken ct
    )
    {
        var group = string.IsNullOrWhiteSpace(scopeGroup) ? OwnerScopeGroup : scopeGroup.Trim();
        if (!string.Equals(group, OwnerScopeGroup, StringComparison.Ordinal))
            throw new ProviderConnectionException(
                400,
                "CONNECTION_INVALID",
                "That Google permission is not one we ask for here."
            );
        if (!(await PlatformAsync(ct)).Offered)
            throw new ProviderConnectionException(
                409,
                "CONNECTION_NOT_OFFERED",
                "Google is not available to connect yet."
            );
        return await google.StartAsync(tenantId, actorId, group, ct);
    }

    public async Task<ProviderConnectionSummary> CompleteAsync(
        Guid tenantId,
        Guid actorId,
        ProviderConnectionCallbackRequest request,
        CancellationToken ct
    )
    {
        await google.CompleteAsync(tenantId, actorId, request, ct);
        return await SummaryAsync(tenantId, ct) ?? throw NotFound();
    }

    public async Task<ProviderConnectionSummary> TestAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        CancellationToken ct
    )
    {
        await RequireOwnAsync(tenantId, connectionId, ct);
        if (await google.VerifyAsync(tenantId, ct) == GoogleCheckOutcome.Unavailable)
            throw new ProviderConnectionException(
                503,
                "CONNECTION_PROVIDER_UNAVAILABLE",
                "Google could not be reached. Try again shortly."
            );
        return await SummaryAsync(tenantId, ct) ?? throw NotFound();
    }

    public async Task RevokeAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        CancellationToken ct
    )
    {
        await RequireOwnAsync(tenantId, connectionId, ct);
        await google.RevokeAsync(tenantId, actorId, ct);
    }

    /// <summary>Configured means the Founder's redirect address and the Google app credentials are both present; nothing here reads a secret.</summary>
    private async Task<bool> ConfiguredAsync(CancellationToken ct) =>
        options.ValidRedirect is not null
        && await appCredentials.ResolveAsync(GoogleConnectionService.Provider, ct) is not null;

    private async Task RequireOwnAsync(Guid tenantId, Guid connectionId, CancellationToken ct)
    {
        var record = await store.FindActiveAsync(tenantId, ct);
        if (record is null || record.ConnectionId != connectionId)
            throw NotFound();
    }

    private static ProviderConnectionException NotFound() =>
        new(404, "CONNECTION_NOT_FOUND", $"There is no {DisplayName} connection to show.");

    public static ProviderConnectionSummary Summarise(
        GoogleConnectionRecord record,
        DateTimeOffset now
    )
    {
        var status = record.Status;
        if (status == CustomerConnectionStatuses.Connected && record.ExpiresAt is { } ends)
            status =
                ends <= now ? CustomerConnectionStatuses.NeedsRepair
                : ends - now <= ExpiryWarning ? CustomerConnectionStatuses.Expiring
                : status;
        return new ProviderConnectionSummary(
            record.ConnectionId,
            Platform,
            status,
            record.AccountName,
            record.AccountId,
            record.ScopeGroups,
            record.ExpiresAt,
            record.ConnectedAt,
            record.LastVerifiedAt,
            record.LastFailureCode
        );
    }
}
