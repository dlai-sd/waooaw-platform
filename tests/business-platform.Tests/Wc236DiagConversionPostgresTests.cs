// Architecture-Asset: as-implemented-reference-architecture.md#12.3 | finding F9 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
// WC-236 diagnostic batch 3 (Business Platform): "a trial customer hires the professional after completing profiling". CHARACTERISATION tests.
// Each test asserts the ACTUAL behaviour of the UNCHANGED code and records the PREDICTION (reference architecture section 12.3) and the INVARIANT
// it relates to. Select with: dotnet test --filter "FullyQualifiedName~Wc236DiagConversion".
//
// Interpretation rules applied: a link row is not memory consumed by the professional; stored understanding is not consumed understanding; a hire
// relationship existing is not the hired professional being able to act. Each test records what the customer experiences, what is lost or re-asked.
//
// Levels: the REAL TrialHireLinkService, TrialHireContinuityService, EfTrialBindingLookup, StorePreviewSource, EfStoredDeclarationReader,
// PostgresTrialHireLinkStore, PostgresCarryOverStore, PostgresTrialRetentionStore, PostgresContextFactStore, ContextReadService and
// ContextSnapshotBuilder over REAL PostgreSQL. The EF model creates the relationship and conversation tables; the REAL init files
// 99zzzzzzzz-wc213-03 (context_facts, with its CHECK constraints and append-only trigger) and 99zzzzzzzz-wc220-03 (trial_hire_links,
// trial_carry_over_links, trial_retention) are applied. The connecting role is a superuser, so row-level security is bypassed.
// Substitutions: the Billing reader (external), the Agent Operation store and the observation source (empty in-memory twins: nothing is
// written to them in the scenarios), the improvement ledger (in-memory twin) and the trial erasure (recorded, not run).
// Database: WC236_DIAG_NPGSQL (an Npgsql connection string to a throwaway server's superuser) or, when unset, a Testcontainers PostgreSQL.
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Options;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;
using Kits = Waooaw.BusinessPlatform.Tests.TrialEndHire;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc236DiagConversionFixture : IAsyncLifetime
{
    private PostgreSqlContainer? _container;
    private string _admin = string.Empty;
    public string DatabaseName { get; } = "wc236_conv_" + Guid.NewGuid().ToString("N");

    public string ConnectionFor()
    {
        var builder = new NpgsqlConnectionStringBuilder(_admin) { Database = DatabaseName };
        return builder.ConnectionString;
    }

    public async Task InitializeAsync()
    {
        var configured = Environment.GetEnvironmentVariable("WC236_DIAG_NPGSQL");
        if (string.IsNullOrWhiteSpace(configured))
        {
            _container = new PostgreSqlBuilder("pgvector/pgvector:pg16").Build();
            await _container.StartAsync();
            configured = _container.GetConnectionString();
        }
        _admin = configured;
        await using (var admin = new NpgsqlConnection(_admin))
        {
            await admin.OpenAsync();
            await ExecuteAsync(
                admin,
                """
                DO $roles$ DECLARE r text;
                BEGIN
                  FOREACH r IN ARRAY ARRAY['bp_owner','business_app'] LOOP
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOBYPASSRLS', r); END IF;
                  END LOOP;
                END $roles$;
                """
            );
            await ExecuteAsync(admin, $"CREATE DATABASE {DatabaseName}");
        }
        await using var db = new NpgsqlConnection(ConnectionFor());
        await db.OpenAsync();
        await using (
            var relationships = new EmploymentRelationshipDbContext(
                new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                    .UseNpgsql(ConnectionFor())
                    .Options
            )
        )
            await ExecuteAsync(db, relationships.Database.GenerateCreateScript());
        await using (
            var conversations = new ConversationStoreDbContext(
                new DbContextOptionsBuilder<ConversationStoreDbContext>()
                    .UseNpgsql(ConnectionFor())
                    .Options
            )
        )
            await ExecuteAsync(db, conversations.Database.GenerateCreateScript());
        await ExecuteAsync(
            db,
            "GRANT ALL ON SCHEMA business TO bp_owner; GRANT USAGE ON SCHEMA business TO business_app;"
        );
        foreach (
            var file in new[]
            {
                "99zzzzzzzz-wc213-03-context-facts.sql",
                "99zzzzzzzz-wc220-03-bp-trial-end-hire.sql",
            }
        )
            await ExecuteAsync(
                db,
                await File.ReadAllTextAsync(
                    RepositoryPaths.Resolve($"infrastructure/postgres/init/{file}")
                )
            );
    }

    public async Task DisposeAsync()
    {
        NpgsqlConnection.ClearAllPools();
        await using (var admin = new NpgsqlConnection(_admin))
        {
            await admin.OpenAsync();
            await ExecuteAsync(admin, $"DROP DATABASE IF EXISTS {DatabaseName} WITH (FORCE)");
        }
        if (_container is not null)
            await _container.DisposeAsync();
    }

    public static async Task ExecuteAsync(NpgsqlConnection connection, string sql)
    {
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }
}

public abstract class Wc236ConvBase(Wc236DiagConversionFixture db)
{
    protected Wc236DiagConversionFixture Db { get; } = db;
    protected static readonly DateTimeOffset Now = new(2027, 1, 1, 9, 0, 0, TimeSpan.Zero);
    protected const string ProfessionalType = "DIGITAL_MARKETING_LOCAL_SERVICE";

    protected sealed class Factory<T>(DbContextOptions<T> options) : IDbContextFactory<T>
        where T : DbContext
    {
        public T CreateDbContext() => (T)Activator.CreateInstance(typeof(T), options)!;
    }

    protected Factory<EmploymentRelationshipDbContext> RelationshipFactory() =>
        new(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(Db.ConnectionFor())
                .Options
        );

    protected Factory<ConversationStoreDbContext> ConversationFactory() =>
        new(
            new DbContextOptionsBuilder<ConversationStoreDbContext>()
                .UseNpgsql(Db.ConnectionFor())
                .Options
        );

