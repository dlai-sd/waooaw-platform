// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (live cross-core acceptance: proposal, check, approval, execution and a later change of fact)
// Constitutional basis: C-049, C-059, C-063
// Synthetic data only. Real PostgreSQL for the owner's facts; the real artifact service, restriction check, policy service, approval service and execution gate.

using System.Text.Json;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.BusinessPlatform.Tests.Policy;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;
using PolicyVerdict = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The artifact proposal is the one the real OFFER skill produced (tests/fixtures/wc229/offer-artifact-proposal.json, asserted equal to a fresh run by the
/// DMA test). The rule set is the publishable restriction data itself. The owner states what a sale costs, the item is checked, approved and passes the
/// execution gate; then the owner states a different cost and the same approval no longer executes, a fresh approval is refused, and nothing recorded earlier
/// is rewritten. Policy stays off outside this test: here it is built and enabled in memory only, nothing is published.
/// </summary>
public sealed class Wc229OfferAcceptanceTests(WC213MemoryDatabase database)
    : IClassFixture<WC213MemoryDatabase>
{
    private sealed class MovingClock(DateTimeOffset start) : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = start;

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private static JsonElement Read(string path) =>
        JsonDocument.Parse(File.ReadAllText(RepositoryPaths.Resolve(path))).RootElement.Clone();

    private static Task State(OwnerStatementRecorder recorder, int cost, Guid message) =>
        recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            message,
            $"A sale costs me about {cost} rupees.",
            JsonSerializer.SerializeToElement(
                new
                {
                    ownerPoints = new object[]
                    {
                        new
                        {
                            kind = "FIGURE",
                            quote = $"costs me about {cost} rupees",
                            figureKey = "variable_cost",
                            value = cost,
                            unit = "INR",
                        },
                    },
                }
            ),
            default
        );

    [Fact]
    public async Task AnOfferTheRealSkillProducedIsCheckedApprovedAndExecutedAndAChangedCostStopsTheOldApprovalWithoutRewritingAnything()
    {
        var clock = new MovingClock(Wc225Kit.Now);
        var store = new PostgresContextFactStore(database.App);
        var recorder = new OwnerStatementRecorder(
            new ContextFactWriter(store, clock),
            store,
            clock,
            Wc225Kit.Config((MemorySwitches.OwnerStatements, "true"))
        );
        var fixture = Read("tests/fixtures/wc229/offer-artifact-proposal.json");
        var proposal = fixture.GetProperty("artifactProposal");
        var content = proposal.GetProperty("content");
        var profitable = fixture.GetProperty("profitableCost").GetInt32();
        var lossMaking = fixture.GetProperty("lossMakingCost").GetInt32();

        var rig = new Wc216P2Kit.Rig([new RestrictionsFactsCheck(store, clock)], publish: false);
        rig.RuleSets.Seed(
            Wc216P2Kit.Published(
                "v1",
                body: Read("src/digital-marketing-agent/contracts/policy-restrictions.v1.json")
            )
        );
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
        var gateway = new Mock<IRelationshipConstitutionalGateway>();
        gateway
            .Setup(value =>
                value.AuthorizeAndRecordAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<Guid>(),
                    It.IsAny<object>(),
                    It.IsAny<int>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(Guid.NewGuid());
        var decisions = new RealWorkDecisionService(
            ledger,
            artifacts,
            gateway.Object,
            TimeProvider.System,
            policyRecheck: rig.Service
        );
        var engine = new Mock<IPublishEvidenceGuard>();
        engine
            .Setup(value =>
                value.VerifyAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<int>(),
                    It.IsAny<long?>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(new PublishGuardVerdict(true, null));
        var gate = new PolicyExecutionGate(rig.Service, engine.Object);

        await State(recorder, profitable, Guid.Parse("55555555-0000-4000-8000-000000000001"));
        var artifact = artifacts.Propose(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            new ArtifactProposal(
                proposal.GetProperty("artifactType").GetString()!,
                content,
                proposal.GetProperty("plainLanguageSummary").GetString()!
            )
        );
        PolicyCheckRequest Request() =>
            new(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                artifact.ArtifactId,
                artifact.Digest,
                "req-1",
                "OFFER",
                "none",
                null,
                "en",
                artifact.PlainLanguageSummary,
                null,
                null,
                null,
                clock.Now,
                artifact.Content
            );

        var first = await rig.Service.CheckAsync(Request(), default);
        Assert.Equal(PolicyVerdict.Allow, first.Verdict);

        var approved = await decisions.ApproveAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Guid.NewGuid(),
            "digital-marketing",
            artifact.ArtifactId,
            artifact.Digest,
            Guid.NewGuid(),
            1,
            default
        );
        Assert.Equal(DecisionKinds.Approval, approved.Kind);
        Assert.True(
            (
                await gate.VerifyAsync(Request(), artifact.ArtifactId, artifact.Version, 1, default)
            ).Allowed
        );

        clock.Now = clock.Now.AddHours(2);
        await State(recorder, lossMaking, Guid.Parse("55555555-0000-4000-8000-000000000002"));

        var later = await gate.VerifyAsync(
            Request(),
            artifact.ArtifactId,
            artifact.Version,
            1,
            default
        );
        Assert.False(later.Allowed);
        Assert.Equal(PolicyVerdict.HoldForOwner, later.Policy);
        var fresh = artifacts.Propose(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            new ArtifactProposal(
                "OFFER",
                JsonSerializer.SerializeToElement(
                    new { type = "OFFER_STRUCTURE", priceRef = new { @ref = "p", value = 4000.0 } }
                ),
                "Another offer."
            )
        );
        var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            decisions.ApproveAsync(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                Guid.NewGuid(),
                "digital-marketing",
                fresh.ArtifactId,
                fresh.Digest,
                Guid.NewGuid(),
                1,
                default
            )
        );
        Assert.Equal("REAL_WORK_APPROVAL_RESTRICTION_HELD", refused.Code);

        var kept = artifacts.Get(Wc225Kit.TenantA, Wc225Kit.Rel1, artifact.ArtifactId)!;
        Assert.Equal(artifact.Digest, kept.Digest);
        Assert.Equal(artifact.Content.GetRawText(), kept.Content.GetRawText());
        Assert.NotNull(
            (
                await rig.Memory.LatestAsync(
                    Wc225Kit.TenantA,
                    Wc225Kit.Rel1,
                    artifact.Digest,
                    default
                )
            )
        );
    }
}
