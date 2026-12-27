// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R001, WC231-R003, WC231-R004, WC231-R005, WC231-R006, WC231-R012
// Constitutional basis: C-023, C-059, C-063, C-078, FD-21, FD-22, ADR-068 Amendment 1
// Synthetic data only: a throwaway PostgreSQL with the real migrations, replayed once to prove they are idempotent.

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc231Database : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-05-retention-and-erasure.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc231-01-lesson-payload-erasure-and-consent-events.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc231-02-lesson-payload-store-erasure-and-consent-gate.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("wc231")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app; CREATE SCHEMA payload_store;"
        );
        foreach (var migration in Migrations)
        {
            var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(migration));
            await ExecuteAsync(sql);
            await ExecuteAsync(sql);
        }
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    public async Task<object?> AsAppAsync(Guid tenant, Guid relationship, string sql)
    {
        await using var connection = new NpgsqlConnection(App);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var scope = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true), set_config('app.current_relationship_id', @r, true)",
                connection,
                transaction
            )
        )
        {
            scope.Parameters.AddWithValue("t", tenant.ToString("D"));
            scope.Parameters.AddWithValue("r", relationship.ToString("D"));
            await scope.ExecuteNonQueryAsync();
        }
        await using var command = new NpgsqlCommand(sql, connection, transaction);
        var result = await command.ExecuteScalarAsync();
        await transaction.CommitAsync();
        return result;
    }
}

public sealed class Wc231LessonStorageTests(Wc231Database database) : IClassFixture<Wc231Database>
{
    private static LedgerScope NewScope() => new(Guid.NewGuid(), Guid.NewGuid());

    private static LessonRecord NewLesson(string text = "Reels at 7pm got more saves") =>
        new(
            "ls_" + Guid.NewGuid().ToString("N")[..12],
            "SKILL",
            text,
            "timing matters",
            "saves up",
            null,
            DateTimeOffset.UtcNow
        );

    private PostgresLedgerStore Store() => new(database.App, lessonPayloadStore: true);

    private Task<object?> Owner(string sql) => database.ExecuteAsync(sql);

    [Fact]
    public async Task Lesson_text_and_digest_live_only_in_the_payload_and_the_ledger_row_holds_a_random_reference()
    {
        var scope = NewScope();
        var lesson = NewLesson();
        Assert.True(await Store().AddLessonAsync(scope, lesson, default));
        Assert.False(await Store().AddLessonAsync(scope, lesson, default));

        Assert.Equal(
            1L,
            await Owner(
                $"SELECT count(*) FROM business.ledger_lessons WHERE lesson_id='{lesson.LessonId}' AND lesson_text IS NULL AND hypothesis IS NULL AND outcome IS NULL AND payload_ref_id IS NOT NULL"
            )
        );
        Assert.Equal(
            1L,
            await Owner(
                $"SELECT count(*) FROM payload_store.lesson_payloads WHERE lesson_id='{lesson.LessonId}' AND lesson_text='{lesson.Text}' AND length(text_digest)=64"
            )
        );
        var read = Assert.Single(await Store().LessonsAsync(scope, default));
        Assert.Equal((lesson.Text, lesson.Hypothesis, lesson.Outcome), (read.Text, read.Hypothesis, read.Outcome));
    }

    [Fact]
    public async Task Selective_erasure_empties_the_payload_once_keeps_the_ledger_row_and_shows_erased_in_the_export()
    {
        var scope = NewScope();
        var keep = NewLesson("keep this");
        var erase = NewLesson("erase this");
        await Store().AddLessonAsync(scope, keep, default);
        await Store().AddLessonAsync(scope, erase, default);

        Assert.Equal("ERASED", await Store().EraseLessonAsync(scope, erase.LessonId, "CUSTOMER_REQUEST", "owner", default));
        Assert.Equal("ALREADY_ERASED", await Store().EraseLessonAsync(scope, erase.LessonId, "CUSTOMER_REQUEST", "owner", default));
        Assert.Equal("NOT_FOUND", await Store().EraseLessonAsync(scope, "ls_missing00000", "CUSTOMER_REQUEST", "owner", default));

        Assert.Equal(keep.LessonId, Assert.Single(await Store().LessonsAsync(scope, default)).LessonId);
        var export = await Store().LessonsForExportAsync(scope, default);
        Assert.Equal(2, export.Count);
        var erased = export.Single(row => row.LessonId == erase.LessonId);
        Assert.True(erased.Erased);
        Assert.Equal((string.Empty, null, null), (erased.Text, erased.Hypothesis, erased.Outcome));
        Assert.Equal(
            1L,
            await Owner(
                $"SELECT count(*) FROM payload_store.lesson_payloads WHERE lesson_id='{erase.LessonId}' AND erased_at IS NOT NULL AND lesson_text IS NULL AND text_digest IS NULL"
            )
        );
        Assert.Equal(1L, await Owner($"SELECT count(*) FROM business.ledger_lesson_erasure_events WHERE lesson_id='{erase.LessonId}'"));
        Assert.Equal(1L, await Owner($"SELECT count(*) FROM business.ledger_lessons WHERE lesson_id='{erase.LessonId}'"));
    }

