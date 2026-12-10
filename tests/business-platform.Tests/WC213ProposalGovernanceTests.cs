// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R028, WC213-R030, WC213-R031, WC213-R037, WC213-R046, WC213-R067
// Constitutional basis: C-023, C-049, C-059, C-062, C-063

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

/// <summary>Reads one committed conformance scenario; the tests never copy scenario text.</summary>
internal static class Wc213Fixtures
{
    public static JsonElement Scenario(int level, int number)
    {
        var directory = Path.Join(
            RepositoryPaths.Root(),
            "tests",
            "fixtures",
            "dma-mesh",
            "scenarios"
        );
        var file = Directory.GetFiles(directory, $"level-{level}-{number:00}-*.json").Single();
        using var document = JsonDocument.Parse(File.ReadAllText(file));
        return document.RootElement.GetProperty("scenario").Clone();
    }
}

internal sealed class Wc213RecordingDenials : IScopeDenialLog
{
    public List<(string Surface, Guid Token, Guid Requested)> Calls { get; } = [];

    public void Denied(
        string surface,
        Guid tenantId,
        Guid tokenRelationshipId,
        Guid requestedRelationshipId
    ) => Calls.Add((surface, tokenRelationshipId, requestedRelationshipId));
}

/// <summary>The agent intake with the memory switches set as a test needs them, over the in-memory store and ledger.</summary>
internal sealed class Wc213Rig
{
    public Harness H { get; } = new();
    public InMemoryLedgerStore Ledger { get; } = new();
    public Wc213RecordingDenials Denials { get; } = new();
    public ImprovementLedgerService LedgerService { get; }
    public AgentOperationService Service { get; }
    public LedgerScope Scope => new(Harness.Tenant, Harness.Relationship);

    public Wc213Rig(bool provenance, bool ledger)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [MemorySwitches.ContextRead] = provenance ? "true" : "false",
                    [MemorySwitches.ImprovementLedger] = ledger ? "true" : "false",
                }
            )
            .Build();
        LedgerService = new ImprovementLedgerService(
            Ledger,
            new OperationGoalBaselineSource(H.Store),
            Denials,
            H.Clock
        );
        Service = new AgentOperationService(
            H.Store,
            H.Relationships,
            H.Limits,
            H.Connections,
            H.Alerts,
            H.Clock,
            false,
            null,
            new ConfiguredProposalGovernance(configuration, LedgerService)
        );
    }

    public Task<ProposalOutcome> ProposeAsync(params OperationProposal[] proposals) =>
        Service.ProposeAsync(H.Caller, proposals, CancellationToken.None);

    public static OperationProposal Proposal(
        string key,
        string kind,
        object? payload,
        string? sourceRef = "observation:obs_4c1e",
        double? confidence = 0.7,
        string title = "Posts about three times in ninety days",
        string? body = null
    ) =>
        new(
            key,
            kind,
            null,
            null,
            null,
            title,
            body,
            null,
            null,
            sourceRef,
            "Read from the public profile.",
            confidence,
            null,
            null,
            payload is null ? null : Harness.Pay(payload)
        );
}

public sealed class WC213ProposalGovernanceTests
{
    private static string[] Codes(ProposalOutcome outcome) =>
        outcome.Refused.Select(refusal => refusal.Code).ToArray();

    [Fact]
    public async Task AFindingOrProfileLabelWithoutProvenanceIsRefused_AndOneThatCitesItsSourceIsStored()
    {
        var rig = new Wc213Rig(provenance: true, ledger: false);

        var refused = await rig.ProposeAsync(
            Wc213Rig.Proposal("f1", "FINDING", null),
            Wc213Rig.Proposal("f2", "FINDING", new { basis = "PUBLIC" }),
            Wc213Rig.Proposal("l1", "PROFILE_LABEL", new { group = "Business" }),
            Wc213Rig.Proposal("f3", "FINDING", new { provenance = "INFERRED" }, confidence: null),
            Wc213Rig.Proposal("f4", "FINDING", new { provenance = "SAID" }, sourceRef: null),
            Wc213Rig.Proposal("f5", "FINDING", new { provenance = "GUESSED" })
        );
        var stored = await rig.ProposeAsync(
            Wc213Rig.Proposal("f6", "FINDING", new { provenance = "INFERRED" }),
            Wc213Rig.Proposal(
                "l2",
                "PROFILE_LABEL",
                new { provenance = "SAID" },
                sourceRef: "chat:turn_12"
            )
        );

        Assert.Equal(0, refused.Stored);
        Assert.All(Codes(refused), code => Assert.Equal("DMA_PROVENANCE_MISSING", code));
        Assert.Equal(6, refused.Refused.Count);
        Assert.Equal(2, stored.Stored);
        var items = await rig.H.Store.ListAsync(Harness.Tenant, Harness.Relationship, default);
        Assert.Equal(2, items.Count);
        Assert.All(items, item => Assert.Equal("AGENT", item.Origin));
    }

