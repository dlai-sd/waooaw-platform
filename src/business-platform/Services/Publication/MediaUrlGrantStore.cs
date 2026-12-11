// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §5 (delivery URLs; WC-219 package W1: durable store)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Collections.Concurrent;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>One issued delivery URL as it is stored: the hash that locates it, never the URL itself, and the approved asset it names.</summary>
public sealed record MediaUrlGrant(
    string LocatorHash,
    Guid TenantId,
    Guid RelationshipId,
    string IdempotencyKey,
    string AssetRef,
    string Digest,
    DateTimeOffset ExpiresAt,
    bool Revoked = false
);

/// <summary>Where the issued delivery URLs live, so any instance can serve a URL another one issued and a restart loses none.</summary>
public interface IMediaUrlGrantStore
{
    Task AddAsync(MediaUrlGrant grant, CancellationToken ct);

    Task<MediaUrlGrant?> FindAsync(string locatorHash, CancellationToken ct);

    /// <summary>Revokes every live URL of one intent; the asset digests of the URLs revoked.</summary>
    Task<IReadOnlyList<string>> RevokeAsync(
        Guid tenantId,
        string idempotencyKey,
        DateTimeOffset at,
        CancellationToken ct
    );

    /// <summary>Removes the URLs that expired more than <see cref="MediaUrlRetention.AfterExpiry"/> ago.</summary>
    Task PurgeAsync(DateTimeOffset asOf, CancellationToken ct);
}

public static class MediaUrlRetention
{
    public static readonly TimeSpan AfterExpiry = TimeSpan.FromDays(7);
}

/// <summary>For tests and for a host without PostgreSQL. It has the memory of one instance only, which is what the durable store replaces.</summary>
public sealed class InMemoryMediaUrlGrantStore : IMediaUrlGrantStore
{
    private readonly ConcurrentDictionary<string, MediaUrlGrant> _rows = new(
        StringComparer.Ordinal
    );

    public Task AddAsync(MediaUrlGrant grant, CancellationToken ct)
    {
        _rows[grant.LocatorHash] = grant;
        return Task.CompletedTask;
    }

    public Task<MediaUrlGrant?> FindAsync(string locatorHash, CancellationToken ct) =>
        Task.FromResult(_rows.GetValueOrDefault(locatorHash));

    public Task<IReadOnlyList<string>> RevokeAsync(
        Guid tenantId,
        string idempotencyKey,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        var revoked = new List<string>();
        foreach (var pair in _rows)
            if (
                pair.Value.TenantId == tenantId
                && !pair.Value.Revoked
                && string.Equals(
                    pair.Value.IdempotencyKey,
                    idempotencyKey,
                    StringComparison.Ordinal
                )
            )
            {
                _rows[pair.Key] = pair.Value with { Revoked = true };
                revoked.Add(pair.Value.Digest);
            }
        return Task.FromResult<IReadOnlyList<string>>(revoked);
    }

    public Task PurgeAsync(DateTimeOffset asOf, CancellationToken ct)
    {
        foreach (var pair in _rows)
            if (pair.Value.ExpiresAt < asOf - MediaUrlRetention.AfterExpiry)
                _rows.TryRemove(pair.Key, out _);
        return Task.CompletedTask;
    }
}

/// <summary>
/// <c>business.media_delivery_urls</c> through the application role. A URL is written inside the issuing tenant's and relationship's scope;
/// the public route finds one by token hash, and an intent revokes its URLs, through functions that return or change only that. The row
/// holds the hash of the token, the asset reference and digest, and the expiry.
/// </summary>
public sealed class PostgresMediaUrlGrantStore(string connectionString) : IMediaUrlGrantStore
{
    public async Task AddAsync(MediaUrlGrant grant, CancellationToken ct)
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            grant.TenantId,
            grant.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.media_delivery_urls (locator_hash, tenant_id, relationship_id, idempotency_key, asset_ref, asset_digest, expires_at) "
                    + "VALUES (@hash,@t,@r,@key,@ref,@digest,@expires)",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("hash", grant.LocatorHash);
            insert.Parameters.AddWithValue("t", grant.TenantId);
            insert.Parameters.AddWithValue("r", grant.RelationshipId);
            insert.Parameters.AddWithValue("key", grant.IdempotencyKey);
            insert.Parameters.AddWithValue("ref", grant.AssetRef);
            insert.Parameters.AddWithValue("digest", grant.Digest);
            insert.Parameters.AddWithValue("expires", grant.ExpiresAt.ToUniversalTime());
            await insert.ExecuteNonQueryAsync(ct);
            await transaction.CommitAsync(ct);
        }
    }

    public async Task<MediaUrlGrant?> FindAsync(string locatorHash, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var select = new NpgsqlCommand(
            "SELECT tenant_id, relationship_id, idempotency_key, asset_ref, asset_digest, expires_at, revoked FROM business.wc219_media_url_resolve(@hash)",
            connection
        );
        select.Parameters.AddWithValue("hash", locatorHash);
        await using var reader = await select.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct)
            ? new MediaUrlGrant(
                locatorHash,
                reader.GetGuid(0),
                reader.GetGuid(1),
                reader.GetString(2),
                reader.GetString(3),
                reader.GetString(4).Trim(),
                reader.GetFieldValue<DateTimeOffset>(5),
                reader.GetBoolean(6)
            )
            : null;
    }

    public async Task<IReadOnlyList<string>> RevokeAsync(
        Guid tenantId,
        string idempotencyKey,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var call = new NpgsqlCommand(
            "SELECT asset_digest FROM business.wc219_media_url_revoke(@t, @key, @at)",
            connection
        );
        call.Parameters.AddWithValue("t", tenantId);
        call.Parameters.AddWithValue("key", idempotencyKey);
        call.Parameters.AddWithValue("at", at.ToUniversalTime());
        var revoked = new List<string>();
        await using var reader = await call.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            revoked.Add(reader.GetString(0).Trim());
        return revoked;
    }

    public async Task PurgeAsync(DateTimeOffset asOf, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var call = new NpgsqlCommand(
            "SELECT business.wc219_media_url_purge(@asof)",
            connection
        );
        call.Parameters.AddWithValue("asof", asOf.ToUniversalTime());
        await call.ExecuteNonQueryAsync(ct);
    }
}
