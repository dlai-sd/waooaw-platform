// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H2, §5.1, §8, §9, §10 (GH-R001, GH-R010)
// Constitutional basis: C-023, C-059, C-063

using System.Security.Cryptography;
using Microsoft.AspNetCore.Http;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Services.Connections;

/// <summary>One connection as the facts route returns it: ids, names, closed status and health, scope names and times. No secret.</summary>
public sealed record ConnectionFactView(
    Guid ConnectionId,
    string Connector,
    string AccountId,
    string AccountName,
    string Status,
    string Health,
    IReadOnlyList<string> Scopes,
    DateTimeOffset? ExpiresAt,
    DateTimeOffset? LastVerifiedAt
);

public sealed record RelationshipConnectionsResponse(
    string SchemaVersion,
    Guid RelationshipId,
    IReadOnlyList<ConnectionFactView> Connections
);

/// <summary>Whether a relationship belongs to a tenant. Another tenant's relationship answers the same as an unknown one.</summary>
public interface IRelationshipTenantCheck
{
    Task<bool> ExistsAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

/// <summary>The signed workload call that guards the facts route: only Professional Runtime may read it (ADR-046).</summary>
public interface IRelationshipConnectionsGate
{
    /// <summary>Returns the signed context or throws <see cref="InferenceWorkloadRejectedException"/> for any other caller.</summary>
    Task<PlatformWorkloadContext> RequireAsync(
        HttpContext http,
        string route,
        CancellationToken ct
    );
}

public sealed class WorkloadRelationshipConnectionsGate(InferenceWorkloadValidator validator)
    : IRelationshipConnectionsGate
{
    public const string Purpose = "CONNECTION_FACTS";
    public const string Operation = "readRelationshipConnections";
    public const string ActorSource = "PR_RUNTIME";

    // The call carries no body, so the signed request digest is the digest of the empty body.
    private static readonly string EmptyBodyDigest = Convert.ToHexStringLower(
        SHA256.HashData(Array.Empty<byte>())
    );

    public Task<PlatformWorkloadContext> RequireAsync(
        HttpContext http,
        string route,
        CancellationToken ct
    ) =>
        validator.RequirePlatformAsync(
            http,
            "professional-runtime",
            "business-platform",
            Purpose,
            route,
            Operation,
            EmptyBodyDigest,
            ct,
            ActorSource
        );
}

/// <summary>Builds the facts response for one relationship from the one connection interface (never a key).</summary>
public sealed class RelationshipConnectionsService(
    IRelationshipTenantCheck relationships,
    ICustomerConnectionInterface connections
)
{
    public const string SchemaVersion = "1.0.0";

    /// <summary>Null when the relationship is unknown or belongs to another tenant.</summary>
    public async Task<RelationshipConnectionsResponse?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        if (!await relationships.ExistsAsync(tenantId, relationshipId, ct))
            return null;
        var facts = await connections.ListAsync(tenantId, ct);
        return new RelationshipConnectionsResponse(
            SchemaVersion,
            relationshipId,
            [.. facts.Select(View)]
        );
    }

    public static ConnectionFactView View(ConnectionFacts fact) =>
        new(
            fact.ConnectionId,
            fact.Connector,
            fact.AccountId,
            fact.AccountName,
            fact.Status,
            fact.Health,
            fact.Scopes ?? [],
            fact.ExpiresAt,
            fact.LastVerifiedAt
        );
}

public sealed class EmploymentRelationshipTenantCheck(EmploymentRelationshipService relationships)
    : IRelationshipTenantCheck
{
    public async Task<bool> ExistsAsync(Guid tenantId, Guid relationshipId, CancellationToken ct) =>
        await relationships.GetAsync(tenantId, relationshipId, ct) is not null;
}
