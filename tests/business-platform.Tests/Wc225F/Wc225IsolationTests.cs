// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md Story 7 (R056-R058; six surfaces across two tenants and two relationships)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.ProfessionalTrace;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Services.TrialPlanner;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

internal sealed class Wc225Clock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

internal sealed class Wc225SilentDenials : IScopeDenialLog
{
    public void Denied(
        string surface,
        Guid tenantId,
        Guid tokenRelationshipId,
        Guid requestedRelationshipId
    ) { }
}

/// <summary>The planner store as row security presents it: a read only ever sees the one tenant and relationship it names.</summary>
internal sealed class Wc225TurnStore : ITrialPlannerStore
{
    private readonly Dictionary<(Guid, Guid, Guid, int), JsonElement> turns = [];

    public void Add(Guid tenant, Guid relationship, Guid run, int step, object record) =>
        turns[(tenant, relationship, run, step)] = JsonSerializer.SerializeToElement(record);

    public Task<JsonElement?> GetFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        CancellationToken ct
    ) => Task.FromResult<JsonElement?>(null);

    public Task PutFactAsync(
        Guid tenantId,
        Guid relationshipId,
        string key,
        JsonElement value,
        CancellationToken ct
    ) => Task.CompletedTask;

    public Task<bool> AppendTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        string dayKey,
        bool largeMoment,
        JsonElement record,
        CancellationToken ct
    ) => Task.FromResult(true);

    public Task<JsonElement?> GetTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid runId,
        int stepIndex,
        CancellationToken ct
    ) =>
        Task.FromResult(
            turns.TryGetValue((tenantId, relationshipId, runId, stepIndex), out var found)
                ? (JsonElement?)found
                : null
        );

    public Task<int> CountLargeMomentsAsync(
        Guid tenantId,
        Guid relationshipId,
        string dayKey,
        CancellationToken ct
    ) => Task.FromResult(0);
}

/// <summary>Billing as the offering-usage owner behaves, for many identities at once, so one tenant's settlement can be seen not to touch another's.</summary>
internal sealed class Wc225Billing : IAuthenticatedOfferingUsageGateway
{
    public sealed class Held(OfferingUsageIdentity identity, Guid reservationId, long maximumUnits)
    {
        public OfferingUsageIdentity Identity { get; } = identity;
        public Guid ReservationId { get; } = reservationId;
        public long MaximumUnits { get; } = maximumUnits;
        public string State { get; set; } = OfferingUsageStates.Reserved;
        public long ActualUnits { get; set; }
    }

    public long UnitPaise { get; set; } = 360;
    public long Maximum { get; set; } = 1;
    public Dictionary<Guid, Held> ByExecution { get; } = [];
    public List<string> Calls { get; } = [];

    private OfferingUsageReceipt Receipt(Held held) =>
        new(
            held.ReservationId,
            held.State,
            held.MaximumUnits,
            UnitPaise,
            UnitPaise * held.MaximumUnits,
            "thread",
            Guid.NewGuid(),
            "1",
            false
        );

    public Task<OfferingUsageReceipt> ReserveAsync(
        OfferingUsageIdentity identity,
        long maximumUnits,
        CancellationToken ct
    )
    {
        var held = new Held(identity, Guid.NewGuid(), Maximum);
        ByExecution[identity.WorkItemId] = held;
        return Task.FromResult(Receipt(held));
    }

    public Task<OfferingUsageReceipt> SettleAsync(
        OfferingUsageIdentity identity,
        Guid reservationId,
        long actualUnits,
        Guid evidenceId,
        CancellationToken ct
    )
    {
        var held = ByExecution[identity.WorkItemId];
        Assert.Equal(held.ReservationId, reservationId);
        Calls.Add($"settle:{identity.TenantId:N}:{actualUnits}");
        held.State = OfferingUsageStates.Settled;
        held.ActualUnits = actualUnits;
        return Task.FromResult(Receipt(held));
    }

