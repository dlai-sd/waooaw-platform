// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 and 2 (the Business Platform half of the goal journey, on real services and a real PostgreSQL)
// Constitutional basis: C-059, ADR-046

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Moq;
using Npgsql;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

/// <summary>
/// The goal journey of the Business Platform on the real services, controllers and stores, against a PostgreSQL built from the whole init chain and used as the
/// application login (bp_runtime, row security forced), with every switch the journey needs on. Only ports to other systems are stand-ins (the owner's membership
/// check, the customer's connections, package limits, the WhatsApp sender, which is closed). It writes the exact JSON the runtime will read to the directory named by
/// WC228_WIRE_DIR (default test-results/wc228-wire under the repository), with the ids and times that are not deterministic replaced by placeholders.
/// </summary>
public sealed class Wc228GoalJourneyBpTests(
    HireChainDatabase database,
    OwnerGatewayIdentityFixture identity
) : IClassFixture<HireChainDatabase>, IClassFixture<OwnerGatewayIdentityFixture>, IDisposable
{
    private static readonly Guid Tenant = Guid.Parse("00000228-0000-4000-8000-0000000000a1");
    private static readonly Guid Rel1 = Guid.Parse("00000228-0000-4000-8000-0000000000b1");
    private static readonly Guid Rel2 = Guid.Parse("00000228-0000-4000-8000-0000000000b2");
    private static readonly DateTimeOffset T0 = new(2026, 12, 10, 6, 30, 0, TimeSpan.Zero);
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);
    private const string EngagementKey = "0123456789abcdef01234567";
    private const string SecondEngagementKey = "fedcba9876543210fedcba98";
    private const string Metric = "enquiries_per_week";

    private sealed class StepClock(DateTimeOffset start) : TimeProvider
    {
        public DateTimeOffset Value { get; set; } = start;

        public override DateTimeOffset GetUtcNow() => Value;
    }

    private readonly X509Certificate2 _peer = X509Certificate2.CreateFromPem(
        File.ReadAllText(
            Path.Combine(
                identity.CredentialsPath,
                "workloads",
                "professional-runtime",
                "tls-cert.pem"
            )
        )
    );
    private readonly StepClock _clock = new(T0);
    private readonly Dictionary<string, string> _scrub = [];

    private IConfiguration Config() =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = identity.CredentialsPath,
                    [SchedulerOptions.EnabledKey] = "true",
                    [EngagementSwitches.Enabled] = "true",
                    [MemorySwitches.IndustryKnowledgeWrite] = "true",
                    [MemorySwitches.PendingApprovals] = "true",
                    [MemorySwitches.ContextRead] = "true",
                    [MemorySwitches.SkillReadiness] = "true",
                    [MemorySwitches.ImprovementLedger] = "true",
                    [MemorySwitches.OwnerStatements] = "true",
                }
            )
            .Build();

    // ---- the world: real stores and services on the real database ---------------------------------------------------------------------

    private sealed record World(
        PostgresAgentOperationStore Items,
        AgentOperationService Operations,
        OperationCaller Owner,
        string Skill,
        PostgresContextFactStore Facts,
        PostgresLedgerStore LedgerStore,
        ImprovementLedgerService Ledger,
        RealWorkArtifactService Artifacts,
        ContextSnapshotBuilder Snapshots,
        EngagementContextService Engagement,
        AgentDeclaredAlertService Alerts,
        PooledDbContextFactory<EmploymentRelationshipDbContext> Employment,
        OwnerMemoryController OwnerMemory,
        IndustryKnowledgeWriteController Knowledge,
        EngagementContextController EngagementRoute,
        AlertDeclareController Declare,
        AlertCancelNudgesController Cancel,
        InferenceWorkloadValidator Validator
    );

    private World Build()
    {
        var connection = database.RuntimeConnectionString;
        var config = Config();
        var accessor = new HttpContextAccessor { HttpContext = new DefaultHttpContext() };
        accessor.HttpContext.Items[TenantIsolationMiddleware.TenantIdItemKey] = Tenant.ToString(
            "D"
        );
        var employment = new PooledDbContextFactory<EmploymentRelationshipDbContext>(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(connection)
                .AddInterceptors(
                    new TenantDbConnectionInterceptor(
                        accessor,
                        NullLogger<TenantDbConnectionInterceptor>.Instance
                    )
                )
                .Options
        );
        var conversations = new PooledDbContextFactory<ConversationStoreDbContext>(
            new DbContextOptionsBuilder<ConversationStoreDbContext>().UseNpgsql(connection).Options
        );
        var items = new PostgresAgentOperationStore(conversations);
        var harness = new Harness();
        var skill = harness.Declaration.Cadence.First().SkillId;
        var operations = new AgentOperationService(
            items,
            harness.Relationships,
            harness.Limits,
            harness.Connections,
            harness.Alerts,
            _clock,
            false
        );
        var facts = new PostgresContextFactStore(connection);
        var writer = new ContextFactWriter(facts, _clock);
        var ledgerStore = new PostgresLedgerStore(connection);
        var ledger = new ImprovementLedgerService(
            ledgerStore,
            new OperationGoalBaselineSource(items),
            new Wc225SilentDenials(),
            _clock
        );
        var realWork = new PostgresRealWorkLedger(connection);
        var reader = new ContextReadService(
            facts,
            new PostgresObservationFactSource(connection),
            items,
            new FakeConnections(),
            new Wc225SilentDenials(),
            _clock
        );
        var memory = new OwnerMemoryService(writer, facts, _clock);
        var snapshots = new ContextSnapshotBuilder(
            reader,
            config,
            _clock,
            null,
            ledger,
            null,
            new SkillReadinessReader(ledgerStore, items),
            memory,
            new PendingApprovalReader(realWork, items, _clock)
        );
        var preferences = new EngagementPreferenceService(writer, facts, _clock);
        var engagement = new EngagementContextService(
            snapshots,
            preferences,
            new EngagementRecordReader(employment, facts, _clock),
            ledger,
            config
        );
        var languages = new UnknownOwnerLanguageSource();
        var alerts = new AgentDeclaredAlertService(
            new AlertPolicyService(
                employment,
                Options.Create(new AlertDeliveryOptions()),
                new UnavailableProactiveAllowance(),
                new ClosedAlertWhatsAppSender(),
                _clock
            ),
            new ApprovalDigestBuilder(Mock.Of<IApprovalDigestSource>(), languages),
            languages,
            employment,
            Options.Create(new AgentDeclaredAlertOptions()),
            _clock,
            config,
            writer
        );
        var validator = new InferenceWorkloadValidator(config, TimeProvider.System);
        var access = new Mock<IInboxOwnerAccess>();
        access
            .Setup(value =>
                value.IsActiveParticipantAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(true);
        var ownerContext = new DefaultHttpContext();
        ownerContext.Items[CustomerMembershipMiddleware.MembershipItem] =
            new CustomerWorkspaceMembership(Guid.NewGuid(), Tenant, Guid.NewGuid(), ["OWNER"]);
        T Controller<T>(T controller, HttpContext? context = null)
            where T : ControllerBase
        {
            controller.ControllerContext = new ControllerContext
            {
                HttpContext = context ?? new DefaultHttpContext(),
            };
            return controller;
        }
        return new World(
            items,
            operations,
            new OperationCaller(Tenant, Rel1, Guid.NewGuid(), "customer", "customer_owner"),
            skill,
            facts,
            ledgerStore,
            ledger,
            new RealWorkArtifactService(realWork, _clock),
            snapshots,
            engagement,
            alerts,
            employment,
            Controller(
                new OwnerMemoryController(config, access.Object, memory, preferences),
                ownerContext
            ),
            Controller(
                new IndustryKnowledgeWriteController(
                    new MemoryWorkloadAuthority(validator),
                    new IndustryKnowledgeSubmissionService(
                        new IndustryKnowledgeRecorder(writer, _clock),
                        facts,
                        new LoggingKnowledgeWriteAudit(
                            NullLogger<LoggingKnowledgeWriteAudit>.Instance
                        ),
                        _clock
                    ),
                    config,
                    NullLogger<IndustryKnowledgeWriteController>.Instance
                )
            ),
            Controller(new EngagementContextController(validator, engagement, config)),
            Controller(
                new AlertDeclareController(
                    validator,
                    alerts,
                    NullLogger<AlertDeclareController>.Instance
                )
            ),
            Controller(
                new AlertCancelNudgesController(
                    validator,
                    alerts,
                    NullLogger<AlertCancelNudgesController>.Instance
                )
            ),
            validator
        );
    }

    // ---- helpers ----------------------------------------------------------------------------------------------------------------------

    private static string Json(object? value) => JsonSerializer.Serialize(value, Web);

    private static (int Status, string Body) Answer(IActionResult result)
    {
        var objectResult = Assert.IsAssignableFrom<ObjectResult>(result);
        return (objectResult.StatusCode ?? 200, Json(objectResult.Value));
    }

    private void Sign(
        ControllerBase controller,
        JsonElement body,
        string route,
        string purpose,
        string operation,
        string actorSource,
        Guid relationship
    )
    {
        using var manifest = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(identity.CredentialsPath, "manifest.json"))
        );
        var workloads = manifest.RootElement.GetProperty("workloads");
        var source = workloads.GetProperty("professional-runtime");
        var target = workloads.GetProperty("business-platform");
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var envelope = new Dictionary<string, object>
        {
            ["issuer_uri"] = source.GetProperty("identity_uri").GetString()!,
            ["key_id"] = source.GetProperty("delegation_key_id").GetString()!,
            ["target_audience"] = target.GetProperty("audience").GetString()!,
            ["method"] = "POST",
            ["route"] = route,
            ["operation"] = operation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = purpose,
            ["actor_source"] = actorSource,
            ["request_digest"] = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            ),
            ["issued_at"] = now,
            ["not_before"] = now,
            ["expires_at"] = now + 60,
            ["tenant_id"] = Tenant.ToString("D"),
            ["relationship_id"] = relationship.ToString("D"),
            ["actor_subject"] = "professional-runtime",
            ["effective_role"] = "PROFESSIONAL_RUNTIME",
            ["subject_reference"] = Guid.NewGuid().ToString("D"),
            ["command_id"] = Guid.NewGuid().ToString("D"),
            ["idempotency_key"] = Guid.NewGuid().ToString("D"),
            ["expected_versions"] = new Dictionary<string, string>(),
            ["envelope_id"] = Guid.NewGuid().ToString("D"),
        };
        using var signing = ECDsa.Create();
        signing.ImportFromPem(
            File.ReadAllText(
                Path.Combine(
                    identity.CredentialsPath,
                    "workloads",
                    "professional-runtime",
                    "delegation-key.pem"
                )
            )
        );
        var payload = JsonSerializer.SerializeToUtf8Bytes(envelope);
        static string Encode(byte[] value) =>
            Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
        var http = controller.HttpContext;
        http.Request.Method = "POST";
        http.Request.Path = route;
        http.Connection.ClientCertificate = _peer;
        http.Request.Headers.Authorization =
            "Bearer "
            + Encode(payload)
            + "."
            + Encode(
                signing.SignData(
                    payload,
                    HashAlgorithmName.SHA256,
                    DSASignatureFormat.Rfc3279DerSequence
                )
            );
    }

    private async Task<(int Status, string Body)> KnowledgeAsync(
        World world,
        object claim,
        Guid relationship
    )
    {
        var body = JsonSerializer.SerializeToElement(claim, Web);
        var route = MemoryWorkloadAuthority.KnowledgeRoute;
        Sign(
            world.Knowledge,
            body,
            route,
            MemoryWorkloadAuthority.PurposeOf(route),
            MemoryWorkloadAuthority.OperationOf(route),
            MemoryWorkloadAuthority.ActorSource,
            relationship
        );
        return Answer(await world.Knowledge.WriteAsync(body, default));
    }

    private async Task<(int Status, string Body)> ContextRouteAsync(World world, Guid relationship)
    {
        var body = JsonSerializer.SerializeToElement(new { requestId = Guid.NewGuid() }, Web);
        Sign(
            world.EngagementRoute,
            body,
            EngagementContextController.ContextRoute,
            EngagementContextController.ContextPurpose,
            EngagementContextController.ContextOperation,
            SchedulerInternalController.ActorSource,
            relationship
        );
        return Answer(await world.EngagementRoute.ReadAsync(body, default));
    }

    private async Task<(int Status, string Body)> DeclareAsync(
        World world,
        Guid relationship,
        string key,
        string goalRef,
        string state,
        string body
    )
    {
        var element = JsonSerializer.SerializeToElement(
            new Dictionary<string, object?>
            {
                ["schemaVersion"] = "1.0",
                ["tenantId"] = Tenant,
                ["relationshipId"] = relationship,
                ["source"] = "GOAL_ENGAGEMENT",
                ["signal"] = "NUDGE",
                ["severity"] = "INFO",
                ["period"] = key,
                ["goalRef"] = goalRef,
                ["state"] = state,
                ["nextKind"] = "PROPOSE_SKILL",
                ["nextSkill"] = world.Skill,
                ["evidenceValue"] = "9",
                ["body"] = body,
            },
            Web
        );
        Sign(
            world.Declare,
            element,
            "/" + AlertDeclareController.Route,
            AlertDeclareController.Purpose,
            AlertDeclareController.Operation,
            AlertDeclareController.ActorSource,
            relationship
        );
        return Answer(await world.Declare.DeclareAsync(element, default));
    }

    private async Task<ContextSnapshot> SnapshotAsync(World world, Guid relationship) =>
        (await world.Snapshots.BuildForRelationshipAsync(Tenant, relationship, default))!;

    private static JsonElement Goal(ContextSnapshot snapshot) =>
        JsonSerializer
            .SerializeToElement(Assert.Single(snapshot.Kinds[ContextKinds.Goals]), Web)
            .Clone();

    private void Fixture(string name, string json)
    {
        var scrubbed = json;
        foreach (var pair in _scrub)
            scrubbed = scrubbed.Replace(pair.Key, pair.Value);
        var node = JsonNode.Parse(scrubbed)!;
        var directory =
            Environment.GetEnvironmentVariable("WC228_WIRE_DIR")
            ?? Path.Combine(RepositoryPaths.Root(), "test-results", "wc228-wire");
        Directory.CreateDirectory(directory);
        File.WriteAllText(
            Path.Combine(directory, name + ".json"),
            node.ToJsonString(
                new JsonSerializerOptions
                {
                    WriteIndented = true,
                    Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
                }
            ) + "\n"
        );
    }

    private async Task<(int Status, string Body)> OwnerAsync(Func<Task<IActionResult>> call) =>
        Answer(await call());

    private async Task<List<CustomerAlert>> AlertsAsync(World world, Guid relationship)
    {
        await using var db = world.Employment.CreateDbContext();
        return await db
            .CustomerAlerts.Where(alert => alert.RelationshipId == relationship)
            .ToListAsync();
    }

    // ---- the journey ------------------------------------------------------------------------------------------------------------------

    [Fact]
    public async Task TheGoalJourneyRunsOnRealServicesAndARealDatabaseAndWritesTheWireFixtures()
    {
        var world = Build();
        var skill = world.Skill;

        // (1) The agent proposes a measurable goal; it exposes no target until the owner confirms it.
        var proposed = await world.Operations.ProposeAsync(
            world.Owner,
            [
                new OperationProposal(
                    "goal-1",
                    "GOAL",
                    null,
                    null,
                    null,
                    "Get more enquiries",
                    null,
                    null,
                    null,
                    "https://example.org/insights",
                    "Last month's baseline.",
                    0.8,
                    null,
                    null,
                    JsonSerializer.SerializeToElement(
                        new
                        {
                            skillId = skill,
                            measure = Metric,
                            unit = "enquiries",
                            baseline = "4",
                            target = "10",
                            cadence = "WEEKLY",
                            evidenceSource = "insights",
                            authorityState = "RECOMMEND_ONLY",
                        }
                    )
                ),
            ],
            default
        );
        Assert.Equal(1, proposed.Stored);
        var pending = Goal(await SnapshotAsync(world, Rel1));
        Assert.Equal("PROPOSED", pending.GetProperty("state").GetString());
        Assert.False(pending.GetProperty("value").TryGetProperty("target", out _));
        Assert.False(pending.GetProperty("value").TryGetProperty("confirmedAt", out _));

        await world.Operations.ConfirmGoalAsync(world.Owner, skill, true, null, default);
        var confirmed = await SnapshotAsync(world, Rel1);
        var goal = Goal(confirmed);
        var value = goal.GetProperty("value");
        Assert.Equal("CONFIRMED", goal.GetProperty("state").GetString());
        Assert.Equal(
            ("10", "WEEKLY", "enquiries", skill),
            (
                value.GetProperty("target").GetString(),
                value.GetProperty("cadence").GetString(),
                value.GetProperty("unit").GetString(),
                value.GetProperty("skill").GetString()
            )
        );
        Assert.Equal(T0, value.GetProperty("confirmedAt").GetDateTimeOffset());
        Assert.True(value.GetProperty("revision").GetInt32() >= 1);
        Assert.Equal(goal.GetProperty("id").GetString(), goal.GetProperty("goalRef").GetString());
        Assert.Empty((await SnapshotAsync(world, Rel2)).Kinds[ContextKinds.Goals]);
        var goalId = goal.GetProperty("id").GetString()!;
        // the goal's id is derived from the relationship and skill, so it is stable; only the artifact id is random and is replaced
        Fixture("snapshot-1-goal-confirmed", Json(confirmed));

        // (2) The owner sets engagement preferences through the owner-memory endpoint.
        var set = await OwnerAsync(() =>
            world.OwnerMemory.SetPreferencesAsync(
                Rel1,
                JsonSerializer.SerializeToElement(
                    new
                    {
                        enabled = true,
                        minimumHours = 24,
                        maximumPerWeek = 3,
                    }
                ),
                default
            )
        );
        Assert.Equal(200, set.Status);
        var withPreferences = await ContextRouteAsync(world, Rel1);
        Assert.Equal(200, withPreferences.Status);
        using (var document = JsonDocument.Parse(withPreferences.Body))
            Assert.Equal(
                "{\"enabled\":true,\"minimumHours\":24,\"maximumPerWeek\":3}",
                document.RootElement.GetProperty("preferences").GetRawText()
            );
        Assert.Contains(
            "\"preferences\":{\"enabled\":false}",
            (await ContextRouteAsync(world, Rel2)).Body
        );
        Fixture("engagement-context-2-preferences", withPreferences.Body);

        // (3) A signed knowledge write is stored as an observed industry fact for this relationship only.
        var claim = new
        {
            key = "industry.terminology.0123456789",
            text = "An aligner is a removable orthodontic appliance.",
            quote = "removable orthodontic appliance",
            sourceUrl = "https://indiandentalassociation.org/glossary",
            retrievedOn = "2026-12-01",
            claimKind = "TERMINOLOGY",
            risk = "LOWER",
            verificationLevel = 1,
            support = "SUPPORTED",
            knowledgeClass = "PUBLIC_INDUSTRY",
            corroboratedBy = Array.Empty<string>(),
        };
        Assert.Equal(
            (200, "{\"status\":\"RECORDED\",\"key\":\"industry.terminology.0123456789\"}"),
            await KnowledgeAsync(world, claim, Rel1)
        );
        Assert.Equal(
            (200, "{\"status\":\"ALREADY_RECORDED\",\"key\":\"industry.terminology.0123456789\"}"),
            await KnowledgeAsync(world, claim, Rel1)
        );
        var rejected = await KnowledgeAsync(
            world,
            new
            {
                claim.key,
                claim.text,
                claim.quote,
                claim.sourceUrl,
                claim.retrievedOn,
                claim.claimKind,
                claim.risk,
                claim.verificationLevel,
                support = "NOT_SUPPORTED",
                claim.knowledgeClass,
                claim.corroboratedBy,
            },
            Rel1
        );
        Assert.Equal((400, "{\"code\":\"knowledge_support_not_established\"}"), rejected);
        var withKnowledge = await SnapshotAsync(world, Rel1);
        var fact = Assert.Single(
            withKnowledge.Kinds[ContextKinds.Facts],
            entry => entry.Title == "industry.terminology.0123456789"
        );
        Assert.Equal("OBSERVED", fact.Provenance);
        Assert.DoesNotContain(
            (await SnapshotAsync(world, Rel2)).Kinds[ContextKinds.Facts],
            entry => entry.Title.StartsWith("industry.", StringComparison.Ordinal)
        );
        Fixture("snapshot-3-knowledge-fact", Json(withKnowledge));

        // (4) A verified outcome for the skill and a PROPOSED artifact for it: readiness and pending approvals link to the owner's goal.
        var prediction = await world.Ledger.RecordPredictionAsync(
            new LedgerScope(Tenant, Rel1),
            new PredictionInput(
                skill,
                "1.0.0",
                "ledger.prediction",
                "inv_1",
                Metric,
                7m,
                12m,
                "enquiries",
                "low",
                28,
                ["Last month's enquiries"]
            ),
            "p1",
            default
        );
        Assert.NotNull(prediction);
        _clock.Value = T0.AddHours(1);
        var result = await world.Ledger.RecordResultAsync(
            new LedgerScope(Tenant, Rel1),
            new ResultInput(
                "evt_1",
                1,
                Metric,
                9m,
                "enquiries",
                T0.AddMinutes(30),
                "insights_read",
                "work_1",
                "evidence_1",
                ResultDerivations.Independent
            ),
            default
        );
        Assert.NotNull(result.Reconciliation);
        var artifact = world.Artifacts.Propose(
            Tenant,
            Rel1,
            new ArtifactProposal(
                "CONTENT",
                JsonSerializer.SerializeToElement(
                    new { skillId = skill, text = "Draft calendar wording that must not be served" }
                ),
                "A content calendar for the month."
            )
        );
        world.Artifacts.Propose(
            Tenant,
            Rel2,
            new ArtifactProposal(
                "CONTENT",
                JsonSerializer.SerializeToElement(new { skillId = skill }),
                "Another relationship's draft."
            )
        );
        _scrub[artifact.ArtifactId.ToString()] = "<artifactId>";
        var withPending = await SnapshotAsync(world, Rel1);
        var row = Assert.Single(withPending.PendingApprovals!);
        Assert.Equal(
            (artifact.ArtifactId, "CONTENT", skill, goalId),
            (row.ArtifactId, row.Kind, row.Skill, row.GoalRef)
        );
        Assert.Equal(T0.AddHours(1), row.ProposedAt);
        var verified = Assert.Single(withPending.Readiness!.VerifiedSkills);
        Assert.Equal((skill, goalId), (verified.Skill, verified.GoalRef));
        Assert.DoesNotContain("must not be served", Json(withPending));
        Assert.Equal(
            artifact.ArtifactId,
            Assert.Single((await SnapshotAsync(world, Rel1)).PendingApprovals!).ArtifactId
        );
        Assert.NotEqual(
            artifact.ArtifactId,
            Assert.Single((await SnapshotAsync(world, Rel2)).PendingApprovals!).ArtifactId
        );
        Fixture("snapshot-4-pending-approval-and-verified-skill", Json(withPending));

        // (5) The signed goal-engagement declaration is in-app only and idempotent; the record shows it and the second relationship sees nothing.
        var declared = await DeclareAsync(
            world,
            Rel1,
            EngagementKey,
            goalId,
            "IN_PROGRESS",
            "Your enquiries goal has a new result. Want to look at it together?"
        );
        Assert.Equal(200, declared.Status);
        using (var document = JsonDocument.Parse(declared.Body))
        {
            Assert.Equal(
                "portal",
                Assert
                    .Single(document.RootElement.GetProperty("channels").EnumerateArray())
                    .GetString()
            );
            Assert.Equal(
                WhatsAppDecisions.ClassNotEligible,
                document.RootElement.GetProperty("whatsappDecision").GetString()
            );
            Assert.False(document.RootElement.GetProperty("deduplicated").GetBoolean());
        }
        var replay = await DeclareAsync(
            world,
            Rel1,
            EngagementKey,
            goalId,
            "IN_PROGRESS",
            "Your enquiries goal has a new result. Want to look at it together?"
        );
        Assert.Contains("\"deduplicated\":true", replay.Body);
        var rows = await AlertsAsync(world, Rel1);
        var alert = Assert.Single(rows);
        Assert.Equal(
            (AlertSources.AgentDeclared, "NUDGE", goalId),
            (alert.Source, alert.Category, alert.DestinationSubjectId)
        );
        Assert.StartsWith(AlertSources.GoalEngagementKeyPrefix, alert.DedupKey);
        await using (var db = world.Employment.CreateDbContext())
        {
            var deliveries = await db
                .AlertDeliveries.Where(delivery => delivery.AlertId == alert.AlertId)
                .ToListAsync();
            Assert.NotEmpty(deliveries);
            Assert.All(
                deliveries,
                delivery => Assert.Equal(AlertChannels.Portal, delivery.Channel)
            );
        }
        var withRecord = await ContextRouteAsync(world, Rel1);
        using (var document = JsonDocument.Parse(withRecord.Body))
        {
            var entry = Assert.Single(document.RootElement.GetProperty("record").EnumerateArray());
            Assert.Equal(
                (EngagementKey, goalId, "IN_PROGRESS", "PROPOSE_SKILL", skill, "9"),
                (
                    entry.GetProperty("key").GetString(),
                    entry.GetProperty("goalId").GetString(),
                    entry.GetProperty("state").GetString(),
                    entry.GetProperty("nextKind").GetString(),
                    entry.GetProperty("nextSkill").GetString(),
                    entry.GetProperty("evidenceValue").GetString()
                )
            );
            Assert.Equal(T0.AddHours(1), entry.GetProperty("at").GetDateTimeOffset());
            Assert.True(document.RootElement.GetProperty("outcomes").GetArrayLength() >= 1);
            Assert.Equal(
                goalId,
                document.RootElement.GetProperty("outcomes")[0].GetProperty("goalRef").GetString()
            );
        }
        Assert.Contains("\"record\":[]", (await ContextRouteAsync(world, Rel2)).Body);
        Fixture("engagement-context-5-record", withRecord.Body);

        // (6) The owner retracts the preference: engagement is off again. BP still accepts a further declaration; the runtime decides whether to send.
        var retracted = await OwnerAsync(() =>
            world.OwnerMemory.RetractAsync(
                Rel1,
                new OwnerMemoryRetractionRequest(EngagementPreferenceService.Key),
                default
            )
        );
        Assert.Equal(200, retracted.Status);
        _clock.Value = T0.AddHours(1).AddMinutes(1);
        Assert.Equal(
            200,
            (
                await DeclareAsync(
                    world,
                    Rel1,
                    SecondEngagementKey,
                    goalId,
                    "TARGET_MET",
                    "Your enquiries goal reached its target. Shall we plan what comes next?"
                )
            ).Status
        );
        var afterRetraction = await ContextRouteAsync(world, Rel1);
        using (var document = JsonDocument.Parse(afterRetraction.Body))
        {
            Assert.Equal(
                "{\"enabled\":false}",
                document.RootElement.GetProperty("preferences").GetRawText()
            );
            Assert.Equal(2, document.RootElement.GetProperty("record").GetArrayLength());
            Assert.Equal(
                SecondEngagementKey,
                document.RootElement.GetProperty("record")[0].GetProperty("key").GetString()
            );
        }
        Fixture("engagement-context-6-preferences-retracted", afterRetraction.Body);

        // (7) Cancel-nudges closes the unread engagement alerts of this relationship only.
        var cancelBody = JsonSerializer.SerializeToElement(
            new
            {
                schemaVersion = "1.0",
                tenantId = Tenant,
                relationshipId = Rel1,
            },
            Web
        );
        Sign(
            world.Cancel,
            cancelBody,
            "/" + AlertCancelNudgesController.Route,
            AlertCancelNudgesController.Purpose,
            AlertCancelNudgesController.Operation,
            AlertCancelNudgesController.ActorSource,
            Rel1
        );
        var cancelled = Answer(await world.Cancel.CancelAsync(cancelBody, default));
        Assert.Equal((200, "{\"cancelled\":2}"), cancelled);
        Assert.All(
            await AlertsAsync(world, Rel1),
            closed => Assert.Equal("ACKNOWLEDGED", closed.ReadState)
        );
        Assert.Empty(await AlertsAsync(world, Rel2));
    }

    public void Dispose() => _peer.Dispose();
}
