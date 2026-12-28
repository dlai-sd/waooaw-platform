// Implements: work-contracts/WC-229-dma-professional-competency.md P3.1 (WC229-T-AC018, AC019, AC022, AC023, AC025)
// Constitutional basis: C-001, C-005, C-023

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>Approval binds the exact content, the exact asset set and the exact version: any difference refuses before a provider call.</summary>
public sealed class Wc229ApprovalBindingTests
{
    private static ApprovalEvidenceCheck Check(FakeApprovals approvals, List<string> log) =>
        new(approvals, new FakeGuard(log));

    private static Task<PreflightResult> Run(ApprovalEvidenceCheck check) =>
        check.RunAsync(PublicationKit.Request(), new PreflightScratch(), default);

    [Fact]
    public async Task AnApprovedItemWithTheExactDigestPassesAndCarriesTheDecision()
    {
        var scratch = new PreflightScratch();

        var result = await Check(new FakeApprovals(), [])
            .RunAsync(PublicationKit.Request(), scratch, default);

        Assert.True(result.Passed);
        Assert.Equal(PublicationKit.Decision, scratch.DecisionRef);
    }

    [Fact]
    public async Task AnItemEditedAfterApprovalIsRefusedAsAnotherDigestAndNeverPublished()
    {
        var approvals = new FakeApprovals
        {
            Facts = new(true, 1, PublicationKit.Artifact, new string('c', 64)),
        };

        var result = await Run(Check(approvals, []));

        Assert.False(result.Passed);
        Assert.Equal(PublicationCodes.DigestMismatch, result.Code);
    }

    [Fact]
    public async Task AnApprovalGivenForAnotherVersionOrNoApprovalIsRefusedAsNotApproved()
    {
        foreach (
            var facts in new[]
            {
                new PublicationApprovalFacts(
                    true,
                    2,
                    PublicationKit.Artifact,
                    PublicationKit.Digest
                ),
                new PublicationApprovalFacts(false, 1, null, null),
                new PublicationApprovalFacts(true, 1, PublicationKit.Artifact, null),
            }
        )
        {
            var result = await Run(Check(new FakeApprovals { Facts = facts }, []));

            Assert.Equal(PublicationCodes.NotApproved, result.Code);
        }
    }

    [Fact]
    public void AMultiAssetApprovalIsNeverPublishedAsItsFirstAssetOnly()
    {
        var two = JsonSerializer.SerializeToElement(
            new
            {
                caption = "Two pictures",
                mediaKind = "IMAGE",
                assets = new[]
                {
                    new
                    {
                        @ref = "a1",
                        digest = PublicationKit.AssetDigest,
                        contentType = "image/jpeg",
                        bytes = 500_000,
                        width = 1080,
                        height = 1350,
                    },
                    new
                    {
                        @ref = "a2",
                        digest = PublicationKit.AssetDigest,
                        contentType = "image/jpeg",
                        bytes = 500_000,
                        width = 1080,
                        height = 1350,
                    },
                },
                isAiGenerated = true,
                platformId = "INSTAGRAM",
                slotDate = "2026-12-11",
            }
        );

        var refusal = InstagramRenderingValidator.Validate(
            InstagramRendering.Read(two),
            CapabilityRuleSet.Seed,
            PublicationKit.Now
        );

        Assert.Equal(PublicationCodes.InvalidRequest, refusal);
    }

    [Fact]
    public void AnUnsupportedMediaKindIsRefusedNotNarrowedToSomethingElse()
    {
        var carousel = JsonSerializer.SerializeToElement(
            new
            {
                caption = "x",
                mediaKind = "CAROUSEL",
                assets = new[]
                {
                    new
                    {
                        @ref = "a1",
                        digest = PublicationKit.AssetDigest,
                        contentType = "image/jpeg",
                        bytes = 1000,
                        width = 1080,
                        height = 1350,
                    },
                },
                isAiGenerated = true,
                platformId = "INSTAGRAM",
                slotDate = "2026-12-11",
            }
        );

        var refusal = InstagramRenderingValidator.Validate(
            InstagramRendering.Read(carousel),
            CapabilityRuleSet.Seed,
            PublicationKit.Now
        );

        Assert.NotNull(refusal);
    }
}
