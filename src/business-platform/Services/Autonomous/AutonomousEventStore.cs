// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decisions 2, 5, 6, 7, 8, 9 (WC-229)
// Constitutional basis: C-001, C-023, C-059, C-063

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services.Autonomous;

public readonly record struct AutonomousScope(Guid TenantId, Guid RelationshipId);

public sealed record StandingAuthority(
    int Revision,
    string State,
    string CapturedVia,
    string? AcceptanceRef,
    Guid ActorId
);

public sealed record TriggerRecord(string Kind, string Id);

/// <summary>The two configurable technical safety ceilings (ADR-074 Amendment 2 decision 5). They are not commercial allowances and carry no default value here.</summary>
public sealed record AutonomousCeilings(int MaxLineageStage, int MaxTurnsInWindow, TimeSpan Window);

public sealed record DispatchRow(
    Guid DispatchId,
    string TriggerIdentity,
    int Attempt,
    int AuthorityRevision,
    string LineageId,
    int Stage,
    string State,
    string? Code,
    Guid? ReservationId
);

public enum BeginOutcome
{
    Created,
    Existing,
    RecordsConsumed,
    CeilingReached,
    NotAuthorised,
    ParentUnknown,
}

public sealed record BeginResult(
    BeginOutcome Outcome,
    DispatchRow? Dispatch = null,
    string? Code = null,
    IReadOnlyList<string>? Consumed = null
);

public static class DispatchStates
{
    public const string Claimed = "CLAIMED";
    public const string Dispatched = "DISPATCHED";
    public const string Completed = "COMPLETED";
    public const string NoAction = "NO_ACTION";
    public const string Refused = "REFUSED";
    public const string Revoked = "REVOKED";

    public static bool InFlight(string state) => state is Claimed or Dispatched;
}

public interface IAutonomousEventStore
{
    Task<StandingAuthority> AppendAuthorityAsync(
        AutonomousScope scope,
        string state,
        string capturedVia,
        string? acceptanceRef,
        Guid actorId,
        CancellationToken ct
    );

    Task<StandingAuthority?> CurrentAuthorityAsync(AutonomousScope scope, CancellationToken ct);

    /// <summary>
    /// One atomic unit under a per-relationship lock: the authority is read, the identity is deduplicated, the ceilings are checked and the dispatch and every
    /// record claim are written. A record already claimed by another dispatch refuses the whole batch and nothing is written.
    /// </summary>
    Task<BeginResult> BeginAsync(
        AutonomousScope scope,
        string triggerIdentity,
        IReadOnlyList<TriggerRecord> records,
        Guid? parentDispatchId,
        AutonomousCeilings ceilings,
        CancellationToken ct
    );

    Task<DispatchRow?> GetAsync(AutonomousScope scope, Guid dispatchId, CancellationToken ct);

    /// <summary>Moves a dispatch to a new state; false when it is no longer in one of <paramref name="from"/> (another actor already moved it).</summary>
    Task<bool> MarkAsync(
        AutonomousScope scope,
        Guid dispatchId,
        string[] from,
        string state,
        string? code,
        Guid? reservationId,
        CancellationToken ct
    );

    Task<IReadOnlyList<DispatchRow>> InFlightAsync(AutonomousScope scope, CancellationToken ct);
}

public sealed class PostgresAutonomousEventStore(string connectionString) : IAutonomousEventStore
{
    private const string Columns =
        "dispatch_id, trigger_identity, attempt, authority_revision, lineage_id, stage, state, code, reservation_id";