    public Task<OfferingUsageReceipt> ReleaseAsync(
        OfferingUsageIdentity identity,
        Guid reservationId,
        Guid nonDispatchEvidenceId,
        CancellationToken ct
    )
    {
        var held = ByExecution[identity.WorkItemId];
        Calls.Add($"release:{identity.TenantId:N}");
        held.State = OfferingUsageStates.Released;
        return Task.FromResult(Receipt(held));
    }

    public Task<OfferingUsageReceipt?> ReconcileAsync(
        OfferingUsageIdentity identity,
        Guid? reservationId,
        CancellationToken ct
    ) =>
        Task.FromResult(
            ByExecution.TryGetValue(identity.WorkItemId, out var held)
            && held.Identity.TenantId == identity.TenantId
            && held.Identity.RelationshipId == identity.RelationshipId
                ? Receipt(held)
                : null
        );
}

internal sealed class Wc225Mandates : IReasoningMandates
{
    public Dictionary<Guid, JsonObject> ByIdempotency { get; } = [];

    public Task<JsonObject?> FindByIdempotencyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        CancellationToken ct
    ) =>
        Task.FromResult(
            ByIdempotency.TryGetValue(idempotencyIdentity, out var found)
            && found["tenantId"]?.GetValue<string>() == tenantId.ToString("D")
            && found["relationshipId"]?.GetValue<string>() == relationshipId.ToString("D")
                ? found
                : null
        );
}

internal static class Wc225Kit
{
    public const string TypeA = "SOME_TYPE_A";
    public const string TypeB = "SOME_TYPE_B";
    public static readonly DateTimeOffset Now = new(2026, 12, 24, 9, 0, 0, TimeSpan.Zero);
    public static readonly Guid TenantA = Guid.Parse("aaaaaaaa-0000-4000-8000-00000000000a");
    public static readonly Guid TenantB = Guid.Parse("bbbbbbbb-0000-4000-8000-00000000000b");
    public static readonly Guid Rel1 = Guid.Parse("11111111-0000-4000-8000-000000000001");
    public static readonly Guid Rel2 = Guid.Parse("22222222-0000-4000-8000-000000000002");
    public static readonly string Digest = "sha256:" + new string('a', 64);

    public static IConfiguration Config(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.Select(item => new KeyValuePair<string, string?>(item.Key, item.Value))
            )
            .Build();

    public static IConfiguration BothOn(string type = TypeA) =>
        Config(
            (ProfessionalLoopSwitches.KeyFor(type), "true"),
            ("SkillEngine:ContextReadEnabled", "true")
        );

    public static OperationalMandateV1 Mandate(
        Guid tenant,
        Guid relationship,
        string type = TypeA,
        Guid? idempotency = null
    ) =>
        new(
            "1.0",
            Guid.NewGuid(),
            Digest,
            tenant,
            relationship,
            Guid.NewGuid(),
            Guid.NewGuid(),
            "EMPLOYER",
            "ACTIVE",
            "LIVE",
            type,
            1,
            "1.0.0",
            "1",
            Digest,
            1,
            Digest,
            Digest,
            "1.0",
            "1.0",
            "1.0.0",
            "1.0.0",
            Digest,
            "CUSTOMER_PROFILING",
            "1.0.0",
            Digest,
            Digest,
            "1.0.0",
            Digest,
            1,
            1,
            1,
            1,
            "allowance",
            1,
            ["approval"],
            false,
            null,
            "Reason",
            ["llm.complete"],
            [],
            new DateTimeOffset(2027, 1, 1, 0, 0, 0, TimeSpan.Zero),
            idempotency ?? Guid.NewGuid(),
            "decision",
            "evidence",
            null,
            null
        );

