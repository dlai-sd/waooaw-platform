// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Files to change item 2 (WC215-R006)
// Constitutional basis: C-005, C-023, C-027, C-059

using Microsoft.EntityFrameworkCore;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.Evaluators;

namespace Waooaw.ConstitutionalEngine.Data;

/// <summary>
/// Reads evidence rows by id inside a tenant-scoped transaction (<c>app.current_tenant_id</c>, so row security applies);
/// the tenant is also part of the query, so a row of another tenant is never returned on any provider.
/// </summary>
public sealed class EfEvidenceLookup : IEvidenceLookup
{
    private readonly IDbContextFactory<ConstitutionalDbContext> _dbContextFactory;

    public EfEvidenceLookup(IDbContextFactory<ConstitutionalDbContext> dbContextFactory)
    {
        _dbContextFactory = dbContextFactory;
    }

    public async Task<EvidenceRecord?> FindAsync(
        Guid tenantId,
        Guid evidenceId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await _dbContextFactory.CreateDbContextAsync(cancellationToken);
        if (!db.Database.IsRelational())
            return await Query(db, tenantId, evidenceId, cancellationToken);

        await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT pg_catalog.set_config('app.tenant_id', {tenantId.ToString("D")}, true), pg_catalog.set_config('app.current_tenant_id', {tenantId.ToString("D")}, true)",
            cancellationToken
        );
        var record = await Query(db, tenantId, evidenceId, cancellationToken);
        await transaction.CommitAsync(cancellationToken);
        return record;
    }

    private static Task<EvidenceRecord?> Query(
        ConstitutionalDbContext db,
        Guid tenantId,
        Guid evidenceId,
        CancellationToken cancellationToken
    ) =>
        db.Set<EvidenceRecord>()
            .AsNoTracking()
            .FirstOrDefaultAsync(
                record => record.Id == evidenceId && record.TenantId == tenantId,
                cancellationToken
            );
}
