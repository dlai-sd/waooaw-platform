// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §5.2 and §7 (ledger records, row security by relationship)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R034, WC213-R036, WC213-R037, WC213-R041, WC213-R042, WC213-R043
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Text.Json;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>
/// The append-only ledger. A row is added and never changed. Every call names the relationship, and the store reads and writes that
/// relationship's rows only.
/// </summary>
public interface ILedgerStore
{
    /// <summary>False when the prediction id already exists (an idempotent replay).</summary>
    Task<bool> AddPredictionAsync(LedgerScope scope, PredictionRecord row, CancellationToken ct);

    /// <summary>False when this event and sequence were already recorded.</summary>
    Task<bool> AddResultAsync(LedgerScope scope, ResultRecord row, CancellationToken ct);

    Task<bool> AddReconciliationAsync(
        LedgerScope scope,
        ReconciliationRecord row,
        CancellationToken ct
    );

    Task<bool> AddLessonAsync(LedgerScope scope, LessonRecord row, CancellationToken ct);

    Task<IReadOnlyList<PredictionRecord>> PredictionsAsync(LedgerScope scope, CancellationToken ct);

    Task<IReadOnlyList<ResultRecord>> ResultsAsync(LedgerScope scope, CancellationToken ct);

    Task<IReadOnlyList<ReconciliationRecord>> ReconciliationsAsync(
        LedgerScope scope,
        CancellationToken ct
    );

    Task<IReadOnlyList<LessonRecord>> LessonsAsync(LedgerScope scope, CancellationToken ct);

    /// <summary>Public benchmark rows. They hold no customer data and have no relationship.</summary>
    Task<IReadOnlyList<BenchmarkRow>> BenchmarksAsync(
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    );
}

public sealed class InMemoryLedgerStore : ILedgerStore
{
    private readonly object gate = new();
    private readonly List<(LedgerScope Scope, PredictionRecord Row)> predictions = [];
    private readonly List<(LedgerScope Scope, ResultRecord Row)> results = [];
    private readonly List<(LedgerScope Scope, ReconciliationRecord Row)> reconciliations = [];
    private readonly List<(LedgerScope Scope, LessonRecord Row)> lessons = [];
    private readonly List<BenchmarkRow> benchmarks = [];

    public void AddBenchmark(BenchmarkRow row)
    {
        lock (gate)
            benchmarks.Add(row);
    }

    public Task<bool> AddPredictionAsync(
        LedgerScope scope,
        PredictionRecord row,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (predictions.Any(pair => pair.Row.PredictionId == row.PredictionId))
                return Task.FromResult(false);
            predictions.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<bool> AddResultAsync(LedgerScope scope, ResultRecord row, CancellationToken ct)
    {
        lock (gate)
        {
            if (
                results.Any(pair =>
                    pair.Scope == scope
                    && pair.Row.EventId == row.EventId
                    && pair.Row.Sequence == row.Sequence
                )
            )
                return Task.FromResult(false);
            results.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<bool> AddReconciliationAsync(
        LedgerScope scope,
        ReconciliationRecord row,
        CancellationToken ct
    )
    {
        lock (gate)
        {
            if (
                reconciliations.Any(pair =>
                    pair.Row.PredictionId == row.PredictionId && pair.Row.ResultId == row.ResultId
                )
            )
                return Task.FromResult(false);
            reconciliations.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<bool> AddLessonAsync(LedgerScope scope, LessonRecord row, CancellationToken ct)
    {
        lock (gate)
        {
            if (lessons.Any(pair => pair.Row.LessonId == row.LessonId))
                return Task.FromResult(false);
            lessons.Add((scope, row));
            return Task.FromResult(true);
        }
    }

    public Task<IReadOnlyList<PredictionRecord>> PredictionsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(predictions, scope, row => row.CreatedAt));

    public Task<IReadOnlyList<ResultRecord>> ResultsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(results, scope, row => row.RecordedAt));

    public Task<IReadOnlyList<ReconciliationRecord>> ReconciliationsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(reconciliations, scope, row => row.ComputedAt));

    public Task<IReadOnlyList<LessonRecord>> LessonsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) => Task.FromResult(Read(lessons, scope, row => row.CreatedAt));

    public Task<IReadOnlyList<BenchmarkRow>> BenchmarksAsync(
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    )
    {
        lock (gate)
            return Task.FromResult<IReadOnlyList<BenchmarkRow>>(
                benchmarks
                    .Where(row =>
                        row.Domain == domain
                        && row.Metric == metric
                        && (
                            row.City is null
                            || string.Equals(row.City, city, StringComparison.OrdinalIgnoreCase)
                        )
                    )
                    .ToArray()
            );
    }

    private IReadOnlyList<T> Read<T>(
        List<(LedgerScope Scope, T Row)> rows,
        LedgerScope scope,
        Func<T, DateTimeOffset> order
    )
    {
        lock (gate)
            return rows.Where(pair => pair.Scope == scope)
                .Select(pair => pair.Row)
                .OrderBy(order)
                .ToArray();
    }
}

public sealed class PostgresLedgerStore(string connectionString) : ILedgerStore
{
    private async Task<T> InScopeAsync<T>(
        LedgerScope scope,
        Func<NpgsqlConnection, NpgsqlTransaction, Task<T>> work,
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
            var value = await work(connection, transaction);
            await transaction.CommitAsync(ct);
            return value;
        }
    }

