// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H1, §6 (GH-R003)
// Constitutional basis: C-023, C-059, C-063

using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Connections;

/// <summary>The closed health set of a connection. It is derived from the stored record, never stored separately.</summary>
public static class ConnectionHealth
{
    public const string Ok = "OK";
    public const string Degraded = "DEGRADED";
    public const string NeedsRepair = "NEEDS_REPAIR";
    public const string Revoked = "REVOKED";

    public static readonly IReadOnlyList<string> All = [Ok, Degraded, NeedsRepair, Revoked];
}

/// <summary>Derives `health` exactly as pack H section 6 states, from the record's status and times.</summary>
public static class ConnectionHealthDeriver
{
    /// <summary>The health job runs about daily; verification is overdue after two intervals.</summary>
    public static readonly TimeSpan VerificationInterval = TimeSpan.FromHours(24);

    public static string Derive(
        string status,
        DateTimeOffset connectedAt,
        DateTimeOffset? lastVerifiedAt,
        DateTimeOffset? expiresAt,
        string? lastFailureCode,
        DateTimeOffset now
    )
    {
        if (status == CustomerConnectionStatuses.Revoked)
            return ConnectionHealth.Revoked;
        if (status == CustomerConnectionStatuses.NeedsRepair)
            return ConnectionHealth.NeedsRepair;
        if (
            status
            is not (CustomerConnectionStatuses.Connected or CustomerConnectionStatuses.Expiring)
        )
            return ConnectionHealth.NeedsRepair;
        if (expiresAt is { } expiry && expiry <= now)
            return ConnectionHealth.NeedsRepair;
        if (!string.IsNullOrEmpty(lastFailureCode))
            return ConnectionHealth.Degraded;
        var verified = lastVerifiedAt ?? connectedAt;
        return now - verified > VerificationInterval * 2
            ? ConnectionHealth.Degraded
            : ConnectionHealth.Ok;
    }
}
