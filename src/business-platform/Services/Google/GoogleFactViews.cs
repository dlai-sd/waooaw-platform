// Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §4 H7, §5.1 (WC217-R028, WC217-R029)
// Constitutional basis: C-023, C-059, C-063

using Waooaw.BusinessPlatform.Services.Connections;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>One Google location as the facts route returns it: an opaque reference and its version.</summary>
public sealed record GoogleLocationView(string Ref, int Version);

/// <summary>Maps the Google facts onto the one facts entry the route returns for a connection. Ids, names, closed values and times only.</summary>
public static class GoogleFactViews
{
    public static ConnectionFactView From(GoogleConnectionFacts facts) =>
        new(
            facts.ConnectionId,
            facts.Connector,
            facts.AccountId,
            facts.AccountName,
            facts.Status,
            facts.Health,
            facts.ScopeGroups,
            facts.ExpiresAt,
            facts.LastVerifiedAt,
            facts.ScopeGroups,
            facts.ReviewStatus,
            facts.ApiAccess,
            [.. facts.Locations.Select(l => new GoogleLocationView(l.Ref, l.Version))]
        );
}
