// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §4.3 (OFFER), §9 GF-R029 (WC215-R038)
// Constitutional basis: C-001, C-023, C-059, C-062, C-063

using System.Text.Json;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>
/// What the platform wrote when the owner approved an OFFER: the exact terms of that approved version, the base of
/// <c>offer.terms</c>. An offer change is a new item version and needs a fresh approval, so it is a new entry; an earlier entry is never edited.
/// </summary>
public sealed record ApprovedOffer(
    Guid TenantId,
    Guid RelationshipId,
    Guid OfferId,
    Guid ItemId,
    int ApprovedVersionNo,
    string ArtifactDigest,
    JsonElement Terms,
    Guid ApprovalEvidenceId,
    Guid ApprovedBy,
    DateTimeOffset ApprovedAt
);

/// <summary>Written only by the approval act of the platform; there is no writer for a skill or an agent.</summary>
public interface IApprovedOfferStore
{
    /// <summary>False when the same offer id was already stored (an idempotent replay).</summary>
    Task<bool> RecordAsync(ApprovedOffer offer, CancellationToken ct);

    Task<IReadOnlyList<ApprovedOffer>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    );
}

public sealed class InMemoryApprovedOfferStore : IApprovedOfferStore
{
    private readonly object _gate = new();
    private readonly List<ApprovedOffer> _rows = [];

    public Task<bool> RecordAsync(ApprovedOffer offer, CancellationToken ct)
    {
        lock (_gate)
        {
            if (
                _rows.Any(item =>
                    item.TenantId == offer.TenantId
                    && item.RelationshipId == offer.RelationshipId
                    && item.OfferId == offer.OfferId
                )
            )
                return Task.FromResult(false);
            _rows.Add(offer);
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<ApprovedOffer>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<ApprovedOffer>>(
                _rows
                    .Where(item =>
                        item.TenantId == tenantId && item.RelationshipId == relationshipId
                    )
                    .OrderBy(item => item.ApprovedAt)
                    .ToArray()
            );
    }
}

public sealed class PostgresApprovedOfferStore(string connectionString) : IApprovedOfferStore
{
    public async Task<bool> RecordAsync(ApprovedOffer offer, CancellationToken ct)
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            offer.TenantId,
            offer.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.approved_offers (tenant_id, relationship_id, offer_id, item_id, approved_version_no, artifact_digest, terms, approval_evidence_id, approved_by, approved_at) "
                    + "VALUES (@t,@r,@o,@i,@v,@d,@x::jsonb,@e,@b,@a) ON CONFLICT DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("t", offer.TenantId);
            insert.Parameters.AddWithValue("r", offer.RelationshipId);
            insert.Parameters.AddWithValue("o", offer.OfferId);
            insert.Parameters.AddWithValue("i", offer.ItemId);
            insert.Parameters.AddWithValue("v", offer.ApprovedVersionNo);
            insert.Parameters.AddWithValue("d", offer.ArtifactDigest);
            insert.Parameters.AddWithValue("x", offer.Terms.GetRawText());
            insert.Parameters.AddWithValue("e", offer.ApprovalEvidenceId);
            insert.Parameters.AddWithValue("b", offer.ApprovedBy);
            insert.Parameters.AddWithValue("a", offer.ApprovedAt.ToUniversalTime());
            var written = await insert.ExecuteNonQueryAsync(ct) > 0;
            await transaction.CommitAsync(ct);
            return written;
        }
    }

    public async Task<IReadOnlyList<ApprovedOffer>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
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
            await using var select = new NpgsqlCommand(
                "SELECT offer_id, item_id, approved_version_no, artifact_digest, terms::text, approval_evidence_id, approved_by, approved_at "
                    + "FROM business.approved_offers WHERE tenant_id = @t AND relationship_id = @r ORDER BY approved_at",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            var offers = new List<ApprovedOffer>();
            await using (var reader = await select.ExecuteReaderAsync(ct))
                while (await reader.ReadAsync(ct))
                {
                    using var document = JsonDocument.Parse(reader.GetString(4));
                    offers.Add(
                        new ApprovedOffer(
                            tenantId,
                            relationshipId,
                            reader.GetGuid(0),
                            reader.GetGuid(1),
                            reader.GetInt32(2),
                            reader.GetString(3).Trim(),
                            document.RootElement.Clone(),
                            reader.GetGuid(5),
                            reader.GetGuid(6),
                            reader.GetFieldValue<DateTimeOffset>(7)
                        )
                    );
                }
            await transaction.CommitAsync(ct);
            return offers;
        }
    }
}
