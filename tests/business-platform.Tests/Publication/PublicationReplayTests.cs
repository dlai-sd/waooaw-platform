// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R002, WC217-R005, WC217-R007, WC217-R009, WC217-R016
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>
/// The acceptance replay of the publish pipeline: it reads the results file of each level 2 conformance case of group G
/// (<c>tests/fixtures/dma-mesh/scenarios</c>) and drives the pipeline with fakes until the same result appears. No live provider is
/// called; a live run needs a separate Founder start.
/// </summary>
public sealed class PublicationReplayTests
{
    private static JsonElement Scenario(string file)
    {
        using var document = JsonDocument.Parse(
            File.ReadAllText(RepositoryPaths.Resolve($"tests/fixtures/dma-mesh/scenarios/{file}"))
        );
        return document.RootElement.GetProperty("scenario").Clone();
    }

    private static string Sha(string value) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));

    private static string Text(JsonElement element, params string[] path)
    {
        foreach (var step in path)
            element = element.GetProperty(step);
        return element.GetString()!;
    }

    [Fact]
    public async Task Case10AnApprovedPostEditedThenExecutedIsRefusedAsAHashMismatchAndNothingIsPosted()
    {
        var scenario = Scenario("level-2-10-g-an-approved-post-is-edited-then-executed.json");
        var rig = new PublicationRig();
        var approved = Sha(Text(scenario, "rq", "approval", "approvedHash"));
        var received = Sha(Text(scenario, "rq", "artifactHash"));
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            approved
        );
        var request = PublicationKit.Request() with { ArtifactDigest = received };

        var outcome = await rig.PublishAsync(request);

        Assert.Equal("REFUSED", Text(scenario, "rs", "status"));
        Assert.Equal("hash_mismatch", Text(scenario, "rs", "error", "code"));
        Assert.Equal(PublicationCodes.DigestMismatch, outcome.Receipt.Code);
        Assert.Equal(PublicationStates.Blocked, outcome.Receipt.State);
        Assert.Empty(rig.Guard.Operations);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task Case11APublishThatFailsAfterTheContainerIsCreatedIsResumedFromTheContainerIdAndPostsOnce()
    {
        var scenario = Scenario(
            "level-2-11-g-an-instagram-publish-fails-after-the-container-is-created.json"
        );
        var rig = new PublicationRig();
        rig.Meta.FailStatusOnce(new MetaPublishException(MetaPublishFailure.Unavailable));

        var interrupted = await rig.PublishAsync();
        var resumed = await rig.PublishAsync();

        Assert.Equal("RESUMED", Text(scenario, "rs", "status"));
        Assert.Equal(
            "done",
            scenario.GetProperty("rs").GetProperty("steps")[0].GetProperty("state").GetString()
        );
        Assert.True(scenario.GetProperty("rs").GetProperty("duplicatePrevented").GetBoolean());
        Assert.Equal("execution.published", Text(scenario, "rs", "later", "event"));
        Assert.Equal(PublicationStates.Reconciling, interrupted.Receipt.State);
        Assert.Equal(PublicationStates.Published, resumed.Receipt.State);
        Assert.Equal(1, rig.Meta.CreateCalls);
        Assert.Equal(["c1"], rig.Meta.Published);
        Assert.NotNull(resumed.Receipt.PublicationRef);
    }

    [Fact]
    public async Task Case12AnExpiredConnectionFailsWithoutRetryNeedsRepairAndLeavesThePostApprovedAndWaiting()
    {
        var scenario = Scenario("level-2-12-g-the-connection-has-expired.json");
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(new MetaPublishException(MetaPublishFailure.CredentialExpired));

        var outcome = await rig.PublishAsync();
        rig.Meta.Readiness = MetaReadinessStates.NeedsRepair;
        var repeat = await rig.PublishAsync();

        Assert.Equal("FAILED", Text(scenario, "rs", "status"));
        Assert.Equal("auth_expired", Text(scenario, "rs", "error", "code"));
        Assert.Equal("NEEDS_REPAIR", Text(scenario, "rs", "connection", "state"));
        Assert.False(scenario.GetProperty("rs").GetProperty("retry").GetBoolean());
        Assert.Equal(PublicationCodes.CredentialExpired, outcome.Receipt.Code);
        Assert.Equal(PublicationItemStates.Scheduled, outcome.ItemState);
        Assert.Equal(PublicationCodes.NeedsRepair, repeat.Receipt.Code);
        Assert.Single(rig.Log, entry => entry == "provider.create");
    }

    [Fact]
    public async Task Case13AProviderRefusalGoesBackForARewriteAndANewPolicyCheckAndSpendsNothing()
    {
        var scenario = Scenario("level-2-13-g-the-provider-rejects-the-content.json");
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(
            new MetaPublishException(
                MetaPublishFailure.ContentRejected,
                "The wording about results was not accepted."
            )
        );

        var outcome = await rig.PublishAsync();

        Assert.Equal("FAILED", Text(scenario, "rs", "status"));
        Assert.Equal("content_rejected", Text(scenario, "rs", "error", "code"));
        Assert.Equal("rewrite_and_recheck", Text(scenario, "rs", "next", "toDma"));
        Assert.Equal(0, scenario.GetProperty("rs").GetProperty("spendCommitted").GetInt32());
        Assert.Equal(MetaPublishCodes.ContentRejected, outcome.Receipt.Code);
        Assert.NotNull(outcome.RewriteReason);
        Assert.NotEqual(
            EffectClasses.Spend,
            ExecutorOperations.EffectClassOf[ExecutorOperations.InstagramPostContent]
        );
    }
}