    private async Task<T> InScopeAsync<T>(
        AutonomousScope scope,
        Func<NpgsqlConnection, NpgsqlTransaction, Task<(T Value, bool Commit)>> work,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            scope.TenantId,
            scope.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using (
                var lockCommand = new NpgsqlCommand(
                    "SELECT pg_advisory_xact_lock(hashtextextended(@key, 0))",
                    connection,
                    transaction
                )
            )
            {
                lockCommand.Parameters.AddWithValue("key", $"autonomous:{scope.RelationshipId:D}");
                await lockCommand.ExecuteNonQueryAsync(ct);
            }
            var (value, commit) = await work(connection, transaction);
            if (commit)
                await transaction.CommitAsync(ct);
            else
                await transaction.RollbackAsync(ct);
            return value;
        }
    }

    private static NpgsqlCommand Command(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        string sql,
        AutonomousScope scope
    )
    {
        var command = new NpgsqlCommand(sql, connection, transaction);
        command.Parameters.AddWithValue("t", scope.TenantId);
        command.Parameters.AddWithValue("r", scope.RelationshipId);
        return command;
    }

    private static DispatchRow Read(NpgsqlDataReader reader) =>
        new(
            reader.GetGuid(0),
            reader.GetString(1),
            reader.GetInt32(2),
            reader.GetInt32(3),
            reader.GetString(4),
            reader.GetInt32(5),
            reader.GetString(6),
            reader.IsDBNull(7) ? null : reader.GetString(7),
            reader.IsDBNull(8) ? null : reader.GetGuid(8)
        );

    private static async Task<StandingAuthority?> LatestAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        AutonomousScope scope,
        CancellationToken ct
    )
    {
        await using var command = Command(
            connection,
            transaction,
            "SELECT revision, state, captured_via, acceptance_ref, actor_id FROM business.standing_authority_events WHERE tenant_id=@t AND relationship_id=@r ORDER BY revision DESC LIMIT 1",
            scope
        );
        await using var reader = await command.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct)
            ? new StandingAuthority(
                reader.GetInt32(0),
                reader.GetString(1),
                reader.GetString(2),
                reader.IsDBNull(3) ? null : reader.GetString(3),
                reader.GetGuid(4)
            )
            : null;
    }

    public Task<StandingAuthority> AppendAuthorityAsync(
        AutonomousScope scope,
        string state,
        string capturedVia,
        string? acceptanceRef,
        Guid actorId,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                var next =
                    (await LatestAsync(connection, transaction, scope, ct))?.Revision + 1 ?? 1;
                await using var command = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.standing_authority_events (tenant_id, relationship_id, revision, state, captured_via, acceptance_ref, actor_id) VALUES (@t,@r,@rev,@state,@via,@ref,@actor)",
                    scope
                );
                command.Parameters.AddWithValue("rev", next);
                command.Parameters.AddWithValue("state", state);
                command.Parameters.AddWithValue("via", capturedVia);
                command.Parameters.AddWithValue("ref", (object?)acceptanceRef ?? DBNull.Value);
                command.Parameters.AddWithValue("actor", actorId);
                await command.ExecuteNonQueryAsync(ct);
                return (
                    new StandingAuthority(next, state, capturedVia, acceptanceRef, actorId),
                    true
                );
            },
            ct
        );

    public Task<StandingAuthority?> CurrentAuthorityAsync(
        AutonomousScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
                (await LatestAsync(connection, transaction, scope, ct), false),
            ct
        );

    public Task<BeginResult> BeginAsync(
        AutonomousScope scope,
        string triggerIdentity,
        IReadOnlyList<TriggerRecord> records,
        Guid? parentDispatchId,
        AutonomousCeilings ceilings,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                var authority = await LatestAsync(connection, transaction, scope, ct);
                if (authority is not { State: "ACTIVE" })
                    return (
                        new BeginResult(
                            BeginOutcome.NotAuthorised,
                            Code: "STANDING_AUTHORITY_NOT_ACTIVE"
                        ),
                        false
                    );

                DispatchRow? existing = null;
                await using (
                    var find = Command(
                        connection,
                        transaction,
                        $"SELECT {Columns} FROM business.autonomous_dispatches WHERE tenant_id=@t AND relationship_id=@r AND trigger_identity=@identity ORDER BY attempt DESC LIMIT 1",
                        scope
                    )
                )
                {
                    find.Parameters.AddWithValue("identity", triggerIdentity);
                    await using var reader = await find.ExecuteReaderAsync(ct);
                    if (await reader.ReadAsync(ct))
                        existing = Read(reader);
                }
                if (
                    existing is not null
                    && existing.State is not (DispatchStates.Refused or DispatchStates.Revoked)
                )
                    return (new BeginResult(BeginOutcome.Existing, existing), false);

                string lineage;
                int stage;
                var attempt = (existing?.Attempt ?? 0) + 1;
                if (existing is not null)
                {
                    lineage = existing.LineageId;
                    stage = existing.Stage;
                }
                else if (parentDispatchId is { } parentId)
                {
                    await using var parentCommand = Command(
                        connection,
                        transaction,
                        $"SELECT {Columns} FROM business.autonomous_dispatches WHERE tenant_id=@t AND relationship_id=@r AND dispatch_id=@id",
                        scope
                    );
                    parentCommand.Parameters.AddWithValue("id", parentId);
                    await using var reader = await parentCommand.ExecuteReaderAsync(ct);
                    if (!await reader.ReadAsync(ct))
                        return (
                            new BeginResult(
                                BeginOutcome.ParentUnknown,
                                Code: "LINEAGE_PARENT_UNKNOWN"
                            ),
                            false
                        );
                    var parent = Read(reader);
                    lineage = parent.LineageId;
                    stage = parent.Stage + 1;
                }
                else
                {
                    lineage = "L-" + triggerIdentity[7..23];
                    stage = 0;
                }

                if (existing is null && stage > ceilings.MaxLineageStage)
                    return (
                        new BeginResult(
                            BeginOutcome.CeilingReached,
                            Code: "LINEAGE_SAFETY_CEILING"
                        ),
                        false
                    );
                await using (
                    var count = Command(
                        connection,
                        transaction,
                        "SELECT count(*) FROM business.autonomous_dispatches WHERE tenant_id=@t AND relationship_id=@r AND created_at > now() - make_interval(secs => @secs)",
                        scope
                    )
                )
                {
                    count.Parameters.AddWithValue("secs", ceilings.Window.TotalSeconds);
                    if ((long)(await count.ExecuteScalarAsync(ct))! >= ceilings.MaxTurnsInWindow)
                        return (
                            new BeginResult(
                                BeginOutcome.CeilingReached,
                                Code: "RELATIONSHIP_SAFETY_CEILING"
                            ),
                            false
                        );
                }

                if (existing is null)
                {
                    var consumed = new List<string>();
                    foreach (var record in records)
                    {
                        await using var claimed = Command(
                            connection,
                            transaction,
                            "SELECT 1 FROM business.autonomous_trigger_claims WHERE tenant_id=@t AND relationship_id=@r AND record_kind=@kind AND record_id=@id",
                            scope
                        );
                        claimed.Parameters.AddWithValue("kind", record.Kind);
                        claimed.Parameters.AddWithValue("id", record.Id);
                        if (await claimed.ExecuteScalarAsync(ct) is not null)
                            consumed.Add(record.Id);
                    }
                    if (consumed.Count > 0)
                        return (
                            new BeginResult(
                                BeginOutcome.RecordsConsumed,
                                Code: "TRIGGER_RECORD_ALREADY_CONSUMED",
                                Consumed: consumed
                            ),
                            false
                        );
                }

                var dispatchId = DispatchIdentity.For(
                    scope.RelationshipId,
                    triggerIdentity,
                    attempt
                );
                await using (
                    var insert = Command(
                        connection,
                        transaction,
                        "INSERT INTO business.autonomous_dispatches (dispatch_id, tenant_id, relationship_id, trigger_identity, attempt, authority_revision, lineage_id, stage, state) VALUES (@id,@t,@r,@identity,@attempt,@rev,@lineage,@stage,'CLAIMED')",
                        scope
                    )
                )
                {
                    insert.Parameters.AddWithValue("id", dispatchId);
                    insert.Parameters.AddWithValue("identity", triggerIdentity);
                    insert.Parameters.AddWithValue("attempt", attempt);
                    insert.Parameters.AddWithValue("rev", authority.Revision);
                    insert.Parameters.AddWithValue("lineage", lineage);
                    insert.Parameters.AddWithValue("stage", stage);
                    await insert.ExecuteNonQueryAsync(ct);
                }
                if (existing is null)
                    foreach (var record in records)
                    {
                        await using var claim = Command(
                            connection,
                            transaction,
                            "INSERT INTO business.autonomous_trigger_claims (tenant_id, relationship_id, record_kind, record_id, trigger_identity, dispatch_id) VALUES (@t,@r,@kind,@id,@identity,@dispatch)",
                            scope
                        );
                        claim.Parameters.AddWithValue("kind", record.Kind);
                        claim.Parameters.AddWithValue("id", record.Id);
                        claim.Parameters.AddWithValue("identity", triggerIdentity);
                        claim.Parameters.AddWithValue("dispatch", dispatchId);
                        await claim.ExecuteNonQueryAsync(ct);
                    }
                return (
                    new BeginResult(
                        BeginOutcome.Created,
                        new DispatchRow(
                            dispatchId,
                            triggerIdentity,
                            attempt,
                            authority.Revision,
                            lineage,
                            stage,
                            DispatchStates.Claimed,
                            null,
                            null
                        )
                    ),
                    true
                );
            },
            ct
        );

    public Task<DispatchRow?> GetAsync(
        AutonomousScope scope,
        Guid dispatchId,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var command = Command(
                    connection,
                    transaction,
                    $"SELECT {Columns} FROM business.autonomous_dispatches WHERE tenant_id=@t AND relationship_id=@r AND dispatch_id=@id",
                    scope
                );
                command.Parameters.AddWithValue("id", dispatchId);
                await using var reader = await command.ExecuteReaderAsync(ct);
                return (await reader.ReadAsync(ct) ? Read(reader) : null, false);
            },
            ct
        );

    public Task<bool> MarkAsync(
        AutonomousScope scope,
        Guid dispatchId,
        string[] from,
        string state,
        string? code,
        Guid? reservationId,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var command = Command(
                    connection,
                    transaction,
                    "UPDATE business.autonomous_dispatches SET state=@state, code=@code, reservation_id=COALESCE(@reservation, reservation_id), updated_at=now() WHERE tenant_id=@t AND relationship_id=@r AND dispatch_id=@id AND state = ANY(@from)",
                    scope
                );
                command.Parameters.AddWithValue("id", dispatchId);
                command.Parameters.AddWithValue("state", state);
                command.Parameters.AddWithValue("code", (object?)code ?? DBNull.Value);
                command.Parameters.AddWithValue(
                    "reservation",
                    (object?)reservationId ?? DBNull.Value
                );
                command.Parameters.AddWithValue("from", from);
                var changed = await command.ExecuteNonQueryAsync(ct) == 1;
                return (changed, changed);
            },
            ct
        );

    public Task<IReadOnlyList<DispatchRow>> InFlightAsync(
        AutonomousScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<DispatchRow>>(
            scope,
            async (connection, transaction) =>
            {
                var rows = new List<DispatchRow>();
                await using var command = Command(
                    connection,
                    transaction,
                    $"SELECT {Columns} FROM business.autonomous_dispatches WHERE tenant_id=@t AND relationship_id=@r AND state IN ('CLAIMED','DISPATCHED') ORDER BY created_at",
                    scope
                );
                await using var reader = await command.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(Read(reader));
                return (rows, false);
            },
            ct
        );
}

/// <summary>The one dispatch identity: the same trigger and attempt always give the same id, so a reservation made for it is idempotent.</summary>
public static class DispatchIdentity
{
    public static Guid For(Guid relationshipId, string triggerIdentity, int attempt) =>
        InferenceKindAdmission.NameBased(
            $"waooaw:autonomous-dispatch:{relationshipId:D}:{triggerIdentity}:{attempt}"
        );
}
