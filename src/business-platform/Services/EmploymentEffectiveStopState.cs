// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R019 (effective stop state)
// Constitutional basis: C-059 (Implementation Traceability)

using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// The current effective stop of one relationship: the existing dispatch-stop fence row, read through the append-only versioned record
/// business.employment_effective_stop_states (the highest version decides). A fence row with no version is a stop; a RELEASED latest version is not.
/// Every Business Platform consumer of the fence reads it here, so a release restores dispatch and a later stop stops again.
/// </summary>
public static class EmploymentEffectiveStopState
{
    public const string Stopped = "STOPPED";
    public const string Released = "RELEASED";

    public static Task<bool> IsStoppedAsync(
        DatabaseFacade database,
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) => IsStoppedAsync(database, tenantId, relationshipId.ToString("D"), cancellationToken);

    public static async Task<bool> IsStoppedAsync(
        DatabaseFacade database,
        Guid tenantId,
        string relationshipRef,
        CancellationToken cancellationToken
    ) =>
        await database
            .SqlQuery<int>(
                $"""
                SELECT 1 AS "Value" WHERE EXISTS (
                    SELECT 1 FROM constitutional.employment_dispatch_stops f
                    WHERE f.tenant_id = {tenantId} AND f.relationship_ref = {relationshipRef}
                ) AND NOT EXISTS (
                    SELECT 1 FROM business.employment_effective_stop_states v
                    WHERE v.tenant_id = {tenantId} AND v.relationship_ref = {relationshipRef}
                      AND v.effective_state = 'RELEASED'
                      AND v.state_version = (
                          SELECT max(m.state_version) FROM business.employment_effective_stop_states m
                          WHERE m.tenant_id = v.tenant_id AND m.relationship_ref = v.relationship_ref)
                )
                """
            )
            .AnyAsync(cancellationToken);

    // A latch row is a historical record once a later RELEASED version exists; it stays current on a store without the record.
    public static async Task<bool> LatchIsCurrentAsync(
        DatabaseFacade database,
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) =>
        !database.IsRelational()
        || !await IsReleasedAsync(database, tenantId, relationshipId, cancellationToken);

    // Whether the latest recorded effective state is RELEASED (the latch row alone is a historical record once it is).
    public static async Task<bool> IsReleasedAsync(
        DatabaseFacade database,
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var relationshipRef = relationshipId.ToString("D");
        try
        {
            return await database
                .SqlQuery<int>(
                    $"""
                    SELECT 1 AS "Value" FROM business.employment_effective_stop_states v
                    WHERE v.tenant_id = {tenantId} AND v.relationship_ref = {relationshipRef}
                      AND v.effective_state = 'RELEASED'
                      AND v.state_version = (
                          SELECT max(m.state_version) FROM business.employment_effective_stop_states m
                          WHERE m.tenant_id = v.tenant_id AND m.relationship_ref = v.relationship_ref)
                    """
                )
                .AnyAsync(cancellationToken);
        }
        // A database without the record (the update has not run) keeps every latch current: fail closed.
        catch (Npgsql.PostgresException exception)
            when (exception.SqlState == Npgsql.PostgresErrorCodes.UndefinedTable)
        {
            return false;
        }
    }

    // Appends a new effective state under the relationship's dispatch lock; the caller holds the transaction (the tenant setting and the lock are
    // transaction-local). Returns the version, or null on a store without the record (in-memory tests).
    public static async Task<long?> RecordAsync(
        DatabaseFacade database,
        Guid tenantId,
        Guid relationshipId,
        string state,
        string authorityRef,
        string? originAuthorityRef,
        CancellationToken cancellationToken
    )
    {
        if (!database.IsRelational())
            return null;
        var relationshipRef = relationshipId.ToString("D");
        await database.ExecuteSqlInterpolatedAsync(
            $"SELECT set_config('app.current_tenant_id', {tenantId.ToString("D")}, true)",
            cancellationToken
        );
        var versions = await database
            .SqlQuery<long>(
                $"SELECT business.record_employment_stop_state({tenantId}, {relationshipRef}, {state}, {authorityRef}, {originAuthorityRef}) AS \"Value\""
            )
            .ToListAsync(cancellationToken);
        return versions.Single();
    }
}
