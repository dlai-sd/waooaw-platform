// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §4 SD-5, §5.2
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R018, WC225-R021
// Constitutional basis: C-049, C-059, C-063

using System.Security.Cryptography;
using System.Text;
using Npgsql;

namespace Waooaw.BusinessPlatform.Services.QualityThresholds;

/// <summary>One audited change. <c>RowHash = sha256(PrevHash + line)</c>; the line is pinned by test vectors shared with the harness.</summary>
public sealed record ThresholdEvent(
    Guid EventId,
    Guid RequestId,
    string ProfessionalTypeId,
    string ThresholdKey,
    string Language,
    string Action,
    decimal? OldValue,
    decimal? NewValue,
    string Reason,
    string ChangedBy,
    bool Loosening,
    bool LooseningAcknowledged,
    long SetVersion,
    string PrevHash,
    string RowHash,
    DateTimeOffset ChangedAt,
    string? StepUpRef = null,
    DateTimeOffset? StepUpAt = null
);

public sealed record ThresholdOverride(
    string ProfessionalTypeId,
    string ThresholdKey,
    string Language,
    decimal Value,
    bool Accepted,
    string ChangedBy,
    DateTimeOffset ChangedAt
);

public sealed record ThresholdSnapshotRecord(
    Guid SnapshotId,
    long SetVersion,
    string ChainHead,
    string Digest,
    string Scope,
    string ExportedBy,
    DateTimeOffset ExportedAt
);

/// <summary>What the service asks the store to apply; the store computes the old value, the set version and the hashes.</summary>
public sealed record ThresholdChange(
    Guid RequestId,
    string ProfessionalTypeId,
    string ThresholdKey,
    string Language,
    string Action,
    decimal? NewValue,
    string Reason,
    string ChangedBy,
    bool Loosening,
    bool LooseningAcknowledged,
    DateTimeOffset At,
    string? StepUpRef = null,
    DateTimeOffset? StepUpAt = null
);

public enum ThresholdApplyOutcome
{
    Applied,
    Replayed,
    Conflict,
}

public sealed record ThresholdApplyResult(ThresholdApplyOutcome Outcome, ThresholdEvent Event);

public static class ThresholdActions
{
    public const string Set = "SET";
    public const string Clear = "CLEAR";
    public const string Accept = "ACCEPT";
}

public static class ThresholdChain
{
    public static string Sha256Hex(string text) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))).ToLowerInvariant();

    /// <summary>The canonical line of an event (no timestamps, no free text: the reason enters as its own hash).</summary>
    public static string EventLine(
        Guid eventId,
        Guid requestId,
        string typeId,
        string key,
        string language,
        string action,
        decimal? oldValue,
        decimal? newValue,
        long setVersion,
        string changedBy,
        string reason,
        bool loosening,
        string? stepUpRef = null,
        DateTimeOffset? stepUpAt = null
    )
    {
        var line = string.Join(
            '|',
            eventId.ToString("D"),
            requestId.ToString("D"),
            typeId,
            key,
            language,
            action,
            QualityThresholdCatalogue.CanonicalNumber(oldValue),
            QualityThresholdCatalogue.CanonicalNumber(newValue),
            setVersion.ToString(System.Globalization.CultureInfo.InvariantCulture),
            changedBy,
            Sha256Hex(reason),
            loosening ? "true" : "false"
        );
        // Version 2 appends the step-up evidence; an event without it keeps the version 1 line, so older chains still verify.
        return stepUpRef is null
            ? line
            : line
                + "|stepup|"
                + stepUpRef
                + "|"
                + (stepUpAt?.ToUnixTimeSeconds() ?? 0).ToString(
                    System.Globalization.CultureInfo.InvariantCulture
                );
    }

    public static string RowHash(string previousHash, string eventLine) =>
        Sha256Hex(previousHash + eventLine);

    public static string RowHash(string previousHash, ThresholdEvent change) =>
        RowHash(
            previousHash,
            EventLine(
                change.EventId,
                change.RequestId,
                change.ProfessionalTypeId,
                change.ThresholdKey,
                change.Language,
                change.Action,
                change.OldValue,
                change.NewValue,
                change.SetVersion,
                change.ChangedBy,
                change.Reason,
                change.Loosening,
                change.StepUpRef,
                change.StepUpAt
            )
        );

    /// <summary>Replays a chain: true when every link continues the previous one and every row hash matches its content.</summary>
    public static bool Verify(IReadOnlyList<ThresholdEvent> events)
    {
        var head = string.Empty;
        foreach (var change in events)
        {
            if (change.PrevHash != head || RowHash(head, change) != change.RowHash)
                return false;
            head = change.RowHash;
        }

        return true;
    }

    /// <summary>The override table implied by a chain: a SET writes a value, CLEAR removes it, ACCEPT keeps its value and marks it kept.</summary>
    public static Dictionary<
        (string Type, string Key, string Language),
        (decimal Value, bool Accepted)
    > Replay(IReadOnlyList<ThresholdEvent> events)
    {
        var overrides = new Dictionary<(string, string, string), (decimal, bool)>();
        foreach (var change in events)
        {
            var slot = (change.ProfessionalTypeId, change.ThresholdKey, change.Language);
            switch (change.Action)
            {
                case ThresholdActions.Set:
                    overrides[slot] = (change.NewValue!.Value, false);
                    break;
                case ThresholdActions.Clear:
                    overrides.Remove(slot);
                    break;
                case ThresholdActions.Accept:
                    overrides[slot] = (change.NewValue!.Value, true);
                    break;
            }
        }

        return overrides;
    }
}

