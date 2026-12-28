// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (a restriction that applies now is applied when the owner approves, not only when the item was first checked)
// Constitutional basis: C-049, C-059, C-063
// Synthetic data only.

using System.Text.Json;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;
using PolicyVerdict = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.Wc229;

public sealed class Wc229ApprovalRecheckTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();

    private sealed class Recheck(PolicyVerdict verdict) : IApprovalPolicyRecheck
    {
        public PolicyVerdict Verdict { get; set; } = verdict;
        public List<JsonElement> Asked { get; } = [];

        public Task<ApprovalPolicyVerdict> RecheckRestrictionsAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        )
        {
            Asked.Add(request.Content);
            return Task.FromResult(new ApprovalPolicyVerdict(Verdict, []));
        }
    }

    private static (
        RealWorkDecisionService Decisions,
        RealWorkArtifactService Artifacts,
        Mock<IRelationshipConstitutionalGateway> Gateway
    ) Build(IApprovalPolicyRecheck? recheck)
    {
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
            policyRecheck: recheck
        );
        return (decisions, artifacts, gateway);
    }

    private static ArtifactView Propose(RealWorkArtifactService artifacts) =>
        artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal(
                "OFFER",
                JsonSerializer.SerializeToElement(new { price = 100, discountPercent = 20 }),
                "A discounted offer for your review."
            )
        );

    private static Task<DecisionView> Approve(
        RealWorkDecisionService decisions,
        ArtifactView artifact
    ) =>
        decisions.ApproveAsync(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            "digital-marketing",
            artifact.ArtifactId,
            artifact.Digest,
            Guid.NewGuid(),
            1,
            CancellationToken.None
        );

    [Fact]
    public async Task An_artifact_that_a_restriction_now_holds_or_refuses_is_not_approved_and_stays_proposed_with_its_content_untouched()
    {
        var recheck = new Recheck(PolicyVerdict.HoldForOwner);
        var (decisions, artifacts, gateway) = Build(recheck);
        var artifact = Propose(artifacts);

        var held = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            Approve(decisions, artifact)
        );
        Assert.Equal("REAL_WORK_APPROVAL_RESTRICTION_HELD", held.Code);
        recheck.Verdict = PolicyVerdict.Block;
        var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            Approve(decisions, artifact)
        );
        Assert.Equal("REAL_WORK_APPROVAL_RESTRICTION_REFUSED", refused.Code);

        gateway.Verify(
            value =>
                value.AuthorizeAndRecordAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<Guid>(),
                    It.IsAny<object>(),
                    It.IsAny<int>(),
                    It.IsAny<CancellationToken>()
                ),
            Times.Never
        );
        var after = artifacts.Get(Tenant, Relationship, artifact.ArtifactId)!;
        Assert.Equal(ArtifactStatus.Proposed, after.Status);
        Assert.Equal(artifact.Digest, after.Digest);
        Assert.Equal(artifact.Content.GetRawText(), after.Content.GetRawText());
        Assert.Equal(20, recheck.Asked[0].GetProperty("discountPercent").GetInt32());
    }

    [Fact]
    public async Task Once_the_restriction_no_longer_applies_the_same_artifact_is_approved_and_without_a_recheck_nothing_changes_from_before()
    {
        var recheck = new Recheck(PolicyVerdict.HoldForOwner);
        var (decisions, artifacts, _) = Build(recheck);
        var artifact = Propose(artifacts);
        await Assert.ThrowsAsync<RealWorkConflictException>(() => Approve(decisions, artifact));
        recheck.Verdict = PolicyVerdict.Allow;
        Assert.Equal(DecisionKinds.Approval, (await Approve(decisions, artifact)).Kind);

        var (plain, plainArtifacts, _) = Build(null);
        Assert.Equal(DecisionKinds.Approval, (await Approve(plain, Propose(plainArtifacts))).Kind);
    }
}