    [Fact]
    public async Task WithTheSwitchOffTheIntakeBehavesAsBefore()
    {
        var rig = new Wc213Rig(provenance: false, ledger: false);

        var outcome = await rig.ProposeAsync(
            Wc213Rig.Proposal("f1", "FINDING", null),
            Wc213Rig.Proposal("g1", "GOAL", new { skillId = rig.H.Declaration.Cadence[0].SkillId }),
            Wc213Rig.Proposal("p1", "PREDICTION", new { skillId = "11" }),
            Wc213Rig.Proposal("x1", "FACT", null)
        );

        Assert.Equal(2, outcome.Stored);
        Assert.Equal(["OPERATION_REQUEST_INVALID", "OPERATION_REQUEST_INVALID"], Codes(outcome));
    }

    [Fact]
    public async Task AnAgentCannotWriteAnObservedFactOrAResult()
    {
        var rig = new Wc213Rig(provenance: true, ledger: true);

        var outcome = await rig.ProposeAsync(
            Wc213Rig.Proposal("o1", "FINDING", new { provenance = "OBSERVED" }),
            Wc213Rig.Proposal("o2", "PROFILE_LABEL", new { provenance = "OWNER" }),
            Wc213Rig.Proposal("o3", "FACT", null),
            Wc213Rig.Proposal("o4", "OBSERVED_FACT", null),
            Wc213Rig.Proposal("o5", "RESULT", null),
            Wc213Rig.Proposal("o6", "RECONCILIATION", null)
        );

        Assert.Equal(0, outcome.Stored);
        Assert.All(Codes(outcome), code => Assert.Equal("OPERATION_PROVENANCE_RESERVED", code));
        Assert.Equal(6, outcome.Refused.Count);
        Assert.Empty(await rig.H.Store.ListAsync(Harness.Tenant, Harness.Relationship, default));
        Assert.Empty(await rig.Ledger.ResultsAsync(rig.Scope, default));
    }

    [Fact]
    public async Task AGoalWithoutABaselineAndAMeasureIsRefused()
    {
        var rig = new Wc213Rig(provenance: true, ledger: false);
        var skill = rig.H.Declaration.Cadence[0].SkillId;

        var refused = await rig.ProposeAsync(
            Wc213Rig.Proposal("g1", "GOAL", new { skillId = skill }),
            Wc213Rig.Proposal(
                "g2",
                "GOAL",
                new { skillId = skill, measure = "enquiries_per_week" }
            ),
            Wc213Rig.Proposal("g3", "GOAL", new { skillId = skill, baseline = 4 }),
            Wc213Rig.Proposal(
                "g4",
                "GOAL",
                new
                {
                    skillId = skill,
                    measure = "enquiries_per_week",
                    baseline = (string?)null,
                }
            )
        );
        var stored = await rig.ProposeAsync(
            Wc213Rig.Proposal(
                "g5",
                "GOAL",
                new
                {
                    skillId = skill,
                    measure = "enquiries_per_week",
                    baseline = 4,
                    asOf = "2026-12-01",
                    source = "owner stated",
                }
            )
        );

        Assert.Equal(0, refused.Stored);
        Assert.All(Codes(refused), code => Assert.Equal("OPERATION_GOAL_BASELINE_MISSING", code));
        Assert.Equal(4, refused.Refused.Count);
        Assert.Equal(1, stored.Stored);
        var goal = Assert.Single(
            await rig.H.Store.ListAsync(Harness.Tenant, Harness.Relationship, default)
        );
        Assert.Equal("PROPOSED", goal.State);
        Assert.Equal("AGENT", goal.Origin);
    }

