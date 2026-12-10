// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §1a U1, GH-R020
// Constitutional basis: C-023, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Connections;

/// <summary>
/// Removes a customer's provider secrets and connection rows when a hire ends (WC213-R011). It is called by the relationship
/// service after a termination; the caller decides whether the customer still has another live hire.
/// </summary>
public interface IProviderConnectionPurge
{
    /// <summary>Deletes every secret and connection row of the tenant and returns how many connection rows were removed.</summary>
    Task<int> PurgeTenantConnectionsAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}
