// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R005, WC217-R006, WC217-R009, WC217-R020, WC217-R021, WC217-R022
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>The resume, retry and refusal branches of the publish service that the happy-path tests do not reach.</summary>
public sealed class PublicationServiceResumeTests
{
    private static MetaPublishException Fail(MetaPublishFailure failure) => new(failure);

    private static PublicationCommand Command(JsonElement media, int version = 1) =>
        new(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            Guid.Empty,
            PublicationKit.Item,
            PublicationKit.Slot,
            version,
            "INSTAGRAM",
            new DateOnly(2026, 12, 11),
            PublicationKit.Account,
            "Happy festival from the clinic.",
            media
        );

    private static JsonElement Picture(string kind = "IMAGE", bool ai = false) =>
        JsonSerializer.SerializeToElement(
            new
            {
                mediaKind = kind,
                isAiGenerated = ai,
                assets = new[]
                {
                    new
                    {
                        @ref = "asset-1",
                        digest = PublicationKit.AssetDigest,
                        contentType = "image/jpeg",
                        bytes = 500_000,
                        width = 1080,
                        height = 1350,
                    },
                },
            }
        );

    [Fact]
    public async Task ARateLimitOnContainerCreationIsRetriedOnceBecauseItSpendsNothing()
    {
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(Fail(MetaPublishFailure.RateLimited));

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Published, outcome.Receipt.State);
        Assert.Equal(2, rig.Log.Count(entry => entry == "provider.create"));
        Assert.Equal(1, rig.Meta.CreateCalls);
    }

    [Fact]
    public async Task ARateLimitAtMediaPublishWaitsAndTheNextRequestPublishesBecauseNothingWasPosted()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Fail(MetaPublishFailure.RateLimited));

        var waiting = await rig.PublishAsync();
        var step = MetaPublishStep.Parse((await rig.IntentAsync()).StepRef);
        var resumed = await rig.PublishAsync();

        Assert.Equal(
            (PublicationStates.Reconciling, PublicationCodes.RateLimited),
            (waiting.Receipt.State, waiting.Receipt.Code)
        );
        Assert.False(step!.PublishAttempted);
        Assert.Equal(PublicationStates.Published, resumed.Receipt.State);
        Assert.Equal(["c1"], rig.Meta.Published);
    }

    [Theory]
    [InlineData(
        MetaPublishFailure.ScopeInsufficient,
        PublicationStates.Blocked,
        PublicationCodes.ScopeInsufficient
    )]
    [InlineData(
        MetaPublishFailure.NotConfigured,
        PublicationStates.Blocked,
        PublicationCodes.NotConfigured
    )]
    [InlineData(
        MetaPublishFailure.NotAuthorized,
        PublicationStates.Blocked,
        MetaPublishCodes.EvidenceVerificationRequired
    )]
    [InlineData(
        MetaPublishFailure.Unavailable,
        PublicationStates.Reconciling,
        PublicationCodes.ProviderUnavailable
    )]
    public async Task EveryOtherProviderRefusalIsBlockedOrWaitingWithItsCode(
        MetaPublishFailure failure,
        string state,
        string code
    )
    {
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(Fail(failure));

        var outcome = await rig.PublishAsync();

        Assert.Equal((state, code), (outcome.Receipt.State, outcome.Receipt.Code));
        Assert.Equal(PublicationItemStates.Scheduled, outcome.ItemState);
    }

    [Fact]
    public async Task AnUnexpectedFailureWaitsAndReadsInsteadOfPublishingBlind()
    {
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(new InvalidOperationException("boom"));

        var outcome = await rig.PublishAsync();

        Assert.Equal(
            (PublicationStates.Reconciling, PublicationCodes.ProviderUnavailable),
            (outcome.Receipt.State, outcome.Receipt.Code)
        );
        Assert.DoesNotContain(rig.Log, entry => entry == "provider.publish");
    }

    [Fact]
    public async Task AContainerThatErrorsDuringProcessingFailsTheIntentWithTheRewriteReason()
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.Error, 2207026),
        ]);

        var outcome = await rig.PublishAsync();

        Assert.Equal(
            (PublicationStates.Failed, MetaPublishCodes.ContentRejected),
            (outcome.Receipt.State, outcome.Receipt.Code)
        );
        Assert.NotNull(outcome.RewriteReason);
        Assert.Contains("slot-key-0001", rig.Media.Settled);
    }

    [Fact]
    public async Task AContainerThatExpiresAgainAfterTheRenewalWaitsAndNeverLoops()
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.Expired, null),
        ]);
        rig.Meta.Script["c2"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.Expired, null),
        ]);

        var outcome = await rig.PublishAsync();

        Assert.Equal(
            (PublicationStates.Reconciling, MetaPublishCodes.ContainerExpired),
            (outcome.Receipt.State, outcome.Receipt.Code)
        );
        Assert.Equal(["c1", "c2"], rig.Meta.Created);
        Assert.Empty(rig.Meta.Published);
    }

    [Fact]
    public async Task ARepeatAfterAPublishTimeoutOnlyReadsAndWhenTheProviderPostedItTheReceiptIsSettled()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Fail(MetaPublishFailure.Unavailable));
        await rig.PublishAsync();
        rig.Meta.Published.Add("c1");

        var repeat = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Published, repeat.Receipt.State);
        Assert.Equal("c1", repeat.Receipt.PublicationRef);
        Assert.Single(rig.Log, entry => entry == "provider.publish");
        Assert.Equal(
            PublicationItemStates.Published,
            Assert.Single(rig.Settler.Settlements).ItemState
        );
    }

    [Fact]
    public async Task ABlockedIntentRunsAgainOnceTheConnectionIsRepaired()
    {
        var rig = new PublicationRig();
        rig.Meta.Readiness = MetaReadinessStates.NeedsRepair;
        var blocked = await rig.PublishAsync();
        rig.Meta.Readiness = MetaReadinessStates.Ready;

        var published = await rig.PublishAsync();

        Assert.Equal(PublicationCodes.NeedsRepair, blocked.Receipt.Code);
        Assert.Equal(PublicationStates.Published, published.Receipt.State);
    }

    [Fact]
    public async Task ACommandWithoutAnApprovedArtifactIsRefusedAndAnApprovedOneBuildsTheRequestFromTheItem()
    {
        var rig = new PublicationRig();
        rig.Approvals.Facts = new PublicationApprovalFacts(false, 0, null, null);
        var refused = await rig.Service.PublishInstagramAsync(Command(Picture()), default);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );

        var published = await rig.Service.PublishInstagramAsync(
            Command(Picture(ai: true)),
            default
        );
        var request = rig.Service.BuildRequest(Command(Picture()), PublicationKit.Digest);

        Assert.Equal(PublicationCodes.NotApproved, refused.Receipt.Code);
        Assert.Equal(PublicationStates.Published, published.Receipt.State);
        Assert.Equal(
            PublicationService.IdempotencyKeyOf(
                PublicationKit.Relationship,
                PublicationKit.Slot,
                1,
                ExecutorOperations.InstagramPostContent
            ),
            request.IdempotencyKey
        );
        Assert.Equal(
            (SandboxFamilies.MetaPublish, SandboxTargetKinds.Account, PublicationKit.Account),
            (request.Family, request.TargetKind, request.TargetRef)
        );
        var rendering = InstagramRendering.Read(request.Rendering)!;
        Assert.Equal(
            ("INSTAGRAM", "2026-12-11", "IMAGE"),
            (rendering.PlatformId, rendering.SlotDate, rendering.MediaKind)
        );
        Assert.Single(rendering.Assets);
    }

    [Fact]
    public async Task ACommandWithNoPictureIsRefusedAsInvalidBeforeAnyProviderCallAndTheRequestHashFollowsTheContent()
    {
        var rig = new PublicationRig();

        var outcome = await rig.Service.PublishInstagramAsync(Command(default), default);
        var other = rig.Service.BuildRequest(Command(Picture()), PublicationKit.Digest);
        var same = rig.Service.BuildRequest(Command(Picture()), PublicationKit.Digest);
        var changed = rig.Service.BuildRequest(Command(Picture()), new string('c', 64));

        Assert.Equal(PublicationCodes.InvalidRequest, outcome.Receipt.Code);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
        Assert.Equal(other.CanonicalRequestDigest, same.CanonicalRequestDigest);
        Assert.NotEqual(other.CanonicalRequestDigest, changed.CanonicalRequestDigest);
    }

    [Theory]
    [InlineData(PublicationCodes.SandboxOnly)]
    [InlineData(PublicationCodes.NotApproved)]
    [InlineData(PublicationCodes.DigestMismatch)]
    [InlineData(PublicationCodes.CredentialExpired)]
    [InlineData(PublicationCodes.NeedsRepair)]
    [InlineData(PublicationCodes.AccountUnsupported)]
    [InlineData(PublicationCodes.Stopped)]
    [InlineData(PublicationCodes.KillSwitch)]
    [InlineData(PublicationCodes.KillSwitchUnknown)]
    [InlineData(PublicationCodes.ScopeTargetChanged)]
    [InlineData(MetaPublishCodes.ContainerInProgress)]
    public void EveryRefusalTheOwnerMeetsHasPlainWords(string code)
    {
        Assert.False(string.IsNullOrWhiteSpace(PublicationOwnerMessages.For(code)));
    }

    [Fact]
    public void ACodeWithNoWordsHereIsLeftToTheRoute()
    {
        Assert.Null(PublicationOwnerMessages.For(PublicationCodes.PolicyBlocked));
        Assert.Null(PublicationOwnerMessages.For(null));
    }

    [Fact]
    public void AReelIsCheckedAgainstTheReelLimitsAndAnythingElseIsRefused()
    {
        var rules = CapabilityRuleSet.Seed;
        RenderingAsset Asset(double? seconds, long bytes) =>
            new("a", new string('b', 64), "video/mp4", bytes, null, null, seconds);
        InstagramRendering Reel(RenderingAsset asset, string kind = InstagramRendering.Reel) =>
            new("Clip", kind, [asset], false, "INSTAGRAM", null);

        Assert.Null(
            InstagramRenderingValidator.Validate(
                Reel(Asset(30, 1_000_000)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Reel(Asset(1, 1_000_000)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Reel(Asset(null, 1_000_000)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Reel(Asset(30, rules.MaxReelBytes + 1)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Reel(Asset(30, 1_000), "CAROUSEL"),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(null, rules, PublicationKit.Now)
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                new("x", "IMAGE", [], false, "INSTAGRAM", null),
                rules,
                PublicationKit.Now
            )
        );
    }

    [Fact]
    public void AnImageOutsideTheSizeOrAspectLimitsIsRefusedAndAMalformedRenderingReadsAsNothing()
    {
        var rules = CapabilityRuleSet.Seed;
        RenderingAsset Image(long bytes, int? width, int? height) =>
            new("a", new string('b', 64), "image/jpeg", bytes, width, height, null);
        InstagramRendering Of(RenderingAsset asset) =>
            new("Hi", InstagramRendering.Image, [asset], false, "INSTAGRAM", null);

        Assert.Null(
            InstagramRenderingValidator.Validate(
                Of(Image(1_000, 1080, 1350)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Of(Image(rules.MaxImageBytes + 1, 1080, 1350)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Of(Image(1_000, 100, 100)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Of(Image(1_000, 1440, 100)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                Of(Image(1_000, null, null)),
                rules,
                PublicationKit.Now
            )
        );
        Assert.Null(InstagramRendering.Read(JsonSerializer.SerializeToElement("text")));
        var lenient = InstagramRendering.Read(
            JsonSerializer.SerializeToElement(
                new { assets = new object[] { "x", new { @ref = "r" } } }
            )
        )!;
        Assert.Equal(InstagramRendering.Image, lenient.MediaKind);
        Assert.Single(lenient.Assets);
    }
}
