// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S3: pending approvals in the context snapshot)
// Constitutional basis: C-059

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228PendingApprovalsTests
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);
    private static readonly Guid GoalItem = Guid.Parse("aaaaaaaa-1111-4000-8000-000000000001");
    private static readonly Guid NodeItem = Guid.Parse("aaaaaaaa-2222-4000-8000-000000000002");

    private readonly InMemoryRealWorkLedger _ledger = new();
    private readonly InMemoryAgentOperationStore _items = new();
    private readonly RealWorkArtifactService _artifacts;

    public Wc228PendingApprovalsTests() =>
        _artifacts = new RealWorkArtifactService(_ledger, new Wc225Clock(Wc225Kit.Now));

    private static OperationItem Owned(
        string kind,
        object payload,
        Guid id,
        Guid? relationship = null
    ) =>
        new(
            Wc225Kit.TenantA,
            relationship ?? Wc225Kit.Rel1,
            id,
            kind,
            null,
            null,
            null,
            "owner item",
            null,
            null,
            null,
            OperationVocabulary.States.Approved,
            OperationVocabulary.AuthorStates.ApprovedVersion,
            1,
            1,
            OperationVocabulary.Origins.Agent,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(payload),
            Wc225Kit.Now,
            Wc225Kit.Now,
            "test"
        );

    private ArtifactView Propose(
        object content,
        Guid? relationship = null,
        string kind = "CONTENT"
    ) =>
        _artifacts.Propose(
            Wc225Kit.TenantA,
            relationship ?? Wc225Kit.Rel1,
            new ArtifactProposal(
                kind,
                JsonSerializer.SerializeToElement(content),
                "A private summary."
            )
        );

    private async Task<IReadOnlyList<SnapshotPendingApproval>> ReadAsync(
        Guid? relationship = null,
        Guid? tenant = null
    ) =>
        await new PendingApprovalReader(_ledger, _items, new Wc225Clock(Wc225Kit.Now)).ReadAsync(
            tenant ?? Wc225Kit.TenantA,
            relationship ?? Wc225Kit.Rel1,
            default
        );

    [Fact]
    public async Task APendingArtifactIsListedWithTheGoalAndWorkstreamTheOwnersRecordsAnswerTo()
    {
        await _items.InsertAsync(
            Owned(OperationVocabulary.Kinds.Goal, new { skillId = "SKILL_ONE" }, GoalItem),
            default
        );
        var node = Owned(
            OperationVocabulary.Kinds.PlanNode,
            new { skillId = "SKILL_ONE", workstreamId = "ws_a" },
            NodeItem
        );
        await _items.InsertAsync(node, default);
        var artifact = Propose(
            new
            {
                skillId = "SKILL_ONE",
                workstreamId = "ws_a",
                text = "secret draft wording",
            }
        );

        var row = Assert.Single(await ReadAsync());

        Assert.Equal(artifact.ArtifactId, row.ArtifactId);
        Assert.Equal("CONTENT", row.Kind);
        Assert.Equal("SKILL_ONE", row.Skill);
        Assert.Equal(ContextLinks.WorkstreamId(node), row.WorkstreamRef);
        Assert.Equal(
            ContextReadService.IdOf(ContextKinds.Goals, GoalItem.ToString("N")),
            row.GoalRef
        );
        Assert.True(row.ProposedAt <= DateTimeOffset.UtcNow.AddMinutes(1));
        var wire = JsonSerializer.Serialize(row, Web);
        using var document = JsonDocument.Parse(wire);
        Assert.Equal(
            ["artifactId", "goalRef", "kind", "proposedAt", "skill", "workstreamRef"],
            document.RootElement.EnumerateObject().Select(p => p.Name).Order().ToArray()
        );
        Assert.DoesNotContain("secret", wire);
    }

    [Fact]
    public async Task AnArtifactWithNoMatchingOwnerRecordCarriesNoLinkAndAClaimedGoalOfAnotherRelationshipIsIgnored()
    {
        var foreign = Guid.NewGuid();
        await _items.InsertAsync(
            Owned(
                OperationVocabulary.Kinds.Goal,
                new { skillId = "SKILL_ONE" },
                foreign,
                Wc225Kit.Rel2
            ),
            default
        );
        Propose(new { goalRef = foreign.ToString("N"), workstreamId = "ws_unknown" });

        var row = Assert.Single(await ReadAsync());

        Assert.Null(row.Skill);
        Assert.Null(row.GoalRef);
        Assert.Null(row.WorkstreamRef);
        var wire = JsonSerializer.Serialize(row, Web);
        Assert.DoesNotContain("goalRef", wire);
        Assert.DoesNotContain("workstreamRef", wire);
    }

    [Fact]
    public async Task OnlyThisRelationshipsUndecidedArtifactsAreListed()
    {
        var mine = Propose(new { text = "mine" });
        Propose(new { text = "other relationship" }, Wc225Kit.Rel2);
        var withdrawn = Propose(new { text = "withdrawn" });
        _artifacts.Withdraw(Wc225Kit.TenantA, Wc225Kit.Rel1, withdrawn.ArtifactId);

        Assert.Equal([mine.ArtifactId], (await ReadAsync()).Select(row => row.ArtifactId));
        Assert.Single(await ReadAsync(Wc225Kit.Rel2));
        Assert.Empty(await ReadAsync(tenant: Wc225Kit.TenantB));
        Assert.Empty(await ReadAsync(Guid.NewGuid()));
    }

    [Fact]
    public async Task TheSnapshotCarriesTheSectionOnlyWithItsSwitchOn()
    {
        Propose(new { text = "pending" });
        var service = new ContextReadService(
            new InMemoryContextFactStore(),
            new Wc213FakeObserved(),
            _items,
            new FakeConnections(),
            new Wc225SilentDenials(),
            new Wc225Clock(Wc225Kit.Now)
        );
        var reader = new PendingApprovalReader(_ledger, _items, new Wc225Clock(Wc225Kit.Now));
        ContextSnapshotBuilder Builder(params (string, string)[] extra) =>
            new(
                service,
                Wc225Kit.Config([
                    (Services.TrialPass.ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
                    ("SkillEngine:ContextReadEnabled", "true"),
                    .. extra,
                ]),
                new Wc225Clock(Wc225Kit.Now),
                pendingApprovals: reader
            );
        var mandate = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);

        var off = await Builder().BuildAsync(mandate, default);
        var on = await Builder((MemorySwitches.PendingApprovals, "true"))
            .BuildAsync(mandate, default);

        Assert.Null(off!.PendingApprovals);
        Assert.Single(on!.PendingApprovals!);
        Assert.Contains("\"pendingApprovals\":[{\"artifactId\"", JsonSerializer.Serialize(on, Web));
        Assert.DoesNotContain("pendingApprovals", JsonSerializer.Serialize(off, Web));
    }
}
