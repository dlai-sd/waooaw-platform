// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §4.2, §7, U12 (WC217-R005, WC217-R007, WC217-R013, WC217-R023, WC217-R026)
// Constitutional basis: C-023, C-059, C-062, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>
/// The one custody component behind <see cref="IMetaPublishConnection"/>: the Page access token is read from the secure store only inside
/// the call that needs it, handed to the Instagram adapter and dropped. No member returns it, no log line carries it, and every
/// provider call first checks the Constitutional Engine reference it was given. A refused token marks the connection as needing repair
/// and is never retried.
/// </summary>
public sealed class ProviderCustodyMetaPublishConnection(
    ICustomerConnectionInterface connections,
    SocialCallLedger ledger,
    ISecretVault vault,
    SocialPlatformRegistry registry,
    TimeProvider clock,
    ConnectionEventOptions? events = null,
    ILogger<ProviderCustodyMetaPublishConnection>? logger = null
) : IMetaPublishConnection
{
    private const string InstagramConnector = "META_INSTAGRAM";
    private const string FacebookConnector = "META_FACEBOOK";
    private const string InstagramBasicScope = "instagram_basic";

    public async Task<MetaPublishReadiness> GetReadinessAsync(
        Guid tenantId,
        string accountId,
        CancellationToken ct
    )
    {
        var facts = await connections.ListAsync(tenantId, ct);
        var instagram = facts.FirstOrDefault(fact =>
            fact.Connector == InstagramConnector
            && string.Equals(fact.AccountId, accountId, StringComparison.Ordinal)
        );
        if (instagram is null)
            return new MetaPublishReadiness(
                facts.Any(fact =>
                    fact.Connector == FacebookConnector
                    && string.Equals(fact.AccountId, accountId, StringComparison.Ordinal)
                )
                    ? MetaReadinessStates.ScopeMissing
                    : MetaReadinessStates.NeedsConnection,
                null
            );
        if (
            instagram.Status == CustomerConnectionStatuses.NeedsRepair
            || instagram.Health is ConnectionHealth.NeedsRepair or ConnectionHealth.Revoked
        )
            return new MetaPublishReadiness(
                MetaReadinessStates.NeedsRepair,
                instagram.ConnectionId
            );
        if (instagram.Scopes?.Contains(InstagramBasicScope, StringComparer.Ordinal) != true)
            return new MetaPublishReadiness(
                MetaReadinessStates.ScopeMissing,
                instagram.ConnectionId
            );
        return new MetaPublishReadiness(MetaReadinessStates.Ready, instagram.ConnectionId);
    }

    public async Task<string> CreateContainerAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        MetaContainerSpec spec,
        CancellationToken ct
    )
    {
        RequireClearance(clearance);
        var (row, token, adapter) = await OpenAsync(tenantId, connectionId, ct);
        return await GuardedAsync(
            tenantId,
            row,
            async () =>
            {
                var instagramUserId = await adapter.ResolveAccountAsync(row.AccountId, token, ct);
                return await adapter.CreateContainerAsync(
                    instagramUserId,
                    token,
                    new GraphContainerSpec(
                        spec.MediaKind,
                        spec.MediaUrl,
                        spec.Caption,
                        spec.IsAiGenerated
                    ),
                    ct
                );
            },
            ct
        );
    }

    public async Task<MetaContainerStatus> GetContainerStatusAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string containerId,
        CancellationToken ct
    )
    {
        RequireClearance(clearance);
        var (row, token, adapter) = await OpenAsync(tenantId, connectionId, ct);
        return await GuardedAsync(
            tenantId,
            row,
            async () =>
            {
                var state = await adapter.GetContainerStatusAsync(containerId, token, ct);
                return new MetaContainerStatus(state.Code, state.Subcode);
            },
            ct
        );
    }

    public async Task<string> PublishContainerAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string containerId,
        CancellationToken ct
    )
    {
        RequireClearance(clearance);
        var (row, token, adapter) = await OpenAsync(tenantId, connectionId, ct);
        try
        {
            var mediaId = await GuardedAsync(
                tenantId,
                row,
                async () =>
                {
                    var instagramUserId = await adapter.ResolveAccountAsync(
                        row.AccountId,
                        token,
                        ct
                    );
                    return await adapter.PublishContainerAsync(
                        instagramUserId,
                        token,
                        containerId,
                        ct
                    );
                },
                ct
            );
            await RecordCallAsync(tenantId, connectionId, SocialCallOutcomes.Ok, null, mediaId, ct);
            return mediaId;
        }
        catch (MetaPublishException failure)
        {
            await RecordCallAsync(
                tenantId,
                connectionId,
                SocialCallOutcomes.Failed,
                failure.Failure.ToString().ToUpperInvariant(),
                null,
                ct
            );
            throw;
        }
    }

    public async Task<MetaPublishedMedia> ReadMediaAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string mediaId,
        CancellationToken ct
    )
    {
        RequireClearance(clearance);
        var (row, token, adapter) = await OpenAsync(tenantId, connectionId, ct);
        return await GuardedAsync(
            tenantId,
            row,
            async () =>
            {
                var detail = await adapter.ReadMediaAsync(mediaId, token, ct);
                return new MetaPublishedMedia(
                    detail.Id,
                    detail.Permalink,
                    detail.Timestamp,
                    detail.ConfigIssue
                );
            },
            ct
        );
    }

    private static void RequireClearance(ExecutorClearance clearance)
    {
        if (
            clearance is null
            || clearance.DecisionRef == Guid.Empty
            || !ExecutorOperations.IsAdmitted(clearance.Operation)
        )
            throw new MetaPublishException(MetaPublishFailure.NotAuthorized);
    }

    private async Task<(
        CustomerProviderConnection Row,
        string Token,
        InstagramAdapter Adapter
    )> OpenAsync(Guid tenantId, Guid connectionId, CancellationToken ct)
    {
        if (registry.Find("instagram") is not InstagramAdapter adapter)
            throw new MetaPublishException(MetaPublishFailure.NotConfigured);
        var row =
            await ledger.InTenantAsync(
                tenantId,
                db =>
                    db.Connections.AsNoTracking()
                        .SingleOrDefaultAsync(
                            connection =>
                                connection.Id == connectionId
                                && connection.TenantId == tenantId
                                && connection.Provider == ProviderConnectionService.MetaProvider,
                            ct
                        ),
                ct
            ) ?? throw new MetaPublishException(MetaPublishFailure.NotConfigured);
        if (
            row.Status
            is CustomerConnectionStatuses.Revoked
                or CustomerConnectionStatuses.NeedsRepair
        )
            throw new MetaPublishException(MetaPublishFailure.CredentialExpired);
        string? token;
        try
        {
            token = await vault.GetSecretAsync(row.SecretName, row.SecretVersion, ct);
        }
        catch (ProviderSecretStoreException)
        {
            throw new MetaPublishException(MetaPublishFailure.Unavailable);
        }
        if (string.IsNullOrEmpty(token))
        {
            await MarkNeedsRepairAsync(tenantId, row, ct);
            throw new MetaPublishException(MetaPublishFailure.CredentialExpired);
        }
        return (row, token, adapter);
    }

    // A refused token is a repair for the owner, never a retry (level 2 case 12).
    private async Task<T> GuardedAsync<T>(
        Guid tenantId,
        CustomerProviderConnection row,
        Func<Task<T>> call,
        CancellationToken ct
    )
    {
        try
        {
            return await call();
        }
        catch (MetaPublishException failure)
            when (failure.Failure == MetaPublishFailure.CredentialExpired)
        {
            await MarkNeedsRepairAsync(tenantId, row, ct);
            logger?.LogWarning(
                "meta_publish_connection_needs_repair tenant={TenantId} connection={ConnectionId}",
                tenantId,
                row.Id
            );
            throw;
        }
    }

    private Task MarkNeedsRepairAsync(
        Guid tenantId,
        CustomerProviderConnection connection,
        CancellationToken ct
    ) =>
        ledger.InTenantAsync(
            tenantId,
            async db =>
            {
                var updated = await db
                    .Connections.Where(row =>
                        row.Id == connection.Id
                        && row.TenantId == tenantId
                        && (
                            row.Status == CustomerConnectionStatuses.Connected
                            || row.Status == CustomerConnectionStatuses.Expiring
                        )
                    )
                    .ExecuteUpdateAsync(
                        set =>
                            set.SetProperty(
                                row => row.Status,
                                CustomerConnectionStatuses.NeedsRepair
                            ),
                        ct
                    );
                if (
                    updated == 1
                    && ConnectionEventPublisher.Stage(
                        db,
                        events,
                        connection,
                        ConnectionChanges.NeedsRepair,
                        ConnectionReasons.ProviderRefused,
                        clock.GetUtcNow()
                    )
                        is not null
                )
                    await db.SaveChangesAsync(ct);
                return updated;
            },
            ct
        );

    // The call ledger of the shared social service (WC199-R011) records the outcome; a failure to record never changes the result.
    private async Task RecordCallAsync(
        Guid tenantId,
        Guid connectionId,
        string outcome,
        string? failureCode,
        string? reference,
        CancellationToken ct
    )
    {
        try
        {
            await ledger.RecordAsync(
                tenantId,
                connectionId,
                "instagram",
                SocialCallOperations.Publish,
                outcome,
                failureCode,
                null,
                reference,
                ct
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning(
                "meta_publish_call_not_recorded tenant={TenantId} connection={ConnectionId}",
                tenantId,
                connectionId
            );
        }
    }
}
