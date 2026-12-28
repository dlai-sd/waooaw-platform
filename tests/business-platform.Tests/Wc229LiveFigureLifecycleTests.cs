// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (live cross-core business-fact lifecycle)
// Constitutional basis: C-059

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The Business Platform half of the live lifecycle, on a real PostgreSQL with the real stores: the owner states a cost, the recorder stores it, the read service
/// serves it, the restriction check (reading the same Postgres) holds a loss-making offer. When WC229_SERVED_SNAPSHOT_OUT names a file, the snapshot the platform
/// served is written there, and the Professional Runtime acceptance test (tests/professional_evaluation/test_wc229_live_lifecycle.py) reads that file through
/// its own context reader and applies its own checks to it: two real implementations agreeing on one real served record, with no fixture between them.
/// </summary>
public sealed class Wc229LiveFigureLifecycleTests(WC213MemoryDatabase database)
    : IClassFixture<WC213MemoryDatabase>
{
    private static readonly Guid Message = Guid.Parse("44444444-0000-4000-8000-000000000004");

    private const string Restrictions = """
        {"restrictions": [
          {"id": "OFFER_EFFECTIVE_CONTRIBUTION_NOT_POSITIVE", "kind": "arithmetic", "payloadType": "OFFER_STRUCTURE",
           "expression": [["+", {"path": "priceRef.value"}], ["-", {"fact": "figure.variable_cost", "unit": "INR"}]],
           "fails": {"op": "<=", "value": 0}, "outcome": "HOLD", "code": "contribution_not_positive"}
        ]}
        """;

    [Fact]
    public async Task AFigureTheOwnerStatesIsStoredServedAndAppliedFromARealDatabaseAndTheServedRecordIsExported()
    {
        var clock = new Wc225Clock(Wc225Kit.Now);
        var store = new PostgresContextFactStore(database.App);
        var writer = new ContextFactWriter(store, clock);
        var recorder = new OwnerStatementRecorder(
            writer,
            store,
            clock,
            Wc225Kit.Config((MemorySwitches.OwnerStatements, "true"))
        );
        const string said = "Each haircut costs me about 120 rupees in products and time.";

        var written = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Message,
            said,
            JsonSerializer.SerializeToElement(
                new
                {
                    ownerPoints = new object[]
                    {
                        new
                        {
                            kind = "FIGURE",
                            quote = "costs me about 120 rupees",
                            figureKey = "variable_cost",
                            value = 120,
                            unit = "INR",
                        },
                    },
                }
            ),
            default
        );
        Assert.Equal(1, written);

        var service = new ContextReadService(
            store,
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc213RecordingDenials(),
            clock
        );
        var read = await service.ReadAsync(
            new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1),
            Wc225Kit.Rel1,
            [ContextKinds.Facts],
            default
        );
        var entry = Assert.Single(read.Kinds[ContextKinds.Facts]);
        Assert.Equal("figure.variable_cost", entry.Title);

        var check = new RestrictionsFactsCheck(store, clock);
        var rules = new PolicyRuleSet(
            "rules",
            "1",
            CounselStatuses.NotReviewed,
            JsonDocument.Parse(Restrictions).RootElement.Clone()
        );
        var offer = JsonDocument
            .Parse("""{"type": "OFFER_STRUCTURE", "priceRef": {"ref": "p", "value": 100}}""")
            .RootElement.Clone();
        var request = new PolicyCheckRequest(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Guid.NewGuid(),
            "d",
            "r",
            "OFFER",
            "none",
            null,
            "en",
            "",
            null,
            null,
            null,
            Wc225Kit.Now,
            offer
        );
        Assert.Equal(
            PolicyVerdict.HoldForOwner,
            (await check.CheckAsync(request, rules, default)).Verdict
        );

        if (Environment.GetEnvironmentVariable("WC229_SERVED_SNAPSHOT_OUT") is { Length: > 0 } path)
        {
            var served = JsonSerializer.SerializeToElement(
                entry,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            );
            var withRelationship = JsonSerializer.Serialize(
                new
                {
                    ownerSaid = said,
                    relationshipId = Wc225Kit.Rel1.ToString(),
                    entry = served,
                    heldOffer = new { priceRef = new { value = 100 }, verdict = "HOLD_FOR_OWNER" },
                }
            );
            await File.WriteAllTextAsync(path, withRelationship);
        }
    }
}
