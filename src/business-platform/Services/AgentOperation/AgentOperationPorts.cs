// Implements: work-contracts/WC-174-agent-operation-modes-calendar-and-dma-journey.md WC174-R010, R018, R022, R023, R034
// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R015
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R014, WC213-R016
// Constitutional basis: C-001, C-023, C-059, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>What Agent Operation needs to know of the relationship; the agent's identity stays inside the declaration.</summary>
public sealed record OperationRelationship(
    string ProfessionalType,
    bool Stopped,
    ExperienceDeclaration? Declaration,
    bool Paused = false
);

public interface IOperationRelationshipSource
{
    Task<OperationRelationship?> GetAsync(OperationCaller caller, CancellationToken ct);
}

public sealed class WorkbenchOperationRelationshipSource(
    EmploymentRelationshipService relationships,
    WorkbenchProjectionService projection
) : IOperationRelationshipSource
{
    public async Task<OperationRelationship?> GetAsync(OperationCaller caller, CancellationToken ct)
    {
        var relationship = await relationships.GetAsync(caller.TenantId, caller.RelationshipId, ct);
        if (relationship is null)
            return null;
        var declaration = caller.Workbench is null
            ? null
            : await projection.GetDeclarationAsync(caller.Workbench, ct);
        return new OperationRelationship(
            relationship.ProfessionalType,
            relationship.State
                is EmploymentRelationshipState.StoppedEmergency
                    or EmploymentRelationshipState.Terminated,
            declaration,
            relationship.State == EmploymentRelationshipState.Paused
        );
    }
}

/// <summary>What the owner (the billing engine, through the workbench reader) says is left of each counted component.</summary>
public interface IOperationPackageLimits
{
    /// <summary>Remaining quantity per component id, or null when the owner cannot be read (never guessed).</summary>
    Task<IReadOnlyDictionary<string, int>?> RemainingAsync(
        OperationCaller caller,
        CancellationToken ct
    );
}

public sealed class WorkbenchOperationPackageLimits(IWorkbenchCommercialReader reader)
    : IOperationPackageLimits
{
    public async Task<IReadOnlyDictionary<string, int>?> RemainingAsync(
        OperationCaller caller,
        CancellationToken ct
    )
    {
        if (caller.Workbench is null)
            return null;
        var wallet = await reader.GetWalletAsync(caller.Workbench, ct);
        return wallet.Available
            ? wallet.Components.ToDictionary(
                component => component.ComponentId,
                component => component.Remaining,
                StringComparer.Ordinal
            )
            : null;
    }
}

/// <summary>Alerts go through the WC-171 policy; this port only names the situation.</summary>
public interface IOperationAlertSink
{
    Task RaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        string signal,
        string severity,
        string period,
        string meaning,
        CancellationToken ct,
        string destinationSurface = "ALERTS",
        string? destinationSubjectId = null
    );
}

/// <summary>
/// Raises operation alerts through the policy. WhatsApp consent, a received STOP and the 24-hour service window are read
/// from the customer's WhatsApp contact (WC196-R005); the policy still decides quiet hours, allowance and the gate.
/// </summary>
public sealed class PolicyOperationAlertSink(
    AlertPolicyService policy,
    IDbContextFactory<EmploymentRelationshipDbContext>? dbFactory = null,
    TimeProvider? clock = null
) : IOperationAlertSink
{
    private static readonly TimeSpan ServiceWindow = TimeSpan.FromHours(24);

    public async Task RaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        string signal,
        string severity,
        string period,
        string meaning,
        CancellationToken ct,
        string destinationSurface = "ALERTS",
        string? destinationSubjectId = null
    )
    {
        var (consent, stopped, outside) = await ContactAsync(tenantId, ct);
        await policy.RaiseAsync(
            new AlertEvent(
                AlertSources.AgentDeclared,
                tenantId,
                relationshipId,
                signal,
                severity,
                period,
                meaning,
                Category: "OPERATION",
                DestinationSurface: destinationSurface,
                DestinationSubjectId: destinationSubjectId,
                OutsideServiceWindow: outside
            ),
            whatsAppConsent: consent,
            stopReceived: stopped,
            ct
        );
    }

    private async Task<(bool Consent, bool Stopped, bool OutsideWindow)> ContactAsync(
        Guid tenantId,
        CancellationToken ct
    )
    {
        if (dbFactory is null)
            return (false, false, false);
        try
        {
            await using var db = await dbFactory.CreateDbContextAsync(ct);
            var contacts = await db
                .WhatsAppJourneyContacts.AsNoTracking()
                .Where(contact => contact.TenantId == tenantId)
                .ToListAsync(ct);
            var active = contacts
                .Where(contact => contact.OptedOutAt is null)
                .OrderByDescending(contact => contact.LastInboundAt)
                .FirstOrDefault();
            if (active is null)
                return (false, contacts.Count > 0, false);
            var now = (clock ?? TimeProvider.System).GetUtcNow();
            return (true, false, now - active.LastInboundAt > ServiceWindow);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return (false, false, false);
        }
    }
}

