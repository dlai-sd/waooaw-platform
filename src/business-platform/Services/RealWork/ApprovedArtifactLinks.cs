// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §2a (Owner approves, act 1), §9 GF-R015, GF-R024 (WC215-R024, WC215-R032)
// Constitutional basis: C-001, C-023, C-059, C-063

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>One approved version of one owner item and the artifact the owner approved for it, with the evidence that proves it.</summary>
public sealed record ApprovedArtifactLinkRow(
    Guid TenantId,
    Guid RelationshipId,
    Guid ItemId,
    int ApprovedVersionNo,
    Guid ArtifactId,
    string ArtifactDigest,
    string ArtifactType,
    Guid ApprovalEvidenceId,
    Guid ApprovedBy,
    DateTimeOffset LinkedAt
);

/// <summary>The append-only store of <c>(tenant, relationship, itemId, approvedVersionNo) → (artifactId, digest)</c>.</summary>
public interface IApprovedArtifactLinkStore
{
    /// <summary>Idempotent: the same link again returns the stored one; a different artifact or digest for the same key is a conflict.</summary>
    Task<ApprovedArtifactLinkRow> RecordAsync(ApprovedArtifactLinkRow row, CancellationToken ct);

    Task<ApprovedArtifactLinkRow?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    );
}

public sealed class InMemoryApprovedArtifactLinkStore : IApprovedArtifactLinkStore
{
    private readonly object _gate = new();
    private readonly List<ApprovedArtifactLinkRow> _rows = [];

    public Task<ApprovedArtifactLinkRow> RecordAsync(
        ApprovedArtifactLinkRow row,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            var existing = _rows.FirstOrDefault(item => SameKey(item, row));
            if (existing is null)
            {
                _rows.Add(row);
                return Task.FromResult(row);
            }
            return
                existing.ArtifactId == row.ArtifactId
                && existing.ArtifactDigest == row.ArtifactDigest
                ? Task.FromResult(existing)
                : throw new RealWorkConflictException("REAL_WORK_APPROVED_LINK_CONFLICT");
        }
    }

    public Task<ApprovedArtifactLinkRow?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _rows.FirstOrDefault(item =>
                    item.TenantId == tenantId
                    && item.RelationshipId == relationshipId
                    && item.ItemId == itemId
                    && item.ApprovedVersionNo == approvedVersionNo
                )
            );
    }

    private static bool SameKey(ApprovedArtifactLinkRow left, ApprovedArtifactLinkRow right) =>
        left.TenantId == right.TenantId
        && left.RelationshipId == right.RelationshipId
        && left.ItemId == right.ItemId
        && left.ApprovedVersionNo == right.ApprovedVersionNo;
}

public sealed class PostgresApprovedArtifactLinkStore(string connectionString)
    : IApprovedArtifactLinkStore
{
    private const string Columns =
        "item_id, approved_version_no, artifact_id, artifact_digest, artifact_type, approval_evidence_id, approved_by, linked_at";

    public async Task<ApprovedArtifactLinkRow> RecordAsync(
        ApprovedArtifactLinkRow row,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            row.TenantId,
            row.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using (
                var insert = new NpgsqlCommand(
                    "INSERT INTO business.approved_artifact_links (tenant_id, relationship_id, item_id, approved_version_no, artifact_id, artifact_digest, artifact_type, approval_evidence_id, approved_by, linked_at) "
                        + "VALUES (@t,@r,@i,@v,@a,@d,@y,@e,@b,@l) ON CONFLICT DO NOTHING",
                    connection,
                    transaction
                )
            )
            {
                insert.Parameters.AddWithValue("t", row.TenantId);
                insert.Parameters.AddWithValue("r", row.RelationshipId);
                insert.Parameters.AddWithValue("i", row.ItemId);
                insert.Parameters.AddWithValue("v", row.ApprovedVersionNo);
                insert.Parameters.AddWithValue("a", row.ArtifactId);
                insert.Parameters.AddWithValue("d", row.ArtifactDigest);
                insert.Parameters.AddWithValue("y", row.ArtifactType);
                insert.Parameters.AddWithValue("e", row.ApprovalEvidenceId);
                insert.Parameters.AddWithValue("b", row.ApprovedBy);
                insert.Parameters.AddWithValue("l", row.LinkedAt.ToUniversalTime());
                await insert.ExecuteNonQueryAsync(ct);
            }
            var stored =
                await ReadAsync(
                    connection,
                    transaction,
                    row.TenantId,
                    row.RelationshipId,
                    row.ItemId,
                    row.ApprovedVersionNo,
                    ct
                ) ?? throw new RealWorkConflictException("REAL_WORK_APPROVED_LINK_CONFLICT");
            await transaction.CommitAsync(ct);
            return
                stored.ArtifactId == row.ArtifactId && stored.ArtifactDigest == row.ArtifactDigest
                ? stored
                : throw new RealWorkConflictException("REAL_WORK_APPROVED_LINK_CONFLICT");
        }
    }

    public async Task<ApprovedArtifactLinkRow?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            tenantId,
            relationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            var row = await ReadAsync(
                connection,
                transaction,
                tenantId,
                relationshipId,
                itemId,
                approvedVersionNo,
                ct
            );
            await transaction.CommitAsync(ct);
            return row;
        }
    }

    private static async Task<ApprovedArtifactLinkRow?> ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    )
    {
        await using var select = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.approved_artifact_links WHERE tenant_id = @t AND relationship_id = @r AND item_id = @i AND approved_version_no = @v",
            connection,
            transaction
        );
        select.Parameters.AddWithValue("t", tenantId);
        select.Parameters.AddWithValue("r", relationshipId);
        select.Parameters.AddWithValue("i", itemId);
        select.Parameters.AddWithValue("v", approvedVersionNo);
        await using var reader = await select.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct)
            ? new ApprovedArtifactLinkRow(
                tenantId,
                relationshipId,
                reader.GetGuid(0),
                reader.GetInt32(1),
                reader.GetGuid(2),
                reader.GetString(3).Trim(),
                reader.GetString(4),
                reader.GetGuid(5),
                reader.GetGuid(6),
                reader.GetFieldValue<DateTimeOffset>(7)
            )
            : null;
    }
}

/// <summary>The real port the publish guard reads (<see cref="IApprovedArtifactLinks"/>); it only ever reads what an owner act stored.</summary>
public sealed class ApprovedArtifactLinks(IApprovedArtifactLinkStore store) : IApprovedArtifactLinks
{
    public async Task<ApprovedArtifactLink?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        CancellationToken ct
    )
    {
        var row = await store.FindAsync(tenantId, relationshipId, itemId, approvedVersionNo, ct);
        return row is null
            ? null
            : new ApprovedArtifactLink(row.ArtifactId, row.ArtifactDigest, row.ArtifactType);
    }
}