public interface IQualityThresholdStore
{
    Task<IReadOnlyList<ThresholdOverride>> ListOverridesAsync(CancellationToken ct);

    Task<IReadOnlyList<ThresholdEvent>> ListEventsAsync(CancellationToken ct);

    /// <summary>Applies one change, its audit event and the new chain link in one step; a request id is recorded once.</summary>
    Task<ThresholdApplyResult> ApplyAsync(ThresholdChange change, CancellationToken ct);

    Task RecordSnapshotAsync(ThresholdSnapshotRecord snapshot, CancellationToken ct);

    Task<ThresholdSnapshotRecord?> FindSnapshotAsync(string digest, CancellationToken ct);
}

public sealed class InMemoryQualityThresholdStore : IQualityThresholdStore
{
    private readonly object _gate = new();
    private readonly List<ThresholdEvent> _events = [];
    private readonly List<ThresholdSnapshotRecord> _snapshots = [];
    private readonly Dictionary<(string, string, string), ThresholdOverride> _overrides = [];

    public Task<IReadOnlyList<ThresholdOverride>> ListOverridesAsync(CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<ThresholdOverride>>([.. _overrides.Values]);
    }

    public Task<IReadOnlyList<ThresholdEvent>> ListEventsAsync(CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<ThresholdEvent>>([.. _events]);
    }

    public Task<ThresholdApplyResult> ApplyAsync(ThresholdChange change, CancellationToken ct)
    {
        lock (_gate)
        {
            var existing = _events.Find(item => item.RequestId == change.RequestId);
            if (existing is not null)
                return Task.FromResult(
                    new ThresholdApplyResult(
                        Same(existing, change)
                            ? ThresholdApplyOutcome.Replayed
                            : ThresholdApplyOutcome.Conflict,
                        existing
                    )
                );
            var slot = (change.ProfessionalTypeId, change.ThresholdKey, change.Language);
            decimal? old = _overrides.TryGetValue(slot, out var current) ? current.Value : null;
            var previous = _events.Count == 0 ? string.Empty : _events[^1].RowHash;
            var eventId = Guid.NewGuid();
            var version = _events.Count + 1L;
            var newValue = change.NewValue;
            var line = ThresholdChain.EventLine(
                eventId,
                change.RequestId,
                change.ProfessionalTypeId,
                change.ThresholdKey,
                change.Language,
                change.Action,
                old,
                newValue,
                version,
                change.ChangedBy,
                change.Reason,
                change.Loosening,
                change.StepUpRef,
                change.StepUpAt
            );
            var applied = new ThresholdEvent(
                eventId,
                change.RequestId,
                change.ProfessionalTypeId,
                change.ThresholdKey,
                change.Language,
                change.Action,
                old,
                newValue,
                change.Reason,
                change.ChangedBy,
                change.Loosening,
                change.LooseningAcknowledged,
                version,
                previous,
                ThresholdChain.RowHash(previous, line),
                change.At,
                change.StepUpRef,
                change.StepUpAt
            );
            _events.Add(applied);
            switch (change.Action)
            {
                case ThresholdActions.Clear:
                    _overrides.Remove(slot);
                    break;
                default:
                    _overrides[slot] = new ThresholdOverride(
                        slot.ProfessionalTypeId,
                        slot.ThresholdKey,
                        slot.Language,
                        newValue!.Value,
                        change.Action == ThresholdActions.Accept,
                        change.ChangedBy,
                        change.At
                    );
                    break;
            }

            return Task.FromResult(
                new ThresholdApplyResult(ThresholdApplyOutcome.Applied, applied)
            );
        }
    }

