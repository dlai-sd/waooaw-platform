// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S3: workstream, goal and skill linkage, verified skills and goal outcomes in the context read)
// Constitutional basis: C-059

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228GoalLinkageTests
{
    private static readonly DateTimeOffset Earlier = Wc225Kit.Now.AddDays(-3);
    private static readonly Guid GoalId = Guid.Parse("aaaaaaaa-1111-4000-8000-000000000001");
    private static readonly Guid NodeId = Guid.Parse("aaaaaaaa-2222-4000-8000-000000000002");
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    private static OperationItem Item(
        string kind,
        object payload,
        Guid? id = null,
        string state = OperationVocabulary.States.Approved,
        int version = 1,
        int approved = 1,
        Guid? tenant = null,
        Guid? relationship = null
    ) =>
        new(
            tenant ?? Wc225Kit.TenantA,
            relationship ?? Wc225Kit.Rel1,
            id ?? Guid.NewGuid(),
            kind,
            null,
            null,
            null,
            "An item",
            null,
            null,
            null,
            state,
            approved == version && approved > 0
                ? OperationVocabulary.AuthorStates.ApprovedVersion
                : OperationVocabulary.AuthorStates.AgentSuggested,
            version,
            approved,
            OperationVocabulary.Origins.Agent,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(payload),
            Earlier,
            Earlier,
            "test"
        );

    private static async Task<(
        ContextReadService Service,
        InMemoryAgentOperationStore Items
    )> RigAsync(params OperationItem[] items)
    {
        var store = new InMemoryAgentOperationStore();
        foreach (var item in items)
            await store.InsertAsync(item, default);
        return (
            new ContextReadService(
                new InMemoryContextFactStore(),
                new Wc213FakeObserved(),
                store,
                new FakeConnections(),
                new Wc225SilentDenials(),
                new Wc225Clock(Wc225Kit.Now)
            ),
            store
        );
    }

    private static Task<ContextReadResult> ReadAsync(
        ContextReadService service,
        Guid? tenant = null,
        Guid? relationship = null
    ) =>
        service.ReadAsync(
            new ContextScope(tenant ?? Wc225Kit.TenantA, relationship ?? Wc225Kit.Rel1),
            relationship ?? Wc225Kit.Rel1,
            [ContextKinds.Goals, ContextKinds.Workstreams],
            default
        );

    private static object Goal(string skill = "SKILL_ONE") =>
        new
        {
            skillId = skill,
            measure = "enquiries_per_week",
            baseline = "4",
            target = "10",
            cadence = "WEEKLY",
            unit = "enquiries",
            deadline = "2027-03-31",
            priority = "HIGH",
        };

    [Fact]
    public async Task AWorkstreamAndItsGoalAreLinkedBySkillAndTheReferencesAreTheEntryIds()
    {
        var (service, _) = await RigAsync(
            Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId),
            Item(
                OperationVocabulary.Kinds.PlanNode,
                new { skillId = "SKILL_ONE", workstreamId = "ws_a" },
                NodeId
            )
        );

        var result = await ReadAsync(service);

        var goal = Assert.Single(result.Kinds[ContextKinds.Goals]);
        var stream = Assert.Single(result.Kinds[ContextKinds.Workstreams]);
        Assert.Equal("SKILL_ONE", stream.Skill);
        Assert.Equal(goal.Id, stream.GoalRef);
        Assert.Equal(stream.Id, stream.WorkstreamRef);
        Assert.Equal(goal.Id, goal.GoalRef);
        Assert.Equal(stream.Id, goal.WorkstreamRef);
        Assert.Equal("SKILL_ONE", goal.Skill);
        Assert.Equal(stream.Id, goal.Value.GetProperty("workstreamRef").GetString());
    }

    [Fact]
    public async Task AWorkstreamThatNamesNoSkillOrGoalCarriesNoLinkAndNothingIsWrittenOnTheWire()
    {
        var (service, _) = await RigAsync(
            Item(OperationVocabulary.Kinds.PlanNode, new { workstreamId = "ws_a" }, NodeId)
        );

        var stream = Assert.Single((await ReadAsync(service)).Kinds[ContextKinds.Workstreams]);

        Assert.Null(stream.GoalRef);
        Assert.Null(stream.Skill);
        var wire = JsonSerializer.Serialize(stream, Web);
        Assert.DoesNotContain("goalRef", wire);
        Assert.DoesNotContain("\"skill\"", wire);
    }

    [Fact]
    public async Task ASkillNamedByTwoWorkstreamsGivesTheGoalNoSingleWorkstream()
    {
        var (service, _) = await RigAsync(
            Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId),
            Item(
                OperationVocabulary.Kinds.PlanNode,
                new { skillId = "SKILL_ONE", workstreamId = "ws_a" }
            ),
            Item(
                OperationVocabulary.Kinds.PlanNode,
                new { skillId = "SKILL_ONE", workstreamId = "ws_b" }
            )
        );

        var result = await ReadAsync(service);

        var goal = Assert.Single(result.Kinds[ContextKinds.Goals]);
        Assert.Null(goal.WorkstreamRef);
        Assert.False(goal.Value.TryGetProperty("workstreamRef", out _));
        Assert.All(
            result.Kinds[ContextKinds.Workstreams],
            stream => Assert.Equal(goal.Id, stream.GoalRef)
        );
    }

    [Fact]
    public async Task APayloadNamingAnotherRelationshipsGoalIsNotALinkAndOtherRelationshipsItemsAreNeverRead()
    {
        var foreign = Item(
            OperationVocabulary.Kinds.Goal,
            Goal(),
            Guid.NewGuid(),
            relationship: Wc225Kit.Rel2
        );
        var (service, _) = await RigAsync(
            foreign,
            Item(
                OperationVocabulary.Kinds.PlanNode,
                new { goalRef = foreign.ItemId.ToString("N"), workstreamId = "ws_a" },
                NodeId
            )
        );

        var own = await ReadAsync(service);
        var other = await ReadAsync(service, relationship: Wc225Kit.Rel2);
        var otherTenant = await ReadAsync(service, tenant: Wc225Kit.TenantB);

        Assert.Null(Assert.Single(own.Kinds[ContextKinds.Workstreams]).GoalRef);
        Assert.Empty(own.Kinds[ContextKinds.Goals]);
        Assert.Empty(other.Kinds[ContextKinds.Workstreams]);
        Assert.Equal(
            ContextLinks.GoalId(foreign),
            Assert.Single(other.Kinds[ContextKinds.Goals]).GoalRef
        );
        Assert.Empty(otherTenant.Kinds[ContextKinds.Goals]);
    }

    [Fact]
    public async Task APendingGoalCarriesItsGoalReferenceSkillAndWorkstream()
    {
        var (service, _) = await RigAsync(
            Item(
                OperationVocabulary.Kinds.Goal,
                Goal(),
                GoalId,
                OperationVocabulary.States.Proposed,
                1,
                0
            ),
            Item(
                OperationVocabulary.Kinds.PlanNode,
                new { skillId = "SKILL_ONE", workstreamId = "ws_a" },
                NodeId
            )
        );

        var goal = Assert.Single((await ReadAsync(service)).Kinds[ContextKinds.Goals]);

        Assert.Equal(OperationVocabulary.States.Proposed, goal.State);
        Assert.Equal(
            ContextLinks.GoalId(Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId)),
            goal.GoalRef
        );
        Assert.Equal("SKILL_ONE", goal.Skill);
        Assert.NotNull(goal.WorkstreamRef);
        Assert.False(goal.Value.TryGetProperty("confirmedAt", out _));
    }

    [Fact]
    public async Task TheGoalLedLayerCheckCountsExactlyTheGoalsTheContextReadServesAsConfirmed()
    {
        var (service, items) = await RigAsync(
            Item(
                OperationVocabulary.Kinds.Goal,
                Goal("S1"),
                state: OperationVocabulary.States.Confirmed
            ),
            Item(OperationVocabulary.Kinds.Goal, Goal("S2"), version: 2, approved: 2),
            Item(
                OperationVocabulary.Kinds.Goal,
                Goal("S3"),
                state: OperationVocabulary.States.PendingConfirmation
            ),
            Item(
                OperationVocabulary.Kinds.Goal,
                Goal("S4"),
                state: OperationVocabulary.States.Proposed,
                approved: 0
            ),
            Item(OperationVocabulary.Kinds.Goal, Goal("S5"), version: 2, approved: 1)
        );

        var served = (await ReadAsync(service))
            .Kinds[ContextKinds.Goals]
            .Where(entry => entry.Value.TryGetProperty("confirmedAt", out _))
            .Select(entry => entry.Skill ?? string.Empty)
            .Order()
            .ToArray();

        Assert.Equal(["S1", "S2"], served);
        var check = new Services.TrialPass.OperationActiveGoalCheck(items);
        Assert.True(await check.HasActiveGoalAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default));
        foreach (var skill in new[] { "S3", "S4", "S5" })
        {
            var (_, only) = await RigAsync(
                (await items.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default))
                    .Where(item => ContextLinks.SkillOf(item) == skill)
                    .ToArray()
            );
            Assert.False(
                await new Services.TrialPass.OperationActiveGoalCheck(only).HasActiveGoalAsync(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    default
                )
            );
        }
    }

    [Fact]
    public async Task AGoalEntryCarriesItsDefinitionRevisionAndConfirmationWhereTheRecordHoldsThem()
    {
        var (service, _) = await RigAsync(
            Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId, version: 3, approved: 3),
            Item(
                OperationVocabulary.Kinds.Goal,
                new { skillId = "SKILL_TWO", target = "better" },
                state: OperationVocabulary.States.Approved
            )
        );

        var goals = (await ReadAsync(service)).Kinds[ContextKinds.Goals];

        var value = goals.Single(entry => entry.Skill == "SKILL_ONE").Value;
        Assert.Equal("SKILL_ONE", value.GetProperty("skill").GetString());
        Assert.Equal("10", value.GetProperty("target").GetString());
        Assert.Equal("WEEKLY", value.GetProperty("cadence").GetString());
        Assert.Equal("enquiries", value.GetProperty("unit").GetString());
        Assert.Equal("2027-03-31", value.GetProperty("deadline").GetString());
        Assert.Equal("HIGH", value.GetProperty("priority").GetString());
        Assert.Equal(3, value.GetProperty("revision").GetInt32());
        Assert.Equal(Earlier, value.GetProperty("confirmedAt").GetDateTimeOffset());
        var sparse = goals.Single(entry => entry.Skill == "SKILL_TWO").Value;
        Assert.False(sparse.TryGetProperty("unit", out _));
        Assert.False(sparse.TryGetProperty("deadline", out _));
        Assert.False(sparse.TryGetProperty("priority", out _));
    }

    [Fact]
    public async Task OnlyAConfirmedGoalServesItsTargetAndCadenceAndAnotherRelationshipNeverSeesThem()
    {
        var (service, _) = await RigAsync(
            Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId),
            Item(
                OperationVocabulary.Kinds.Goal,
                Goal("SKILL_TWO"),
                state: OperationVocabulary.States.Proposed,
                version: 1,
                approved: 0
            ),
            Item(
                OperationVocabulary.Kinds.Goal,
                Goal("SKILL_THREE"),
                state: OperationVocabulary.States.Confirmed
            )
        );

        var goals = (await ReadAsync(service)).Kinds[ContextKinds.Goals];

        var confirmed = goals.Single(entry => entry.Skill == "SKILL_ONE").Value;
        Assert.Equal("10", confirmed.GetProperty("target").GetString());
        Assert.Equal("WEEKLY", confirmed.GetProperty("cadence").GetString());
        Assert.Equal("4", confirmed.GetProperty("baseline").GetString());
        Assert.Equal("enquiries_per_week", confirmed.GetProperty("measure").GetString());
        Assert.Equal(
            "10",
            goals
                .Single(entry => entry.Skill == "SKILL_THREE")
                .Value.GetProperty("target")
                .GetString()
        );
        var proposed = goals.Single(entry => entry.Skill == "SKILL_TWO").Value;
        Assert.False(proposed.TryGetProperty("target", out _));
        Assert.False(proposed.TryGetProperty("cadence", out _));
        Assert.False(proposed.TryGetProperty("confirmedAt", out _));
        Assert.Equal("4", proposed.GetProperty("baseline").GetString());
        var other = await ReadAsync(service, relationship: Wc225Kit.Rel2);
        Assert.DoesNotContain("\"target\"", JsonSerializer.Serialize(other.Kinds, Web));
        Assert.Empty(other.Kinds[ContextKinds.Goals]);
    }

    [Fact]
    public async Task ARevisionAndConfirmationTheGoalPayloadNamesAreServedAsTheyAre()
    {
        var (service, _) = await RigAsync(
            Item(
                OperationVocabulary.Kinds.Goal,
                new
                {
                    skillId = "SKILL_ONE",
                    revision = 7,
                    confirmedAt = "2026-12-01T00:00:00+00:00",
                }
            )
        );

        var value = Assert.Single((await ReadAsync(service)).Kinds[ContextKinds.Goals]).Value;

        Assert.Equal(7, value.GetProperty("revision").GetInt32());
        Assert.Equal("2026-12-01T00:00:00+00:00", value.GetProperty("confirmedAt").GetString());
    }

    // ---- verified skills -------------------------------------------------------------------------------------------------------------

    private static async Task<InMemoryLedgerStore> VerifiedAsync(
        LedgerScope scope,
        string skill,
        string metric,
        decimal value,
        DateTimeOffset computedAt
    )
    {
        var store = new InMemoryLedgerStore();
        await AddAsync(store, scope, skill, metric, value, computedAt);
        return store;
    }

    private static async Task AddAsync(
        InMemoryLedgerStore store,
        LedgerScope scope,
        string skill,
        string metric,
        decimal value,
        DateTimeOffset computedAt
    )
    {
        var id = Guid.NewGuid().ToString("N")[..8];
        await store.AddPredictionAsync(
            scope,
            new PredictionRecord(
                $"pred-{id}",
                skill,
                "1.0.0",
                "op",
                null,
                metric,
                4m,
                8m,
                "enquiries",
                "MEDIUM",
                30,
                [],
                Earlier
            ),
            default
        );
        await store.AddResultAsync(
            scope,
            new ResultRecord(
                $"res-{id}",
                $"evt-{id}",
                1,
                metric,
                value,
                "enquiries",
                computedAt,
                "platform",
                "work",
                "evidence",
                ResultDerivations.Independent,
                false,
                computedAt
            ),
            default
        );
        await store.AddReconciliationAsync(
            scope,
            new ReconciliationRecord($"rec-{id}", $"pred-{id}", $"res-{id}", true, 0m, computedAt),
            default
        );
    }

    [Fact]
    public async Task AVerifiedSkillIsListedWithItsLatestVerificationItsGoalAndItsWorkstreamAndOnlyForThisRelationship()
    {
        var scope = new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        var ledger = await VerifiedAsync(scope, "SKILL_ONE", "enquiries_per_week", 9m, Earlier);
        await AddAsync(ledger, scope, "SKILL_ONE", "enquiries_per_week", 11m, Wc225Kit.Now);
        await AddAsync(
            ledger,
            new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel2),
            "SKILL_OTHER",
            "m",
            1m,
            Wc225Kit.Now
        );
        var items = new InMemoryAgentOperationStore();
        await items.InsertAsync(Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId), default);
        var node = Item(
            OperationVocabulary.Kinds.PlanNode,
            new { skillId = "SKILL_ONE", workstreamId = "ws_a" },
            NodeId
        );
        await items.InsertAsync(node, default);
        var reader = new SkillReadinessReader(ledger, items);

        var rows = await reader.ReadAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default);
        var readiness = new SnapshotReadiness(rows, Wc225Kit.Now);

        var verified = Assert.Single(readiness.VerifiedSkills);
        Assert.Equal("SKILL_ONE", verified.Skill);
        Assert.Equal(Wc225Kit.Now, verified.VerifiedAt);
        Assert.Equal(
            ContextLinks.GoalId(Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId)),
            verified.GoalRef
        );
        Assert.Equal(ContextLinks.WorkstreamId(node), verified.WorkstreamRef);
        using var wire = JsonDocument.Parse(JsonSerializer.Serialize(readiness, Web));
        var row = wire.RootElement.GetProperty("verifiedSkills")[0];
        Assert.Equal(
            ["goalRef", "skill", "verifiedAt", "workstreamRef"],
            row.EnumerateObject().Select(property => property.Name).Order().ToArray()
        );
        Assert.Equal(
            "VERIFIED_OUTCOME",
            wire.RootElement.GetProperty("skills")[0].GetProperty("state").GetString()
        );
        Assert.Empty(
            new SnapshotReadiness(
                await reader.ReadAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, default),
                Wc225Kit.Now
            ).VerifiedSkills
        );
    }

    [Fact]
    public async Task AVerifiedSkillWithNoGoalOrWorkstreamRecordHasNoLinkAndAGoalOnlySkillIsNotVerified()
    {
        var scope = new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        var ledger = await VerifiedAsync(scope, "SKILL_ONE", "m", 1m, Earlier);
        var items = new InMemoryAgentOperationStore();
        await items.InsertAsync(Item(OperationVocabulary.Kinds.Goal, Goal("SKILL_TWO")), default);

        var rows = await new SkillReadinessReader(ledger, items).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            default
        );

        var verified = Assert.Single(new SnapshotReadiness(rows, Wc225Kit.Now).VerifiedSkills);
        Assert.Null(verified.GoalRef);
        Assert.Null(verified.WorkstreamRef);
        Assert.Equal(
            SkillReadinessStates.ApprovedGoal,
            rows.Single(row => row.SkillId == "SKILL_TWO").State
        );
    }

    // ---- ledger outcomes -------------------------------------------------------------------------------------------------------------

    private static ImprovementLedgerService LedgerFor(
        InMemoryLedgerStore store,
        InMemoryAgentOperationStore items
    ) =>
        new(
            store,
            new OperationGoalBaselineSource(items),
            new Wc225SilentDenials(),
            new Wc225Clock(Wc225Kit.Now)
        );

    [Fact]
    public async Task AnOutcomeCarriesSkillMetricUnitValueAndTimeAndTheGoalItMeasuresOnlyWhenTheGoalNamesThatMetric()
    {
        var scope = new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        var store = await VerifiedAsync(scope, "SKILL_ONE", "enquiries_per_week", 9m, Earlier);
        await AddAsync(store, scope, "SKILL_ONE", "other_metric", 2m, Earlier.AddDays(1));
        var items = new InMemoryAgentOperationStore();
        var goal = Item(OperationVocabulary.Kinds.Goal, Goal(), GoalId, version: 2, approved: 2);
        await items.InsertAsync(goal, default);

        var context = await LedgerFor(store, items)
            .ContextAsync(scope, Wc225Kit.Rel1, "SKILL_ONE", default);

        var measured = context.Reconciliations.Single(row => row.Metric == "enquiries_per_week");
        Assert.Equal("SKILL_ONE", measured.Skill);
        Assert.Equal(9m, measured.Value);
        Assert.Equal("enquiries", measured.Unit);
        Assert.Equal(Earlier, measured.ComputedAt);
        Assert.Equal(ContextLinks.GoalId(goal), measured.GoalRef);
        Assert.Equal(2, measured.GoalRevision);
        var unbound = context.Reconciliations.Single(row => row.Metric == "other_metric");
        Assert.Null(unbound.GoalRef);
        Assert.Null(unbound.GoalRevision);
        using var wire = JsonDocument.Parse(JsonSerializer.Serialize(unbound, Web));
        Assert.False(wire.RootElement.TryGetProperty("goalRef", out _));
        Assert.Equal(2m, wire.RootElement.GetProperty("value").GetDecimal());
    }

    [Fact]
    public async Task AnotherRelationshipsGoalNeverBindsAnOutcome()
    {
        var scope = new LedgerScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        var store = await VerifiedAsync(scope, "SKILL_ONE", "enquiries_per_week", 9m, Earlier);
        var items = new InMemoryAgentOperationStore();
        await items.InsertAsync(
            Item(OperationVocabulary.Kinds.Goal, Goal(), relationship: Wc225Kit.Rel2),
            default
        );

        var context = await LedgerFor(store, items)
            .ContextAsync(scope, Wc225Kit.Rel1, "SKILL_ONE", default);

        Assert.Null(Assert.Single(context.Reconciliations).GoalRef);
    }
}