    protected sealed class NoGoals : IGoalBaselineSource
    {
        public Task<GoalBaseline?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            string skillId,
            CancellationToken ct
        ) => Task.FromResult<GoalBaseline?>(null);
    }

    /// <summary>The services of the carry-over path over real Postgres stores; the Billing reader is the only external substitute.</summary>
    internal sealed class Path
    {
        public required Kits.FakeBilling Billing { get; init; }
        public required Kits.MemoryFunnel Funnel { get; init; }
        public required InMemoryLedgerStore Ledger { get; init; }
        public required IContextFactStore Facts { get; init; }
        public required ITrialHireLinkStore Links { get; init; }
        public required ICarryOverStore Carry { get; init; }
        public required TrialHireLinkService Link { get; init; }
        public required TrialHireContinuityService Continuity { get; init; }
    }

    internal Path BuildPath(
        IContextFactStore? facts = null,
        InMemoryLedgerStore? ledger = null,
        Kits.FakeBilling? billing = null,
        Kits.MemoryFunnel? funnel = null
    )
    {
        var connection = Db.ConnectionFor();
        var clock = new Wc225Clock(Now);
        billing ??= new Kits.FakeBilling();
        funnel ??= new Kits.MemoryFunnel();
        ledger ??= new InMemoryLedgerStore();
        facts ??= new PostgresContextFactStore(connection);
        var links = new PostgresTrialHireLinkStore(connection);
        var carry = new PostgresCarryOverStore(connection);
        return new Path
        {
            Billing = billing,
            Funnel = funnel,
            Ledger = ledger,
            Facts = facts,
            Links = links,
            Carry = carry,
            Link = new TrialHireLinkService(
                new EfTrialBindingLookup(RelationshipFactory()),
                billing,
                new PostgresTrialRetentionStore(connection),
                links,
                carry,
                facts,
                ledger,
                new StorePreviewSource(ConversationFactory()),
                new TrialFunnelService(
                    funnel,
                    Kits.Kit.Config((TrialEndHireSwitches.FunnelKey, "true")),
                    clock
                ),
                Kits.Kit.Retention(90),
                Kits.Kit.Config(),
                clock
            ),
            Continuity = new TrialHireContinuityService(
                links,
                carry,
                new EfStoredDeclarationReader(ConversationFactory())
            ),
        };
    }

    protected async Task SeedRelationshipAsync(
        Guid tenant,
        Guid relationship,
        EmploymentRelationshipState state,
        Guid? trialId = null,
        DateTimeOffset? trialExpiresAt = null,
        string bindingStatus = "ACTIVE",
        string version = "1.0.0"
    )
    {
        var participant = Guid.NewGuid();
        await using var db = RelationshipFactory().CreateDbContext();
        db.EmploymentRelationships.Add(
            new EmploymentRelationship
            {
                TenantId = tenant,
                RelationshipId = relationship,
                InitiatingParticipantId = participant,
                EvaluationIntentId = Guid.NewGuid(),
                ProfessionalType = ProfessionalType,
                ProfessionalVersion = version,
                State = state,
            }
        );
        db.RelationshipParticipants.Add(
            new RelationshipParticipant
            {
                TenantId = tenant,
                RelationshipId = relationship,
                ParticipantId = participant,
                Role =
                    trialId is null
                        ? RelationshipParticipantRole.Employer
                        : RelationshipParticipantRole.Evaluator,
                BoundEvidenceId = Guid.NewGuid(),
            }
        );
        if (trialId is not null)
            db.RelationshipTrialBindings.Add(
                new RelationshipTrialBinding
                {
                    TenantId = tenant,
                    RelationshipId = relationship,
                    CustomerId = tenant,
                    CorrelationId = Guid.NewGuid(),
                    TrialId = trialId,
                    StartsAt = (trialExpiresAt ?? Now.AddDays(10)).AddDays(-14),
                    ExpiresAt = trialExpiresAt ?? Now.AddDays(10),
                    Status = bindingStatus,
                }
            );
        await db.SaveChangesAsync();
    }

    protected static ContextFact Fact(
        string key,
        string provenance,
        object value,
        string evidence,
        DateTimeOffset observedAt,
        bool google = false,
        int? retentionDays = null,
        DateTimeOffset? expiresAt = null,
        string? sourceRef = null
    ) =>
        new(
            key,
            provenance,
            JsonSerializer.SerializeToElement(value),
            evidence,
            observedAt,
            google,
            retentionDays,
            expiresAt,
            sourceRef
        );

    protected async Task AppendAsync(Guid tenant, Guid relationship, ContextFact fact) =>
        Assert.True(
            await new PostgresContextFactStore(Db.ConnectionFor()).AppendAsync(
                tenant,
                relationship,
                fact,
                fact.Provenance == ContextProvenance.Said ? "OWNER_CHAT" : "PLATFORM",
                Now.AddDays(-1),
                default
            )
        );

    protected async Task DeclareAsync(
        Guid tenant,
        Guid relationship,
        Guid conversation,
        IEnumerable<(string Kind, string OutputId, DateTimeOffset At, string? PieceStates)> rows
    )
    {
        // Foreign keys to conversation and execution rows are not the mechanism under test: this one seeding connection relaxes them.
        var seed = new NpgsqlConnectionStringBuilder(Db.ConnectionFor())
        {
            Options = "-c session_replication_role=replica",
        };
        await using var context = new ConversationStoreDbContext(
            new DbContextOptionsBuilder<ConversationStoreDbContext>()
                .UseNpgsql(seed.ConnectionString)
                .Options
        );
        var sequence = 0L;
        foreach (var row in rows)
            context.OutputDeclarations.Add(
                new ConversationOutputDeclaration
                {
                    TenantId = tenant,
                    RelationshipId = relationship,
                    ConversationId = conversation,
                    ExecutionId = Guid.NewGuid(),
                    Sequence = ++sequence,
                    OutputId = row.OutputId,
                    ComponentId = row.Kind.ToLowerInvariant(),
                    ComponentKind = row.Kind,
                    DeclarationJson = "{}",
                    PieceStatesJson = row.PieceStates,
                    DeclaredAt = row.At,
                }
            );
        await context.SaveChangesAsync();
    }

    protected async Task<List<object?[]>> RowsAsync(string sql, params (string Name, object Value)[] args)
    {
        await using var connection = new NpgsqlConnection(Db.ConnectionFor());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        foreach (var (name, value) in args)
            command.Parameters.AddWithValue(name, value);
        var rows = new List<object?[]>();
        await using var reader = await command.ExecuteReaderAsync();
        while (await reader.ReadAsync())
        {
            var row = new object?[reader.FieldCount];
            reader.GetValues(row!);
            rows.Add(row.Select(value => value is DBNull ? null : value).ToArray());
        }
        return rows;
    }

    protected async Task<long> CountAsync(string sql, params (string Name, object Value)[] args) =>
        Convert.ToInt64((await RowsAsync(sql, args))[0][0]);

    protected static async Task SeedLessonAsync(
        InMemoryLedgerStore store,
        Guid tenant,
        Guid relationship,
        string name
    )
    {
        var scope = new LedgerScope(tenant, relationship);
        var at = Now.AddDays(-3);
        await store.AddResultAsync(
            scope,
            new ResultRecord(
                $"rs_{name}",
                $"ev_{name}",
                1,
                "m",
                1m,
                "u",
                at,
                "platform",
                "w",
                "e",
                ResultDerivations.Independent,
                false,
                at
            ),
            default
        );
        await store.AddReconciliationAsync(
            scope,
            new ReconciliationRecord($"rc_{name}", "pr", $"rs_{name}", true, 0m, at),
            default
        );
        await store.AddLessonAsync(
            scope,
            new LessonRecord($"ls_{name}", "SKILL_ONE", $"line {name}", null, null, $"rc_{name}", at),
            default
        );
    }

    protected static string[] SourceFilesContaining(string directory, params string[] tokens)
    {
        var root = System.IO.Path.Combine(RepositoryPaths.Root(), directory);
        return Directory
            .EnumerateFiles(root, "*.cs", SearchOption.AllDirectories)
            .Where(file =>
            {
                var text = File.ReadAllText(file);
                return tokens.Any(token => text.Contains(token, StringComparison.Ordinal));
            })
            .Select(file => System.IO.Path.GetRelativePath(root, file).Replace('\\', '/'))
            .OrderBy(file => file, StringComparer.Ordinal)
            .ToArray();
    }

    /// <summary>A trial with its own conversation, a stored picture and lessons, ready to be hired from.</summary>
    internal sealed record TrialPicture(
        Guid Tenant,
        Guid TrialRelationship,
        Guid TrialId,
        Guid Conversation,
        InMemoryLedgerStore Ledger
    );

    internal async Task<TrialPicture> SeedTrialPictureAsync(
        DateTimeOffset? trialExpiresAt = null,
        int extraFacts = 0
    )
    {
        var tenant = Guid.NewGuid();
        var trialRelationship = Guid.NewGuid();
        var trialId = Guid.NewGuid();
        var conversation = Guid.NewGuid();
        await SeedRelationshipAsync(
            tenant,
            trialRelationship,
            EmploymentRelationshipState.TrialActive,
            trialId,
            trialExpiresAt ?? Now.AddDays(5)
        );
        // SAID: the owner's own words, old or new. OBSERVED fresh and stale (30-day rule). Google-derived. A statement the owner later retracted.
        await AppendAsync(tenant, trialRelationship, Fact("business.name", "SAID", new { text = "Sharma Dental" }, "msg:1", Now.AddDays(-5)));
        await AppendAsync(tenant, trialRelationship, Fact("business.location", "SAID", new { text = "Baner, Pune" }, "msg:2", Now.AddDays(-400)));
        await AppendAsync(tenant, trialRelationship, Fact("site.hours", "OBSERVED", new { text = "9 to 6" }, "obs:hours", Now.AddDays(-10), sourceRef: "observation:abc"));
        await AppendAsync(tenant, trialRelationship, Fact("site.services", "OBSERVED", new { text = "scaling" }, "obs:services", Now.AddDays(-45)));
        await AppendAsync(tenant, trialRelationship, Fact("google.rating", "OBSERVED", new { text = "4.6" }, "obs:rating", Now.AddDays(-2), google: true, retentionDays: 30, expiresAt: Now.AddDays(20)));
        await AppendAsync(tenant, trialRelationship, Fact("owner.nickname", "SAID", new { text = "Bob" }, "msg:3", Now.AddDays(-20)));
        await AppendAsync(tenant, trialRelationship, Fact("owner.nickname", "SAID", new { retracted = true }, "msg:4", Now.AddDays(-19)));
        for (var i = 0; i < extraFacts; i++)
            await AppendAsync(tenant, trialRelationship, Fact($"extra.fact_{i:D3}", "SAID", new { text = "x" + i }, $"msg:x{i}", Now.AddDays(-2)));
        await DeclareAsync(
            tenant,
            trialRelationship,
            conversation,
            [
                ("PREVIEW", "out_p1", Now.AddDays(-4), null),
                ("PLAN", "out_plan", Now.AddDays(-3), null),
                ("WEBSITE_PREVIEW", "out_wp", Now.AddDays(-3), null),
                ("MARKET_SNAPSHOT", "out_snap", Now.AddDays(-3), null),
                ("PUZZLE", "out_puzzle", Now.AddDays(-2), """{"business_name":{"state":"CONFIRMED","value":"Sharma Dental"}}"""),
                ("PROFILE", "out_profile", Now.AddDays(-2), null),
                ("GOALS", "out_goals", Now.AddDays(-1), null),
            ]
        );
        var ledger = new InMemoryLedgerStore();
        await SeedLessonAsync(ledger, tenant, trialRelationship, "one");
        await SeedLessonAsync(ledger, tenant, trialRelationship, "two");
        return new TrialPicture(tenant, trialRelationship, trialId, conversation, ledger);
    }

    internal async Task<(Path Path, FromTrialCheck Check)> CheckAsync(TrialPicture trial, InMemoryLedgerStore? ledger = null, IContextFactStore? facts = null)
    {
        var path = BuildPath(facts, ledger ?? trial.Ledger);
        path.Billing.Status = Kits.Kit.Status(trial.TrialId, "ACTIVE", Now.AddDays(5), 5);
        var check = await path.Link.ValidateAsync(trial.Tenant, trial.TrialId, ProfessionalType, "1.0.0", default);
        Assert.True(check.Ok, check.Code);
        return (path, check);
    }
}

