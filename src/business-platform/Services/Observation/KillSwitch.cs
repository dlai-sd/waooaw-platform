// Implements: adr/ADR-063-skill-tool-surface-and-fetch-worker.md section 5 (kill switch per skill and per relationship, fail closed, evidence per toggle)
// Constitutional basis: C-023, C-059, C-063
using Npgsql;

namespace Waooaw.BusinessPlatform.Services.Observation;

public sealed record KillSwitchChange(
    string SkillId,
    Guid? RelationshipId,
    bool Held,
    string Reason,
    string ChangedBy,
    Guid EvidenceId,
    DateTimeOffset ChangedAt
);

public interface IKillSwitchStore
{
    Task AppendAsync(KillSwitchChange change, CancellationToken ct);
    Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct);
}

/// <summary>Records the constitutional evidence of one toggle and returns its id. A toggle without evidence is not made.</summary>
public interface IKillSwitchEvidence
{
    Task<Guid> RecordAsync(
        string subject,
        string skillId,
        Guid? relationshipId,
        bool held,
        string reason,
        CancellationToken ct
    );
}

public sealed class KillSwitchEvidenceUnavailableException : Exception;

/// <summary>Until the Constitutional Engine call is wired for this action, no toggle can be recorded: the switch is never changed without evidence.</summary>
public sealed class UnconfiguredKillSwitchEvidence : IKillSwitchEvidence
{
    public Task<Guid> RecordAsync(
        string subject,
        string skillId,
        Guid? relationshipId,
        bool held,
        string reason,
        CancellationToken ct
    ) => Task.FromException<Guid>(new KillSwitchEvidenceUnavailableException());
}

public sealed class PostgresKillSwitchStore(string connectionString) : IKillSwitchStore
{
    public async Task AppendAsync(KillSwitchChange change, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "INSERT INTO business.skill_kill_switch_events (skill_id, relationship_id, held, reason, changed_by, evidence_id, changed_at) VALUES (@s,@r,@h,@why,@by,@e,@at)",
            connection
        );
        command.Parameters.AddWithValue("s", change.SkillId);
        command.Parameters.AddWithValue("r", (object?)change.RelationshipId ?? DBNull.Value);
        command.Parameters.AddWithValue("h", change.Held);
        command.Parameters.AddWithValue("why", change.Reason);
        command.Parameters.AddWithValue("by", change.ChangedBy);
        command.Parameters.AddWithValue("e", change.EvidenceId);
        command.Parameters.AddWithValue("at", change.ChangedAt);
        await command.ExecuteNonQueryAsync(ct);
    }

    public async Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT business.skill_is_held(@s, @r)",
            connection
        );
        command.Parameters.AddWithValue("s", skillId);
        command.Parameters.AddWithValue("r", relationshipId);
        return (bool)(await command.ExecuteScalarAsync(ct))!;
    }
}

public sealed class KillSwitchService(
    IKillSwitchStore store,
    IKillSwitchEvidence evidence,
    TimeProvider clock
)
{
    private static readonly System.Text.RegularExpressions.Regex SkillIdPattern = new(
        "^[A-Z][A-Z0-9_]{2,63}$"
    );

    /// <summary>Evidence first, then the event. If the evidence cannot be recorded, the switch does not change.</summary>
    public async Task<KillSwitchChange> SetAsync(
        string founder,
        string skillId,
        Guid? relationshipId,
        bool held,
        string reason,
        CancellationToken ct
    )
    {
        if (!SkillIdPattern.IsMatch(skillId) || reason.Trim().Length is < 3 or > 300)
            throw new ArgumentException("kill_switch_invalid");
        var evidenceId = await evidence.RecordAsync(
            founder,
            skillId,
            relationshipId,
            held,
            reason.Trim(),
            ct
        );
        var change = new KillSwitchChange(
            skillId,
            relationshipId,
            held,
            reason.Trim(),
            founder,
            evidenceId,
            clock.GetUtcNow()
        );
        await store.AppendAsync(change, ct);
        return change;
    }

    /// <summary>What Professional Runtime reads. A read that fails is an error, never "not held": the caller fails closed.</summary>
    public Task<bool> HeldAsync(string skillId, Guid relationshipId, CancellationToken ct) =>
        store.IsHeldAsync(skillId, relationshipId, ct);
}
