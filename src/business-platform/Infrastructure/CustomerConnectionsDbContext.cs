// Implements: work-contracts/WC-149-paid-provider-consumption-and-customer-account-connection.md WC149-R007
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R017, WC213-R026
// Constitutional basis: C-023, C-059, C-063, C-083, C-084

using Microsoft.EntityFrameworkCore;

namespace Waooaw.BusinessPlatform.Infrastructure;

public static class CustomerConnectionStatuses
{
    public const string Connected = "CONNECTED";
    public const string Expiring = "EXPIRING";
    public const string NeedsRepair = "NEEDS_REPAIR";
    public const string Revoked = "REVOKED";
}

/// <summary>A customer's connected provider account. The token itself lives only in Key Vault under secret_name.</summary>
public sealed class CustomerProviderConnection
{
    public Guid Id { get; set; }
    public Guid TenantId { get; set; }
    public string Provider { get; set; } = string.Empty;
    public string Status { get; set; } = CustomerConnectionStatuses.Connected;
    public string AccountId { get; set; } = string.Empty;
    public string AccountName { get; set; } = string.Empty;
    public List<string> Scopes { get; set; } = [];
    public string SecretName { get; set; } = string.Empty;
    public string SecretVersion { get; set; } = string.Empty;
    public DateTimeOffset? ExpiresAt { get; set; }
    public DateTimeOffset ConnectedAt { get; set; }
    public DateTimeOffset? RevokedAt { get; set; }
    public Guid CreatedBy { get; set; }
    public DateTimeOffset? LastVerifiedAt { get; set; }
    public string? LastFailureCode { get; set; }
    public DateTimeOffset? LastCheckedAt { get; set; }
}

/// <summary>One post's numbers as normalized by an adapter, never the provider's raw payload. It expires and is purged.</summary>
public sealed class SocialPerformanceSnapshot
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public Guid TenantId { get; set; }
    public Guid ConnectionId { get; set; }
    public string Platform { get; set; } = string.Empty;
    public string PostId { get; set; } = string.Empty;
    public string Title { get; set; } = string.Empty;
    public string Excerpt { get; set; } = string.Empty;
    public DateTimeOffset? PublishedAt { get; set; }
    public long? Views { get; set; }
    public long? Likes { get; set; }
    public long? Comments { get; set; }
    public long? Shares { get; set; }
    public DateTimeOffset FetchedAt { get; set; }
    public DateOnly FetchedOn { get; set; }
    public DateTimeOffset ExpiresAt { get; set; }
}

public static class SocialCallOperations
{
    public const string Connect = "CONNECT";
    public const string Read = "READ";
    public const string Publish = "PUBLISH";
    public const string Renew = "RENEW";
    public const string Revoke = "REVOKE";
    public const string PublicRead = "PUBLIC_READ";
    public const string Check = "CHECK";
}

public static class SocialCallOutcomes
{
    public const string Ok = "OK";
    public const string Refused = "REFUSED";
    public const string Failed = "FAILED";
}

/// <summary>The evidence of one call made for a connection, and what the per-connection daily budget counts.</summary>
public sealed class SocialConnectionCall
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public Guid TenantId { get; set; }
    public Guid? ConnectionId { get; set; }
    public string Platform { get; set; } = string.Empty;
    public string Operation { get; set; } = string.Empty;
    public string Outcome { get; set; } = string.Empty;
    public string? FailureCode { get; set; }
    public string? IdempotencyKey { get; set; }
    public string? Reference { get; set; }
    public DateTimeOffset CalledAt { get; set; }
}

/// <summary>A single-use OAuth state, stored only as its SHA-256 digest and bound to one tenant and actor.</summary>
public sealed class ProviderConnectionState
{
    public string StateHash { get; set; } = string.Empty;
    public Guid TenantId { get; set; }
    public Guid ActorId { get; set; }
    public string Provider { get; set; } = string.Empty;
    public DateTimeOffset CreatedAt { get; set; }
    public DateTimeOffset ExpiresAt { get; set; }
    public DateTimeOffset? ConsumedAt { get; set; }

    /// <summary>The scope set the owner agreed to ask for: Base (the Page scopes) or Instagram (Base plus the Instagram scopes).</summary>
    public string ScopeSet { get; set; } = MetaScopeSets.Base;
}

public static class MetaScopeSets
{
    public const string Base = "BASE";
    public const string Instagram = "INSTAGRAM";
}

/// <summary>One `connection.changed` row in the outbox. It holds ids, a closed change and reason, and scope names, never a secret.</summary>
public sealed class ConnectionEventRow
{
    public Guid EventId { get; set; } = Guid.NewGuid();
    public Guid TenantId { get; set; }
    public Guid? RelationshipId { get; set; }
    public Guid ConnectionId { get; set; }
    public string Connector { get; set; } = string.Empty;
    public string Change { get; set; } = string.Empty;
    public string ReasonCode { get; set; } = string.Empty;
    public List<string> ScopesNow { get; set; } = [];
    public DateTimeOffset OccurredAt { get; set; }
    public DateTimeOffset? DeliveredAt { get; set; }
    public int DeliveryAttempts { get; set; }
}

public sealed class CustomerConnectionsDbContext : DbContext
{
    public CustomerConnectionsDbContext(DbContextOptions<CustomerConnectionsDbContext> options)
        : base(options) { }