    [Fact]
    public async Task One_relationship_cannot_erase_or_read_another_relationships_lesson()
    {
        var owner = NewScope();
        var other = new LedgerScope(owner.TenantId, Guid.NewGuid());
        var lesson = NewLesson();
        await Store().AddLessonAsync(owner, lesson, default);

        Assert.Equal("NOT_FOUND", await Store().EraseLessonAsync(other, lesson.LessonId, "CUSTOMER_REQUEST", "x", default));
        Assert.Empty(await Store().LessonsAsync(other, default));
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                other.TenantId,
                other.RelationshipId,
                $"SELECT business.wc231_erase_lesson('{owner.TenantId}','{owner.RelationshipId}','{lesson.LessonId}','CUSTOMER_REQUEST','x')"
            )
        );
        Assert.Equal("42501", refused.SqlState);
        Assert.Single(await Store().LessonsAsync(owner, default));
    }

    [Fact]
    public async Task The_application_role_cannot_rewrite_a_payload_or_switch_the_consent_gate()
    {
        var scope = NewScope();
        var lesson = NewLesson();
        await Store().AddLessonAsync(scope, lesson, default);
        foreach (var sql in new[]
        {
            "UPDATE payload_store.lesson_payloads SET lesson_text='changed'",
            "DELETE FROM payload_store.lesson_payloads",
            "SELECT business.wc231_set_consent_gate(true)",
        })
        {
            var refused = await Assert.ThrowsAsync<PostgresException>(() => database.AsAppAsync(scope.TenantId, scope.RelationshipId, sql));
            Assert.Equal("42501", refused.SqlState);
        }
        Assert.Equal(lesson.Text, Assert.Single(await Store().LessonsAsync(scope, default)).Text);
    }

    [Fact]
    public async Task The_consent_gate_fails_closed_when_on_hides_and_refuses_after_withdrawal_and_still_lets_the_owner_erase()
    {
        var scope = NewScope();
        var before = NewLesson("written before the gate");
        await Store().AddLessonAsync(scope, before, default);
        Assert.Single(await Store().LessonsAsync(scope, default)); // gate off: an existing relationship is not broken

        await Owner("SELECT business.wc231_set_consent_gate(true)");
        try
        {
            Assert.Empty(await Store().LessonsAsync(scope, default)); // no consent event: fail closed
            Assert.False(await Store().AddLessonAsync(scope, NewLesson(), default));

            await Store().RecordLearningConsentAsync(scope, "GRANTED", "owner", default);
            Assert.Single(await Store().LessonsAsync(scope, default));
            Assert.True(await Store().AddLessonAsync(scope, NewLesson("after consent"), default));

            await Store().RecordLearningConsentAsync(scope, "WITHDRAWN", "owner", default);
            Assert.Empty(await Store().LessonsAsync(scope, default));
            Assert.False(await Store().AddLessonAsync(scope, NewLesson(), default));
            Assert.Equal("ERASED", await Store().EraseLessonAsync(scope, before.LessonId, "CONSENT_WITHDRAWN", "owner", default));

            var events = await Store().LearningConsentEventsAsync(scope, default);
            Assert.Equal(new[] { "GRANTED", "WITHDRAWN" }, events.Select(e => e.State));
            Assert.True(events[1].Epoch > events[0].Epoch);
        }
        finally
        {
            await Owner("SELECT business.wc231_set_consent_gate(false)");
        }
    }

    [Fact]
    public async Task Whole_relationship_erasure_leaves_no_orphan_payload_or_erasure_event()
    {
        var scope = NewScope();
        var lesson = NewLesson();
        await Store().AddLessonAsync(scope, lesson, default);
        await Store().EraseLessonAsync(scope, lesson.LessonId, "CUSTOMER_REQUEST", "owner", default);
        var live = NewLesson("live");
        await Store().AddLessonAsync(scope, live, default);

        await database.AsAppAsync(
            scope.TenantId,
            scope.RelationshipId,
            $"SELECT business.wc213_erase_relationship('{scope.TenantId}','{scope.RelationshipId}','owner_request', now())"
        );

        Assert.Equal(0L, await Owner($"SELECT count(*) FROM business.ledger_lessons WHERE relationship_id='{scope.RelationshipId}'"));
        Assert.Equal(0L, await Owner($"SELECT count(*) FROM payload_store.lesson_payloads WHERE relationship_id='{scope.RelationshipId}'"));
        Assert.Equal(0L, await Owner($"SELECT count(*) FROM business.ledger_lesson_erasure_events WHERE relationship_id='{scope.RelationshipId}'"));
    }
}