/// <summary>Posts one plain message into the shared conversation, once for a key. A failure never blocks the caller (WC196-R006).</summary>
public interface IOperationConversationNotice
{
    Task PostOnceAsync(
        Guid tenantId,
        Guid relationshipId,
        string text,
        string onceKey,
        CancellationToken ct
    );
}

public sealed class ConversationOperationNotice(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
    ConversationOutboundContributionService contributions,
    TimeProvider clock,
    ILogger<ConversationOperationNotice> logger
) : IOperationConversationNotice
{
    public async Task PostOnceAsync(
        Guid tenantId,
        Guid relationshipId,
        string text,
        string onceKey,
        CancellationToken ct
    )
    {
        var key = AgentOperationService.Derive(relationshipId, "conversation-notice", onceKey);
        await PostAsync(
            tenantId,
            relationshipId,
            text,
            "INFORM",
            key,
            $"operation-notice:{key:D}",
            ct
        );
    }

    /// <summary>
    /// Writes one platform-authored (SYSTEM) text into the relationship's own conversation through the canonical outbound contribution, once for the key. The
    /// participant is the relationship's own active one, so the relationship's authority is the one the conversation already enforces. A failure never blocks
    /// the caller. True when the call reached the conversation (a replay of the same key counts: it is the same message).
    /// </summary>
    public async Task<bool> PostAsync(
        Guid tenantId,
        Guid relationshipId,
        string text,
        string dialogueAct,
        Guid key,
        string payloadReference,
        CancellationToken ct
    )
    {
        try
        {
            await using var db = await dbFactory.CreateDbContextAsync(ct);
            var participant = await db
                .RelationshipParticipants.AsNoTracking()
                .Where(value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.Status == "ACTIVE"
                )
                .OrderBy(value => value.Role == RelationshipParticipantRole.Employer ? 0 : 1)
                .Select(value => (Guid?)value.ParticipantId)
                .FirstOrDefaultAsync(ct);
            if (participant is null)
                return false;
            await contributions.CommitAsync(
                tenantId,
                participant.Value,
                relationshipId,
                new OutboundConversationContributionV1(
                    "SYSTEM",
                    "TEXT",
                    dialogueAct,
                    text,
                    "INDUCTION",
                    null,
                    "WEB",
                    key,
                    payloadReference,
                    Convert.ToHexStringLower(
                        System.Security.Cryptography.SHA256.HashData(
                            System.Text.Encoding.UTF8.GetBytes(text)
                        )
                    ),
                    false,
                    null
                ),
                clock.GetUtcNow(),
                ct
            );
            return true;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger.LogWarning(
                "operation_notice_not_posted relationship={RelationshipHash} reason={Reason}",
                OperationMetrics.RefOf(relationshipId),
                exception.GetType().Name
            );
            return false;
        }
    }
}