    private static NpgsqlCommand Command(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        string sql,
        LedgerScope scope
    )
    {
        var command = new NpgsqlCommand(sql, connection, transaction);
        command.Parameters.AddWithValue("t", scope.TenantId);
        command.Parameters.AddWithValue("r", scope.RelationshipId);
        return command;
    }

    public Task<bool> AddPredictionAsync(
        LedgerScope scope,
        PredictionRecord row,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_predictions (prediction_id, tenant_id, relationship_id, skill_id, skill_version, operation, invocation_id, metric, low, high, unit, confidence, horizon_days, basis, created_at) "
                        + "VALUES (@id,@t,@r,@skill,@ver,@op,@inv,@metric,@low,@high,@unit,@conf,@horizon,@basis::jsonb,@at) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.PredictionId);
                insert.Parameters.AddWithValue("skill", row.SkillId);
                insert.Parameters.AddWithValue("ver", (object?)row.SkillVersion ?? DBNull.Value);
                insert.Parameters.AddWithValue("op", (object?)row.Operation ?? DBNull.Value);
                insert.Parameters.AddWithValue("inv", (object?)row.InvocationId ?? DBNull.Value);
                insert.Parameters.AddWithValue("metric", row.Metric);
                insert.Parameters.AddWithValue("low", row.Low);
                insert.Parameters.AddWithValue("high", row.High);
                insert.Parameters.AddWithValue("unit", row.Unit);
                insert.Parameters.AddWithValue("conf", row.Confidence);
                insert.Parameters.AddWithValue("horizon", row.HorizonDays);
                insert.Parameters.AddWithValue("basis", JsonSerializer.Serialize(row.Basis));
                insert.Parameters.AddWithValue("at", row.CreatedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<bool> AddResultAsync(LedgerScope scope, ResultRecord row, CancellationToken ct) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_results (result_id, tenant_id, relationship_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation, prediction_missing, recorded_at) "
                        + "VALUES (@id,@t,@r,@event,@seq,@metric,@value,@unit,@at,@source,@work,@evidence,@deriv,@missing,@rec) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.ResultId);
                insert.Parameters.AddWithValue("event", row.EventId);
                insert.Parameters.AddWithValue("seq", row.Sequence);
                insert.Parameters.AddWithValue("metric", row.Metric);
                insert.Parameters.AddWithValue("value", row.Value);
                insert.Parameters.AddWithValue("unit", row.Unit);
                insert.Parameters.AddWithValue("at", row.MeasuredAt);
                insert.Parameters.AddWithValue("source", row.Source);
                insert.Parameters.AddWithValue("work", row.WorkItemId);
                insert.Parameters.AddWithValue("evidence", row.EvidenceId);
                insert.Parameters.AddWithValue("deriv", row.Derivation);
                insert.Parameters.AddWithValue("missing", row.PredictionMissing);
                insert.Parameters.AddWithValue("rec", row.RecordedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<bool> AddReconciliationAsync(
        LedgerScope scope,
        ReconciliationRecord row,
        CancellationToken ct
    ) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_reconciliations (reconciliation_id, tenant_id, relationship_id, prediction_id, result_id, in_range, error_size, computed_at) "
                        + "VALUES (@id,@t,@r,@prediction,@result,@in,@err,@at) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.ReconciliationId);
                insert.Parameters.AddWithValue("prediction", row.PredictionId);
                insert.Parameters.AddWithValue("result", row.ResultId);
                insert.Parameters.AddWithValue("in", row.InRange);
                insert.Parameters.AddWithValue("err", row.ErrorSize);
                insert.Parameters.AddWithValue("at", row.ComputedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<bool> AddLessonAsync(LedgerScope scope, LessonRecord row, CancellationToken ct) =>
        InScopeAsync(
            scope,
            async (connection, transaction) =>
            {
                await using var insert = Command(
                    connection,
                    transaction,
                    "INSERT INTO business.ledger_lessons (lesson_id, tenant_id, relationship_id, skill_id, lesson_text, hypothesis, outcome, created_from_reconciliation_id, created_at) "
                        + "VALUES (@id,@t,@r,@skill,@text,@hyp,@out,@rec,@at) ON CONFLICT DO NOTHING",
                    scope
                );
                insert.Parameters.AddWithValue("id", row.LessonId);
                insert.Parameters.AddWithValue("skill", row.SkillId);
                insert.Parameters.AddWithValue("text", row.Text);
                insert.Parameters.AddWithValue("hyp", (object?)row.Hypothesis ?? DBNull.Value);
                insert.Parameters.AddWithValue("out", (object?)row.Outcome ?? DBNull.Value);
                insert.Parameters.AddWithValue(
                    "rec",
                    (object?)row.CreatedFromReconciliationId ?? DBNull.Value
                );
                insert.Parameters.AddWithValue("at", row.CreatedAt);
                return await insert.ExecuteNonQueryAsync(ct) > 0;
            },
            ct
        );

    public Task<IReadOnlyList<PredictionRecord>> PredictionsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<PredictionRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT prediction_id, skill_id, skill_version, operation, invocation_id, metric, low, high, unit, confidence, horizon_days, basis::text, created_at "
                        + "FROM business.ledger_predictions WHERE tenant_id=@t AND relationship_id=@r ORDER BY created_at, prediction_id",
                    scope
                );
                var rows = new List<PredictionRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new PredictionRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.IsDBNull(2) ? null : reader.GetString(2),
                            reader.IsDBNull(3) ? null : reader.GetString(3),
                            reader.IsDBNull(4) ? null : reader.GetString(4),
                            reader.GetString(5),
                            reader.GetDecimal(6),
                            reader.GetDecimal(7),
                            reader.GetString(8),
                            reader.GetString(9),
                            reader.GetInt32(10),
                            JsonSerializer.Deserialize<string[]>(reader.GetString(11)) ?? [],
                            reader.GetFieldValue<DateTimeOffset>(12)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<ResultRecord>> ResultsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<ResultRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT result_id, event_id, sequence, metric, value, unit, measured_at, source, work_item_id, evidence_id, derivation, prediction_missing, recorded_at "
                        + "FROM business.ledger_results WHERE tenant_id=@t AND relationship_id=@r ORDER BY recorded_at, result_id",
                    scope
                );
                var rows = new List<ResultRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new ResultRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetInt64(2),
                            reader.GetString(3),
                            reader.GetDecimal(4),
                            reader.GetString(5),
                            reader.GetFieldValue<DateTimeOffset>(6),
                            reader.GetString(7),
                            reader.GetString(8),
                            reader.GetString(9),
                            reader.GetString(10),
                            reader.GetBoolean(11),
                            reader.GetFieldValue<DateTimeOffset>(12)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<ReconciliationRecord>> ReconciliationsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<ReconciliationRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT reconciliation_id, prediction_id, result_id, in_range, error_size, computed_at "
                        + "FROM business.ledger_reconciliations WHERE tenant_id=@t AND relationship_id=@r ORDER BY computed_at, reconciliation_id",
                    scope
                );
                var rows = new List<ReconciliationRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new ReconciliationRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetString(2),
                            reader.GetBoolean(3),
                            reader.GetDecimal(4),
                            reader.GetFieldValue<DateTimeOffset>(5)
                        )
                    );
                return rows;
            },
            ct
        );

    public Task<IReadOnlyList<LessonRecord>> LessonsAsync(
        LedgerScope scope,
        CancellationToken ct
    ) =>
        InScopeAsync<IReadOnlyList<LessonRecord>>(
            scope,
            async (connection, transaction) =>
            {
                await using var select = Command(
                    connection,
                    transaction,
                    "SELECT lesson_id, skill_id, lesson_text, hypothesis, outcome, created_from_reconciliation_id, created_at "
                        + "FROM business.ledger_lessons WHERE tenant_id=@t AND relationship_id=@r ORDER BY created_at, lesson_id",
                    scope
                );
                var rows = new List<LessonRecord>();
                await using var reader = await select.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    rows.Add(
                        new LessonRecord(
                            reader.GetString(0),
                            reader.GetString(1),
                            reader.GetString(2),
                            reader.IsDBNull(3) ? null : reader.GetString(3),
                            reader.IsDBNull(4) ? null : reader.GetString(4),
                            reader.IsDBNull(5) ? null : reader.GetString(5),
                            reader.GetFieldValue<DateTimeOffset>(6)
                        )
                    );
                return rows;
            },
            ct
        );

    public async Task<IReadOnlyList<BenchmarkRow>> BenchmarksAsync(
        string domain,
        string? city,
        string metric,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var select = new NpgsqlCommand(
            "SELECT domain, city, metric, value_low, value_high, value_text, source, source_date, retrieved_at FROM business.benchmarks "
                + "WHERE domain=@d AND metric=@m AND (city IS NULL OR lower(city)=lower(@c)) ORDER BY source_date DESC, source",
            connection
        );
        select.Parameters.AddWithValue("d", domain);
        select.Parameters.AddWithValue("m", metric);
        select.Parameters.AddWithValue("c", (object?)city ?? DBNull.Value);
        var rows = new List<BenchmarkRow>();
        await using var reader = await select.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(
                new BenchmarkRow(
                    reader.GetString(0),
                    reader.IsDBNull(1) ? null : reader.GetString(1),
                    reader.GetString(2),
                    reader.IsDBNull(3) ? null : reader.GetDecimal(3),
                    reader.IsDBNull(4) ? null : reader.GetDecimal(4),
                    reader.GetString(5),
                    reader.GetString(6),
                    DateOnly.FromDateTime(reader.GetDateTime(7)),
                    reader.GetFieldValue<DateTimeOffset>(8)
                )
            );
        return rows;
    }
}