public sealed class Wc236DiagConversionPostgresTests(Wc236DiagConversionFixture db)
    : Wc236ConvBase(db),
        IClassFixture<Wc236DiagConversionFixture>
{
    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 1: what lands in the hire relationship
    // ------------------------------------------------------------------------------------------------------------------------------------

    // PREDICTION (12.3 Memory): SAID and fresh OBSERVED facts are copied as PLATFORM facts with provenance, evidence, observation date and expiry; source_ref
    // is not persisted; Google-derived and stale (>30 days) OBSERVED facts are not; previews, plans and lessons are references only.
    // INVARIANT: the owner's own words are not lost at conversion; a reference is not consumed memory.
    [Fact]
    public async Task S1_only_said_and_fresh_observed_facts_are_copied_as_platform_rows_and_everything_else_is_a_reference()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        await SeedRelationshipAsync(trial.Tenant, hire, EmploymentRelationshipState.Configuring);
        var (path, check) = await CheckAsync(trial);

        var report = await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);

        // SAID x4 (name, location 400 days old, nickname, retraction marker) + fresh OBSERVED hours; the stale OBSERVED and the Google fact stay out.
        Assert.Equal(new CarryOverReport(5, 3, 2, 1), report);
        var rows = await RowsAsync(
            "SELECT key, provenance, written_by, evidence_ref, observed_at, google_derived, expires_at, recorded_at FROM business.context_facts "
                + "WHERE tenant_id = @t AND relationship_id = @r ORDER BY key, evidence_ref",
            ("t", trial.Tenant),
            ("r", hire)
        );
        Assert.Equal(
            ["business.location", "business.name", "owner.nickname", "owner.nickname", "site.hours"],
            rows.Select(row => (string)row[0]!).ToArray()
        );
        // Provenance is kept, but the writer becomes PLATFORM even for words the owner said in chat (the original OWNER_CHAT writer is lost).
        Assert.All(rows, row => Assert.Equal("PLATFORM", row[2]));
        Assert.Equal(["SAID", "SAID", "SAID", "SAID", "OBSERVED"], rows.Select(row => (string)row[1]!).ToArray());
        Assert.Equal(["msg:2", "msg:1", "msg:3", "msg:4", "obs:hours"], rows.Select(row => (string)row[3]!).ToArray());
        // The observation date is the trial's own date: a fact copied on day 25 of its 30 is not refreshed, and a 400-day-old SAID fact is carried as it was.
        Assert.Equal(Now.AddDays(-400).UtcDateTime, (DateTime)rows[0][4]!);
        Assert.All(rows, row => Assert.False((bool)row[5]!));
        // source_ref is not persisted: there is no such column, so the trial's own fact also reads back with its evidence ref as its source.
        Assert.Equal(0, await CountAsync("SELECT count(*) FROM information_schema.columns WHERE table_schema = 'business' AND table_name = 'context_facts' AND column_name = 'source_ref'"));
        var trialFacts = await path.Facts.ListAsync(trial.Tenant, trial.TrialRelationship, Now, default);
        Assert.Equal("obs:hours", trialFacts.Single(fact => fact.Key == "site.hours").Source);

        // References only, never copies.
        var carried = await path.Carry.ListAsync(trial.Tenant, hire, default);
        Assert.Equal(
            [
                ("FACT", "business.location:SAID:msg:2"),
                ("FACT", "business.name:SAID:msg:1"),
                ("FACT", "owner.nickname:SAID:msg:3"),
                ("FACT", "owner.nickname:SAID:msg:4"),
                ("FACT", "site.hours:OBSERVED:obs:hours"),
                ("LESSON", "ls_one"),
                ("LESSON", "ls_two"),
                ("PREVIEW", "out_p1"),
                ("PREVIEW", "out_plan"),
                ("PREVIEW", "out_wp"),
            ],
            carried.OrderBy(item => item.Kind, StringComparer.Ordinal).ThenBy(item => item.SourceRef, StringComparer.Ordinal).ToArray()
        );
        // PUZZLE, PROFILE, GOALS and the market snapshot are not carried: the PUZZLE piece states stay in the trial conversation.
        Assert.DoesNotContain(carried, item => item.SourceRef is "out_puzzle" or "out_profile" or "out_goals" or "out_snap");
        Assert.Contains("carry_over_done", path.Funnel.Items.Select(item => item.Name));
    }

    // PREDICTION (12.3 Memory): the continuity projection returns the link, the carried references (cap 200) and the latest PUZZLE, PROFILE, PLAN, GOALS declarations as references.
    // INVARIANT: a projection of references is not memory consumed by the professional (see S5).
    [Fact]
    public async Task S1_the_continuity_projection_returns_references_and_the_latest_induction_declarations()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var (path, check) = await CheckAsync(trial);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);

        var continuity = await path.Continuity.ReadAsync(trial.Tenant, hire, default);

        Assert.True(continuity.TrialHire);
        Assert.Equal("TRIAL_CONVERSION", continuity.Link!.Kind);
        Assert.Equal(trial.TrialId, continuity.Link.SourceTrialId);
        Assert.Equal(10, continuity.Carried.Count);
        Assert.Equal(
            [("GOALS", "out_goals"), ("PLAN", "out_plan"), ("PROFILE", "out_profile"), ("PUZZLE", "out_puzzle")],
            continuity.Pieces.Select(piece => (piece.Kind, piece.OutputId)).ToArray()
        );
        Assert.All(continuity.Pieces, piece => Assert.Equal("REFERENCED_FROM_TRIAL", piece.State));
        // PLAN is both a carried PREVIEW-kind reference and a piece: the same declaration twice, as an id only.
        Assert.Contains(continuity.Carried, item => item.Kind == "PREVIEW" && item.Ref == "out_plan");
        // A hire that is not linked answers an empty continuity, not an error.
        Assert.Same(TrialHireContinuity.None, await path.Continuity.ReadAsync(trial.Tenant, Guid.NewGuid(), default));
    }

    // PREDICTION (12.3 Memory): the carried references are capped at 200 in the projection, and the preview scan looks at the 200 newest declarations only.
    // ACTUAL refinement: the cap in the projection orders by kind (FACT, LESSON, PREVIEW) so previews and lessons are cut first; the 200 newest declarations are
    // taken BEFORE the PREVIEW/PLAN filter, so a noisy trial hides older previews.
    [Fact]
    public async Task S1_the_two_caps_of_200_cut_previews_and_lessons_first_and_a_noisy_trial_hides_older_previews()
    {
        var trial = await SeedTrialPictureAsync(extraFacts: 195);
        var hire = Guid.NewGuid();
        var (path, check) = await CheckAsync(trial);
        // 100 older previews, then 150 newer non-preview declarations: the newest 200 hold only 50 of the 100 previews.
        await DeclareAsync(
            trial.Tenant,
            trial.TrialRelationship,
            Guid.NewGuid(),
            Enumerable.Range(0, 100).Select(i => ("PREVIEW", $"old_p{i:D3}", Now.AddDays(-100).AddMinutes(i), (string?)null))
                .Concat(Enumerable.Range(0, 150).Select(i => ("MARKET_SNAPSHOT", $"new_s{i:D3}", Now.AddDays(-50).AddMinutes(i), (string?)null)))
        );

        var report = await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);

        // The newest 200 declarations are the picture's 7, the 150 snapshots and only 43 of the 100 old previews: 3 + 43 preview references, not 3 + 100.
        Assert.Equal(46, report.Previews);
        Assert.Equal(200, report.Facts);
        Assert.Equal(2, report.Lessons);
        var continuity = await path.Continuity.ReadAsync(trial.Tenant, hire, default);
        Assert.Equal(TrialHireContinuityService.MaximumItems, continuity.Carried.Count);
        Assert.Equal(200, continuity.Carried.Count(item => item.Kind == "FACT"));
        Assert.DoesNotContain(continuity.Carried, item => item.Kind is "LESSON" or "PREVIEW");
        Assert.True(await CountAsync("SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h", ("h", hire)) > 200);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 2: failure windows
    // ------------------------------------------------------------------------------------------------------------------------------------

    private sealed class FlakyFacts(IContextFactStore inner, int succeedBeforeFailure) : IContextFactStore
    {
        private int _calls;

        public async Task<bool> AppendAsync(
            Guid tenantId,
            Guid relationshipId,
            ContextFact fact,
            string writtenBy,
            DateTimeOffset recordedAt,
            CancellationToken ct
        )
        {
            if (Interlocked.Increment(ref _calls) > succeedBeforeFailure)
                throw new InvalidOperationException("injected: the fact store is unavailable");
            return await inner.AppendAsync(tenantId, relationshipId, fact, writtenBy, recordedAt, ct);
        }

        public Task<IReadOnlyList<ContextFact>> ListAsync(Guid tenantId, Guid relationshipId, DateTimeOffset now, CancellationToken ct) =>
            inner.ListAsync(tenantId, relationshipId, now, ct);
    }

    // PREDICTION (12.3 Failure windows): a carry-over that throws after the link insert leaves the link with partial carry; the code comment says "retried safely" but
    // no caller re-runs it and a repeat confirm exits early; an incomplete carry-over is not healed by the acquisition path.
    // INVARIANT: a hire that says "carried from your trial" must not be silently incomplete.
    [Fact]
    public async Task S2_a_carry_over_that_throws_after_the_link_leaves_a_partial_carry_that_no_repeat_continuation_heals()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var (_, check) = await CheckAsync(trial);
        var flaky = BuildPath(new FlakyFacts(new PostgresContextFactStore(Db.ConnectionFor()), 2), trial.Ledger);

        await Assert.ThrowsAsync<InvalidOperationException>(() => flaky.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default));

        // Partial state: the link stands, two of five facts landed, no previews, no lessons, and the "carry done" event was never recorded.
        Assert.Equal(1, await CountAsync("SELECT count(*) FROM business.trial_hire_links WHERE hire_relationship_id = @h", ("h", hire)));
        Assert.Equal(2, await CountAsync("SELECT count(*) FROM business.context_facts WHERE relationship_id = @h", ("h", hire)));
        var carried = await flaky.Carry.ListAsync(trial.Tenant, hire, default);
        Assert.Equal(2, carried.Count(item => item.Kind == "FACT"));
        Assert.DoesNotContain(carried, item => item.Kind is "PREVIEW" or "LESSON");
        Assert.Contains("hire_intent_created", flaky.Funnel.Items.Select(item => item.Name));
        Assert.DoesNotContain("carry_over_done", flaky.Funnel.Items.Select(item => item.Name));
        // To the reader the hire IS a trial hire: the continuity says so with a partial list.
        var continuity = await flaky.Continuity.ReadAsync(trial.Tenant, hire, default);
        Assert.True(continuity.TrialHire);
        Assert.Equal(2, continuity.Carried.Count);

        // A repeat acquisition continuation: (a) a COMPLETED intent returns before any trial code (source order), (b) a not-COMPLETED intent
        // re-validates, and Validate refuses its own earlier link as FROM_TRIAL_ALREADY_CONVERTED.
        var repeat = await flaky.Link.ValidateAsync(trial.Tenant, trial.TrialId, ProfessionalType, "1.0.0", default);
        Assert.False(repeat.Ok);
        Assert.Equal(FromTrialCodes.AlreadyConverted, repeat.Code);
        var controller = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Controllers/AcquisitionController.cs"));
        var completedReturn = controller.IndexOf("acquisitionIntent.Status == \"COMPLETED\"", StringComparison.Ordinal);
        var validate = controller.IndexOf("trialHire!.ValidateAsync(", StringComparison.Ordinal);
        var carryCall = controller.IndexOf("trialHire.LinkAndCarryOverAsync(", StringComparison.Ordinal);
        var marksCompleted = controller.IndexOf("acquisitionIntent.Status = \"COMPLETED\"", carryCall, StringComparison.Ordinal);
        Assert.True(0 < completedReturn && completedReturn < validate && validate < carryCall && carryCall < marksCompleted);
        // The catch around the carry logs a warning and carries on (the text says "is retried"); nothing retries.
        var catchBlock = controller[carryCall..marksCompleted];
        Assert.Contains("catch (Exception exception) when (exception is not OperationCanceledException)", catchBlock);
        Assert.Contains("failed and is retried", catchBlock);
        Assert.DoesNotContain("throw;", catchBlock);
        // No caller anywhere in src re-runs it.
        Assert.Equal(["Controllers/AcquisitionController.cs", "Services/TrialEndHire/TrialHireLinkService.cs"], SourceFilesContaining("src/business-platform", "CarryOverAsync("));

        // The service itself IS safe to repeat: a healthy re-run completes the carry with no duplicates, but records no "carry done" because the link was not added again.
        var healthy = BuildPath(ledger: trial.Ledger);
        var healed = await healthy.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);
        Assert.Equal(new CarryOverReport(3, 3, 2, 1), healed);
        Assert.Equal(5, await CountAsync("SELECT count(*) FROM business.context_facts WHERE relationship_id = @h", ("h", hire)));
        Assert.Equal(10, await CountAsync("SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h", ("h", hire)));
        Assert.Equal(1, await CountAsync("SELECT count(*) FROM business.trial_hire_links WHERE hire_relationship_id = @h", ("h", hire)));
        Assert.DoesNotContain("carry_over_done", healthy.Funnel.Items.Select(item => item.Name));
    }

    // PREDICTION (12.3): double-confirm is guarded by the link primary key and ON CONFLICT DO NOTHING; two concurrent link+carry calls on one key leave one link and no duplicates.
    // INVARIANT: one hire relationship carries each item once.
    [Fact]
    public async Task S2_two_concurrent_link_and_carry_calls_on_one_hire_leave_one_link_and_every_item_exactly_once()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var (_, check) = await CheckAsync(trial);
        var first = BuildPath(ledger: trial.Ledger);
        var second = BuildPath(ledger: trial.Ledger);

        var reports = await Task.WhenAll(
            Task.Run(() => first.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default)),
            Task.Run(() => second.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default))
        );

        Assert.Equal(1, await CountAsync("SELECT count(*) FROM business.trial_hire_links WHERE hire_relationship_id = @h", ("h", hire)));
        Assert.Equal(5, await CountAsync("SELECT count(*) FROM business.context_facts WHERE relationship_id = @h", ("h", hire)));
        Assert.Equal(10, await CountAsync("SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h", ("h", hire)));
        // Each item is counted by exactly one of the two callers.
        Assert.Equal((5, 3, 2), (reports.Sum(value => value.Facts), reports.Sum(value => value.Previews), reports.Sum(value => value.Lessons)));
        Assert.Equal(1, first.Funnel.Items.Count(item => item.Name == "hire_intent_created") + second.Funnel.Items.Count(item => item.Name == "hire_intent_created"));
    }

    // NEW FINDING (not in the prediction): the link key is the HIRE relationship, not the trial. Two hire relationships that validated the same trial before either
    // linked (two acquisition intents, two idempotency keys) both link and both receive a full copy of the trial picture.
    // INVARIANT: one trial converts to one hire.
    [Fact]
    public async Task S2_two_hire_relationships_validated_before_either_linked_both_link_to_the_same_trial_and_each_gets_a_full_copy()
    {
        var trial = await SeedTrialPictureAsync();
        var (path, check) = await CheckAsync(trial);
        var second = await path.Link.ValidateAsync(trial.Tenant, trial.TrialId, ProfessionalType, "1.0.0", default);
        Assert.True(second.Ok);
        var hireOne = Guid.NewGuid();
        var hireTwo = Guid.NewGuid();

        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hireOne, check, default);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hireTwo, second, default);

        Assert.Equal(2, await CountAsync("SELECT count(*) FROM business.trial_hire_links WHERE trial_id = @t", ("t", trial.TrialId)));
        Assert.Equal(5, await CountAsync("SELECT count(*) FROM business.context_facts WHERE relationship_id = @h", ("h", hireOne)));
        Assert.Equal(5, await CountAsync("SELECT count(*) FROM business.context_facts WHERE relationship_id = @h", ("h", hireTwo)));
        // After both links, the next validation refuses: the window is the read-then-write gap only.
        Assert.Equal(FromTrialCodes.AlreadyConverted, (await path.Link.ValidateAsync(trial.Tenant, trial.TrialId, ProfessionalType, "1.0.0", default)).Code);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 5: memory consumption on the first hired turn
    // ------------------------------------------------------------------------------------------------------------------------------------

    private static IConfiguration SnapshotConfiguration() =>
        Wc225Kit.Config(
            (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
            ("SkillEngine:ContextReadEnabled", "true"),
            ("SkillEngine:ImprovementLedgerEnabled", "true")
        );

    private ContextSnapshotBuilder SnapshotBuilder(InMemoryLedgerStore ledger)
    {
        var clock = new Wc225Clock(Now);
        var read = new ContextReadService(
            new PostgresContextFactStore(Db.ConnectionFor()),
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc225SilentDenials(),
            clock
        );
        return new ContextSnapshotBuilder(
            read,
            SnapshotConfiguration(),
            clock,
            null,
            new ImprovementLedgerService(ledger, new NoGoals(), new Wc225SilentDenials(), clock)
        );
    }

    // PREDICTION (12.3 Memory): the employed loop reads the hire relationship's OWN context_facts, goals, offers, workstreams and lessons; carried facts are present;
    // goals, offers and lessons are empty on the first turn; the carried references are not read.
    // INVARIANT: stored understanding is not consumed understanding.
    [Fact]
    public async Task S5_the_first_hired_turn_sees_the_carried_facts_and_no_goals_offers_lessons_or_profile_and_the_retraction_still_holds()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var (path, check) = await CheckAsync(trial);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);
        var builder = SnapshotBuilder(trial.Ledger);

        var hired = await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, hire), default);
        var trialSide = await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, trial.TrialRelationship), default);

        Assert.NotNull(hired);
        var facts = hired.Kinds["facts"];
        // The nickname the owner retracted in the trial is hidden in the hire too (statement and marker carried with their dates); stale and Google facts are absent.
        Assert.Equal(["business.location", "business.name", "site.hours"], facts.Select(entry => entry.Title).OrderBy(title => title, StringComparer.Ordinal).ToArray());
        Assert.Equal(
            new Dictionary<string, string> { ["business.location"] = "SAID", ["business.name"] = "SAID", ["site.hours"] = "OBSERVED" },
            facts.ToDictionary(entry => entry.Title, entry => entry.Provenance)
        );
        // Carried facts present; everything else the employed loop reads is empty in the hire scope.
        foreach (var kind in new[] { "profile", "goals", "approved_offers", "workstreams" })
            Assert.Empty(hired.Kinds[kind]);
        Assert.True(hired.Ledger is null || hired.Ledger.Lessons.Count == 0);
        // The lessons exist (two under the trial relationship) and are linked by reference, but the hire's snapshot does not see them.
        Assert.Equal(2, trialSide!.Ledger!.Lessons.Count);
        Assert.Equal(2, (await path.Carry.ListAsync(trial.Tenant, hire, default)).Count(item => item.Kind == "LESSON"));
        // Nothing of the conversation (PUZZLE piece states, previews) is in the snapshot either.
        Assert.Null(hired.Conversation);
    }

    // PREDICTION (12.3 Memory): nothing dereferences trial_carry_over_links or the continuity outputs; the only consumers are the continuity HTTP read, package fit,
    // goal confirmation and the trial-hire check; no code skips induction questions because of carried facts.
    // INVARIANT: a reference nobody reads is not memory.
    [Fact]
    public void S5_no_runtime_reader_dereferences_the_carry_over_tables_or_the_continuity_outputs()
    {
        var writers = SourceFilesContaining("src/business-platform", "ICarryOverStore", "trial_carry_over_links", "PostgresCarryOverStore");
        Assert.Equal(
            ["Services/TrialEndHire/PostgresTrialEndHireStores.cs", "Services/TrialEndHire/TrialEndHirePorts.cs", "Services/TrialEndHire/TrialEndHireRegistration.cs", "Services/TrialEndHire/TrialHireContinuityService.cs", "Services/TrialEndHire/TrialHireLinkService.cs"],
            writers
        );
        var continuity = SourceFilesContaining("src/business-platform", "TrialHireContinuityService", "TrialHireContinuity ", "IStoredDeclarationReader");
        Assert.Equal(
            ["Controllers/TrialHireContinuityController.cs", "Services/TrialEndHire/TrialEndHireRegistration.cs", "Services/TrialEndHire/TrialHireContinuityService.cs"],
            continuity
        );
        // The link table is read by the trial-hire checks only (never by the context, conversation, gateway or mandate code).
        var linkReaders = SourceFilesContaining("src/business-platform", "ITrialHireLinkStore", "trial_hire_links", "IsTrialHireAsync");
        Assert.DoesNotContain(linkReaders, file => file.StartsWith("Services/Context/", StringComparison.Ordinal) || file.Contains("Conversation", StringComparison.Ordinal) || file.Contains("Mandate", StringComparison.Ordinal));
        // The record every reader of the hire's facts goes through (ContextReadService) and the snapshot builder mention neither the link, nor carry-over, nor the trial.
        foreach (var file in new[] { "Services/Context/ContextReadService.cs", "Services/Context/ContextSnapshotBuilder.cs", "Services/Context/ContextStores.cs" })
        {
            var text = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/" + file));
            Assert.DoesNotContain("CarryOver", text, StringComparison.Ordinal);
            Assert.DoesNotContain("carry_over", text, StringComparison.Ordinal);
            Assert.DoesNotContain("TrialHire", text, StringComparison.Ordinal);
            Assert.DoesNotContain("trial_hire", text, StringComparison.Ordinal);
        }
        // The hire setup asks for the business name, location and nature again and is not pre-filled from the trial: its request has no trial reference.
        var setup = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Controllers/EmploymentRelationshipsController.cs"));
        Assert.Contains("(Field: \"NAME\", Value: request.BusinessName)", setup);
        Assert.Contains("(Field: \"LOCATION\", Value: request.Location)", setup);
        Assert.Contains("(Field: \"BUSINESS_NATURE\", Value: request.BusinessNature)", setup);
    }

    // PREDICTION (12.3 Memory): the hire's conversation is new, so profiling piece states start empty. The piece states the agent is handed are read by ConversationId only.
    // INVARIANT: understanding the trial conversation reached (piece states) is not consumed by the hired conversation.
    [Fact]
    public async Task S5_the_hire_conversation_starts_with_no_piece_states_while_the_trial_conversation_has_them()
    {
        var trial = await SeedTrialPictureAsync();
        var gateway = new HttpConversationExecutionGateway(null!, stores: ConversationFactory());
        var method = typeof(HttpConversationExecutionGateway).GetMethod("PieceStatesAsync", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!;

        async Task<IReadOnlyDictionary<string, JsonElement>?> StatesOf(Guid conversation) =>
            await (Task<IReadOnlyDictionary<string, JsonElement>?>)method.Invoke(gateway, [conversation, CancellationToken.None])!;

        var trialStates = await StatesOf(trial.Conversation);
        var hireStates = await StatesOf(Guid.NewGuid());

        Assert.Equal(["business_name"], trialStates!.Keys.ToArray());
        Assert.Null(hireStates);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 6: retention and purge
    // ------------------------------------------------------------------------------------------------------------------------------------

    // PREDICTION (12.3 Purge): only RETAINED rows past retain_until are taken; a trial with a link becomes HIRED and is kept, otherwise erased and PURGED; a converted trial
    // with no retention row never reaches the purge.
    // INVARIANT: the data retention promise ("kept for N days, then removed") holds for every ended trial; a converted trial's data has its own end.
    [Fact]
    public async Task S6_an_expired_trial_hired_later_is_kept_an_unhired_one_is_purged_and_a_converted_trial_without_a_mark_is_never_looked_at()
    {
        var connection = Db.ConnectionFor();
        var store = new PostgresTrialRetentionStore(connection);
        var links = new PostgresTrialHireLinkStore(connection);
        var erasure = new Kits.FakeErasure();
        var clock = new Wc225Clock(Now);
        var service = new TrialRetentionService(
            store,
            links,
            erasure,
            new TrialFunnelService(new Kits.MemoryFunnel(), Kits.Kit.Config(), clock),
            Kits.Kit.Retention(90),
            clock,
            Microsoft.Extensions.Logging.Abstractions.NullLogger<TrialRetentionService>.Instance
        );
        var tenant = Guid.NewGuid();
        var (hiredTrial, hiredRel) = (Guid.NewGuid(), Guid.NewGuid());
        var (lapsedTrial, lapsedRel) = (Guid.NewGuid(), Guid.NewGuid());
        var (convertedTrial, convertedRel) = (Guid.NewGuid(), Guid.NewGuid());
        var ended = Now.AddDays(-100);
        await service.MarkEndedAsync(tenant, hiredRel, hiredTrial, ended, default);
        await service.MarkEndedAsync(tenant, lapsedRel, lapsedTrial, ended, default);
        // The converted trial: billing converted it, BP never ended it, so no mark exists. It keeps its facts.
        await SeedRelationshipAsync(tenant, convertedRel, EmploymentRelationshipState.TrialActive, convertedTrial, Now.AddDays(-20));
        await AppendAsync(tenant, convertedRel, Fact("business.name", "SAID", new { text = "Sharma Dental" }, "msg:1", Now.AddDays(-30)));
        await links.AddAsync(new TrialHireLink(tenant, Guid.NewGuid(), hiredTrial, hiredRel, TrialHireLinkKinds.Return, Now.AddDays(-50)), default);
        await links.AddAsync(new TrialHireLink(tenant, Guid.NewGuid(), convertedTrial, convertedRel, TrialHireLinkKinds.Conversion, Now.AddDays(-25)), default);

        var purged = await service.PurgeDueAsync(default);

        Assert.Equal(1, purged);
        Assert.Equal(TrialRetentionStates.Hired, (await store.GetAsync(tenant, hiredRel, default))!.State);
        var lapsed = (await store.GetAsync(tenant, lapsedRel, default))!;
        Assert.Equal(TrialRetentionStates.Purged, lapsed.State);
        Assert.NotNull(lapsed.PurgedAt);
        var erased = Assert.Single(erasure.Calls);
        Assert.Equal((tenant, lapsedRel, TrialRetentionService.PurgeRequester), erased);
        // The converted trial (even with a link) has no retention row at all: the purge job cannot see it, today or in any future run.
        Assert.Null(await store.GetAsync(tenant, convertedRel, default));
        Assert.Null(await store.GetByTrialAsync(tenant, convertedTrial, default));
        Assert.Equal(1, await CountAsync("SELECT count(*) FROM business.context_facts WHERE relationship_id = @r", ("r", convertedRel)));
        Assert.Equal(0, await service.PurgeDueAsync(default));
        Assert.DoesNotContain(erasure.Calls, call => call.Item2 == convertedRel);
        // The row the job would need is only ever inserted by TrialEndService, for a trial Billing reports EXPIRED (see the authority tests): the only caller.
        var callers = SourceFilesContaining("src/business-platform", ".MarkEndedAsync(");
        Assert.Equal(["Services/TrialEndService.cs"], callers);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 7: direct hire comparison
    // ------------------------------------------------------------------------------------------------------------------------------------

    // PREDICTION (12.3 Memory): a direct hire starts with empty facts, piece states and lessons; a trial hire differs only by the carried fact rows (the first-turn snapshot).
    // ACTUAL refinement: the continuity read and the carried references differ too, but the first-turn snapshot differs ONLY by fact rows.
    [Fact]
    public async Task S7_a_direct_hire_and_a_trial_hire_differ_on_the_first_turn_only_by_the_carried_fact_rows()
    {
        var trial = await SeedTrialPictureAsync();
        var trialHire = Guid.NewGuid();
        var directHire = Guid.NewGuid();
        await SeedRelationshipAsync(trial.Tenant, directHire, EmploymentRelationshipState.Configuring);
        var (path, check) = await CheckAsync(trial);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, trialHire, check, default);
        var builder = SnapshotBuilder(trial.Ledger);

        var fromTrial = (await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, trialHire), default))!;
        var direct = (await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, directHire), default))!;

        Assert.Equal(3, fromTrial.Kinds["facts"].Count);
        Assert.Empty(direct.Kinds["facts"]);
        foreach (var kind in new[] { "profile", "goals", "approved_offers", "workstreams" })
        {
            Assert.Empty(fromTrial.Kinds[kind]);
            Assert.Empty(direct.Kinds[kind]);
        }
        Assert.Equal(direct.Ledger?.Lessons.Count ?? 0, fromTrial.Ledger?.Lessons.Count ?? 0);
        Assert.Equal(direct.Conversation, fromTrial.Conversation);
        // Piece states: both hire conversations are new.
        var gateway = new HttpConversationExecutionGateway(null!, stores: ConversationFactory());
        var method = typeof(HttpConversationExecutionGateway).GetMethod("PieceStatesAsync", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!;
        foreach (var conversation in new[] { Guid.NewGuid(), Guid.NewGuid() })
            Assert.Null(await (Task<IReadOnlyDictionary<string, JsonElement>?>)method.Invoke(gateway, [conversation, CancellationToken.None])!);
        // The continuity read is where they differ: references only.
        Assert.True((await path.Continuity.ReadAsync(trial.Tenant, trialHire, default)).TrialHire);
        Assert.False((await path.Continuity.ReadAsync(trial.Tenant, directHire, default)).TrialHire);
    }
}
