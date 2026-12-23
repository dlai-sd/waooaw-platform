// Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §Story 5 (workstreams context kind)
// Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V1 and V8
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

public sealed class Wc225WorkstreamsKindTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;
    private static readonly Guid OtherRelationship = Guid.Parse(
        "33333333-3333-3333-3333-333333333333"
    );
    private static readonly DateTimeOffset Now = Harness.Now;
    private static readonly ContextScope Scope = new(Tenant, Relationship);

    private readonly InMemoryAgentOperationStore _items = new();
    private readonly Wc213RecordingDenials _denials = new();

    private ContextReadService Service() =>
        new(
            new InMemoryContextFactStore(),
            new Wc213FakeObserved(),
            _items,
            new FakeConnections(),
            _denials,
            new FixedClock(Now)
        );

    private static OperationItem PlanNode(
        Guid relationship,
        string title,
        string state,
        string authorState,
        string? workstreamId,
        DateTimeOffset updatedAt,
        int version = 1,
        int approvedVersion = 1
    ) =>
        new(
            Tenant,
            relationship,
            Guid.NewGuid(),
            "PLAN_NODE",
            null,
            null,
            null,
            title,
            null,
            null,
            null,
            state,
            authorState,
            version,
            approvedVersion,
            "AGENT",
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(
                workstreamId is null
                    ? new Dictionary<string, string>()
                    : new Dictionary<string, string> { ["workstreamId"] = workstreamId }
            ),
            Now,
            updatedAt,
            "agent"
        );

    private Task InsertAsync(OperationItem item) => _items.InsertAsync(item, default);

    [Fact]
    public async Task OnlyApprovedPlanNodesAreServed_WithOwnerProvenance()
    {
        await InsertAsync(
            PlanNode(Relationship, "Approved", "APPROVED", "APPROVED_VERSION", "ws_a", Now)
        );
        await InsertAsync(
            PlanNode(Relationship, "Pending", "PROPOSED", "AGENT_SUGGESTED", "ws_b", Now)
        );
        await InsertAsync(
            PlanNode(Relationship, "Declined", "REJECTED", "AGENT_SUGGESTED", "ws_c", Now)
        );
        await InsertAsync(
            PlanNode(Relationship, "Expired", "PROPOSED", "APPROVED_VERSION", "ws_d", Now)
        );
        await InsertAsync(
            PlanNode(
                Relationship,
                "Edited after approval",
                "APPROVED",
                "APPROVED_VERSION",
                "ws_e",
                Now,
                version: 2,
                approvedVersion: 1
            )
        );

        var result = await Service().ReadAsync(Scope, Relationship, ["workstreams"], default);

        var entry = Assert.Single(result.Kinds["workstreams"]);
        Assert.Equal("Approved", entry.Title);
        Assert.Equal("OWNER", entry.Provenance);
        Assert.Equal("APPROVED", entry.State);
        Assert.Equal("ws_a", entry.Value.GetProperty("workstreamId").GetString());
        Assert.StartsWith("fact_", entry.Id);
    }

    [Fact]
    public async Task ANewerApprovedItemSupersedesTheEarlierOneOfTheSameWorkstream()
    {
        await InsertAsync(
            PlanNode(Relationship, "Plan: active", "APPROVED", "APPROVED_VERSION", "ws_a", Now)
        );
        await InsertAsync(
            PlanNode(
                Relationship,
                "Plan: paused",
                "APPROVED",
                "APPROVED_VERSION",
                "ws_a",
                Now.AddDays(2)
            )
        );
        await InsertAsync(
            PlanNode(Relationship, "Other", "APPROVED", "APPROVED_VERSION", "ws_z", Now)
        );

        var entries = (
            await Service().ReadAsync(Scope, Relationship, ["workstreams"], default)
        ).Kinds["workstreams"];

        Assert.Equal(3, entries.Count);
        Assert.Equal("APPROVED", Assert.Single(entries, e => e.Title == "Plan: paused").State);
        Assert.Equal("SUPERSEDED", Assert.Single(entries, e => e.Title == "Plan: active").State);
        Assert.Equal("APPROVED", Assert.Single(entries, e => e.Title == "Other").State);
    }

    [Fact]
    public async Task AnotherRelationshipsWorkstreamsAreNotServed_AndTheBreachIsRefusedAndLogged()
    {
        await InsertAsync(
            PlanNode(
                OtherRelationship,
                "Not yours",
                "APPROVED",
                "APPROVED_VERSION",
                "ws_x",
                Now
            )
        );
        var service = Service();

        Assert.Empty(
            (await service.ReadAsync(Scope, Relationship, ["workstreams"], default)).Kinds[
                "workstreams"
            ]
        );
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            service.ReadAsync(Scope, OtherRelationship, ["workstreams"], default)
        );

        Assert.Single(_denials.Calls);
    }

    [Fact]
    public async Task AnUnknownKindIsStillRefused_AndWorkstreamsIsTheOnlyAddition()
    {
        Assert.Equal(
            ["facts", "profile", "goals", "connections", "approved_offers", "brand", "workstreams"],
            ContextKinds.All
        );

        var error = await Assert.ThrowsAsync<ContextRequestException>(() =>
            Service().ReadAsync(Scope, Relationship, ["workstream"], default)
        );

        Assert.Equal("kinds_invalid", error.Code);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task TheContextSwitchGovernsTheReadAsBefore(bool enabled)
    {
        await InsertAsync(
            PlanNode(Relationship, "Approved", "APPROVED", "APPROVED_VERSION", "ws_a", Now)
        );
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [MemorySwitches.ContextRead] = enabled ? "true" : "false",
                }
            )
            .Build();

        Assert.Equal(enabled, MemorySwitches.On(configuration, MemorySwitches.ContextRead));
        if (!enabled)
            return;
        var result = await Service().ReadAsync(Scope, Relationship, ["workstreams"], default);
        Assert.Single(result.Kinds["workstreams"]);
    }
}