    public DbSet<CustomerProviderConnection> Connections => Set<CustomerProviderConnection>();
    public DbSet<ProviderConnectionState> States => Set<ProviderConnectionState>();
    public DbSet<SocialPerformanceSnapshot> Snapshots => Set<SocialPerformanceSnapshot>();
    public DbSet<SocialConnectionCall> Calls => Set<SocialConnectionCall>();
    public DbSet<ConnectionEventRow> ConnectionEvents => Set<ConnectionEventRow>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<CustomerProviderConnection>(e =>
        {
            e.ToTable("customer_provider_connections", "business");
            e.HasKey(c => c.Id);
            e.Property(c => c.Id).HasColumnName("id").ValueGeneratedNever();
            e.Property(c => c.TenantId).HasColumnName("tenant_id");
            e.Property(c => c.Provider).HasColumnName("provider");
            e.Property(c => c.Status).HasColumnName("status");
            e.Property(c => c.AccountId).HasColumnName("account_id");
            e.Property(c => c.AccountName).HasColumnName("account_name");
            e.Property(c => c.Scopes).HasColumnName("scopes").HasColumnType("text[]");
            e.Property(c => c.SecretName).HasColumnName("secret_name");
            e.Property(c => c.SecretVersion).HasColumnName("secret_version");
            e.Property(c => c.ExpiresAt).HasColumnName("expires_at");
            e.Property(c => c.ConnectedAt).HasColumnName("connected_at");
            e.Property(c => c.RevokedAt).HasColumnName("revoked_at");
            e.Property(c => c.CreatedBy).HasColumnName("created_by");
            e.Property(c => c.LastVerifiedAt).HasColumnName("last_verified_at");
            e.Property(c => c.LastFailureCode).HasColumnName("last_failure_code");
            e.Property(c => c.LastCheckedAt).HasColumnName("last_checked_at");
        });

        modelBuilder.Entity<ProviderConnectionState>(e =>
        {
            e.ToTable("provider_connection_states", "business");
            e.HasKey(s => s.StateHash);
            e.Property(s => s.StateHash).HasColumnName("state_hash");
            e.Property(s => s.TenantId).HasColumnName("tenant_id");
            e.Property(s => s.ActorId).HasColumnName("actor_id");
            e.Property(s => s.Provider).HasColumnName("provider");
            e.Property(s => s.CreatedAt).HasColumnName("created_at");
            e.Property(s => s.ExpiresAt).HasColumnName("expires_at");
            e.Property(s => s.ConsumedAt).HasColumnName("consumed_at");
            e.Property(s => s.ScopeSet).HasColumnName("scope_set");
        });

        modelBuilder.Entity<ConnectionEventRow>(e =>
        {
            e.ToTable("connection_events_outbox", "business");
            e.HasKey(x => x.EventId);
            e.Property(x => x.EventId).HasColumnName("event_id").ValueGeneratedNever();
            e.Property(x => x.TenantId).HasColumnName("tenant_id");
            e.Property(x => x.RelationshipId).HasColumnName("relationship_id");
            e.Property(x => x.ConnectionId).HasColumnName("connection_id");
            e.Property(x => x.Connector).HasColumnName("connector");
            e.Property(x => x.Change).HasColumnName("change");
            e.Property(x => x.ReasonCode).HasColumnName("reason_code");
            e.Property(x => x.ScopesNow).HasColumnName("scopes_now").HasColumnType("text[]");
            e.Property(x => x.OccurredAt).HasColumnName("occurred_at");
            e.Property(x => x.DeliveredAt).HasColumnName("delivered_at");
            e.Property(x => x.DeliveryAttempts).HasColumnName("delivery_attempts");
        });

        modelBuilder.Entity<SocialPerformanceSnapshot>(e =>
        {
            e.ToTable("social_performance_snapshots", "business");
            e.HasKey(x => x.Id);
            e.Property(x => x.Id).HasColumnName("id").ValueGeneratedNever();
            e.Property(x => x.TenantId).HasColumnName("tenant_id");
            e.Property(x => x.ConnectionId).HasColumnName("connection_id");
            e.Property(x => x.Platform).HasColumnName("platform");
            e.Property(x => x.PostId).HasColumnName("post_id");
            e.Property(x => x.Title).HasColumnName("title");
            e.Property(x => x.Excerpt).HasColumnName("excerpt");
            e.Property(x => x.PublishedAt).HasColumnName("published_at");
            e.Property(x => x.Views).HasColumnName("views");
            e.Property(x => x.Likes).HasColumnName("likes");
            e.Property(x => x.Comments).HasColumnName("comments");
            e.Property(x => x.Shares).HasColumnName("shares");
            e.Property(x => x.FetchedAt).HasColumnName("fetched_at");
            e.Property(x => x.FetchedOn).HasColumnName("fetched_on");
            e.Property(x => x.ExpiresAt).HasColumnName("expires_at");
        });

        modelBuilder.Entity<SocialConnectionCall>(e =>
        {
            e.ToTable("social_connection_calls", "business");
            e.HasKey(x => x.Id);
            e.Property(x => x.Id).HasColumnName("id").ValueGeneratedNever();
            e.Property(x => x.TenantId).HasColumnName("tenant_id");
            e.Property(x => x.ConnectionId).HasColumnName("connection_id");
            e.Property(x => x.Platform).HasColumnName("platform");
            e.Property(x => x.Operation).HasColumnName("operation");
            e.Property(x => x.Outcome).HasColumnName("outcome");
            e.Property(x => x.FailureCode).HasColumnName("failure_code");
            e.Property(x => x.IdempotencyKey).HasColumnName("idempotency_key");
            e.Property(x => x.Reference).HasColumnName("reference");
            e.Property(x => x.CalledAt).HasColumnName("called_at");
        });
    }
}