    [Fact]
    public async Task APredictionOrLessonGoesToTheLedgerAndNeverToTheCalendar_AndASingleNumberIsRefused()
    {
        var rig = new Wc213Rig(provenance: false, ledger: true);
        var request = Wc213Fixtures.Scenario(2, 5).GetProperty("rq");
        var later = Wc213Fixtures.Scenario(2, 5).GetProperty("rs").GetProperty("later");
        var prediction = Wc213Rig.Proposal(
            "p1",
            "PREDICTION",
            new
            {
                skillId = request.GetProperty("skill").GetString(),
                metric = request.GetProperty("metric").GetString(),
                low = request.GetProperty("low").GetDecimal(),
                high = request.GetProperty("high").GetDecimal(),
                unit = "enquiries",
                confidence = request.GetProperty("confidence").GetString(),
                horizonDays = request.GetProperty("horizonDays").GetInt32(),
                basis = request
                    .GetProperty("basis")
                    .EnumerateArray()
                    .Select(item => item.GetString())
                    .ToArray(),
            },
            title: "Prediction"
        );

        var outcome = await rig.ProposeAsync(
            prediction,
            Wc213Rig.Proposal(
                "l1",
                "LESSON",
                new
                {
                    skillId = request.GetProperty("skill").GetString(),
                    experiment = new
                    {
                        hypothesis = "Offer plus carousel",
                        outcome = "Beat the range",
                    },
                },
                title: "Lesson",
                body: later.GetProperty("lesson").GetProperty("proposed").GetString()
            ),
            Wc213Rig.Proposal(
                "p2",
                "PREDICTION",
                new
                {
                    skillId = "11",
                    metric = "enquiries_per_500_rupees",
                    value = 9,
                    unit = "enquiries",
                    confidence = "low",
                    horizonDays = 28,
                    basis = new[] { "last campaign" },
                },
                title: "Single number"
            )
        );

        Assert.Equal(2, outcome.Stored);
        Assert.Equal(["prediction_range_required"], Codes(outcome));
        Assert.Empty(await rig.H.Store.ListAsync(Harness.Tenant, Harness.Relationship, default));
        var recorded = Assert.Single(await rig.Ledger.PredictionsAsync(rig.Scope, default));
        Assert.Equal((7m, 12m, 28), (recorded.Low, recorded.High, recorded.HorizonDays));
        Assert.Single(await rig.Ledger.LessonsAsync(rig.Scope, default));
        Assert.DoesNotContain("PREDICTION", OperationVocabulary.Kinds.Calendar);
        Assert.DoesNotContain("LESSON", OperationVocabulary.Kinds.Calendar);

        // The same proposal key names the same prediction, so a replay adds nothing.
        await rig.ProposeAsync(prediction);
        Assert.Single(await rig.Ledger.PredictionsAsync(rig.Scope, default));
    }

    [Fact]
    public async Task ALedgerKindIsRefusedAsInvalidWhileTheLedgerIsOff()
    {
        var rig = new Wc213Rig(provenance: true, ledger: false);

        var outcome = await rig.ProposeAsync(
            Wc213Rig.Proposal("p1", "PREDICTION", new { skillId = "11" })
        );

        Assert.Equal(["OPERATION_REQUEST_INVALID"], Codes(outcome));
        Assert.Empty(await rig.Ledger.PredictionsAsync(rig.Scope, default));
    }

    [Fact]
    public async Task ASkillProposalIsStoredAsASuggestionAndCreatesNoArtifactUntilTheOwnerApproves()
    {
        var rig = new Wc213Rig(provenance: true, ledger: true);
        var artifacts = new RealWorkArtifactService(new InMemoryRealWorkLedger(), rig.H.Clock);

        var outcome = await rig.ProposeAsync(Harness.Content("c1"));

        Assert.Equal(1, outcome.Stored);
        var item = Assert.Single(
            await rig.H.Store.ListAsync(Harness.Tenant, Harness.Relationship, default)
        );
        AssertSuggestion(item);
        Assert.Empty(artifacts.List(Harness.Tenant, Harness.Relationship));
    }

    internal static void AssertSuggestion(OperationItem item)
    {
        Assert.Equal("AGENT", item.Origin);
        Assert.Equal("AGENT_SUGGESTED", item.AuthorState);
        Assert.Equal("PROPOSED", item.State);
        Assert.Equal(0, item.ApprovedVersionNo);
        Assert.False(item.IsApproved);
    }
}

/// <summary>R067 against PostgreSQL: the stored item is a suggestion with the real grants and row security, and no artifact exists.</summary>
[Collection(Wc136PostgresFixture.CollectionName)]
public sealed class WC213ProposalPostgresTests(Wc136PostgresFixture fixture) : IAsyncLifetime
{
    public async Task InitializeAsync()
    {
        var sql = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/99zzzzzzzz-wc174-01-agent-operation.sql"
            )
        );
        await fixture.ExecuteAsync(sql);
    }

    public Task DisposeAsync() => Task.CompletedTask;

    [Fact]
    public async Task AProposalIsStoredThroughProposeAsyncAsAnAgentSuggestionAndCreatesNoArtifact()
    {
        var rig = new Wc213Rig(provenance: true, ledger: true);
        var store = new PostgresAgentOperationStore(fixture.AppConversations);
        var caller = new OperationCaller(
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid(),
            "PR_RUNTIME",
            "customer_owner"
        );
        var service = new AgentOperationService(
            store,
            rig.H.Relationships,
            rig.H.Limits,
            rig.H.Connections,
            rig.H.Alerts,
            rig.H.Clock,
            false
        );
        var artifacts = new RealWorkArtifactService(new InMemoryRealWorkLedger(), rig.H.Clock);

        var outcome = await service.ProposeAsync(caller, [Harness.Content("c1")], default);

        Assert.Equal(1, outcome.Stored);
        var item = Assert.Single(
            await store.ListAsync(caller.TenantId, caller.RelationshipId, default)
        );
        WC213ProposalGovernanceTests.AssertSuggestion(item);
        Assert.Empty(artifacts.List(caller.TenantId, caller.RelationshipId));
    }
}
