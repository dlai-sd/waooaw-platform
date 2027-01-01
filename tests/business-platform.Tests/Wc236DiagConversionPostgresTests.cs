// Architecture-Asset: as-implemented-reference-architecture.md#12.3 | finding F9 | story S2 | desired behaviour (WC236-R005): converted from the batch 3 characterisation; the tests that still carry a PREDICTION note characterise behaviour R005 keeps
// WC-236 batch 3 (Business Platform): "a trial customer hires the professional after completing profiling". Tests named R005_ assert the desired behaviour; the
// others characterise carry-over content that the contract keeps (what is copied and how).
// Select with: dotnet test --filter "FullyQualifiedName~Wc236DiagConversion".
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
                "99zzzzzzzz-wc236-10-trial-conversion-identity.sql",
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
                Role = trialId is null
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

    protected async Task<List<object?[]>> RowsAsync(
        string sql,
        params (string Name, object Value)[] args
    )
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
            new LessonRecord(
                $"ls_{name}",
                "SKILL_ONE",
                $"line {name}",
                null,
                null,
                $"rc_{name}",
                at
            ),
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
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact("business.name", "SAID", new { text = "Sharma Dental" }, "msg:1", Now.AddDays(-5))
        );
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact(
                "business.location",
                "SAID",
                new { text = "Baner, Pune" },
                "msg:2",
                Now.AddDays(-400)
            )
        );
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact(
                "site.hours",
                "OBSERVED",
                new { text = "9 to 6" },
                "obs:hours",
                Now.AddDays(-10),
                sourceRef: "observation:abc"
            )
        );
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact(
                "site.services",
                "OBSERVED",
                new { text = "scaling" },
                "obs:services",
                Now.AddDays(-45)
            )
        );
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact(
                "google.rating",
                "OBSERVED",
                new { text = "4.6" },
                "obs:rating",
                Now.AddDays(-2),
                google: true,
                retentionDays: 30,
                expiresAt: Now.AddDays(20)
            )
        );
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact("owner.nickname", "SAID", new { text = "Bob" }, "msg:3", Now.AddDays(-20))
        );
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact("owner.nickname", "SAID", new { retracted = true }, "msg:4", Now.AddDays(-19))
        );
        for (var i = 0; i < extraFacts; i++)
            await AppendAsync(
                tenant,
                trialRelationship,
                Fact(
                    $"extra.fact_{i:D3}",
                    "SAID",
                    new { text = "x" + i },
                    $"msg:x{i}",
                    Now.AddDays(-2)
                )
            );
        await DeclareAsync(
            tenant,
            trialRelationship,
            conversation,
            [
                ("PREVIEW", "out_p1", Now.AddDays(-4), null),
                ("PLAN", "out_plan", Now.AddDays(-3), null),
                ("WEBSITE_PREVIEW", "out_wp", Now.AddDays(-3), null),
                ("MARKET_SNAPSHOT", "out_snap", Now.AddDays(-3), null),
                (
                    "PUZZLE",
                    "out_puzzle",
                    Now.AddDays(-2),
                    """{"business_name":{"state":"CONFIRMED","value":"Sharma Dental"}}"""
                ),
                ("PROFILE", "out_profile", Now.AddDays(-2), null),
                ("GOALS", "out_goals", Now.AddDays(-1), null),
            ]
        );
        var ledger = new InMemoryLedgerStore();
        await SeedLessonAsync(ledger, tenant, trialRelationship, "one");
        await SeedLessonAsync(ledger, tenant, trialRelationship, "two");
        return new TrialPicture(tenant, trialRelationship, trialId, conversation, ledger);
    }

    internal async Task<(Path Path, FromTrialCheck Check)> CheckAsync(
        TrialPicture trial,
        InMemoryLedgerStore? ledger = null,
        IContextFactStore? facts = null
    )
    {
        var path = BuildPath(facts, ledger ?? trial.Ledger);
        path.Billing.Status = Kits.Kit.Status(trial.TrialId, "ACTIVE", Now.AddDays(5), 5);
        var check = await path.Link.ValidateAsync(
            trial.Tenant,
            trial.TrialId,
            ProfessionalType,
            "1.0.0",
            default
        );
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
            [
                "business.location",
                "business.name",
                "owner.nickname",
                "owner.nickname",
                "site.hours",
            ],
            rows.Select(row => (string)row[0]!).ToArray()
        );
        // Provenance is kept, but the writer becomes PLATFORM even for words the owner said in chat (the original OWNER_CHAT writer is lost).
        Assert.All(rows, row => Assert.Equal("PLATFORM", row[2]));
        Assert.Equal(
            ["SAID", "SAID", "SAID", "SAID", "OBSERVED"],
            rows.Select(row => (string)row[1]!).ToArray()
        );
        Assert.Equal(
            ["msg:2", "msg:1", "msg:3", "msg:4", "obs:hours"],
            rows.Select(row => (string)row[3]!).ToArray()
        );
        // The observation date is the trial's own date: a fact copied on day 25 of its 30 is not refreshed, and a 400-day-old SAID fact is carried as it was.
        Assert.Equal(Now.AddDays(-400).UtcDateTime, (DateTime)rows[0][4]!);
        Assert.All(rows, row => Assert.False((bool)row[5]!));
        // source_ref is not persisted: there is no such column, so the trial's own fact also reads back with its evidence ref as its source.
        Assert.Equal(
            0,
            await CountAsync(
                "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'business' AND table_name = 'context_facts' AND column_name = 'source_ref'"
            )
        );
        var trialFacts = await path.Facts.ListAsync(
            trial.Tenant,
            trial.TrialRelationship,
            Now,
            default
        );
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
            carried
                .OrderBy(item => item.Kind, StringComparer.Ordinal)
                .ThenBy(item => item.SourceRef, StringComparer.Ordinal)
                .ToArray()
        );
        // PUZZLE, PROFILE, GOALS and the market snapshot are not carried: the PUZZLE piece states stay in the trial conversation.
        Assert.DoesNotContain(
            carried,
            item => item.SourceRef is "out_puzzle" or "out_profile" or "out_goals" or "out_snap"
        );
        Assert.Contains("carry_over_done", path.Funnel.Items.Select(item => item.Name));
        // The carry-over is recorded as finished, so nothing is left for a retry.
        Assert.False(await path.Link.CarryPendingAsync(trial.Tenant, hire, default));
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
            [
                ("GOALS", "out_goals"),
                ("PLAN", "out_plan"),
                ("PROFILE", "out_profile"),
                ("PUZZLE", "out_puzzle"),
            ],
            continuity.Pieces.Select(piece => (piece.Kind, piece.OutputId)).ToArray()
        );
        Assert.All(continuity.Pieces, piece => Assert.Equal("REFERENCED_FROM_TRIAL", piece.State));
        // PLAN is both a carried PREVIEW-kind reference and a piece: the same declaration twice, as an id only.
        Assert.Contains(
            continuity.Carried,
            item => item.Kind == "PREVIEW" && item.Ref == "out_plan"
        );
        // A hire that is not linked answers an empty continuity, not an error.
        Assert.Same(
            TrialHireContinuity.None,
            await path.Continuity.ReadAsync(trial.Tenant, Guid.NewGuid(), default)
        );
    }

    // R005 (desired behaviour; was the prediction that the preview scan takes the 200 newest declarations BEFORE the PREVIEW/PLAN filter): a noisy trial no longer hides
    // its older previews, because the filter is applied before the cap.
    // Characterised limit that remains (not part of R005): the continuity projection caps at 200 ordered by kind, so 200 carried facts push lessons and previews out of
    // that projection (the carry rows themselves, and the context read that consumes lessons, are unaffected).
    [Fact]
    public async Task R005_a_noisy_trial_no_longer_hides_older_previews_and_the_projection_cap_still_cuts_previews_and_lessons_first()
    {
        var trial = await SeedTrialPictureAsync(extraFacts: 195);
        var hire = Guid.NewGuid();
        var (path, check) = await CheckAsync(trial);
        // 100 older previews, then 150 newer non-preview declarations: every preview is still linked.
        await DeclareAsync(
            trial.Tenant,
            trial.TrialRelationship,
            Guid.NewGuid(),
            Enumerable
                .Range(0, 100)
                .Select(i =>
                    ("PREVIEW", $"old_p{i:D3}", Now.AddDays(-100).AddMinutes(i), (string?)null)
                )
                .Concat(
                    Enumerable
                        .Range(0, 150)
                        .Select(i =>
                            (
                                "MARKET_SNAPSHOT",
                                $"new_s{i:D3}",
                                Now.AddDays(-50).AddMinutes(i),
                                (string?)null
                            )
                        )
                )
        );

        var report = await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);

        // The picture's 3 previews and plans plus all 100 old previews.
        Assert.Equal(103, report.Previews);
        Assert.Equal(200, report.Facts);
        Assert.Equal(2, report.Lessons);
        var continuity = await path.Continuity.ReadAsync(trial.Tenant, hire, default);
        Assert.Equal(TrialHireContinuityService.MaximumItems, continuity.Carried.Count);
        Assert.Equal(200, continuity.Carried.Count(item => item.Kind == "FACT"));
        Assert.DoesNotContain(continuity.Carried, item => item.Kind is "LESSON" or "PREVIEW");
        Assert.True(
            await CountAsync(
                "SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h",
                ("h", hire)
            ) > 200
        );
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 2: failure windows
    // ------------------------------------------------------------------------------------------------------------------------------------

    private sealed class FlakyFacts(IContextFactStore inner, int succeedBeforeFailure)
        : IContextFactStore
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
            return await inner.AppendAsync(
                tenantId,
                relationshipId,
                fact,
                writtenBy,
                recordedAt,
                ct
            );
        }

        public Task<IReadOnlyList<ContextFact>> ListAsync(
            Guid tenantId,
            Guid relationshipId,
            DateTimeOffset now,
            CancellationToken ct
        ) => inner.ListAsync(tenantId, relationshipId, now, ct);
    }

    // R005 (desired behaviour; was the prediction that a carry-over that throws after the link leaves a partial carry nothing heals): the link stands and is marked as not finished;
    // the same acquisition intent is recognised as its own earlier claim; a finishing run (the sweep, the replay of a completed intent or the first read of the carried context)
    // adds only what is missing, records "carry done" once and leaves nothing pending.
    // INVARIANT: a hire that says "carried from your trial" is completed, not silently incomplete.
    [Fact]
    public async Task R005_a_carry_over_that_throws_after_the_link_is_pending_recognised_on_replay_and_healed_without_duplicates()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var intent = Guid.NewGuid();
        var (_, check) = await CheckAsync(trial);
        var flaky = BuildPath(
            new FlakyFacts(new PostgresContextFactStore(Db.ConnectionFor()), 2),
            trial.Ledger
        );

        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            flaky.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default, intent)
        );

        // Partial state: the link stands, two of five facts landed, no previews, no lessons, and the "carry done" event was never recorded.
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_hire_links WHERE hire_relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.Equal(
            2,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @h",
                ("h", hire)
            )
        );
        var carried = await flaky.Carry.ListAsync(trial.Tenant, hire, default);
        Assert.Equal(2, carried.Count(item => item.Kind == "FACT"));
        Assert.DoesNotContain(carried, item => item.Kind is "PREVIEW" or "LESSON");
        Assert.Contains("hire_intent_created", flaky.Funnel.Items.Select(item => item.Name));
        Assert.DoesNotContain("carry_over_done", flaky.Funnel.Items.Select(item => item.Name));
        // To the reader the hire IS a trial hire: the continuity says so with a partial list.
        var continuity = await flaky.Continuity.ReadAsync(trial.Tenant, hire, default);
        Assert.True(continuity.TrialHire);
        Assert.Equal(2, continuity.Carried.Count);

        // The link is unfinished and the replay of the same acquisition intent is recognised as its own claim; any other intent is still refused.
        Assert.True(await flaky.Link.CarryPendingAsync(trial.Tenant, hire, default));
        // This path has its own Billing substitute; give it the same trial status the check used.
        flaky.Billing.Status = Kits.Kit.Status(trial.TrialId, "ACTIVE", Now.AddDays(5), 5);
        Assert.True(
            (
                await flaky.Link.ValidateAsync(
                    trial.Tenant,
                    trial.TrialId,
                    ProfessionalType,
                    "1.0.0",
                    default,
                    intent
                )
            ).Ok
        );
        var other = await flaky.Link.ValidateAsync(
            trial.Tenant,
            trial.TrialId,
            ProfessionalType,
            "1.0.0",
            default,
            Guid.NewGuid()
        );
        Assert.Equal(FromTrialCodes.AlreadyConverted, other.Code);
        // The controller: a completed intent finishes the carry-over before it answers, and a claimed trial is refused with the stable code.
        var controller = File.ReadAllText(
            RepositoryPaths.Resolve("src/business-platform/Controllers/AcquisitionController.cs")
        );
        var completedReturn = controller.IndexOf(
            "acquisitionIntent.Status == \"COMPLETED\"",
            StringComparison.Ordinal
        );
        var resume = controller.IndexOf(
            "trialHire.ResumeCarryOverAsync(",
            StringComparison.Ordinal
        );
        var validate = controller.IndexOf("trialHire!.ValidateAsync(", StringComparison.Ordinal);
        var carryCall = controller.IndexOf(
            "trialHire.LinkAndCarryOverAsync(",
            StringComparison.Ordinal
        );
        var marksCompleted = controller.IndexOf(
            "acquisitionIntent.Status = \"COMPLETED\"",
            carryCall,
            StringComparison.Ordinal
        );
        Assert.True(
            0 < completedReturn
                && completedReturn < resume
                && resume < validate
                && validate < carryCall
                && carryCall < marksCompleted
        );
        var catchBlock = controller[carryCall..marksCompleted];
        Assert.Contains("catch (TrialAlreadyClaimedException)", catchBlock);
        Assert.Contains("FromTrialProblem(FromTrialCodes.AlreadyConverted)", catchBlock);
        Assert.Contains("failed and is retried", catchBlock);

        // The sweep finishes it: only what is missing is added, "carry done" is recorded once, and nothing is left pending.
        var healthy = BuildPath(ledger: trial.Ledger);
        Assert.True(await healthy.Link.HealPendingAsync(50, default) >= 1);
        Assert.False(await healthy.Link.CarryPendingAsync(trial.Tenant, hire, default));
        Assert.Equal(
            5,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.Equal(
            10,
            await CountAsync(
                "SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_hire_links WHERE hire_relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.Contains("carry_over_done", healthy.Funnel.Items.Select(item => item.Name));
        Assert.Null(await healthy.Link.ResumeCarryOverAsync(trial.Tenant, hire, default));
        Assert.DoesNotContain(
            await healthy.Links.PendingCarryAsync(500, default),
            link => link.HireRelationshipId == hire
        );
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

        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_hire_links WHERE hire_relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.Equal(
            5,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.Equal(
            10,
            await CountAsync(
                "SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h",
                ("h", hire)
            )
        );
        // Each item is counted by exactly one of the two callers.
        Assert.Equal(
            (5, 3, 2),
            (
                reports.Sum(value => value.Facts),
                reports.Sum(value => value.Previews),
                reports.Sum(value => value.Lessons)
            )
        );
        Assert.Equal(
            1,
            first.Funnel.Items.Count(item => item.Name == "hire_intent_created")
                + second.Funnel.Items.Count(item => item.Name == "hire_intent_created")
        );
    }

    // R005 (desired behaviour; was the new finding that two hire relationships validated before either linked both link to the same trial and each gets a full copy):
    // the claim of a trial is unique, enforced by the store, so the second hire is refused and copies nothing; two hires racing for one trial leave exactly one link.
    // INVARIANT: one trial converts to one hire.
    [Fact]
    public async Task R005_two_hire_relationships_validated_before_either_linked_cannot_both_claim_the_trial()
    {
        var trial = await SeedTrialPictureAsync();
        var (path, check) = await CheckAsync(trial);
        var second = await path.Link.ValidateAsync(
            trial.Tenant,
            trial.TrialId,
            ProfessionalType,
            "1.0.0",
            default
        );
        Assert.True(second.Ok);
        var hireOne = Guid.NewGuid();
        var hireTwo = Guid.NewGuid();

        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hireOne, check, default);
        var refused = await Assert.ThrowsAsync<TrialAlreadyClaimedException>(() =>
            path.Link.LinkAndCarryOverAsync(trial.Tenant, hireTwo, second, default)
        );

        Assert.Equal(trial.TrialId, refused.TrialId);
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_hire_links WHERE trial_id = @t",
                ("t", trial.TrialId)
            )
        );
        Assert.Equal(
            5,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @h",
                ("h", hireOne)
            )
        );
        Assert.Equal(
            0,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @h",
                ("h", hireTwo)
            )
        );
        Assert.Equal(
            0,
            await CountAsync(
                "SELECT count(*) FROM business.trial_carry_over_links WHERE hire_relationship_id = @h",
                ("h", hireTwo)
            )
        );
        Assert.Equal(
            FromTrialCodes.AlreadyConverted,
            (
                await path.Link.ValidateAsync(
                    trial.Tenant,
                    trial.TrialId,
                    ProfessionalType,
                    "1.0.0",
                    default
                )
            ).Code
        );

        // The same race with both callers at once: one wins, the other is refused, one link stands.
        var racing = await SeedTrialPictureAsync();
        var (racePath, raceCheck) = await CheckAsync(racing);
        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 2)
                .Select(_ =>
                    Task.Run(async () =>
                    {
                        try
                        {
                            await racePath.Link.LinkAndCarryOverAsync(
                                racing.Tenant,
                                Guid.NewGuid(),
                                raceCheck,
                                default
                            );
                            return true;
                        }
                        catch (TrialAlreadyClaimedException)
                        {
                            return false;
                        }
                    })
                )
        );
        Assert.Equal(1, results.Count(won => won));
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_hire_links WHERE trial_id = @t",
                ("t", racing.TrialId)
            )
        );
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 5: memory consumption on the first hired turn
    // ------------------------------------------------------------------------------------------------------------------------------------

    private ContextSnapshotBuilder SnapshotBuilder(
        InMemoryLedgerStore ledger,
        Path? carriedFrom = null,
        int reconfirmSaidDays = 0
    )
    {
        var clock = new Wc225Clock(Now);
        var configuration = Wc225Kit.Config(
            (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
            ("SkillEngine:ContextReadEnabled", "true"),
            ("SkillEngine:ImprovementLedgerEnabled", "true"),
            (TrialCarriedContextSource.ReconfirmSaidDaysKey, reconfirmSaidDays.ToString())
        );
        var carried = carriedFrom is null
            ? null
            : new TrialCarriedContextSource(
                carriedFrom.Links,
                carriedFrom.Carry,
                carriedFrom.Link,
                ConversationFactory(),
                configuration,
                clock
            );
        var read = new ContextReadService(
            new PostgresContextFactStore(Db.ConnectionFor()),
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc225SilentDenials(),
            clock,
            carried
        );
        return new ContextSnapshotBuilder(
            read,
            configuration,
            clock,
            null,
            new ImprovementLedgerService(ledger, new NoGoals(), new Wc225SilentDenials(), clock),
            carried: carried
        );
    }

    // R005 (desired behaviour; was the prediction that the first hired turn sees carried facts only as ordinary rows and no lessons): the carried facts are served with their
    // provenance and date and labelled as carried; the lessons the trial learned are served through the same snapshot, read from the trial's record by the carried lesson ids;
    // the retraction still hides the retracted statement; a told fact past the reconfirmation period (the Founder's setting, off by default) is served as needing the owner's
    // confirmation; nothing else (profile, goals, offers, workstreams) is invented.
    // INVARIANT: stored understanding is consumed, with its provenance and freshness, and never silently stale.
    [Fact]
    public async Task R005_the_first_hired_turn_consumes_the_carried_facts_and_lessons_with_provenance_and_freshness_and_the_retraction_still_holds()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var (path, check) = await CheckAsync(trial);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);
        var builder = SnapshotBuilder(trial.Ledger, path);

        var hired = await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, hire), default);

        Assert.NotNull(hired);
        var facts = hired.Kinds["facts"];
        // The nickname the owner retracted in the trial is hidden in the hire too; stale and Google facts are absent.
        Assert.Equal(
            ["business.location", "business.name", "site.hours"],
            facts
                .Select(entry => entry.Title)
                .OrderBy(title => title, StringComparer.Ordinal)
                .ToArray()
        );
        Assert.Equal(
            new Dictionary<string, string>
            {
                ["business.location"] = "SAID",
                ["business.name"] = "SAID",
                ["site.hours"] = "OBSERVED",
            },
            facts.ToDictionary(entry => entry.Title, entry => entry.Provenance)
        );
        // Served as carried, with the trial's own date, so the professional can tell a carried fact from one the hire learned.
        Assert.All(facts, entry => Assert.Equal(CarriedStates.FromTrial, entry.State));
        Assert.Equal(
            Now.AddDays(-400),
            facts.Single(entry => entry.Title == "business.location").ObservedAt
        );
        foreach (var kind in new[] { "profile", "goals", "approved_offers", "workstreams" })
            Assert.Empty(hired.Kinds[kind]);
        // The lessons the trial learned reach the hired turn, by id and with their own evidence.
        Assert.Equal(
            ["ls_one", "ls_two"],
            hired
                .Ledger!.Lessons.Select(lesson => lesson.LessonId)
                .OrderBy(id => id, StringComparer.Ordinal)
                .ToArray()
        );
        Assert.Null(hired.Conversation);

        // A told fact older than the reconfirmation period is served as needing the owner's renewed confirmation; a fresh one is not.
        var cautious = await SnapshotBuilder(trial.Ledger, path, reconfirmSaidDays: 100)
            .BuildAsync(Wc225Kit.Mandate(trial.Tenant, hire), default);
        var states = cautious!
            .Kinds["facts"]
            .ToDictionary(entry => entry.Title, entry => entry.State);
        Assert.Equal(CarriedStates.Reconfirm, states["business.location"]);
        Assert.Equal(CarriedStates.FromTrial, states["business.name"]);
        Assert.Equal(CarriedStates.FromTrial, states["site.hours"]);
        // A hire that did not come from a trial is served exactly as before: no carried label, no borrowed lessons.
        var directHire = Guid.NewGuid();
        var direct = await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, directHire), default);
        Assert.Empty(direct!.Kinds["facts"]);
        Assert.True(direct.Ledger is null || direct.Ledger.Lessons.Count == 0);
    }

    // R005: a hire whose carry-over stopped halfway is finished by the first read of its carried context, so the professional never consumes a half-copied picture.
    [Fact]
    public async Task R005_reading_the_carried_context_finishes_an_unfinished_carry_over_first()
    {
        var trial = await SeedTrialPictureAsync();
        var hire = Guid.NewGuid();
        var (_, check) = await CheckAsync(trial);
        var flaky = BuildPath(
            new FlakyFacts(new PostgresContextFactStore(Db.ConnectionFor()), 2),
            trial.Ledger
        );
        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            flaky.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default)
        );
        var healthy = BuildPath(ledger: trial.Ledger);

        var carried = await new TrialCarriedContextSource(
            healthy.Links,
            healthy.Carry,
            healthy.Link,
            ConversationFactory(),
            Kits.Kit.Config(),
            new Wc225Clock(Now)
        ).ForHireAsync(trial.Tenant, hire, default);

        Assert.True(carried!.CarryFinished);
        Assert.Equal(5, carried.FactRefs.Count);
        Assert.Equal(
            ["ls_one", "ls_two"],
            carried.LessonIds.OrderBy(id => id, StringComparer.Ordinal).ToArray()
        );
        Assert.Equal(
            5,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @h",
                ("h", hire)
            )
        );
        Assert.False(await healthy.Link.CarryPendingAsync(trial.Tenant, hire, default));
    }

    // R005 (desired behaviour; was the prediction that nothing dereferences the carry-over): the carry tables are read by the one carried-context source, which the
    // context read, the dispatch snapshot and the profiling gateway consume; those consumers never touch the tables or the link store themselves.
    // Characterised limit that remains (front-end work package): the hire setup form still asks for the business name, location and nature; the server does not pre-fill them.
    [Fact]
    public void R005_the_carry_tables_are_read_only_through_the_one_carried_context_source()
    {
        Assert.Equal(
            [
                "Services/Context/ContextReadService.cs",
                "Services/Context/ContextSnapshotBuilder.cs",
                "Services/HttpConversationExecutionGateway.cs",
                "Services/TrialEndHire/TrialCarriedContextSource.cs",
                "Services/TrialEndHire/TrialEndHireRegistration.cs",
            ],
            SourceFilesContaining("src/business-platform", "ICarriedContextSource")
        );
        var writers = SourceFilesContaining(
            "src/business-platform",
            "ICarryOverStore",
            "trial_carry_over_links",
            "PostgresCarryOverStore"
        );
        Assert.Equal(
            [
                "Services/TrialEndHire/PostgresTrialEndHireStores.cs",
                "Services/TrialEndHire/TrialCarriedContextSource.cs",
                "Services/TrialEndHire/TrialEndHirePorts.cs",
                "Services/TrialEndHire/TrialEndHireRegistration.cs",
                "Services/TrialEndHire/TrialHireContinuityService.cs",
                "Services/TrialEndHire/TrialHireLinkService.cs",
            ],
            writers
        );
        var continuity = SourceFilesContaining(
            "src/business-platform",
            "TrialHireContinuityService",
            "TrialHireContinuity ",
            "IStoredDeclarationReader"
        );
        Assert.Equal(
            [
                "Controllers/TrialHireContinuityController.cs",
                "Services/TrialEndHire/TrialEndHireRegistration.cs",
                "Services/TrialEndHire/TrialHireContinuityService.cs",
            ],
            continuity
        );
        // The consumers see the source, never the link store or the tables.
        foreach (
            var file in new[]
            {
                "Services/Context/ContextReadService.cs",
                "Services/Context/ContextSnapshotBuilder.cs",
                "Services/HttpConversationExecutionGateway.cs",
            }
        )
        {
            var text = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/" + file));
            Assert.DoesNotContain("ICarryOverStore", text, StringComparison.Ordinal);
            Assert.DoesNotContain("ITrialHireLinkStore", text, StringComparison.Ordinal);
            Assert.DoesNotContain("trial_carry_over", text, StringComparison.Ordinal);
            Assert.DoesNotContain("trial_hire_links", text, StringComparison.Ordinal);
        }
        var setup = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Controllers/EmploymentRelationshipsController.cs"
            )
        );
        Assert.Contains("(Field: \"NAME\", Value: request.BusinessName)", setup);
        Assert.Contains("(Field: \"LOCATION\", Value: request.Location)", setup);
        Assert.Contains("(Field: \"BUSINESS_NATURE\", Value: request.BusinessNature)", setup);
    }

    // R005 (desired behaviour; was the prediction that the hire's conversation starts with no piece states): the profiling progress the trial reached is served to the hire as
    // the same piece states the induction already reads (the gateway falls back to them only when the hire's own conversation has none): a told piece keeps its value, basis
    // and evidence; a change still waiting for the owner's decision and the asked flag are not carried; a public observation older than the freshness window is left out so it is
    // observed again. A hire that did not come from a trial has none, and the conversation's own states still come first.
    [Fact]
    public async Task R005_the_hire_conversation_starts_from_the_profiling_the_trial_reached_with_pending_and_stale_pieces_left_out()
    {
        var trial = await SeedTrialPictureAsync();
        await DeclareAsync(
            trial.Tenant,
            trial.TrialRelationship,
            trial.Conversation,
            [
                (
                    "PUZZLE",
                    "out_puzzle_2",
                    Now.AddDays(-1),
                    """{"business_name":{"state":"CONFIRMED","value":"Sharma Dental","basis":"STATED","evidenceRef":"msg:1","asked":true,"pending":{"value":"Sharma Dentistry"}},"site_hours":{"state":"SEEN","value":"9 to 6","basis":"OBSERVED","evidenceRef":"obs:hours"},"near":"WAIT"}"""
                ),
            ]
        );
        var hire = Guid.NewGuid();
        var (path, check) = await CheckAsync(trial);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, hire, check, default);
        TrialCarriedContextSource Source(DateTimeOffset at) =>
            new(
                path.Links,
                path.Carry,
                path.Link,
                ConversationFactory(),
                Kits.Kit.Config(),
                new Wc225Clock(at)
            );

        var fresh = await Source(Now).PieceStatesAsync(trial.Tenant, hire, default);

        Assert.Equal(
            ["business_name", "near", "site_hours"],
            fresh!.Keys.OrderBy(key => key, StringComparer.Ordinal).ToArray()
        );
        Assert.Equal("Sharma Dental", fresh["business_name"].GetProperty("value").GetString());
        Assert.Equal("STATED", fresh["business_name"].GetProperty("basis").GetString());
        Assert.Equal("msg:1", fresh["business_name"].GetProperty("evidenceRef").GetString());
        Assert.False(fresh["business_name"].TryGetProperty("pending", out _));
        Assert.False(fresh["business_name"].TryGetProperty("asked", out _));
        Assert.Equal("WAIT", fresh["near"].GetString());
        Assert.True(
            OutputDeclarationShape.PieceStatesAreValid(JsonSerializer.SerializeToElement(fresh))
        );

        // Sixty days later the public observation is past the freshness window and is observed again; what the owner told stays.
        var later = await Source(Now.AddDays(60)).PieceStatesAsync(trial.Tenant, hire, default);
        Assert.Equal(
            ["business_name", "near"],
            later!.Keys.OrderBy(key => key, StringComparer.Ordinal).ToArray()
        );

        // Not a trial hire: nothing is borrowed. The conversation's own states come first (the gateway reads them before asking the source).
        Assert.Null(await Source(Now).PieceStatesAsync(trial.Tenant, Guid.NewGuid(), default));
        var gateway = new HttpConversationExecutionGateway(null!, stores: ConversationFactory());
        var method = typeof(HttpConversationExecutionGateway).GetMethod(
            "PieceStatesAsync",
            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic
        )!;
        var own = await (Task<IReadOnlyDictionary<string, JsonElement>?>)
            method.Invoke(gateway, [trial.Conversation, CancellationToken.None])!;
        Assert.Contains("business_name", own!.Keys);
        Assert.Null(
            await (Task<IReadOnlyDictionary<string, JsonElement>?>)
                method.Invoke(gateway, [Guid.NewGuid(), CancellationToken.None])!
        );
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 6: retention and purge
    // ------------------------------------------------------------------------------------------------------------------------------------

    // R005 (desired behaviour; was the prediction that a converted trial has no retention mark and is never looked at): a converted trial gets its mark at the moment it is closed,
    // so the retention job decides it like any trial: it waits while its carry-over is unfinished, and once finished it is kept for the hire (HIRED, the default) or erased
    // (PURGED) when the Founder's setting says so. A trial that ended and was hired later is kept; an unhired one is purged.
    // INVARIANT: the data retention promise holds for every ended trial; a converted trial's data has its own end date.
    [Fact]
    public async Task R005_a_converted_trial_is_marked_waits_for_its_carry_over_and_is_then_kept_or_purged_by_the_founders_setting()
    {
        var connection = Db.ConnectionFor();
        var store = new PostgresTrialRetentionStore(connection);
        var links = new PostgresTrialHireLinkStore(connection);
        var erasure = new Kits.FakeErasure();
        var clock = new Wc225Clock(Now);
        TrialRetentionService Service(IConfiguration? configuration) =>
            new(
                store,
                links,
                erasure,
                new TrialFunnelService(new Kits.MemoryFunnel(), Kits.Kit.Config(), clock),
                Kits.Kit.Retention(90),
                clock,
                Microsoft
                    .Extensions
                    .Logging
                    .Abstractions
                    .NullLogger<TrialRetentionService>
                    .Instance,
                configuration
            );
        var service = Service(null);
        var tenant = Guid.NewGuid();
        var (hiredTrial, hiredRel) = (Guid.NewGuid(), Guid.NewGuid());
        var (lapsedTrial, lapsedRel) = (Guid.NewGuid(), Guid.NewGuid());
        var (convertedTrial, convertedRel, convertedHire) = (
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid()
        );
        var ended = Now.AddDays(-100);
        await service.MarkEndedAsync(tenant, hiredRel, hiredTrial, ended, default);
        await service.MarkEndedAsync(tenant, lapsedRel, lapsedTrial, ended, default);
        await SeedRelationshipAsync(
            tenant,
            convertedRel,
            EmploymentRelationshipState.TrialActive,
            convertedTrial,
            Now.AddDays(-20)
        );
        await AppendAsync(
            tenant,
            convertedRel,
            Fact("business.name", "SAID", new { text = "Sharma Dental" }, "msg:1", Now.AddDays(-30))
        );
        await links.AddAsync(
            new TrialHireLink(
                tenant,
                Guid.NewGuid(),
                hiredTrial,
                hiredRel,
                TrialHireLinkKinds.Return,
                Now.AddDays(-50)
            ),
            default
        );
        await links.AddAsync(
            new TrialHireLink(
                tenant,
                convertedHire,
                convertedTrial,
                convertedRel,
                TrialHireLinkKinds.Conversion,
                Now.AddDays(-25)
            ),
            default
        );
        // Closing the converted trial writes its mark, with an end date of its own (the conversion time plus the retention period).
        var mark = await service.MarkConvertedAsync(
            tenant,
            convertedRel,
            convertedTrial,
            ended,
            default
        );
        Assert.Equal(TrialRetentionStates.Retained, mark.State);
        Assert.Equal(ended.AddDays(90), mark.RetainUntil);
        Assert.Equal(
            convertedTrial,
            (await store.GetByTrialAsync(tenant, convertedTrial, default))!.TrialId
        );

        var purged = await service.PurgeDueAsync(default);

        // The unhired trial is purged and the one hired after it ended is kept; the converted trial waits because its carry-over has not finished.
        Assert.Equal(1, purged);
        Assert.Equal(
            TrialRetentionStates.Hired,
            (await store.GetAsync(tenant, hiredRel, default))!.State
        );
        var lapsed = (await store.GetAsync(tenant, lapsedRel, default))!;
        Assert.Equal(TrialRetentionStates.Purged, lapsed.State);
        Assert.NotNull(lapsed.PurgedAt);
        Assert.Equal(
            (tenant, lapsedRel, TrialRetentionService.PurgeRequester),
            Assert.Single(erasure.Calls)
        );
        Assert.Equal(
            TrialRetentionStates.Retained,
            (await store.GetAsync(tenant, convertedRel, default))!.State
        );
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @r",
                ("r", convertedRel)
            )
        );

        // Once the carry-over has finished and by default (the Founder has not decided to erase it) the trial is kept for the hire that reads it; nothing is erased.
        Assert.True(await links.MarkCarryCompletedAsync(tenant, convertedHire, Now, default));
        Assert.Equal(0, await service.PurgeDueAsync(default));
        Assert.Equal(
            TrialRetentionStates.Hired,
            (await store.GetAsync(tenant, convertedRel, default))!.State
        );
        Assert.DoesNotContain(erasure.Calls, call => call.Item2 == convertedRel);

        // With the setting on, a converted trial whose carry-over finished is erased at the end of its retention, like any trial.
        var (trial2, rel2, hire2) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        await service.MarkConvertedAsync(tenant, rel2, trial2, ended, default);
        await links.AddAsync(
            new TrialHireLink(
                tenant,
                hire2,
                trial2,
                rel2,
                TrialHireLinkKinds.Conversion,
                Now.AddDays(-25)
            ),
            default
        );
        await links.MarkCarryCompletedAsync(tenant, hire2, Now, default);
        Assert.Equal(
            1,
            await Service(Kits.Kit.Config((TrialRetentionService.PurgeConvertedKey, "true")))
                .PurgeDueAsync(default)
        );
        Assert.Equal(
            TrialRetentionStates.Purged,
            (await store.GetAsync(tenant, rel2, default))!.State
        );
        Assert.Contains(erasure.Calls, call => call.Item2 == rel2);

        // The marks are written by the trial-end service only (an expired trial, or a converted one when it is closed).
        Assert.Equal(
            ["Services/TrialEndService.cs"],
            SourceFilesContaining(
                "src/business-platform",
                ".MarkEndedAsync(",
                ".MarkConvertedAsync("
            )
        );
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 7: direct hire comparison
    // ------------------------------------------------------------------------------------------------------------------------------------

    // R005 (desired behaviour; was the prediction that the first-turn snapshot differs only by fact rows): a direct hire starts with nothing; a trial hire differs by exactly what
    // the trial carried, its facts and its lessons, and by nothing invented (profile, goals, offers, workstreams, conversation stay the same).
    [Fact]
    public async Task R005_a_direct_hire_and_a_trial_hire_differ_on_the_first_turn_only_by_what_the_trial_carried()
    {
        var trial = await SeedTrialPictureAsync();
        var trialHire = Guid.NewGuid();
        var directHire = Guid.NewGuid();
        await SeedRelationshipAsync(
            trial.Tenant,
            directHire,
            EmploymentRelationshipState.Configuring
        );
        var (path, check) = await CheckAsync(trial);
        await path.Link.LinkAndCarryOverAsync(trial.Tenant, trialHire, check, default);
        var builder = SnapshotBuilder(trial.Ledger, path);

        var fromTrial = (
            await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, trialHire), default)
        )!;
        var direct = (
            await builder.BuildAsync(Wc225Kit.Mandate(trial.Tenant, directHire), default)
        )!;

        Assert.Equal(3, fromTrial.Kinds["facts"].Count);
        Assert.Empty(direct.Kinds["facts"]);
        foreach (var kind in new[] { "profile", "goals", "approved_offers", "workstreams" })
        {
            Assert.Empty(fromTrial.Kinds[kind]);
            Assert.Empty(direct.Kinds[kind]);
        }
        Assert.Equal(2, fromTrial.Ledger?.Lessons.Count ?? 0);
        Assert.Equal(0, direct.Ledger?.Lessons.Count ?? 0);
        Assert.Equal(direct.Conversation, fromTrial.Conversation);
        // The profiling progress differs the same way: the trial hire starts from the trial's piece states, the direct hire from none.
        var source = new TrialCarriedContextSource(
            path.Links,
            path.Carry,
            path.Link,
            ConversationFactory(),
            Kits.Kit.Config(),
            new Wc225Clock(Now)
        );
        Assert.Equal(
            ["business_name"],
            (await source.PieceStatesAsync(trial.Tenant, trialHire, default))!.Keys.ToArray()
        );
        Assert.Null(await source.PieceStatesAsync(trial.Tenant, directHire, default));
        // The continuity read is where they differ: references only.
        Assert.True((await path.Continuity.ReadAsync(trial.Tenant, trialHire, default)).TrialHire);
        Assert.False(
            (await path.Continuity.ReadAsync(trial.Tenant, directHire, default)).TrialHire
        );
    }
}