    public Task RecordSnapshotAsync(ThresholdSnapshotRecord snapshot, CancellationToken ct)
    {
        lock (_gate)
            _snapshots.Add(snapshot);
        return Task.CompletedTask;
    }

    public Task<ThresholdSnapshotRecord?> FindSnapshotAsync(string digest, CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult(_snapshots.Find(item => item.Digest == digest));
    }

    internal static bool Same(ThresholdEvent existing, ThresholdChange change) =>
        existing.ProfessionalTypeId == change.ProfessionalTypeId
        && existing.ThresholdKey == change.ThresholdKey
        && existing.Language == change.Language
        && existing.Action == change.Action
        && existing.NewValue == change.NewValue;
}

public sealed class PostgresQualityThresholdStore(string connectionString) : IQualityThresholdStore
{
    private const string EventColumns =
        "event_id, request_id, professional_type_id, threshold_key, language, action, old_value, new_value, reason, changed_by, "
        + "loosening, loosening_acknowledged, set_version, prev_hash, row_hash, changed_at, stepup_ref, stepup_at";

    public async Task<IReadOnlyList<ThresholdOverride>> ListOverridesAsync(CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT professional_type_id, threshold_key, language, value, accepted, changed_by, changed_at "
                + "FROM business.quality_threshold_overrides ORDER BY professional_type_id, threshold_key, language",
            connection
        );
        var rows = new List<ThresholdOverride>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(
                new ThresholdOverride(
                    reader.GetString(0),
                    reader.GetString(1),
                    reader.GetString(2),
                    reader.GetDecimal(3),
                    reader.GetBoolean(4),
                    reader.GetString(5),
                    reader.GetFieldValue<DateTimeOffset>(6)
                )
            );
        return rows;
    }

    public async Task<IReadOnlyList<ThresholdEvent>> ListEventsAsync(CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            $"SELECT {EventColumns} FROM business.quality_threshold_events ORDER BY set_version",
            connection
        );
        var rows = new List<ThresholdEvent>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(ReadEvent(reader));
        return rows;
    }

    public async Task<ThresholdApplyResult> ApplyAsync(ThresholdChange change, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);
        // One writer at a time extends the chain, so two Founder sessions can never fork it.
        await using (
            var gate = new NpgsqlCommand(
                "SELECT pg_advisory_xact_lock(hashtext('quality_threshold_chain'))",
                connection,
                transaction
            )
        )
            await gate.ExecuteNonQueryAsync(ct);

        await using (
            var find = new NpgsqlCommand(
                $"SELECT {EventColumns} FROM business.quality_threshold_events WHERE request_id = @r",
                connection,
                transaction
            )
        )
        {
            find.Parameters.AddWithValue("r", change.RequestId);
            await using var reader = await find.ExecuteReaderAsync(ct);
            if (await reader.ReadAsync(ct))
            {
                var existing = ReadEvent(reader);
                await reader.CloseAsync();
                await transaction.RollbackAsync(ct);
                return new ThresholdApplyResult(
                    InMemoryQualityThresholdStore.Same(existing, change)
                        ? ThresholdApplyOutcome.Replayed
                        : ThresholdApplyOutcome.Conflict,
                    existing
                );
            }
        }

        decimal? old = null;
        await using (
            var read = new NpgsqlCommand(
                "SELECT value FROM business.quality_threshold_overrides WHERE professional_type_id = @t AND threshold_key = @k AND language = @l",
                connection,
                transaction
            )
        )
        {
            read.Parameters.AddWithValue("t", change.ProfessionalTypeId);
            read.Parameters.AddWithValue("k", change.ThresholdKey);
            read.Parameters.AddWithValue("l", change.Language);
            if (await read.ExecuteScalarAsync(ct) is decimal current)
                old = current;
        }

        var previous = string.Empty;
        await using (
            var head = new NpgsqlCommand(
                "SELECT row_hash FROM business.quality_threshold_events ORDER BY set_version DESC LIMIT 1",
                connection,
                transaction
            )
        )
            previous = await head.ExecuteScalarAsync(ct) as string ?? string.Empty;

        long version;
        await using (
            var next = new NpgsqlCommand(
                "SELECT nextval('business.quality_threshold_set_version_seq')",
                connection,
                transaction
            )
        )
            version = (long)(await next.ExecuteScalarAsync(ct))!;

        var eventId = Guid.NewGuid();
        var line = ThresholdChain.EventLine(
            eventId,
            change.RequestId,
            change.ProfessionalTypeId,
            change.ThresholdKey,
            change.Language,
            change.Action,
            old,
            change.NewValue,
            version,
            change.ChangedBy,
            change.Reason,
            change.Loosening,
            change.StepUpRef,
            change.StepUpAt
        );
        var rowHash = ThresholdChain.RowHash(previous, line);
        await using (
            var insert = new NpgsqlCommand(
                "INSERT INTO business.quality_threshold_events (event_id, request_id, professional_type_id, threshold_key, language, action, "
                    + "old_value, new_value, reason, changed_by, loosening, loosening_acknowledged, set_version, prev_hash, row_hash, changed_at, "
                    + "stepup_ref, stepup_at) "
                    + "VALUES (@e, @r, @t, @k, @l, @a, @o, @n, @why, @by, @loose, @ack, @v, @p, @h, @at, @sr, @sa)",
                connection,
                transaction
            )
        )
        {
            insert.Parameters.AddWithValue("sr", (object?)change.StepUpRef ?? DBNull.Value);
            insert.Parameters.AddWithValue("sa", (object?)change.StepUpAt ?? DBNull.Value);
            insert.Parameters.AddWithValue("e", eventId);
            insert.Parameters.AddWithValue("r", change.RequestId);
            insert.Parameters.AddWithValue("t", change.ProfessionalTypeId);
            insert.Parameters.AddWithValue("k", change.ThresholdKey);
            insert.Parameters.AddWithValue("l", change.Language);
            insert.Parameters.AddWithValue("a", change.Action);
            insert.Parameters.AddWithValue("o", (object?)old ?? DBNull.Value);
            insert.Parameters.AddWithValue("n", (object?)change.NewValue ?? DBNull.Value);
            insert.Parameters.AddWithValue("why", change.Reason);
            insert.Parameters.AddWithValue("by", change.ChangedBy);
            insert.Parameters.AddWithValue("loose", change.Loosening);
            insert.Parameters.AddWithValue("ack", change.LooseningAcknowledged);
            insert.Parameters.AddWithValue("v", version);
            insert.Parameters.AddWithValue("p", previous);
            insert.Parameters.AddWithValue("h", rowHash);
            insert.Parameters.AddWithValue("at", change.At);
            await insert.ExecuteNonQueryAsync(ct);
        }

        var text =
            change.Action == ThresholdActions.Clear
                ? "DELETE FROM business.quality_threshold_overrides WHERE professional_type_id = @t AND threshold_key = @k AND language = @l"
                : "INSERT INTO business.quality_threshold_overrides (professional_type_id, threshold_key, language, value, accepted, changed_by, changed_at) "
                    + "VALUES (@t, @k, @l, @n, @acc, @by, @at) ON CONFLICT (professional_type_id, threshold_key, language) DO UPDATE SET "
                    + "value = EXCLUDED.value, accepted = EXCLUDED.accepted, changed_by = EXCLUDED.changed_by, changed_at = EXCLUDED.changed_at";
        await using (var write = new NpgsqlCommand(text, connection, transaction))
        {
            write.Parameters.AddWithValue("t", change.ProfessionalTypeId);
            write.Parameters.AddWithValue("k", change.ThresholdKey);
            write.Parameters.AddWithValue("l", change.Language);
            if (change.Action != ThresholdActions.Clear)
            {
                write.Parameters.AddWithValue("n", change.NewValue!.Value);
                write.Parameters.AddWithValue("acc", change.Action == ThresholdActions.Accept);
                write.Parameters.AddWithValue("by", change.ChangedBy);
                write.Parameters.AddWithValue("at", change.At);
            }

            await write.ExecuteNonQueryAsync(ct);
        }

        await transaction.CommitAsync(ct);
        return new ThresholdApplyResult(
            ThresholdApplyOutcome.Applied,
            new ThresholdEvent(
                eventId,
                change.RequestId,
                change.ProfessionalTypeId,
                change.ThresholdKey,
                change.Language,
                change.Action,
                old,
                change.NewValue,
                change.Reason,
                change.ChangedBy,
                change.Loosening,
                change.LooseningAcknowledged,
                version,
                previous,
                rowHash,
                change.At,
                change.StepUpRef,
                change.StepUpAt
            )
        );
    }

    public async Task RecordSnapshotAsync(ThresholdSnapshotRecord snapshot, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "INSERT INTO business.quality_threshold_snapshots (snapshot_id, set_version, chain_head, digest, scope, exported_by, exported_at) "
                + "VALUES (@i, @v, @h, @d, @s, @by, @at)",
            connection
        );
        command.Parameters.AddWithValue("i", snapshot.SnapshotId);
        command.Parameters.AddWithValue("v", snapshot.SetVersion);
        command.Parameters.AddWithValue("h", snapshot.ChainHead);
        command.Parameters.AddWithValue("d", snapshot.Digest);
        command.Parameters.AddWithValue("s", snapshot.Scope);
        command.Parameters.AddWithValue("by", snapshot.ExportedBy);
        command.Parameters.AddWithValue("at", snapshot.ExportedAt);
        await command.ExecuteNonQueryAsync(ct);
    }

    public async Task<ThresholdSnapshotRecord?> FindSnapshotAsync(
        string digest,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var command = new NpgsqlCommand(
            "SELECT snapshot_id, set_version, chain_head, digest, scope, exported_by, exported_at "
                + "FROM business.quality_threshold_snapshots WHERE digest = @d ORDER BY exported_at DESC LIMIT 1",
            connection
        );
        command.Parameters.AddWithValue("d", digest);
        await using var reader = await command.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct)
            ? new ThresholdSnapshotRecord(
                reader.GetGuid(0),
                reader.GetInt64(1),
                reader.GetString(2),
                reader.GetString(3),
                reader.GetString(4),
                reader.GetString(5),
                reader.GetFieldValue<DateTimeOffset>(6)
            )
            : null;
    }

    private static ThresholdEvent ReadEvent(NpgsqlDataReader reader) =>
        new(
            reader.GetGuid(0),
            reader.GetGuid(1),
            reader.GetString(2),
            reader.GetString(3),
            reader.GetString(4),
            reader.GetString(5),
            reader.IsDBNull(6) ? null : reader.GetDecimal(6),
            reader.IsDBNull(7) ? null : reader.GetDecimal(7),
            reader.GetString(8),
            reader.GetString(9),
            reader.GetBoolean(10),
            reader.GetBoolean(11),
            reader.GetInt64(12),
            reader.GetString(13),
            reader.GetString(14),
            reader.GetFieldValue<DateTimeOffset>(15),
            reader.IsDBNull(16) ? null : reader.GetString(16),
            reader.IsDBNull(17) ? null : reader.GetFieldValue<DateTimeOffset>(17)
        );
}