    public static JsonObject MandateJson(OperationalMandateV1 mandate) =>
        new()
        {
            ["tenantId"] = mandate.TenantId.ToString("D"),
            ["relationshipId"] = mandate.RelationshipId.ToString("D"),
            ["actorId"] = mandate.ActorId.ToString("D"),
            ["agentInstanceId"] = mandate.AgentInstanceId.ToString("D"),
            ["professionalType"] = mandate.ProfessionalType,
            ["professionalVersion"] = mandate.ProfessionalVersion,
            ["skillId"] = mandate.SkillId,
            ["skillVersion"] = mandate.SkillVersion,
            ["relationshipLifecycle"] = mandate.RelationshipLifecycle,
            ["engagementMode"] = mandate.EngagementMode,
            ["budgetAllowanceRef"] = mandate.BudgetAllowanceRef,
        };

    public static async Task<ContextReadService> ReaderAsync(
        params (Guid Tenant, Guid Relationship, string Key, DateTimeOffset At)[] facts
    )
    {
        var store = new InMemoryContextFactStore();
        foreach (var fact in facts)
            await store.AppendAsync(
                fact.Tenant,
                fact.Relationship,
                new ContextFact(
                    fact.Key,
                    ContextProvenance.Said,
                    JsonSerializer.SerializeToElement(new { text = "synthetic " + fact.Key }),
                    "evidence:" + fact.Key,
                    fact.At
                ),
                "test",
                fact.At,
                default
            );
        return new ContextReadService(
            store,
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc225SilentDenials(),
            new Wc225Clock(Now)
        );
    }

    public static object TurnRecord(string type, string reservationId, string saw) =>
        new
        {
            schema = "waooaw.turn-record/v1",
            runId = Guid.NewGuid().ToString("D"),
            stepIndex = 0,
            typeId = type,
            version = "1.0.0",
            adapterDigest = Digest,
            manifestDigest = Digest,
            skillVersions = new[] { "skill_a@1.0.0" },
            modelRoute = new { provider = "provider_x", model = "model_y" },
            requestDigest = Digest,
            proposalDigest = Digest,
            action = "RUN_TOOL",
            gate = new { accepted = true, refusals = Array.Empty<string>() },
            ceVerdict = "ALLOW",
            reservation = new
            {
                id = reservationId,
                estimatePaise = 360,
                settledPaise = 120,
            },
            toolsCalled = new[] { "context.read" },
            saw = new[] { saw },
            verification = "VERIFIED",
            outcome = "EXECUTED",
            binding = new { bindingCompleteness = "ADMISSION_ONLY" },
        };
}