/// <summary>
/// What a caller may know about a connected account: scopes, derived health and times (WC213-R014). Never a key, token, vault
/// path or secret-like value; every member is an id, a name, a closed status, a scope name or a time.
/// </summary>
public sealed record ConnectionFacts(
    Guid ConnectionId,
    string Connector,
    string Status,
    string AccountId,
    string AccountName,
    IReadOnlyList<string>? Scopes = null,
    string Health = ConnectionHealth.Ok,
    DateTimeOffset? LastVerifiedAt = null,
    DateTimeOffset? ExpiresAt = null
);

public sealed record ConnectedPost(string ProviderPostId, DateTimeOffset PublishedAt);

public sealed class ConnectionNeedsRepairException() : Exception("The connection needs repair.");

/// <summary>
/// The only way any agent or platform part obtains a customer's connected account (WC174-R034, FD7). It returns facts
/// and results, never a key. What sits behind it (today the WC-149 custody) can change without touching a caller.
/// </summary>
public interface ICustomerConnectionInterface
{
    Task<IReadOnlyList<ConnectionFacts>> ListAsync(Guid tenantId, CancellationToken ct);

    Task<ConnectedPost> PublishAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        string message,
        string approvalNote,
        CancellationToken ct
    );
}

/// <summary>The as-built custody (WC-149) behind the interface: a Meta Page connection held in the platform's key custody.</summary>
public sealed class ProviderCustodyConnectionInterface(
    IProviderConnectionService custody,
    ISocialConnectionService social,
    TimeProvider? clock = null
) : ICustomerConnectionInterface
{
    public const string InstagramPublishScope = "instagram_content_publish";

    private ConnectionFacts Fact(ProviderConnectionSummary connection, string connector) =>
        new(
            connection.Id,
            connector,
            connection.Status,
            connection.AccountId,
            connection.AccountName,
            [.. connection.Scopes],
            ConnectionHealthDeriver.Derive(
                connection.Status,
                connection.ConnectedAt,
                connection.LastVerifiedAt,
                connection.ExpiresAt,
                connection.LastFailureCode,
                (clock ?? TimeProvider.System).GetUtcNow()
            ),
            connection.LastVerifiedAt,
            connection.ExpiresAt
        );

    public async Task<IReadOnlyList<ConnectionFacts>> ListAsync(Guid tenantId, CancellationToken ct)
    {
        var connections = await custody.ListAsync(tenantId, ct);
        var facts = new List<ConnectionFacts>();
        foreach (
            var connection in connections.Where(connection =>
                connection.Provider == "linkedin"
                && connection.Status != CustomerConnectionStatuses.Revoked
            )
        )
            facts.Add(Fact(connection, "LINKEDIN"));
        foreach (
            var connection in connections.Where(connection =>
                connection.Provider == ProviderConnectionService.MetaProvider
                && connection.Status != CustomerConnectionStatuses.Revoked
            )
        )
        {
            facts.Add(Fact(connection, "META_FACEBOOK"));
            if (connection.Scopes.Contains(InstagramPublishScope, StringComparer.Ordinal))
                facts.Add(Fact(connection, "META_INSTAGRAM"));
        }
        return facts;
    }

    public async Task<ConnectedPost> PublishAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        string message,
        string approvalNote,
        CancellationToken ct
    )
    {
        try
        {
            // Meta keeps its WC-149 path; every other platform posts through its adapter, with an idempotency key and evidence.
            var other = (await custody.ListAsync(tenantId, ct) ?? []).Any(connection =>
                connection.Id == connectionId
                && connection.Provider != ProviderConnectionService.MetaProvider
            );
            var result = other
                ? await social.PublishAsync(tenantId, actorId, connectionId, message, ct)
                : await custody.PublishAsync(
                    tenantId,
                    actorId,
                    connectionId,
                    new ProviderConnectionPublishRequest(message, true, approvalNote),
                    ct
                );
            return new ConnectedPost(result.ProviderPostId, result.PublishedAt);
        }
        catch (ProviderConnectionException failure)
            when (failure.Code is "CONNECTION_NEEDS_REPAIR" or "CONNECTION_REVOKED")
        {
            throw new ConnectionNeedsRepairException();
        }
    }
}