public sealed class Wc225IsolationTests
{
    [Fact]
    public async Task ContextSnapshotOfOneRelationshipNeverIncludesAnotherTenantOrRelationship()
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "a1", Wc225Kit.Now),
            (Wc225Kit.TenantA, Wc225Kit.Rel2, "a2", Wc225Kit.Now),
            (Wc225Kit.TenantB, Wc225Kit.Rel1, "b1", Wc225Kit.Now),
            (Wc225Kit.TenantB, Wc225Kit.Rel2, "b2", Wc225Kit.Now)
        );
        var builder = new ContextSnapshotBuilder(
            read,
            Wc225Kit.BothOn(),
            new Wc225Clock(Wc225Kit.Now)
        );

        foreach (
            var (tenant, relationship, expected) in new[]
            {
                (Wc225Kit.TenantA, Wc225Kit.Rel1, "a1"),
                (Wc225Kit.TenantA, Wc225Kit.Rel2, "a2"),
                (Wc225Kit.TenantB, Wc225Kit.Rel1, "b1"),
                (Wc225Kit.TenantB, Wc225Kit.Rel2, "b2"),
            }
        )
        {
            var snapshot = await builder.BuildAsync(
                Wc225Kit.Mandate(tenant, relationship),
                default
            );

            var keys = snapshot!
                .Kinds.Values.SelectMany(list => list)
                .Select(entry => entry.Title)
                .ToArray();
            Assert.Equal([expected], keys);
        }
    }

    [Fact]
    public async Task ConfigurationOfOneProfessionalTypeNeverSwitchesAnotherOn()
    {
        var read = await Wc225Kit.ReaderAsync(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "a1", Wc225Kit.Now)
        );
        var builder = new ContextSnapshotBuilder(
            read,
            Wc225Kit.BothOn(Wc225Kit.TypeA),
            new Wc225Clock(Wc225Kit.Now)
        );

        Assert.NotNull(
            await builder.BuildAsync(
                Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.TypeA),
                default
            )
        );
        Assert.Null(
            await builder.BuildAsync(
                Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.TypeB),
                default
            )
        );
    }

    [Fact]
    public async Task EvidenceAndWorkflowStateOfATurnAreReadableOnlyInsideItsOwnTenantAndRelationship()
    {
        var store = new Wc225TurnStore();
        var runA = Guid.NewGuid();
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            runA,
            0,
            Wc225Kit.TurnRecord("T", Guid.NewGuid().ToString("D"), "fact_a")
        );
        var service = new ProfessionalTurnTraceService(store);

        Assert.NotNull(await service.ReadAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, runA, default));
        Assert.Null(await service.ReadAsync(Wc225Kit.TenantA, Wc225Kit.Rel2, runA, default));
        Assert.Null(await service.ReadAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, runA, default));
    }

    [Fact]
    public async Task Wc236R013_TheTraceNamesTheBindingInForceAndEveryElementStillUnbound()
    {
        var store = new Wc225TurnStore();
        var run = Guid.NewGuid();
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            0,
            Wc225Kit.TurnRecord("T", Guid.NewGuid().ToString("D"), "fact_a")
        );

        var trace = await new ProfessionalTurnTraceService(store).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            default
        );

        var binding = trace!.Binding!;
        Assert.Equal("ADMISSION_ONLY", binding.BindingCompleteness);
        Assert.Empty(binding.BoundElements);
        Assert.Contains("promptLayerPins", binding.UnboundElements);
        Assert.Contains("modelProfile", binding.UnboundElements);
        Assert.Equal(11, binding.UnboundElements.Count);
        Assert.Equal("provider_x", trace.ModelRoute.Provider);
    }

    [Fact]
    public async Task ModelRequestAndCostSettlementOfOneTenantNeverTouchTheOthers()
    {
        var billing = new Wc225Billing { Maximum = 3 };
        var mandates = new Wc225Mandates();
        var reservations = new BillingReasoningReservations(
            billing,
            new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
            Wc225Kit.BothOn(),
            new Wc225Clock(Wc225Kit.Now),
            mandates: mandates
        );
        var a = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);
        var b = Wc225Kit.Mandate(Wc225Kit.TenantB, Wc225Kit.Rel1);
        var executionA = Guid.NewGuid();
        var executionB = Guid.NewGuid();
        mandates.ByIdempotency[a.IdempotencyIdentity] = Wc225Kit.MandateJson(a);
        mandates.ByIdempotency[b.IdempotencyIdentity] = Wc225Kit.MandateJson(b);
        Assert.NotNull(await reservations.ReserveAsync(a, executionA, default));
        Assert.NotNull(await reservations.ReserveAsync(b, executionB, default));

        IProfessionalReasoningReservations contract = reservations;
        await contract.CloseAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            a.IdempotencyIdentity,
            executionA,
            new ReasoningSpend(2, 720, 2, "turn_a"),
            default
        );

        Assert.Equal(OfferingUsageStates.Settled, billing.ByExecution[executionA].State);
        Assert.Equal(OfferingUsageStates.Reserved, billing.ByExecution[executionB].State);
        Assert.All(billing.Calls, call => Assert.Contains(Wc225Kit.TenantA.ToString("N"), call));

        // A close that names tenant B's execution under another relationship finds nothing and changes nothing.
        await contract.CloseAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel2,
            b.IdempotencyIdentity,
            executionB,
            default
        );
        Assert.Equal(OfferingUsageStates.Reserved, billing.ByExecution[executionB].State);
    }
}
